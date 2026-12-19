"""Synthetic facts and offline model responses."""

import json
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, date, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any
from unittest.mock import MagicMock
from uuid import uuid4

import httpx
import pytest
import sqlalchemy as sa
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy.dialects.postgresql import TSVECTOR
from sqlalchemy.ext.compiler import compiles

from app import worker
from app.core.errors import Problem
from app.providers.planner import Options
from app.repositories import plans as repo
from app.repositories.seed import OWNER, WORKSPACE, stable_id
from app.services.plans import generate


@compiles(TSVECTOR, "sqlite")
def vector(*args: object, **kwargs: object) -> str:
    return "TEXT"


@pytest.fixture
def options() -> Options:
    return Options(
        openai_api_key=SecretStr("synthetic-only"),
        openai_model="fixture",
        openai_verified_model="fixture",
        openai_context_tokens=10000,
        openai_input_usd_per_million=Decimal(1),
        openai_output_usd_per_million=Decimal(2),
        openai_monthly_budget_usd=Decimal(1),
    )


@pytest.fixture
def engine(db: sa.Connection) -> MagicMock:
    if db.dialect.name == "sqlite":
        for table in (repo.nodes, repo.claims, repo.calls):
            table.create(db)
    brand = stable_id("Dior")
    db.execute(
        repo.nodes.insert().values(
            id=brand, workspace_id=WORKSPACE, kind="designer", catalog_id=brand
        )
    )
    for name, start, end in [
        ("Hedi Slimane", 2000, 2007),
        ("Kris Van Assche", 2007, 2018),
    ]:
        person = uuid4()
        db.execute(
            repo.nodes.insert().values(
                id=person, workspace_id=WORKSPACE, kind="person", canonical_name=name
            )
        )
        db.execute(
            repo.claims.insert().values(
                id=uuid4(),
                workspace_id=WORKSPACE,
                subject_id=person,
                object_entity_id=brand,
                claim_id=str(start),
                predicate="creative_director_of",
                valid_from=date(start, 1, 1),
                valid_to=date(end, 1, 1),
                from_precision="year",
                to_precision="year",
                confidence="high",
                verification="corroborated",
                created_by=OWNER,
                note="private-note",
            )
        )
    db.execute(
        repo.claims.insert().values(
            id=uuid4(),
            workspace_id=WORKSPACE,
            subject_id=brand,
            claim_id="native",
            predicate="known_as",
            value="ディオール",
            value_type="text",
            confidence="high",
            verification="single_source",
            created_by=OWNER,
        )
    )
    result = MagicMock()
    result.begin.return_value.__enter__.return_value = db
    return result


def fake(options: Options, payload: str) -> dict[str, Any]:
    assert "private-note" not in payload and "synthetic-only" not in payload
    choices = json.loads(payload)["choices"]
    return {
        "usage": {"prompt_tokens": 100, "completion_tokens": 50},
        "choices": [
            {
                "finish_reason": "stop",
                "message": {"content": json.dumps({"queries": choices})},
            }
        ],
    }


def test_generate(db: sa.Connection, engine: MagicMock, options: Options) -> None:
    batch = generate(engine, "dior", True, options, fake)
    assert {x.query for x in batch.queries if x.family == "creator_brand"} == {
        "Hedi Slimane Dior",
        "Kris Van Assche Dior",
    }
    assert any(x.query == "ディオール" and x.requires_evidence for x in batch.queries)
    assert all(
        x.requires_evidence or x.family in ("name", "creator_brand")
        for x in batch.queries
    )
    assert not repo.read(db, WORKSPACE)
    assert db.scalar(sa.select(repo.calls.c.usd)) == Decimal("0.0002")
    for mode in ("malformed", "tenure", "citation"):

        def bad(opt: Options, payload: str, mode: str = mode) -> dict[str, Any]:
            response = fake(opt, payload)
            message = response["choices"][0]["message"]
            if mode == "malformed":
                message["content"] = "synthetic-only"
            elif mode == "citation":
                message["content"] = message["content"].replace("catalog:", "invented:")
            else:
                message["content"] = message["content"].replace(
                    "Kris Van Assche", "Hedi Slimane"
                )
            return response

        with pytest.raises(ValueError, match="Malformed|untraceable"):
            generate(engine, "dior", False, options, bad)
    generate(engine, "saint-laurent", False, options, fake)
    assert repo.read(db, WORKSPACE)[0].seed == "saint-laurent"
    assert not repo.read(db, WORKSPACE, "dior")
    assert db.scalar(sa.select(sa.func.sum(repo.calls.c.usd))) == Decimal("0.001")

    def failed(opt: Options, payload: str) -> dict[str, Any]:
        raise RuntimeError("synthetic-only")

    with pytest.raises(ValueError, match="reservation retained") as error:
        generate(engine, "dior", True, options, failed)
    assert "synthetic-only" not in str(error.value)
    assert db.scalar(sa.select(sa.func.sum(repo.calls.c.usd))) == Decimal("0.015096")


def test_review(
    db: sa.Connection, client: TestClient, engine: MagicMock, options: Options
) -> None:
    generate(engine, "dior", False, options, fake)
    path = "/api/v1/discovery/plans"
    params = {"seed": "dior", "limit": "1"}
    result = client.get(path, params=params).json()
    item = result["items"][0]
    params["cursor"] = result["page"]["next_cursor"]
    assert client.get(path, params=params).json()["items"][0]["id"] != item["id"]
    other = uuid4()
    assert not repo.read(db, other)
    with pytest.raises(Problem) as error:
        repo.decide(db, other, repo.read(db, WORKSPACE)[0].id, "approved")
    assert error.value.status == 404
    from app.api.routes.catalog import current_context
    from app.main import app
    from app.repositories.catalog import RequestContext

    app.dependency_overrides[current_context] = lambda: RequestContext(OWNER, other)
    try:
        assert client.get(path, params={"seed": "dior"}).json()["items"] == []
        assert (
            client.patch(
                path + "/" + item["id"], json={"status": "approved"}
            ).status_code
            == 404
        )
    finally:
        app.dependency_overrides.pop(current_context)
    items = client.get(path, params={"seed": "dior"}).json()["items"]
    assert all(
        i["status"] == ("proposed" if i["requires_evidence"] else "approved")
        for i in items
    )
    auto = next(i for i in items if i["status"] == "approved")
    assert (
        client.patch(path + "/" + auto["id"], json={"status": "rejected"}).json()[
            "status"
        ]
        == "rejected"
    )
    item = next(i for i in items if i["status"] == "proposed")
    url = path + "/" + item["id"]
    assert client.patch(url, json={"status": "approved"}).json()["status"] == "approved"
    assert client.patch(url, json={"status": "rejected"}).status_code == 409


def test_budget(tmp_path: Path, options: Options) -> None:
    for key, value in [
        ("openai_api_key", SecretStr("")),
        ("openai_monthly_budget_usd", Decimal(0)),
        ("openai_verified_model", ""),
    ]:
        with pytest.raises(ValueError):
            options.model_copy(update={key: value}).check()
    engine = sa.create_engine("sqlite:///" + str(tmp_path / "calls.db"))
    repo.calls.create(engine)

    def attempt(i: int) -> bool:
        try:
            with engine.begin() as db:
                repo.reserve(db, "fixture", Decimal(1), Decimal(1))
                return True
        except ValueError:
            return False

    with ThreadPoolExecutor(2) as pool:
        assert sum(pool.map(attempt, range(2))) == 1
    engine.dispose()


def test_saint_laurent(
    db: sa.Connection, client: TestClient, engine: MagicMock, options: Options
) -> None:
    brand = stable_id("Saint Laurent")
    db.execute(
        repo.nodes.insert().values(
            id=brand, workspace_id=WORKSPACE, kind="designer", catalog_id=brand
        )
    )
    director, founder = uuid4(), uuid4()
    for uid, name in [
        (director, "Anthony Vaccarello"),
        (founder, "Yves Saint Laurent"),
    ]:
        db.execute(
            repo.nodes.insert().values(
                id=uid, workspace_id=WORKSPACE, kind="person", canonical_name=name
            )
        )
    expected = {}
    for person, start, precision, end in [
        (director, date(2016, 1, 1), "year", None),
        (director, date(2016, 4, 1), "month", date(2026, 10, 9)),
        (founder, date(1961, 1, 1), "year", None),
    ]:
        uid = uuid4()
        db.execute(
            repo.claims.insert().values(
                id=uid,
                workspace_id=WORKSPACE,
                subject_id=person,
                object_entity_id=brand,
                claim_id=str(uid),
                predicate="creative_director_of",
                valid_from=start,
                from_precision=precision,
                valid_to=end,
                to_precision="day" if end else None,
                confidence="high",
                verification="single_source",
                created_by=OWNER,
            )
        )
        if person == director:
            expected[str(uid)] = (
                str(start),
                precision,
                str(end) if end else None,
                "day" if end else None,
            )
    generate(engine, "saint-laurent", False, options, fake)
    items = client.get(
        "/api/v1/discovery/plans", params={"seed": "saint-laurent"}
    ).json()["items"]
    assert all(
        not re.search("[0-9]{4}", x["query"]) and x["family"] != "name_era"
        for x in items
    )
    creators = [x for x in items if x["family"] == "creator_brand"]
    assert sorted(x["query"] for x in creators) == [
        "Anthony Vaccarello Saint Laurent",
        "Yves Saint Laurent",
    ]
    item = next(x for x in creators if x["query"].startswith("Anthony"))
    assert set(expected) <= set(item["claim_ids"])
    assert {
        t["claim_id"]: (
            t["tenure_from"],
            t["from_precision"],
            t["tenure_to"],
            t["to_precision"],
        )
        for t in item["tenures"]
    } == expected


@pytest.mark.parametrize(
    "status,code,reason",
    [
        (400, "invalid", "rejected"),
        (401, "invalid", "authentication"),
        (403, "invalid", "access denied"),
        (404, "model_not_found", "model not found"),
        (429, "insufficient_quota", "quota exhausted"),
        (429, "rate_limit_exceeded", "rate limit"),
        (404, "other", ""),
        (429, "other", ""),
        (500, "invalid", ""),
        (200, "missing", ""),
        (0, "timeout", ""),
        (0, "network", ""),
    ],
)
def test_refusal(
    db: sa.Connection,
    engine: MagicMock,
    options: Options,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    status: int,
    code: str,
    reason: str,
) -> None:
    amount = options.cost(10000, 2048)
    options.openai_monthly_budget_usd = amount
    post = MagicMock(
        return_value=httpx.Response(
            status or 500,
            request=httpx.Request("POST", "https://fixture.invalid"),
            json={"error": {"code": code, "message": "private synthetic-only"}},
        )
    )
    if not status:
        post.side_effect = (
            httpx.ReadTimeout("private")
            if code == "timeout"
            else httpx.ConnectError("private")
        )
    monkeypatch.setattr(httpx, "post", post)
    monkeypatch.setattr(worker, "engine", lambda: engine)
    monkeypatch.setattr("app.providers.planner.Options", lambda: options)
    monkeypatch.setattr("sys.argv", ["worker", "plan", "--seed", "dior"])
    assert worker.main() == 1
    output = capsys.readouterr().out
    assert (reason or "reservation retained") in output
    assert "private" not in output and "synthetic-only" not in output
    row = db.execute(sa.select(repo.calls)).one()
    assert (row.input_tokens, row.output_tokens, row.usd) == (
        (0, 0, 0) if reason else (None, None, amount)
    )
    if reason:
        repo.reserve(db, "fixture", amount, amount)
    else:
        with pytest.raises(ValueError, match="budget"):
            repo.reserve(db, "fixture", amount, amount)


def test_historical(
    db: sa.Connection, engine: MagicMock, monkeypatch: pytest.MonkeyPatch
) -> None:
    uid = uuid4()
    day = datetime(2026, 12, 17, tzinfo=UTC)
    db.execute(
        repo.calls.insert().values(
            id=uid, created_at=day, model="fixture", usd=Decimal("0.4223072")
        )
    )
    monkeypatch.setattr(worker, "engine", lambda: engine)
    monkeypatch.setattr(
        "sys.argv", ["worker", "settle-refusal", "--id", str(uid), "--model", "fixture"]
    )
    for field, value, original in [
        ("model", "other", "fixture"),
        ("usd", Decimal("0.41"), Decimal("0.4223072")),
        ("usd", Decimal("0.42"), Decimal("0.4223072")),
        ("created_at", day.replace(day=18), day),
        ("input_tokens", 1, None),
        ("output_tokens", 1, None),
    ]:
        db.execute(repo.calls.update().values({field: value}))
        assert worker.main() == 1
        db.execute(repo.calls.update().values({field: original}))
    with pytest.raises(ValueError):
        repo.release_refusal(db, uuid4(), historical_model="fixture")
    assert worker.main() == 0
    assert worker.main() == 1
    row = db.execute(sa.select(repo.calls)).one()
    assert (row.input_tokens, row.output_tokens, row.usd) == (0, 0, 0)
