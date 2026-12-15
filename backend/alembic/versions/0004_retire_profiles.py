"""Retire Instagram brand profiles under D-012."""

import sqlalchemy as sa

from alembic import op

revision = "0004"
down_revision = "0003"


def upgrade() -> None:
    op.drop_constraint("ck_social_brand", "entity_social_settings", type_="check")
    op.drop_column("entity_social_settings", "instagram_profile")


def downgrade() -> None:
    op.add_column("entity_social_settings", sa.Column("instagram_profile", sa.Text))
    op.create_check_constraint(
        "ck_social_brand",
        "entity_social_settings",
        "instagram_profile IN ('ysl','dior')",
    )
