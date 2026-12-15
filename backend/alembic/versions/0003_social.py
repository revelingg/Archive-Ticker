"""Scoped social settings and excerpt retention."""

import sqlalchemy as sa

from alembic import op

revision = "0003"
down_revision = "0002"


def upgrade() -> None:
    op.create_unique_constraint(
        "uq_entities_workspace_id_id", "entities", ["workspace_id", "id"]
    )
    op.create_table(
        "entity_social_settings",
        sa.Column("workspace_id", sa.UUID, primary_key=True),
        sa.Column("entity_id", sa.UUID, primary_key=True),
        sa.Column("search_query", sa.Text, nullable=False),
        sa.Column("instagram_hashtag", sa.Text, nullable=False),
        sa.Column("instagram_profile", sa.Text),
        sa.ForeignKeyConstraint(
            ["workspace_id", "entity_id"],
            ["entities.workspace_id", "entities.id"],
            ondelete="RESTRICT",
            name="fk_social_entity",
        ),
        sa.Index("ix_entity_social_settings_workspace_id", "workspace_id"),
        sa.CheckConstraint(
            "instagram_profile IN ('ysl','dior')", name="ck_social_brand"
        ),
    )
    op.add_column(
        "source_records", sa.Column("excerpt_redacted_at", sa.DateTime(timezone=True))
    )
    op.add_column(
        "source_records",
        sa.Column("source_status", sa.Text, nullable=False, server_default="active"),
    )
    op.create_check_constraint(
        "ck_source_records_status",
        "source_records",
        "source_status IN ('active','deleted')",
    )


def downgrade() -> None:
    op.drop_constraint("ck_source_records_status", "source_records", type_="check")
    op.drop_column("source_records", "source_status")
    op.drop_column("source_records", "excerpt_redacted_at")
    op.drop_table("entity_social_settings")
    op.drop_constraint("uq_entities_workspace_id_id", "entities", type_="unique")
