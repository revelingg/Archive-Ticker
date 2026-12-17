"""Disposable local PostgreSQL stack for writing browser tests."""

import argparse
import os
import re
import signal
from collections.abc import Iterator
from contextlib import contextmanager
from uuid import uuid4

import uvicorn
from alembic.config import Config
from sqlalchemy import URL, Connection, create_engine

from alembic import command
from app.api.routes.catalog import connection
from app.core.database import engine
from app.main import app
from app.repositories.seed import seed


def guard(source: URL, target: URL) -> str:
    """Accept only a database substitution on an unambiguous local URL."""
    name = target.database or ""
    if (
        source.host not in {"localhost", "127.0.0.1", "::1"}
        or source.query
        or any(os.getenv(key) for key in ("PGSERVICE", "PGHOSTADDR", "PGOPTIONS"))
        or source.database == name
        or source == target
        or source.set(database=name) != target
        or not re.fullmatch("at_e2e_[0-9a-f]{32}", name)
    ):
        raise ValueError("Unsafe e2e database target")
    return name


def verify(db: Connection, expected: str) -> None:
    if db.exec_driver_sql("SELECT current_database()").scalar_one() != expected:
        raise RuntimeError("Unexpected PostgreSQL database")


@contextmanager
def stack() -> Iterator[str]:
    """Bind the API for one run and clean up only after successful creation."""
    source = engine().url
    target = source.set(database="at_e2e_" + uuid4().hex)
    name = guard(source, target)
    args = {
        "connect_timeout": 3,
        "options": "-c timezone=UTC",
        "hostaddr": "::1" if source.host == "::1" else "127.0.0.1",
    }
    maintenance = "template1" if source.database == "postgres" else "postgres"
    admin = create_engine(
        source.set(database=maintenance),
        connect_args=args,
        isolation_level="AUTOCOMMIT",
    )
    isolated = create_engine(target, connect_args=args)

    def local_connection() -> Iterator[Connection]:
        with isolated.begin() as db:
            verify(db, name)
            yield db

    try:
        with admin.connect() as control:
            verify(control, maintenance)
            control.exec_driver_sql(f'CREATE DATABASE "{name}" TEMPLATE template0')
            try:
                with isolated.begin() as db:
                    verify(db, name)
                    config = Config("alembic.ini")
                    config.attributes["connection"] = db
                    command.upgrade(config, "head")
                    seed(db)
                previous = app.dependency_overrides.copy()
                app.dependency_overrides[connection] = local_connection
                try:
                    yield name
                finally:
                    app.dependency_overrides = previous
            finally:
                isolated.dispose()
                guard(engine().url, target)
                verify(control, maintenance)
                control.exec_driver_sql(
                    f'DROP DATABASE "{name}"'  # sanitize: allow exact UUID database created by this run
                )
    finally:
        admin.dispose()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8010)
    port = parser.parse_args().port
    signal.signal(signal.SIGTERM, signal.default_int_handler)
    try:
        with stack():
            uvicorn.run(app, host="127.0.0.1", port=port)
    except KeyboardInterrupt:
        pass
