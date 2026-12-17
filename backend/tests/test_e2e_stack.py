"""Synthetic catalog writes confined to disposable test databases."""

import signal
import subprocess
import sys
import time
from pathlib import Path
from unittest.mock import MagicMock

import e2e_stack as launcher
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import URL, text

SOURCE = URL.create(
    "postgresql+psycopg", host="localhost", database="at_e2e_" + "a" * 32
)


def test_guard(monkeypatch: pytest.MonkeyPatch) -> None:
    target = SOURCE.set(database="at_e2e_" + "b" * 32)
    assert launcher.guard(SOURCE, target) == target.database
    for unsafe in (
        SOURCE,
        SOURCE.set(port=5433),
        target.set(database="other"),
        target.set(host="remote"),
    ):
        with pytest.raises(ValueError):
            launcher.guard(SOURCE, unsafe)
    monkeypatch.setenv("PGHOSTADDR", "192.0.2.1")
    with pytest.raises(ValueError):
        launcher.guard(SOURCE, target)


def test_creation_failure(monkeypatch: pytest.MonkeyPatch) -> None:
    factory = MagicMock()
    monkeypatch.setattr(launcher, "create_engine", factory)
    monkeypatch.setattr(
        launcher, "engine", MagicMock(return_value=MagicMock(url=SOURCE))
    )
    control = factory.return_value.connect.return_value.__enter__.return_value
    result = MagicMock()
    result.scalar_one.return_value = "postgres"
    control.exec_driver_sql.side_effect = [result, PermissionError]
    with pytest.raises(PermissionError), launcher.stack():
        pytest.fail("unexpected startup")
    assert control.exec_driver_sql.call_count == 2


def assert_removed(name: str) -> None:
    with launcher.engine().connect() as db:
        assert not db.scalar(
            text("SELECT 1 FROM pg_database WHERE datname=:name"), {"name": name}
        )


@pytest.mark.postgres
def test_startup_failure(monkeypatch: pytest.MonkeyPatch) -> None:
    names = []

    def fail(db: launcher.Connection) -> None:
        names.append(db.exec_driver_sql("SELECT current_database()").scalar_one())
        raise RuntimeError("fixture failure")

    monkeypatch.setattr(launcher, "seed", fail)
    with pytest.raises(RuntimeError, match="fixture failure"), launcher.stack():
        pytest.fail("unexpected startup")
    assert_removed(names[0])


@pytest.mark.postgres
def test_two_runs() -> None:
    base = "/api/v1/entities"
    names = set()
    for _ in range(2):
        with launcher.stack() as name, TestClient(launcher.app) as client:
            names.add(name)
            assert client.get("/api/v1/health").json()["database"] == "ok"
            items = client.get(base + "?limit=200").json()["items"]
            assert sum(item["entity_type"] == "designer" for item in items) == 104
            assert any(item["canonical_name"] == "Undercover" for item in items)
            assert client.get(base + "?q=Fixture").json()["items"] == []
            assert (
                client.post(
                    base, json={"entity_type": "designer", "canonical_name": "Fixture"}
                ).status_code
                == 201
            )
            assert len(client.get(base + "?q=Fixture").json()["items"]) == 1
        assert_removed(name)
    assert len(names) == 2


@pytest.mark.postgres
@pytest.mark.parametrize(
    "channel",
    ["stdin", "break"]
    if sys.platform == "win32"
    else ["stdin", "interrupt", "terminate"],
)
def test_launcher_shutdown(channel: str, tmp_path: Path) -> None:
    log = tmp_path / "launcher.log"
    flags = subprocess.CREATE_NEW_PROCESS_GROUP if sys.platform == "win32" else 0
    with (
        log.open("w") as output,
        subprocess.Popen(
            [sys.executable, "-m", "tests.e2e_stack", "--port", "0", "--stop-on-eof"],
            stdin=subprocess.PIPE,
            stdout=output,
            stderr=output,
            creationflags=flags,
        ) as child,
    ):
        assert child.stdin is not None
        try:
            deadline = time.monotonic() + 30
            while "Uvicorn running on" not in log.read_text():
                assert child.poll() is None and time.monotonic() < deadline, (
                    log.read_text()
                )
                time.sleep(0.05)
            name = next(
                line
                for line in log.read_text().splitlines()
                if line.startswith("at_e2e_")
            )
            if channel == "stdin":
                child.stdin.close()
            elif sys.platform == "win32":
                child.send_signal(signal.CTRL_BREAK_EVENT)
            else:
                child.send_signal(
                    signal.SIGINT if channel == "interrupt" else signal.SIGTERM
                )
            assert child.wait(timeout=15) == 0, log.read_text()
        finally:
            child.stdin.close()
            child.wait(timeout=15)
    assert_removed(name)
