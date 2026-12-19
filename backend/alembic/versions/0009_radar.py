import sqlalchemy as sa

from alembic import op

revision = "0009"
down_revision = "0008"


def upgrade() -> None:
    op.add_column("search_plans", sa.Column("auto_policy", sa.Text))
    op.add_column(
        "search_plans",
        sa.Column("empty_cycles", sa.Integer, nullable=False, server_default="0"),
    )
    op.add_column("search_plans", sa.Column("retirement_reason", sa.Text))


def downgrade() -> None:
    for name in ("retirement_reason", "empty_cycles", "auto_policy"):
        op.drop_column("search_plans", name)
