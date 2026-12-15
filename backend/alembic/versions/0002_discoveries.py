"""Workspace discovery candidates and supporting records."""

import sqlalchemy as sa

from alembic import op

revision = "0002"
down_revision = "0001"
metadata = sa.MetaData(
    naming_convention={
        "pk": "pk_%(table_name)s",
        "fk": "fk_%(table_name)s_%(column_0_name)s",
        "ix": "ix_%(table_name)s_%(column_0_name)s",
    }
)


for table in (
    "workspaces",
    "users",
    "entities",
    "keywords",
    "source_records",
    "data_sources",
):
    sa.Table(table, metadata, sa.Column("id", sa.UUID, primary_key=True))


def reference(name: str, table: str, optional: bool = False) -> sa.Column:
    return sa.Column(
        name,
        sa.UUID,
        sa.ForeignKey(table + ".id", ondelete="RESTRICT"),
        nullable=optional,
        index=True,
    )


keyword_discoveries = sa.Table(
    "keyword_discoveries",
    metadata,
    sa.Column("id", sa.UUID, primary_key=True),
    reference("workspace_id", "workspaces"),
    sa.Column("candidate_text", sa.Text, nullable=False),
    sa.Column("normalized_candidate", sa.Text, nullable=False),
    sa.Column("candidate_type", sa.Text, nullable=False),
    sa.Column("first_seen_at", sa.DateTime(timezone=True), nullable=False),
    reference("data_source_id", "data_sources", True),
    reference("merged_into_keyword_id", "keywords", True),
    reference("merged_into_entity_id", "entities", True),
    reference("related_entity_id", "entities", True),
    reference("source_record_id", "source_records", True),
    sa.Column("evidence_count", sa.Integer, nullable=False),
    sa.Column("confidence", sa.Numeric, nullable=False),
    sa.Column("status", sa.Text, nullable=False),
    sa.Column("discovery_reason", sa.Text, nullable=False),
    sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    sa.Column("reviewed_at", sa.DateTime(timezone=True)),
    reference("reviewed_by_user_id", "users", True),
    sa.Column("review_note", sa.Text),
    sa.CheckConstraint("evidence_count >= 0", name="ck_discoveries_count"),
    sa.CheckConstraint(
        "status IN ('pending','approved','rejected','needs_review','merged')",
        name="ck_discoveries_status",
    ),
    sa.CheckConstraint(
        "(status='merged') = (merged_into_entity_id IS NOT NULL OR merged_into_keyword_id IS NOT NULL)",
        name="ck_discoveries_merge",
    ),
    sa.Index("ix_discovery_review", "workspace_id", "status", "created_at"),
    sa.Index("ix_discovery_term", "workspace_id", "normalized_candidate"),
)
discovery_evidence = sa.Table(
    "discovery_evidence",
    metadata,
    reference("discovery_id", "keyword_discoveries"),
    reference("source_record_id", "source_records"),
    sa.Column("id", sa.UUID, primary_key=True),
    sa.UniqueConstraint(
        "discovery_id", "source_record_id", name="uq_discovery_evidence_pair"
    ),
)


def upgrade() -> None:
    for target in (keyword_discoveries, discovery_evidence):
        target.create(op.get_bind())


def downgrade() -> None:
    op.drop_table("discovery_evidence")
    op.drop_table("keyword_discoveries")
