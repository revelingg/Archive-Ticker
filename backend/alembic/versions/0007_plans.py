from alembic import op

revision = "0007"
down_revision = "0006"


def upgrade() -> None:
    op.execute("""CREATE TABLE search_plans (
    id UUID NOT NULL,
    workspace_id UUID NOT NULL,
    seed_id UUID NOT NULL,
    query TEXT NOT NULL,
    family TEXT NOT NULL,
    tier TEXT NOT NULL,
    requires_evidence BOOLEAN NOT NULL,
    claim_ids JSON NOT NULL,
    model TEXT NOT NULL,
    prompt_version TEXT NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL,
    status TEXT NOT NULL,
    CONSTRAINT pk_search_plans PRIMARY KEY (id),
    CONSTRAINT ck_search_plans_status CHECK (status IN ('proposed','approved','rejected','retired')),
    CONSTRAINT fk_plan_seed FOREIGN KEY(workspace_id, seed_id) REFERENCES entities (workspace_id, id) ON DELETE RESTRICT
)""")
    op.execute(
        """CREATE INDEX ix_search_plans_workspace_id ON search_plans (workspace_id, seed_id, created_at, id)"""
    )
    op.execute("""CREATE TABLE planner_calls (
    id UUID NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL,
    model TEXT NOT NULL,
    usd NUMERIC(24, 12) NOT NULL,
    input_tokens INTEGER,
    output_tokens INTEGER,
    CONSTRAINT pk_planner_calls PRIMARY KEY (id)
)""")


def downgrade() -> None:
    op.drop_table("planner_calls")
    op.drop_table("search_plans")
