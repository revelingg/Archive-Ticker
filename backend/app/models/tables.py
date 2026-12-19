import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

from app.models.knowledge import register
from app.models.plans import register_plans

metadata = sa.MetaData(
    naming_convention={
        "pk": "pk_%(table_name)s",
        "fk": "fk_%(table_name)s_%(column_0_name)s",
        "ix": "ix_%(table_name)s_%(column_0_name)s",
    }
)

users = sa.Table(
    "users",
    metadata,
    sa.Column("id", sa.UUID, primary_key=True),
    sa.Column("email", sa.Text, nullable=False),
    sa.Column("password_hash", sa.Text, nullable=True),
    sa.Column("external_auth_subject", sa.Text, nullable=True),
    sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    sa.Column("is_active", sa.Boolean, nullable=False),
    sa.UniqueConstraint("email", name="uq_users_email"),
)

workspaces = sa.Table(
    "workspaces",
    metadata,
    sa.Column("id", sa.UUID, primary_key=True),
    sa.Column("name", sa.Text, nullable=False),
    sa.Column(
        "owner_user_id",
        sa.UUID,
        sa.ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    ),
    sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    sa.Index("ix_workspaces_owner_user_id_name", "owner_user_id", "name"),
)

workspace_members = sa.Table(
    "workspace_members",
    metadata,
    sa.Column("id", sa.UUID, primary_key=True),
    sa.Column(
        "workspace_id",
        sa.UUID,
        sa.ForeignKey("workspaces.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    ),
    sa.Column(
        "user_id",
        sa.UUID,
        sa.ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    ),
    sa.Column("role", sa.Text, nullable=False),
    sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    sa.CheckConstraint("role IN ('owner','member')", name="ck_workspace_members_role"),
    sa.UniqueConstraint(
        "workspace_id", "user_id", name="uq_workspace_members_workspace_id_user_id"
    ),
)

entities = sa.Table(
    "entities",
    metadata,
    sa.Column("id", sa.UUID, primary_key=True),
    sa.Column(
        "workspace_id",
        sa.UUID,
        sa.ForeignKey("workspaces.id", ondelete="RESTRICT"),
        nullable=True,
        index=True,
    ),
    sa.Column("canonical_name", sa.Text, nullable=False),
    sa.UniqueConstraint("workspace_id", "id", name="uq_entities_workspace_id_id"),
    sa.Column("slug", sa.Text, nullable=False),
    sa.Column("entity_type", sa.Text, nullable=False),
    sa.Column(
        "parent_entity_id",
        sa.UUID,
        sa.ForeignKey("entities.id", ondelete="RESTRICT"),
        nullable=True,
        index=True,
    ),
    sa.Column("origin", sa.Text, nullable=False),
    sa.Column("origin_country", sa.Text, nullable=True),
    sa.Column("category", sa.Text, nullable=True),
    sa.Column("description", sa.Text, nullable=True),
    sa.Column("status", sa.Text, nullable=False),
    sa.Column("monitoring", sa.Boolean, nullable=False),
    sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    sa.CheckConstraint(
        "origin IN ('seed','manual','discovery')", name="ck_entities_origin"
    ),
    sa.CheckConstraint(
        "entity_type <> 'designer' OR status IN ('active','archived','pending')",
        name="ck_entities_designer_status",
    ),
    sa.CheckConstraint("id <> parent_entity_id", name="ck_entities_parent"),
    sa.UniqueConstraint(
        "workspace_id",
        "slug",
        name="uq_entities_workspace_id_slug",
        postgresql_nulls_not_distinct=True,
    ),
    sa.Index(
        "ix_entities_workspace_id_entity_type_status",
        "workspace_id",
        "entity_type",
        "status",
    ),
)

entity_social_settings = sa.Table(
    "entity_social_settings",
    metadata,
    sa.Column("workspace_id", sa.UUID, primary_key=True),
    sa.Column("entity_id", sa.UUID, primary_key=True),
    sa.Column("search_query", sa.Text, nullable=False),
    sa.Column("instagram_hashtag", sa.Text, nullable=False),
    sa.ForeignKeyConstraint(
        ["workspace_id", "entity_id"],
        ["entities.workspace_id", "entities.id"],
        ondelete="RESTRICT",
        name="fk_social_entity",
    ),
    sa.Index("ix_entity_social_settings_workspace_id", "workspace_id"),
)

entity_aliases = sa.Table(
    "entity_aliases",
    metadata,
    sa.Column("id", sa.UUID, primary_key=True),
    sa.Column(
        "entity_id",
        sa.UUID,
        sa.ForeignKey("entities.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    ),
    sa.Column("alias", sa.Text, nullable=False),
    sa.Column("normalized_alias", sa.Text, nullable=False),
    sa.Column("verification_status", sa.Text, nullable=False),
    sa.Column(
        "source_record_id",
        sa.UUID,
        sa.ForeignKey("source_records.id", ondelete="RESTRICT"),
        nullable=True,
        index=True,
    ),
    sa.UniqueConstraint(
        "entity_id",
        "normalized_alias",
        name="uq_entity_aliases_entity_id_normalized_alias",
    ),
    sa.Index("ix_entity_aliases_normalized_alias", "normalized_alias"),
)

entity_relationships = sa.Table(
    "entity_relationships",
    metadata,
    sa.Column("id", sa.UUID, primary_key=True),
    sa.Column(
        "workspace_id",
        sa.UUID,
        sa.ForeignKey("workspaces.id", ondelete="RESTRICT"),
        nullable=True,
        index=True,
    ),
    sa.Column(
        "source_entity_id",
        sa.UUID,
        sa.ForeignKey("entities.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    ),
    sa.Column(
        "target_entity_id",
        sa.UUID,
        sa.ForeignKey("entities.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    ),
    sa.Column("relationship_type", sa.Text, nullable=False),
    sa.Column("confidence", sa.Numeric, nullable=False),
    sa.Column(
        "evidence_reference",
        sa.UUID,
        sa.ForeignKey("source_records.id", ondelete="RESTRICT"),
        nullable=True,
        index=True,
    ),
    sa.CheckConstraint(
        "source_entity_id <> target_entity_id",
        name="ck_entity_relationships_distinct_nodes",
    ),
    sa.Index(
        "ix_entity_relationships_workspace_source_type",
        "workspace_id",
        "source_entity_id",
        "relationship_type",
    ),
)

keywords = sa.Table(
    "keywords",
    metadata,
    sa.Column("id", sa.UUID, primary_key=True),
    sa.Column(
        "workspace_id",
        sa.UUID,
        sa.ForeignKey("workspaces.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    ),
    sa.Column("keyword", sa.Text, nullable=False),
    sa.Column("normalized_keyword", sa.Text, nullable=False),
    sa.Column("language", sa.Text, nullable=False),
    sa.Column("status", sa.Text, nullable=False),
    sa.Column("monitoring", sa.Boolean, nullable=False),
    sa.Column("discovery_method", sa.Text, nullable=False),
    sa.Column(
        "created_by_user_id",
        sa.UUID,
        sa.ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=True,
        index=True,
    ),
    sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    sa.CheckConstraint(
        "status IN ('active','paused','archived')", name="ck_keywords_status"
    ),
    sa.CheckConstraint(
        "discovery_method IN ('manual','search_suggestion','AI','source_mention','import')",
        name="ck_keywords_method",
    ),
    sa.UniqueConstraint(
        "workspace_id",
        "normalized_keyword",
        "language",
        name="uq_keywords_workspace_id_normalized_keyword_language",
    ),
    sa.Index("ix_keywords_normalized_keyword", "normalized_keyword"),
    sa.Index("ix_keywords_workspace_id_status", "workspace_id", "status"),
)

keyword_aliases = sa.Table(
    "keyword_aliases",
    metadata,
    sa.Column("id", sa.UUID, primary_key=True),
    sa.Column(
        "keyword_id",
        sa.UUID,
        sa.ForeignKey("keywords.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    ),
    sa.Column("alias", sa.Text, nullable=False),
    sa.Column("normalized_alias", sa.Text, nullable=False),
    sa.CheckConstraint(
        "alias ~ '[^[:space:]]' AND normalized_alias ~ '[^[:space:]]'",
        name="ck_keyword_aliases_spellings",
    ),
    sa.UniqueConstraint(
        "keyword_id",
        "normalized_alias",
        name="uq_keyword_aliases_keyword_id_normalized_alias",
    ),
)

keyword_entity_links = sa.Table(
    "keyword_entity_links",
    metadata,
    sa.Column("id", sa.UUID, primary_key=True),
    sa.Column(
        "keyword_id",
        sa.UUID,
        sa.ForeignKey("keywords.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    ),
    sa.Column(
        "entity_id",
        sa.UUID,
        sa.ForeignKey("entities.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    ),
    sa.Column("relationship_type", sa.Text, nullable=False),
    sa.Column("confidence", sa.Numeric, nullable=False),
    sa.Column("verified_at", sa.DateTime(timezone=True), nullable=True),
    sa.UniqueConstraint(
        "keyword_id",
        "entity_id",
        "relationship_type",
        name="uq_keyword_entity_links_keyword_id_entity_id_relationship_type",
    ),
)

data_sources = sa.Table(
    "data_sources",
    metadata,
    sa.Column("id", sa.UUID, primary_key=True),
    sa.Column("name", sa.Text, nullable=False),
    sa.Column("provider_type", sa.Text, nullable=False),
    sa.Column("documentation_url", sa.Text, nullable=False),
    sa.Column("approval_status", sa.Text, nullable=False, server_default="pending"),
    sa.Column("enabled", sa.Boolean, nullable=False, server_default=sa.false()),
    sa.Column("expected_cadence_hours", sa.Numeric, nullable=True),
    sa.Column("configuration_json", JSONB, nullable=False),
    sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    sa.CheckConstraint("expected_cadence_hours > 0", name="ck_data_sources_cadence"),
    sa.CheckConstraint(
        "approval_status IN ('pending','approved','denied','revoked')",
        name="ck_data_sources_approval",
    ),
    sa.CheckConstraint(
        "NOT enabled OR approval_status = 'approved'", name="ck_data_sources_enabled"
    ),
    sa.Index("ix_data_sources_approval_status_enabled", "approval_status", "enabled"),
)

ingestion_runs = sa.Table(
    "ingestion_runs",
    metadata,
    sa.Column("id", sa.UUID, primary_key=True),
    sa.Column(
        "workspace_id",
        sa.UUID,
        sa.ForeignKey("workspaces.id", ondelete="RESTRICT"),
        nullable=True,
        index=True,
    ),
    sa.Column(
        "data_source_id",
        sa.UUID,
        sa.ForeignKey("data_sources.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    ),
    sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
    sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
    sa.Column("status", sa.Text, nullable=False),
    sa.Column("records_seen", sa.BigInteger, nullable=False),
    sa.Column("records_inserted", sa.BigInteger, nullable=False),
    sa.Column("records_skipped", sa.BigInteger, nullable=False),
    sa.Column("error_summary", sa.Text, nullable=True),
    sa.Column("cost_estimate", sa.Numeric, nullable=True),
    sa.Column("request_json", JSONB, nullable=False),
    sa.Column("warnings_json", JSONB, nullable=False),
    sa.CheckConstraint(
        "records_seen >= 0 AND records_inserted >= 0 AND records_skipped >= 0 AND cost_estimate >= 0",
        name="ck_ingestion_runs_counts",
    ),
    sa.CheckConstraint("finished_at >= started_at", name="ck_ingestion_runs_finish"),
    sa.CheckConstraint(
        "status IN ('queued','running','succeeded','partially_succeeded','failed','cancelled','skipped')",
        name="ck_ingestion_runs_status",
    ),
    sa.Index(
        "ix_ingestion_runs_data_source_id_status_started_at",
        "data_source_id",
        "status",
        "started_at",
    ),
)

source_records = sa.Table(
    "source_records",
    metadata,
    sa.Column("id", sa.UUID, primary_key=True),
    sa.Column(
        "workspace_id",
        sa.UUID,
        sa.ForeignKey("workspaces.id", ondelete="RESTRICT"),
        nullable=True,
        index=True,
    ),
    sa.Column(
        "data_source_id",
        sa.UUID,
        sa.ForeignKey("data_sources.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    ),
    sa.Column(
        "ingestion_run_id",
        sa.UUID,
        sa.ForeignKey("ingestion_runs.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    ),
    sa.Column("excerpt_redacted_at", sa.DateTime(timezone=True)),
    sa.Column("source_status", sa.Text, nullable=False, server_default="active"),
    sa.CheckConstraint(
        "source_status IN ('active','deleted')", name="ck_source_records_status"
    ),
    sa.Column("external_id", sa.Text, nullable=True),
    sa.Column("canonical_url", sa.Text, nullable=True),
    sa.Column("published_at", sa.DateTime(timezone=True), nullable=True),
    sa.Column("collected_at", sa.DateTime(timezone=True), nullable=False, index=True),
    sa.Column("content_hash", sa.Text, nullable=True),
    sa.Column("dedup_key", sa.Text, nullable=False),
    sa.Column("title", sa.Text, nullable=True),
    sa.Column("text_excerpt", sa.Text, nullable=True),
    sa.Column("language", sa.Text, nullable=True),
    sa.Column("raw_metadata_json", JSONB, nullable=False),
    sa.Column("processing_status", sa.Text, nullable=False),
    sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    sa.CheckConstraint(
        "dedup_key ~ '[^[:space:]]'", name="ck_source_records_dedup"
    ).ddl_if(dialect="postgresql"),
    sa.UniqueConstraint(
        "workspace_id",
        "data_source_id",
        "dedup_key",
        name="uq_source_records_workspace_id_data_source_id_dedup_key",
        postgresql_nulls_not_distinct=True,
    ),
    sa.Index(
        "uq_source_records_external",
        "workspace_id",
        "data_source_id",
        "external_id",
        unique=True,
        postgresql_nulls_not_distinct=True,
        postgresql_where=sa.text("external_id IS NOT NULL"),
    ),
)

observations = sa.Table(
    "observations",
    metadata,
    sa.Column("kb_entity_id", sa.UUID),
    sa.Column("id", sa.UUID, primary_key=True),
    sa.Column(
        "workspace_id",
        sa.UUID,
        sa.ForeignKey("workspaces.id", ondelete="RESTRICT"),
        nullable=True,
        index=True,
    ),
    sa.Column(
        "entity_id",
        sa.UUID,
        sa.ForeignKey("entities.id", ondelete="RESTRICT"),
        nullable=True,
        index=True,
    ),
    sa.Column(
        "keyword_id",
        sa.UUID,
        sa.ForeignKey("keywords.id", ondelete="RESTRICT"),
        nullable=True,
        index=True,
    ),
    sa.Column(
        "data_source_id",
        sa.UUID,
        sa.ForeignKey("data_sources.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    ),
    sa.Column(
        "source_record_id",
        sa.UUID,
        sa.ForeignKey("source_records.id", ondelete="RESTRICT"),
        nullable=True,
        index=True,
    ),
    sa.Column(
        "ingestion_run_id",
        sa.UUID,
        sa.ForeignKey("ingestion_runs.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    ),
    sa.Column("metric_name", sa.Text, nullable=False),
    sa.Column("metric_value", sa.Numeric, nullable=True),
    sa.Column("metric_unit", sa.Text, nullable=False),
    sa.Column("measured_at", sa.DateTime(timezone=True), nullable=False, index=True),
    sa.Column("collected_at", sa.DateTime(timezone=True), nullable=False, index=True),
    sa.Column("time_window_start", sa.DateTime(timezone=True), nullable=True),
    sa.Column("time_window_end", sa.DateTime(timezone=True), nullable=True),
    sa.Column("geography", sa.Text, nullable=True),
    sa.Column("language", sa.Text, nullable=True),
    sa.Column("methodology_version", sa.Text, nullable=False),
    sa.Column("signal_family", sa.Text, nullable=False),
    sa.Column("value_nature", sa.Text, nullable=False),
    sa.Column("quality_status", sa.Text, nullable=False),
    sa.Column("metadata_json", JSONB, nullable=False),
    sa.ForeignKeyConstraint(
        ["workspace_id", "kb_entity_id"],
        ["kb_entities.workspace_id", "kb_entities.id"],
        name="fk_niche_subject",
        ondelete="RESTRICT",
    ),
    sa.Column("collection_key", sa.Text, nullable=False),
    sa.Column("revision", sa.Integer, nullable=False),
    sa.Column(
        "supersedes_id",
        sa.UUID,
        sa.ForeignKey("observations.id", ondelete="RESTRICT"),
        nullable=True,
        index=True,
    ),
    sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    sa.CheckConstraint(
        "quality_status IN ('measured','partial','stale','unknown','unavailable','insufficient')",
        name="ck_observations_quality",
    ),
    sa.CheckConstraint(
        "(metric_value IS NULL) = (quality_status IN ('unknown','unavailable','insufficient'))",
        name="ck_observations_missing",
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
        "((entity_id IS NOT NULL OR keyword_id IS NOT NULL) AND kb_entity_id IS NULL) OR (metric_name='niche_share' AND workspace_id IS NOT NULL AND kb_entity_id IS NOT NULL AND entity_id IS NULL AND keyword_id IS NULL)",
        name="ck_observations_subject",
    ),
    sa.CheckConstraint(
        "(time_window_start IS NULL AND time_window_end IS NULL) OR (time_window_start IS NOT NULL AND time_window_end IS NOT NULL AND time_window_start < time_window_end)",
        name="ck_observations_window",
    ),
    sa.CheckConstraint("revision >= 0", name="ck_observations_revision"),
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
    sa.Index(
        "ix_observations_workspace_id_signal_family_measured_at",
        "workspace_id",
        "signal_family",
        "measured_at",
    ),
    sa.Index(
        "ix_observations_workspace_id_entity_id_metric_name_measured_at",
        "workspace_id",
        "entity_id",
        "metric_name",
        "measured_at",
    ),
    sa.Index(
        "ix_observations_workspace_id_keyword_id_metric_name_measured_at",
        "workspace_id",
        "keyword_id",
        "metric_name",
        "measured_at",
    ),
    sa.Index(
        "ix_observations_data_source_id_collected_at", "data_source_id", "collected_at"
    ),
    sa.Index(
        "uq_observations_supersedes",
        "supersedes_id",
        unique=True,
        postgresql_where=sa.text("supersedes_id IS NOT NULL"),
    ),
)

trend_scores = sa.Table(
    "trend_scores",
    metadata,
    sa.Column("id", sa.UUID, primary_key=True),
    sa.Column(
        "workspace_id",
        sa.UUID,
        sa.ForeignKey("workspaces.id", ondelete="RESTRICT"),
        nullable=True,
        index=True,
    ),
    sa.Column(
        "entity_id",
        sa.UUID,
        sa.ForeignKey("entities.id", ondelete="RESTRICT"),
        nullable=True,
        index=True,
    ),
    sa.Column(
        "keyword_id",
        sa.UUID,
        sa.ForeignKey("keywords.id", ondelete="RESTRICT"),
        nullable=True,
        index=True,
    ),
    sa.Column("time_window_start", sa.DateTime(timezone=True), nullable=False),
    sa.Column("time_window_end", sa.DateTime(timezone=True), nullable=False),
    sa.Column("calculated_at", sa.DateTime(timezone=True), nullable=False),
    sa.Column("popularity_score", sa.Numeric, nullable=True),
    sa.Column("velocity_score", sa.Numeric, nullable=True),
    sa.Column("acceleration_score", sa.Numeric, nullable=True),
    sa.Column("confidence_score", sa.Numeric, nullable=True),
    sa.Column("trend_label", sa.Text, nullable=False),
    sa.Column("component_scores_json", JSONB, nullable=False),
    sa.Column("missing_signals_json", JSONB, nullable=False),
    sa.Column("score_version", sa.Text, nullable=False),
    sa.Column("explanation_summary", sa.Text, nullable=True),
    sa.CheckConstraint(
        "time_window_start < time_window_end", name="ck_trend_scores_window"
    ),
    sa.CheckConstraint(
        "entity_id IS NOT NULL OR keyword_id IS NOT NULL",
        name="ck_trend_scores_subject",
    ),
    sa.CheckConstraint(
        "trend_label IN ('emerging','rising','accelerating','stable','cooling','declining','insufficient_data','peaking','fading')",
        name="ck_trend_scores_label",
    ),
    sa.Index(
        "ix_trend_scores_workspace_id_entity_id_calculated_at",
        "workspace_id",
        "entity_id",
        "calculated_at",
    ),
    sa.Index(
        "ix_trend_scores_workspace_id_keyword_id_calculated_at",
        "workspace_id",
        "keyword_id",
        "calculated_at",
    ),
)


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
    sa.Column("is_rising", sa.Boolean),
    reference("discovery_id", "keyword_discoveries"),
    reference("source_record_id", "source_records"),
    sa.Column("id", sa.UUID, primary_key=True),
    sa.UniqueConstraint(
        "discovery_id", "source_record_id", name="uq_discovery_evidence_pair"
    ),
)

register(metadata)

register_plans(metadata)
