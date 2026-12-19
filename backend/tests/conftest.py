"""Synthetic test databases. PostgreSQL schemas live only inside rolled-back transactions."""

from collections.abc import Iterator
from uuid import uuid4

import pytest
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.ext.compiler import compiles


@compiles(JSONB, "sqlite")
def fixture_json(*args: object, **kwargs: object) -> str:
    return "JSON"


from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import Connection, create_engine
from sqlalchemy.schema import CreateSchema

from alembic import command
from app.api.routes.catalog import connection
from app.core.database import engine
from app.main import app
from app.models import tables as t
from app.repositories.seed import seed


@pytest.fixture
def postgres() -> Iterator[Connection]:
    with engine().connect() as db:
        transaction = db.begin()
        try:
            schema = "fixture_" + uuid4().hex
            db.execute(CreateSchema(schema))
            db.exec_driver_sql(f"SET LOCAL search_path TO {schema}")
            config = Config("alembic.ini")
            config.attributes["connection"] = db
            command.upgrade(config, "head")
            yield db
        finally:
            transaction.rollback()


@pytest.fixture(params=["memory", pytest.param("postgres", marks=pytest.mark.postgres)])
def empty_db(request: pytest.FixtureRequest) -> Iterator[Connection]:
    if request.param == "postgres":
        pg = request.getfixturevalue("postgres")
        yield pg
        return
    # Offline catalog fixture only. PostgreSQL exercises the actual migration.
    memory = create_engine("sqlite://", connect_args={"check_same_thread": False})
    with memory.connect() as conn:
        t.metadata.create_all(
            conn,
            tables=[
                t.users,
                t.workspaces,
                t.workspace_members,
                t.entities,
                t.metadata.tables["search_plans"],
                t.entity_social_settings,
                t.entity_aliases,
                t.entity_relationships,
                t.keywords,
                t.keyword_entity_links,
                t.data_sources,
                t.ingestion_runs,
                t.trend_scores,
                t.observations,
                t.keyword_discoveries,
                t.discovery_evidence,
                t.source_records,
            ],
        )
        yield conn


@pytest.fixture
def db(empty_db: Connection) -> Connection:
    seed(empty_db)
    return empty_db


@pytest.fixture
def client(db: Connection) -> Iterator[TestClient]:
    def fixture_connection() -> Iterator[Connection]:
        with db.begin_nested():
            yield db

    app.dependency_overrides[connection] = fixture_connection
    try:
        with TestClient(app) as test:
            yield test
    finally:
        app.dependency_overrides.clear()
