import sqlalchemy as sa

from alembic import op

revision = "0010"
down_revision = "0009"


def subject(rule: str) -> None:
    op.drop_constraint("ck_observations_subject", "observations", type_="check")
    op.create_check_constraint("ck_observations_subject", "observations", rule)


def upgrade() -> None:
    op.add_column("observations", sa.Column("kb_entity_id", sa.UUID))
    op.create_foreign_key(
        "fk_niche_subject",
        "observations",
        "kb_entities",
        ["workspace_id", "kb_entity_id"],
        ["workspace_id", "id"],
        ondelete="RESTRICT",
    )
    subject(
        "((entity_id IS NOT NULL OR keyword_id IS NOT NULL) AND kb_entity_id IS NULL) OR (metric_name='niche_share' AND workspace_id IS NOT NULL AND kb_entity_id IS NOT NULL AND entity_id IS NULL AND keyword_id IS NULL)"
    )


def downgrade() -> None:
    subject("entity_id IS NOT NULL OR keyword_id IS NOT NULL")
    op.drop_constraint("fk_niche_subject", "observations", type_="foreignkey")
    op.drop_column("observations", "kb_entity_id")
