"""Check PostgreSQL DDL without connecting to a server."""

from io import StringIO

from alembic.config import Config
from sqlalchemy.dialects.postgresql import dialect
from sqlalchemy.schema import CreateColumn, CreateIndex, CreateTable

from alembic import command
from app.models.tables import metadata


def test_baseline_sql() -> None:
    buffer = StringIO()
    command.upgrade(Config("alembic.ini", output_buffer=buffer), "head", sql=True)
    sql = " ".join(buffer.getvalue().split())
    assert sql.count("CREATE TABLE ") == 29
    assert sql.endswith("COMMIT;")
    for table in metadata.sorted_tables:
        # Alembic may emit the same named constraints in a different order.
        ddl = " ".join(str(CreateTable(table).compile(dialect=dialect())).split())
        if table.name in {"observations", "trend_scores"}:
            constraint = f"CONSTRAINT uq_{table.name}_scope UNIQUE (workspace_id, id)"
            assert f"ALTER TABLE {table.name} ADD {constraint};" in sql
            ddl = ddl.replace(", " + constraint, "")
        if table.name == "observations":
            definition = str(
                CreateColumn(table.c.kb_entity_id).compile(dialect=dialect())
            )
            assert f"ALTER TABLE observations ADD COLUMN {definition};" in sql
            assert (
                "ALTER TABLE observations DROP CONSTRAINT ck_observations_subject;"
                in sql
            )
            assert "ALTER TABLE observations ADD CONSTRAINT fk_niche_subject" in sql
            assert (
                "ALTER TABLE observations ADD CONSTRAINT ck_observations_subject" in sql
            )
            ddl = ddl.replace(definition + ", ", "")
        if table.name == "search_plans":
            definition = str(CreateColumn(table.c.tenures).compile(dialect=dialect()))
            added = definition.replace(" NOT NULL", " DEFAULT '[]' NOT NULL")
            assert f"ALTER TABLE search_plans ADD COLUMN {added};" in sql
            assert "ALTER TABLE search_plans ALTER COLUMN tenures DROP DEFAULT;" in sql
            ddl = ddl.replace(definition + ", ", "")
            for column in ("auto_policy", "empty_cycles", "retirement_reason"):
                definition = str(
                    CreateColumn(table.c[column]).compile(dialect=dialect())
                )
                assert f"ALTER TABLE search_plans ADD COLUMN {definition};" in sql
                ddl = ddl.replace(definition + ", ", "")
        if table.name == "discovery_evidence":
            definition = str(CreateColumn(table.c.is_rising).compile(dialect=dialect()))
            assert f"ALTER TABLE discovery_evidence ADD COLUMN {definition};" in sql
            ddl = ddl.replace(definition + ", ", "")
        if table.name == "source_records":
            for column in ("excerpt_redacted_at", "source_status"):
                definition = str(
                    CreateColumn(table.c[column]).compile(dialect=dialect())
                )
                assert f"ALTER TABLE source_records ADD COLUMN {definition};" in sql
                ddl = ddl.replace(definition + ", ", "")
        for part in ddl.removesuffix(" )").split(", CONSTRAINT "):
            assert part in sql
        for index in table.indexes:
            expected = " ".join(
                str(CreateIndex(index).compile(dialect=dialect())).split()
            )
            assert expected in sql
