"""PostgreSQL 16 integration tests with synthetic, disabled source data."""

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from sqlalchemy import Connection, inspect, select
from sqlalchemy.exc import IntegrityError

from app.models import tables as t
from app.repositories.seed import WORKSPACE, seed, stable_id

pytestmark = pytest.mark.postgres


def test_from_empty(postgres: Connection) -> None:
    inspector = inspect(postgres)
    expected = {
        "search_plans",
        "planner_calls",
        "kb_sources",
        "kb_entities",
        "news_items",
        "kb_claims",
        "news_mentions",
        "catalysts",
        "kb_claim_citations",
        "kb_claim_origins",
        "kb_terms",
        "users",
        "workspaces",
        "workspace_members",
        "entities",
        "entity_social_settings",
        "entity_aliases",
        "entity_relationships",
        "keywords",
        "keyword_aliases",
        "keyword_entity_links",
        "data_sources",
        "ingestion_runs",
        "source_records",
        "observations",
        "trend_scores",
        "keyword_discoveries",
        "discovery_evidence",
    }
    assert set(inspector.get_table_names()) == expected | {"alembic_version"}
    for name in expected:
        table = t.metadata.tables[name]
        assert inspector.get_pk_constraint(name)["name"] == f"pk_{name}"
        assert {c["name"]: c["nullable"] for c in inspector.get_columns(name)} == {
            c.name: c.nullable for c in table.c
        }
        indexes = {idx["name"] for idx in inspector.get_indexes(name)}
        assert {idx.name for idx in table.indexes} <= indexes
        assert {c["name"] for c in inspector.get_check_constraints(name)} == {
            rule.name for rule in table.constraints if str(rule.name).startswith("ck_")
        }
        for fk in inspector.get_foreign_keys(name):
            assert fk["options"]["ondelete"] == "RESTRICT"
            assert f"ix_{name}_{fk['constrained_columns'][0]}" in indexes


def test_missingness_and_retries(postgres: Connection) -> None:
    seed(postgres)
    now = datetime.now(UTC)
    source, run = uuid4(), uuid4()
    postgres.execute(
        t.data_sources.insert().values(
            id=source,
            name="Synthetic fixture",
            provider_type="fixture",
            documentation_url="https://fixture.invalid",
            configuration_json={},
            created_at=now,
            updated_at=now,
        )
    )
    assert postgres.execute(
        select(t.data_sources.c.enabled, t.data_sources.c.approval_status).where(
            t.data_sources.c.id == source
        )
    ).one() == (False, "pending")
    with pytest.raises(IntegrityError), postgres.begin_nested():
        postgres.execute(
            t.data_sources.update()
            .where(t.data_sources.c.id == source)
            .values(enabled=True)
        )
    postgres.execute(
        t.ingestion_runs.insert().values(
            id=run,
            workspace_id=WORKSPACE,
            data_source_id=source,
            started_at=now,
            status="running",
            records_seen=0,
            records_inserted=0,
            records_skipped=0,
            request_json={},
            warnings_json=[],
        )
    )
    observation = t.observations.insert().values(
        workspace_id=WORKSPACE,
        entity_id=stable_id("Undercover"),
        data_source_id=source,
        ingestion_run_id=run,
        metric_name="fixture",
        metric_unit="count",
        measured_at=now,
        collected_at=now,
        methodology_version="fixture",
        signal_family="search_interest",
        value_nature="raw",
        quality_status="unknown",
        metadata_json={},
        collection_key="fixture",
        revision=0,
        created_at=now,
    )
    with pytest.raises(IntegrityError), postgres.begin_nested():
        postgres.execute(observation.values(id=uuid4(), metric_value=0))
    postgres.execute(observation.values(id=uuid4()))
    with pytest.raises(IntegrityError), postgres.begin_nested():
        postgres.execute(observation.values(id=uuid4()))
    postgres.execute(
        observation.values(
            id=uuid4(),
            collection_key="second",
            quality_status="measured",
            metric_value=0,
        )
    )
