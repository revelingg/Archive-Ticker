import sqlalchemy as sa

from app.models.knowledge import field


def register_plans(metadata: sa.MetaData) -> None:
    p = sa.Table(
        "search_plans",
        metadata,
        sa.Column("id", sa.UUID, primary_key=True),
        field("workspace_id", sa.UUID),
        field("seed_id", sa.UUID),
        field("query"),
        field("family"),
        field("tier"),
        field("requires_evidence", sa.Boolean),
        field("claim_ids", sa.JSON),
        field("tenures", sa.JSON),
        field("model"),
        field("prompt_version"),
        field("created_at", sa.DateTime(timezone=True)),
        field("status"),
        field("auto_policy", sa.Text, True),
        sa.Column("empty_cycles", sa.Integer, nullable=False, server_default="0"),
        field("retirement_reason", sa.Text, True),
        sa.CheckConstraint(
            "status IN ('proposed','approved','rejected','retired')",
            name="ck_search_plans_status",
        ),
        sa.ForeignKeyConstraint(
            ["workspace_id", "seed_id"],
            ["entities.workspace_id", "entities.id"],
            name="fk_plan_seed",
            ondelete="RESTRICT",
        ),
    )
    sa.Index(
        "ix_search_plans_workspace_id",
        p.c.workspace_id,
        p.c.seed_id,
        p.c.created_at,
        p.c.id,
    )
    sa.Table(
        "planner_calls",
        metadata,
        sa.Column("id", sa.UUID, primary_key=True),
        field("created_at", sa.DateTime(timezone=True)),
        field("model"),
        field("usd", sa.Numeric(24, 12)),
        field("input_tokens", sa.Integer, True),
        field("output_tokens", sa.Integer, True),
    )
