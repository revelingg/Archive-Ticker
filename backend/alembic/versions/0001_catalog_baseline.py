import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision = "0001"
down_revision = None


def upgrade() -> None:
    op.create_table(
        "data_sources",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("provider_type", sa.Text(), nullable=False),
        sa.Column("documentation_url", sa.Text(), nullable=False),
        sa.Column(
            "approval_status", sa.Text(), server_default="pending", nullable=False
        ),
        sa.Column("enabled", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column("expected_cadence_hours", sa.Numeric(), nullable=True),
        sa.Column(
            "configuration_json",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "NOT enabled OR approval_status = 'approved'",
            name="ck_data_sources_enabled",
        ),
        sa.CheckConstraint(
            "approval_status IN ('pending','approved','denied','revoked')",
            name="ck_data_sources_approval",
        ),
        sa.CheckConstraint(
            "expected_cadence_hours > 0", name="ck_data_sources_cadence"
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_data_sources")),
    )
    op.create_index(
        "ix_data_sources_approval_status_enabled",
        "data_sources",
        ["approval_status", "enabled"],
        unique=False,
    )
    op.create_table(
        "users",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("email", sa.Text(), nullable=False),
        sa.Column("password_hash", sa.Text(), nullable=True),
        sa.Column("external_auth_subject", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_users")),
        sa.UniqueConstraint("email", name="uq_users_email"),
    )
    op.create_table(
        "workspaces",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("owner_user_id", sa.UUID(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["owner_user_id"],
            ["users.id"],
            name=op.f("fk_workspaces_owner_user_id"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_workspaces")),
    )
    op.create_index(
        op.f("ix_workspaces_owner_user_id"),
        "workspaces",
        ["owner_user_id"],
        unique=False,
    )
    op.create_index(
        "ix_workspaces_owner_user_id_name",
        "workspaces",
        ["owner_user_id", "name"],
        unique=False,
    )
    op.create_table(
        "entities",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("workspace_id", sa.UUID(), nullable=True),
        sa.Column("canonical_name", sa.Text(), nullable=False),
        sa.Column("slug", sa.Text(), nullable=False),
        sa.Column("entity_type", sa.Text(), nullable=False),
        sa.Column("parent_entity_id", sa.UUID(), nullable=True),
        sa.Column("origin", sa.Text(), nullable=False),
        sa.Column("origin_country", sa.Text(), nullable=True),
        sa.Column("category", sa.Text(), nullable=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("status", sa.Text(), nullable=False),
        sa.Column("monitoring", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "entity_type <> 'designer' OR status IN ('active','archived','pending')",
            name="ck_entities_designer_status",
        ),
        sa.CheckConstraint(
            "origin IN ('seed','manual','discovery')", name="ck_entities_origin"
        ),
        sa.CheckConstraint("id <> parent_entity_id", name="ck_entities_parent"),
        sa.ForeignKeyConstraint(
            ["parent_entity_id"],
            ["entities.id"],
            name=op.f("fk_entities_parent_entity_id"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["workspace_id"],
            ["workspaces.id"],
            name=op.f("fk_entities_workspace_id"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_entities")),
        sa.UniqueConstraint(
            "workspace_id",
            "slug",
            name="uq_entities_workspace_id_slug",
            postgresql_nulls_not_distinct=True,
        ),
    )
    op.create_index(
        op.f("ix_entities_parent_entity_id"),
        "entities",
        ["parent_entity_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_entities_workspace_id"), "entities", ["workspace_id"], unique=False
    )
    op.create_index(
        "ix_entities_workspace_id_entity_type_status",
        "entities",
        ["workspace_id", "entity_type", "status"],
        unique=False,
    )
    op.create_table(
        "ingestion_runs",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("workspace_id", sa.UUID(), nullable=True),
        sa.Column("data_source_id", sa.UUID(), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("status", sa.Text(), nullable=False),
        sa.Column("records_seen", sa.BigInteger(), nullable=False),
        sa.Column("records_inserted", sa.BigInteger(), nullable=False),
        sa.Column("records_skipped", sa.BigInteger(), nullable=False),
        sa.Column("error_summary", sa.Text(), nullable=True),
        sa.Column("cost_estimate", sa.Numeric(), nullable=True),
        sa.Column(
            "request_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False
        ),
        sa.Column(
            "warnings_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False
        ),
        sa.CheckConstraint(
            "status IN ('queued','running','succeeded','partially_succeeded','failed','cancelled','skipped')",
            name="ck_ingestion_runs_status",
        ),
        sa.CheckConstraint(
            "finished_at >= started_at", name="ck_ingestion_runs_finish"
        ),
        sa.CheckConstraint(
            "records_seen >= 0 AND records_inserted >= 0 AND records_skipped >= 0 AND cost_estimate >= 0",
            name="ck_ingestion_runs_counts",
        ),
        sa.ForeignKeyConstraint(
            ["data_source_id"],
            ["data_sources.id"],
            name=op.f("fk_ingestion_runs_data_source_id"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["workspace_id"],
            ["workspaces.id"],
            name=op.f("fk_ingestion_runs_workspace_id"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_ingestion_runs")),
    )
    op.create_index(
        op.f("ix_ingestion_runs_data_source_id"),
        "ingestion_runs",
        ["data_source_id"],
        unique=False,
    )
    op.create_index(
        "ix_ingestion_runs_data_source_id_status_started_at",
        "ingestion_runs",
        ["data_source_id", "status", "started_at"],
        unique=False,
    )
    op.create_index(
        op.f("ix_ingestion_runs_workspace_id"),
        "ingestion_runs",
        ["workspace_id"],
        unique=False,
    )
    op.create_table(
        "keywords",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("workspace_id", sa.UUID(), nullable=False),
        sa.Column("keyword", sa.Text(), nullable=False),
        sa.Column("normalized_keyword", sa.Text(), nullable=False),
        sa.Column("language", sa.Text(), nullable=False),
        sa.Column("status", sa.Text(), nullable=False),
        sa.Column("monitoring", sa.Boolean(), nullable=False),
        sa.Column("discovery_method", sa.Text(), nullable=False),
        sa.Column("created_by_user_id", sa.UUID(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "discovery_method IN ('manual','search_suggestion','AI','source_mention','import')",
            name="ck_keywords_method",
        ),
        sa.CheckConstraint(
            "status IN ('active','paused','archived')", name="ck_keywords_status"
        ),
        sa.ForeignKeyConstraint(
            ["created_by_user_id"],
            ["users.id"],
            name=op.f("fk_keywords_created_by_user_id"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["workspace_id"],
            ["workspaces.id"],
            name=op.f("fk_keywords_workspace_id"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_keywords")),
        sa.UniqueConstraint(
            "workspace_id",
            "normalized_keyword",
            "language",
            name="uq_keywords_workspace_id_normalized_keyword_language",
        ),
    )
    op.create_index(
        op.f("ix_keywords_created_by_user_id"),
        "keywords",
        ["created_by_user_id"],
        unique=False,
    )
    op.create_index(
        "ix_keywords_normalized_keyword",
        "keywords",
        ["normalized_keyword"],
        unique=False,
    )
    op.create_index(
        op.f("ix_keywords_workspace_id"), "keywords", ["workspace_id"], unique=False
    )
    op.create_index(
        "ix_keywords_workspace_id_status",
        "keywords",
        ["workspace_id", "status"],
        unique=False,
    )
    op.create_table(
        "workspace_members",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("workspace_id", sa.UUID(), nullable=False),
        sa.Column("user_id", sa.UUID(), nullable=False),
        sa.Column("role", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "role IN ('owner','member')", name="ck_workspace_members_role"
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_workspace_members_user_id"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["workspace_id"],
            ["workspaces.id"],
            name=op.f("fk_workspace_members_workspace_id"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_workspace_members")),
        sa.UniqueConstraint(
            "workspace_id", "user_id", name="uq_workspace_members_workspace_id_user_id"
        ),
    )
    op.create_index(
        op.f("ix_workspace_members_user_id"),
        "workspace_members",
        ["user_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_workspace_members_workspace_id"),
        "workspace_members",
        ["workspace_id"],
        unique=False,
    )
    op.create_table(
        "keyword_aliases",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("keyword_id", sa.UUID(), nullable=False),
        sa.Column("alias", sa.Text(), nullable=False),
        sa.Column("normalized_alias", sa.Text(), nullable=False),
        sa.CheckConstraint(
            "alias ~ '[^[:space:]]' AND normalized_alias ~ '[^[:space:]]'",
            name="ck_keyword_aliases_spellings",
        ),
        sa.ForeignKeyConstraint(
            ["keyword_id"],
            ["keywords.id"],
            name=op.f("fk_keyword_aliases_keyword_id"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_keyword_aliases")),
        sa.UniqueConstraint(
            "keyword_id",
            "normalized_alias",
            name="uq_keyword_aliases_keyword_id_normalized_alias",
        ),
    )
    op.create_index(
        op.f("ix_keyword_aliases_keyword_id"),
        "keyword_aliases",
        ["keyword_id"],
        unique=False,
    )
    op.create_table(
        "keyword_entity_links",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("keyword_id", sa.UUID(), nullable=False),
        sa.Column("entity_id", sa.UUID(), nullable=False),
        sa.Column("relationship_type", sa.Text(), nullable=False),
        sa.Column("confidence", sa.Numeric(), nullable=False),
        sa.Column("verified_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(
            ["entity_id"],
            ["entities.id"],
            name=op.f("fk_keyword_entity_links_entity_id"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["keyword_id"],
            ["keywords.id"],
            name=op.f("fk_keyword_entity_links_keyword_id"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_keyword_entity_links")),
        sa.UniqueConstraint(
            "keyword_id",
            "entity_id",
            "relationship_type",
            name="uq_keyword_entity_links_keyword_id_entity_id_relationship_type",
        ),
    )
    op.create_index(
        op.f("ix_keyword_entity_links_entity_id"),
        "keyword_entity_links",
        ["entity_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_keyword_entity_links_keyword_id"),
        "keyword_entity_links",
        ["keyword_id"],
        unique=False,
    )
    op.create_table(
        "source_records",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("workspace_id", sa.UUID(), nullable=True),
        sa.Column("data_source_id", sa.UUID(), nullable=False),
        sa.Column("ingestion_run_id", sa.UUID(), nullable=False),
        sa.Column("external_id", sa.Text(), nullable=True),
        sa.Column("canonical_url", sa.Text(), nullable=True),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("collected_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("content_hash", sa.Text(), nullable=True),
        sa.Column("dedup_key", sa.Text(), nullable=False),
        sa.Column("title", sa.Text(), nullable=True),
        sa.Column("text_excerpt", sa.Text(), nullable=True),
        sa.Column("language", sa.Text(), nullable=True),
        sa.Column(
            "raw_metadata_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False
        ),
        sa.Column("processing_status", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "dedup_key ~ '[^[:space:]]'", name="ck_source_records_dedup"
        ),
        sa.ForeignKeyConstraint(
            ["data_source_id"],
            ["data_sources.id"],
            name=op.f("fk_source_records_data_source_id"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["ingestion_run_id"],
            ["ingestion_runs.id"],
            name=op.f("fk_source_records_ingestion_run_id"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["workspace_id"],
            ["workspaces.id"],
            name=op.f("fk_source_records_workspace_id"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_source_records")),
        sa.UniqueConstraint(
            "workspace_id",
            "data_source_id",
            "dedup_key",
            name="uq_source_records_workspace_id_data_source_id_dedup_key",
            postgresql_nulls_not_distinct=True,
        ),
    )
    op.create_index(
        op.f("ix_source_records_collected_at"),
        "source_records",
        ["collected_at"],
        unique=False,
    )
    op.create_index(
        op.f("ix_source_records_data_source_id"),
        "source_records",
        ["data_source_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_source_records_ingestion_run_id"),
        "source_records",
        ["ingestion_run_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_source_records_workspace_id"),
        "source_records",
        ["workspace_id"],
        unique=False,
    )
    op.create_index(
        "uq_source_records_external",
        "source_records",
        ["workspace_id", "data_source_id", "external_id"],
        unique=True,
        postgresql_nulls_not_distinct=True,
        postgresql_where=sa.text("external_id IS NOT NULL"),
    )
    op.create_table(
        "trend_scores",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("workspace_id", sa.UUID(), nullable=True),
        sa.Column("entity_id", sa.UUID(), nullable=True),
        sa.Column("keyword_id", sa.UUID(), nullable=True),
        sa.Column("time_window_start", sa.DateTime(timezone=True), nullable=False),
        sa.Column("time_window_end", sa.DateTime(timezone=True), nullable=False),
        sa.Column("calculated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("popularity_score", sa.Numeric(), nullable=True),
        sa.Column("velocity_score", sa.Numeric(), nullable=True),
        sa.Column("acceleration_score", sa.Numeric(), nullable=True),
        sa.Column("confidence_score", sa.Numeric(), nullable=True),
        sa.Column("trend_label", sa.Text(), nullable=False),
        sa.Column(
            "component_scores_json",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
        ),
        sa.Column(
            "missing_signals_json",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
        ),
        sa.Column("score_version", sa.Text(), nullable=False),
        sa.Column("explanation_summary", sa.Text(), nullable=True),
        sa.CheckConstraint(
            "trend_label IN ('emerging','rising','accelerating','stable','cooling','declining','insufficient_data')",
            name="ck_trend_scores_label",
        ),
        sa.CheckConstraint(
            "entity_id IS NOT NULL OR keyword_id IS NOT NULL",
            name="ck_trend_scores_subject",
        ),
        sa.CheckConstraint(
            "time_window_start < time_window_end", name="ck_trend_scores_window"
        ),
        sa.ForeignKeyConstraint(
            ["entity_id"],
            ["entities.id"],
            name=op.f("fk_trend_scores_entity_id"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["keyword_id"],
            ["keywords.id"],
            name=op.f("fk_trend_scores_keyword_id"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["workspace_id"],
            ["workspaces.id"],
            name=op.f("fk_trend_scores_workspace_id"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_trend_scores")),
    )
    op.create_index(
        op.f("ix_trend_scores_entity_id"), "trend_scores", ["entity_id"], unique=False
    )
    op.create_index(
        op.f("ix_trend_scores_keyword_id"), "trend_scores", ["keyword_id"], unique=False
    )
    op.create_index(
        op.f("ix_trend_scores_workspace_id"),
        "trend_scores",
        ["workspace_id"],
        unique=False,
    )
    op.create_index(
        "ix_trend_scores_workspace_id_entity_id_calculated_at",
        "trend_scores",
        ["workspace_id", "entity_id", "calculated_at"],
        unique=False,
    )
    op.create_index(
        "ix_trend_scores_workspace_id_keyword_id_calculated_at",
        "trend_scores",
        ["workspace_id", "keyword_id", "calculated_at"],
        unique=False,
    )
    op.create_table(
        "entity_aliases",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("entity_id", sa.UUID(), nullable=False),
        sa.Column("alias", sa.Text(), nullable=False),
        sa.Column("normalized_alias", sa.Text(), nullable=False),
        sa.Column("verification_status", sa.Text(), nullable=False),
        sa.Column("source_record_id", sa.UUID(), nullable=True),
        sa.ForeignKeyConstraint(
            ["entity_id"],
            ["entities.id"],
            name=op.f("fk_entity_aliases_entity_id"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["source_record_id"],
            ["source_records.id"],
            name=op.f("fk_entity_aliases_source_record_id"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_entity_aliases")),
        sa.UniqueConstraint(
            "entity_id",
            "normalized_alias",
            name="uq_entity_aliases_entity_id_normalized_alias",
        ),
    )
    op.create_index(
        op.f("ix_entity_aliases_entity_id"),
        "entity_aliases",
        ["entity_id"],
        unique=False,
    )
    op.create_index(
        "ix_entity_aliases_normalized_alias",
        "entity_aliases",
        ["normalized_alias"],
        unique=False,
    )
    op.create_index(
        op.f("ix_entity_aliases_source_record_id"),
        "entity_aliases",
        ["source_record_id"],
        unique=False,
    )
    op.create_table(
        "entity_relationships",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("workspace_id", sa.UUID(), nullable=True),
        sa.Column("source_entity_id", sa.UUID(), nullable=False),
        sa.Column("target_entity_id", sa.UUID(), nullable=False),
        sa.Column("relationship_type", sa.Text(), nullable=False),
        sa.Column("confidence", sa.Numeric(), nullable=False),
        sa.Column("evidence_reference", sa.UUID(), nullable=True),
        sa.CheckConstraint(
            "source_entity_id <> target_entity_id",
            name="ck_entity_relationships_distinct_nodes",
        ),
        sa.ForeignKeyConstraint(
            ["evidence_reference"],
            ["source_records.id"],
            name=op.f("fk_entity_relationships_evidence_reference"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["source_entity_id"],
            ["entities.id"],
            name=op.f("fk_entity_relationships_source_entity_id"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["target_entity_id"],
            ["entities.id"],
            name=op.f("fk_entity_relationships_target_entity_id"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["workspace_id"],
            ["workspaces.id"],
            name=op.f("fk_entity_relationships_workspace_id"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_entity_relationships")),
    )
    op.create_index(
        op.f("ix_entity_relationships_evidence_reference"),
        "entity_relationships",
        ["evidence_reference"],
        unique=False,
    )
    op.create_index(
        op.f("ix_entity_relationships_source_entity_id"),
        "entity_relationships",
        ["source_entity_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_entity_relationships_target_entity_id"),
        "entity_relationships",
        ["target_entity_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_entity_relationships_workspace_id"),
        "entity_relationships",
        ["workspace_id"],
        unique=False,
    )
    op.create_index(
        "ix_entity_relationships_workspace_source_type",
        "entity_relationships",
        ["workspace_id", "source_entity_id", "relationship_type"],
        unique=False,
    )
    op.create_table(
        "observations",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("workspace_id", sa.UUID(), nullable=True),
        sa.Column("entity_id", sa.UUID(), nullable=True),
        sa.Column("keyword_id", sa.UUID(), nullable=True),
        sa.Column("data_source_id", sa.UUID(), nullable=False),
        sa.Column("source_record_id", sa.UUID(), nullable=True),
        sa.Column("ingestion_run_id", sa.UUID(), nullable=False),
        sa.Column("metric_name", sa.Text(), nullable=False),
        sa.Column("metric_value", sa.Numeric(), nullable=True),
        sa.Column("metric_unit", sa.Text(), nullable=False),
        sa.Column("measured_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("collected_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("time_window_start", sa.DateTime(timezone=True), nullable=True),
        sa.Column("time_window_end", sa.DateTime(timezone=True), nullable=True),
        sa.Column("geography", sa.Text(), nullable=True),
        sa.Column("language", sa.Text(), nullable=True),
        sa.Column("methodology_version", sa.Text(), nullable=False),
        sa.Column("signal_family", sa.Text(), nullable=False),
        sa.Column("value_nature", sa.Text(), nullable=False),
        sa.Column("quality_status", sa.Text(), nullable=False),
        sa.Column(
            "metadata_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False
        ),
        sa.Column("collection_key", sa.Text(), nullable=False),
        sa.Column("revision", sa.Integer(), nullable=False),
        sa.Column("supersedes_id", sa.UUID(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "(metric_value IS NULL) = (quality_status IN ('unknown','unavailable','insufficient'))",
            name="ck_observations_missing",
        ),
        sa.CheckConstraint(
            "quality_status IN ('measured','partial','stale','unknown','unavailable','insufficient')",
            name="ck_observations_quality",
        ),
        sa.CheckConstraint(
            "signal_family IN ('search_interest','visual_discovery','social_discussion','video_attention','editorial_attention','marketplace_supply','marketplace_demand')",
            name="ck_observations_family",
        ),
        sa.CheckConstraint(
            "value_nature IN ('raw','sampled','estimated','normalized','ai_derived')",
            name="ck_observations_nature",
        ),
        sa.CheckConstraint(
            "(time_window_start IS NULL AND time_window_end IS NULL) OR (time_window_start IS NOT NULL AND time_window_end IS NOT NULL AND time_window_start < time_window_end)",
            name="ck_observations_window",
        ),
        sa.CheckConstraint(
            "entity_id IS NOT NULL OR keyword_id IS NOT NULL",
            name="ck_observations_subject",
        ),
        sa.CheckConstraint("revision >= 0", name="ck_observations_revision"),
        sa.ForeignKeyConstraint(
            ["data_source_id"],
            ["data_sources.id"],
            name=op.f("fk_observations_data_source_id"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["entity_id"],
            ["entities.id"],
            name=op.f("fk_observations_entity_id"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["ingestion_run_id"],
            ["ingestion_runs.id"],
            name=op.f("fk_observations_ingestion_run_id"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["keyword_id"],
            ["keywords.id"],
            name=op.f("fk_observations_keyword_id"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["source_record_id"],
            ["source_records.id"],
            name=op.f("fk_observations_source_record_id"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["supersedes_id"],
            ["observations.id"],
            name=op.f("fk_observations_supersedes_id"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["workspace_id"],
            ["workspaces.id"],
            name=op.f("fk_observations_workspace_id"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_observations")),
        sa.UniqueConstraint(
            "workspace_id",
            "data_source_id",
            "entity_id",
            "keyword_id",
            "source_record_id",
            "metric_name",
            "metric_unit",
            "geography",
            "language",
            "measured_at",
            "time_window_start",
            "time_window_end",
            "methodology_version",
            "collection_key",
            "revision",
            name="uq_observations_retry",
            postgresql_nulls_not_distinct=True,
        ),
    )
    op.create_index(
        op.f("ix_observations_collected_at"),
        "observations",
        ["collected_at"],
        unique=False,
    )
    op.create_index(
        op.f("ix_observations_data_source_id"),
        "observations",
        ["data_source_id"],
        unique=False,
    )
    op.create_index(
        "ix_observations_data_source_id_collected_at",
        "observations",
        ["data_source_id", "collected_at"],
        unique=False,
    )
    op.create_index(
        op.f("ix_observations_entity_id"), "observations", ["entity_id"], unique=False
    )
    op.create_index(
        op.f("ix_observations_ingestion_run_id"),
        "observations",
        ["ingestion_run_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_observations_keyword_id"), "observations", ["keyword_id"], unique=False
    )
    op.create_index(
        op.f("ix_observations_measured_at"),
        "observations",
        ["measured_at"],
        unique=False,
    )
    op.create_index(
        op.f("ix_observations_source_record_id"),
        "observations",
        ["source_record_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_observations_supersedes_id"),
        "observations",
        ["supersedes_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_observations_workspace_id"),
        "observations",
        ["workspace_id"],
        unique=False,
    )
    op.create_index(
        "ix_observations_workspace_id_entity_id_metric_name_measured_at",
        "observations",
        ["workspace_id", "entity_id", "metric_name", "measured_at"],
        unique=False,
    )
    op.create_index(
        "ix_observations_workspace_id_keyword_id_metric_name_measured_at",
        "observations",
        ["workspace_id", "keyword_id", "metric_name", "measured_at"],
        unique=False,
    )
    op.create_index(
        "ix_observations_workspace_id_signal_family_measured_at",
        "observations",
        ["workspace_id", "signal_family", "measured_at"],
        unique=False,
    )
    op.create_index(
        "uq_observations_supersedes",
        "observations",
        ["supersedes_id"],
        unique=True,
        postgresql_where=sa.text("supersedes_id IS NOT NULL"),
    )


def downgrade() -> None:
    raise RuntimeError("Baseline is forward-only. Apply a corrective revision.")
