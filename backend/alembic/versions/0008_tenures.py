import sqlalchemy as sa

from alembic import op

revision = "0008"
down_revision = "0007"


def upgrade() -> None:
    op.add_column(
        "search_plans",
        sa.Column("tenures", sa.JSON, nullable=False, server_default="[]"),
    )
    op.alter_column("search_plans", "tenures", server_default=None)


def downgrade() -> None:
    op.drop_column("search_plans", "tenures")
