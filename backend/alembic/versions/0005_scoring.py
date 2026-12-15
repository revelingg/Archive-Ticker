"""Preserve rising query provenance and extend score labels."""

import sqlalchemy as sa

from alembic import op

revision = "0005"
down_revision = "0004"
legacy = "'emerging','rising','accelerating','stable','cooling','declining','insufficient_data'"


def labels(values: str) -> None:
    op.drop_constraint("ck_trend_scores_label", "trend_scores", type_="check")
    op.create_check_constraint(
        "ck_trend_scores_label", "trend_scores", f"trend_label IN ({values})"
    )


def upgrade() -> None:
    labels(legacy + ",'peaking','fading'")
    op.add_column("discovery_evidence", sa.Column("is_rising", sa.Boolean))


def downgrade() -> None:
    labels(legacy)
    op.drop_column("discovery_evidence", "is_rising")
