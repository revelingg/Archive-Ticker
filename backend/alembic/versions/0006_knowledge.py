"""Knowledge graph, provenance and news."""

from alembic import op

revision = "0006"
down_revision = "0005"


def upgrade() -> None:
    for name in ("observations", "trend_scores"):
        op.create_unique_constraint(f"uq_{name}_scope", name, ["workspace_id", "id"])
    op.execute("""CREATE TABLE kb_sources (
    workspace_id UUID NOT NULL,
    id UUID NOT NULL,
    publisher TEXT NOT NULL,
    url TEXT NOT NULL,
    title TEXT NOT NULL,
    language TEXT,
    published_at DATE,
    accessed_at DATE NOT NULL,
    source_type TEXT NOT NULL,
    licence TEXT NOT NULL,
    commercial_use TEXT NOT NULL,
    redistribution TEXT NOT NULL,
    ai_processing TEXT NOT NULL,
    retention TEXT NOT NULL,
    retention_days INTEGER,
    access TEXT NOT NULL,
    excerpt_allowed BOOLEAN DEFAULT false NOT NULL,
    CONSTRAINT pk_kb_sources PRIMARY KEY (workspace_id, id),
    CONSTRAINT ck_kb_sources_4 CHECK (commercial_use IN ('allowed', 'denied', 'unverified')),
    CONSTRAINT ck_kb_sources_5 CHECK (redistribution IN ('allowed', 'denied', 'unverified')),
    CONSTRAINT ck_kb_sources_3 CHECK (ai_processing IN ('allowed', 'denied', 'unverified')),
    CONSTRAINT ck_kb_sources_6 CHECK (retention IN ('indefinite', 'limited', 'unverified')),
    CONSTRAINT ck_kb_sources_0 CHECK ((retention='limited')=(retention_days IS NOT NULL) AND retention_days>0),
    CONSTRAINT ck_kb_sources_2 CHECK (access='public'),
    CONSTRAINT ck_kb_sources_1 CHECK (NOT excerpt_allowed OR licence NOT IN ('unknown','unverified','')),
    CONSTRAINT uq_kb_sources_excerpt_allowed UNIQUE (workspace_id, id, excerpt_allowed),
    CONSTRAINT uq_kb_sources_url UNIQUE (workspace_id, url),
    CONSTRAINT fk_kb_sources_workspace_id FOREIGN KEY(workspace_id) REFERENCES workspaces (id) ON DELETE RESTRICT
)""")
    op.execute(
        """CREATE INDEX ix_kb_sources_workspace_id ON kb_sources (workspace_id)"""
    )
    op.execute("""CREATE TABLE kb_entities (
    workspace_id UUID NOT NULL,
    id UUID NOT NULL,
    kind TEXT NOT NULL,
    canonical_name TEXT,
    catalog_id UUID,
    CONSTRAINT pk_kb_entities PRIMARY KEY (workspace_id, id),
    CONSTRAINT ck_kb_entities_1 CHECK (kind IN ('designer', 'person', 'organization', 'collection', 'item', 'aesthetic', 'cultural_reference', 'event')),
    CONSTRAINT ck_kb_entities_0 CHECK ((kind='designer' AND catalog_id IS NOT NULL AND catalog_id=id AND canonical_name IS NULL) OR (kind<>'designer' AND catalog_id IS NULL AND canonical_name IS NOT NULL)),
    CONSTRAINT uq_kb_entities_canonical_name UNIQUE (workspace_id, kind, canonical_name),
    CONSTRAINT fk_kb_entities_workspace_id FOREIGN KEY(workspace_id) REFERENCES workspaces (id) ON DELETE RESTRICT,
    CONSTRAINT fk_kb_entities_catalog_id FOREIGN KEY(workspace_id, catalog_id) REFERENCES entities (workspace_id, id) ON DELETE RESTRICT
)""")
    op.execute(
        """CREATE INDEX ix_kb_entities_catalog_id ON kb_entities (workspace_id, catalog_id)"""
    )
    op.execute(
        """CREATE INDEX ix_kb_entities_workspace_id ON kb_entities (workspace_id)"""
    )
    op.execute("""CREATE TABLE news_items (
    workspace_id UUID NOT NULL,
    id UUID NOT NULL,
    source_id UUID NOT NULL,
    url TEXT NOT NULL,
    title TEXT NOT NULL,
    published_at TIMESTAMP WITH TIME ZONE NOT NULL,
    language TEXT NOT NULL,
    summary TEXT NOT NULL,
    CONSTRAINT pk_news_items PRIMARY KEY (workspace_id, id),
    CONSTRAINT fk_news_items_workspace_id FOREIGN KEY(workspace_id) REFERENCES workspaces (id) ON DELETE RESTRICT,
    CONSTRAINT fk_news_items_source_id FOREIGN KEY(workspace_id, source_id) REFERENCES kb_sources (workspace_id, id) ON DELETE RESTRICT
)""")
    op.execute(
        """CREATE INDEX ix_news_items_source_id ON news_items (workspace_id, source_id)"""
    )
    op.execute(
        """CREATE INDEX ix_news_items_workspace_id ON news_items (workspace_id)"""
    )
    op.execute("""CREATE TABLE kb_claims (
    workspace_id UUID NOT NULL,
    id UUID NOT NULL,
    claim_id TEXT NOT NULL,
    subject_id UUID NOT NULL,
    predicate TEXT NOT NULL,
    object_entity_id UUID,
    value_type TEXT,
    value TEXT,
    valid_from DATE,
    valid_to DATE,
    from_precision TEXT,
    to_precision TEXT,
    confidence TEXT NOT NULL,
    verification TEXT NOT NULL,
    note TEXT,
    created_by UUID NOT NULL,
    supersedes_id UUID,
    search_vector TSVECTOR,
    CONSTRAINT pk_kb_claims PRIMARY KEY (workspace_id, id),
    CONSTRAINT ck_kb_claims_4 CHECK (predicate IN ('founded_by', 'founded_in', 'based_in', 'owned_by', 'creative_director_of', 'designer_of', 'designed', 'part_of', 'signature_item', 'collaborated_with', 'known_as', 'influenced_by', 'worn_by', 'associated_aesthetic', 'succeeded', 'launched')),
    CONSTRAINT ck_kb_claims_0 CHECK ((object_entity_id IS NULL)=(value IS NOT NULL) AND (value IS NULL)=(value_type IS NULL)),
    CONSTRAINT ck_kb_claims_3 CHECK (from_precision IN ('year', 'month', 'day')),
    CONSTRAINT ck_kb_claims_6 CHECK (to_precision IN ('year', 'month', 'day')),
    CONSTRAINT ck_kb_claims_1 CHECK ((valid_from IS NULL)=(from_precision IS NULL) AND (valid_to IS NULL)=(to_precision IS NULL) AND valid_from<=valid_to),
    CONSTRAINT ck_kb_claims_2 CHECK (confidence IN ('high', 'medium', 'low')),
    CONSTRAINT ck_kb_claims_7 CHECK (verification IN ('unverified', 'single_source', 'corroborated', 'disputed', 'rejected')),
    CONSTRAINT ck_kb_claims_5 CHECK (supersedes_id<>id),
    CONSTRAINT uq_kb_claims_supersedes_id UNIQUE (workspace_id, supersedes_id),
    CONSTRAINT uq_kb_claims_subject_id UNIQUE (workspace_id, id, subject_id),
    CONSTRAINT fk_kb_creator FOREIGN KEY(workspace_id, created_by) REFERENCES workspace_members (workspace_id, user_id) ON DELETE RESTRICT,
    CONSTRAINT fk_kb_claims_workspace_id FOREIGN KEY(workspace_id) REFERENCES workspaces (id) ON DELETE RESTRICT,
    CONSTRAINT fk_kb_claims_subject_id FOREIGN KEY(workspace_id, subject_id) REFERENCES kb_entities (workspace_id, id) ON DELETE RESTRICT,
    CONSTRAINT fk_kb_claims_object_entity_id FOREIGN KEY(workspace_id, object_entity_id) REFERENCES kb_entities (workspace_id, id) ON DELETE RESTRICT,
    CONSTRAINT fk_kb_claims_supersedes_id FOREIGN KEY(workspace_id, supersedes_id) REFERENCES kb_claims (workspace_id, id) ON DELETE RESTRICT
)""")
    op.execute(
        """CREATE INDEX ix_kb_claims_object_entity_id ON kb_claims (workspace_id, object_entity_id)"""
    )
    op.execute(
        """CREATE INDEX ix_kb_claims_search ON kb_claims USING gin (search_vector)"""
    )
    op.execute(
        """CREATE INDEX ix_kb_claims_subject_id ON kb_claims (workspace_id, subject_id)"""
    )
    op.execute(
        """CREATE INDEX ix_kb_claims_supersedes_id ON kb_claims (workspace_id, supersedes_id)"""
    )
    op.execute("""CREATE INDEX ix_kb_claims_workspace_id ON kb_claims (workspace_id)""")
    op.execute("""CREATE TABLE news_mentions (
    workspace_id UUID NOT NULL,
    id UUID NOT NULL,
    news_id UUID NOT NULL,
    entity_id UUID NOT NULL,
    confidence TEXT NOT NULL,
    CONSTRAINT pk_news_mentions PRIMARY KEY (workspace_id, id),
    CONSTRAINT ck_news_mentions_0 CHECK (confidence IN ('high', 'medium', 'low')),
    CONSTRAINT uq_news_mentions_entity_id UNIQUE (workspace_id, news_id, entity_id),
    CONSTRAINT fk_news_mentions_workspace_id FOREIGN KEY(workspace_id) REFERENCES workspaces (id) ON DELETE RESTRICT,
    CONSTRAINT fk_news_mentions_news_id FOREIGN KEY(workspace_id, news_id) REFERENCES news_items (workspace_id, id) ON DELETE RESTRICT,
    CONSTRAINT fk_news_mentions_entity_id FOREIGN KEY(workspace_id, entity_id) REFERENCES kb_entities (workspace_id, id) ON DELETE RESTRICT
)""")
    op.execute(
        """CREATE INDEX ix_news_mentions_entity_id ON news_mentions (workspace_id, entity_id)"""
    )
    op.execute(
        """CREATE INDEX ix_news_mentions_news_id ON news_mentions (workspace_id, news_id)"""
    )
    op.execute(
        """CREATE INDEX ix_news_mentions_workspace_id ON news_mentions (workspace_id)"""
    )
    op.execute("""CREATE TABLE catalysts (
    workspace_id UUID NOT NULL,
    id UUID NOT NULL,
    news_id UUID NOT NULL,
    hypothesis TEXT NOT NULL,
    status TEXT NOT NULL,
    observation_id UUID,
    score_id UUID,
    CONSTRAINT pk_catalysts PRIMARY KEY (workspace_id, id),
    CONSTRAINT ck_catalysts_0 CHECK (status IN ('open', 'confirmed', 'refuted', 'expired')),
    CONSTRAINT ck_catalysts_1 CHECK (status NOT IN ('confirmed','refuted') OR observation_id IS NOT NULL),
    CONSTRAINT fk_catalysts_workspace_id FOREIGN KEY(workspace_id) REFERENCES workspaces (id) ON DELETE RESTRICT,
    CONSTRAINT fk_catalysts_news_id FOREIGN KEY(workspace_id, news_id) REFERENCES news_items (workspace_id, id) ON DELETE RESTRICT,
    CONSTRAINT fk_catalysts_observation_id FOREIGN KEY(workspace_id, observation_id) REFERENCES observations (workspace_id, id) ON DELETE RESTRICT,
    CONSTRAINT fk_catalysts_score_id FOREIGN KEY(workspace_id, score_id) REFERENCES trend_scores (workspace_id, id) ON DELETE RESTRICT
)""")
    op.execute(
        """CREATE INDEX ix_catalysts_news_id ON catalysts (workspace_id, news_id)"""
    )
    op.execute(
        """CREATE INDEX ix_catalysts_observation_id ON catalysts (workspace_id, observation_id)"""
    )
    op.execute(
        """CREATE INDEX ix_catalysts_score_id ON catalysts (workspace_id, score_id)"""
    )
    op.execute("""CREATE INDEX ix_catalysts_workspace_id ON catalysts (workspace_id)""")
    op.execute("""CREATE TABLE kb_claim_citations (
    workspace_id UUID NOT NULL,
    id UUID NOT NULL,
    claim_uuid UUID NOT NULL,
    source_id UUID NOT NULL,
    excerpt TEXT,
    permission BOOLEAN,
    CONSTRAINT pk_kb_claim_citations PRIMARY KEY (workspace_id, id),
    CONSTRAINT ck_kb_claim_citations_0 CHECK (excerpt IS NULL OR (permission IS TRUE AND length(excerpt) BETWEEN 1 AND 240)),
    CONSTRAINT fk_kb_excerpt FOREIGN KEY(workspace_id, source_id, permission) REFERENCES kb_sources (workspace_id, id, excerpt_allowed) ON DELETE RESTRICT,
    CONSTRAINT uq_kb_claim_citations_source_id UNIQUE (workspace_id, claim_uuid, source_id),
    CONSTRAINT fk_kb_claim_citations_workspace_id FOREIGN KEY(workspace_id) REFERENCES workspaces (id) ON DELETE RESTRICT,
    CONSTRAINT fk_kb_claim_citations_claim_uuid FOREIGN KEY(workspace_id, claim_uuid) REFERENCES kb_claims (workspace_id, id) ON DELETE RESTRICT,
    CONSTRAINT fk_kb_claim_citations_source_id FOREIGN KEY(workspace_id, source_id) REFERENCES kb_sources (workspace_id, id) ON DELETE RESTRICT
)""")
    op.execute(
        """CREATE INDEX ix_kb_claim_citations_claim_uuid ON kb_claim_citations (workspace_id, claim_uuid)"""
    )
    op.execute(
        """CREATE INDEX ix_kb_claim_citations_source_id ON kb_claim_citations (workspace_id, source_id)"""
    )
    op.execute(
        """CREATE INDEX ix_kb_claim_citations_workspace_id ON kb_claim_citations (workspace_id)"""
    )
    op.execute(
        """CREATE UNIQUE INDEX uq_kb_excerpt ON kb_claim_citations (workspace_id, claim_uuid) WHERE excerpt IS NOT NULL"""
    )
    op.execute("""CREATE TABLE kb_claim_origins (
    workspace_id UUID NOT NULL,
    id UUID NOT NULL,
    note_id UUID NOT NULL,
    claim_id TEXT NOT NULL,
    claim_uuid UUID NOT NULL,
    fingerprint TEXT NOT NULL,
    CONSTRAINT pk_kb_claim_origins PRIMARY KEY (workspace_id, id),
    CONSTRAINT uq_kb_claim_origins_claim_id UNIQUE (workspace_id, note_id, claim_id),
    CONSTRAINT fk_kb_claim_origins_workspace_id FOREIGN KEY(workspace_id) REFERENCES workspaces (id) ON DELETE RESTRICT,
    CONSTRAINT fk_kb_claim_origins_note_id FOREIGN KEY(workspace_id, note_id) REFERENCES kb_entities (workspace_id, id) ON DELETE RESTRICT,
    CONSTRAINT fk_kb_claim_origins_claim_uuid FOREIGN KEY(workspace_id, claim_uuid) REFERENCES kb_claims (workspace_id, id) ON DELETE RESTRICT
)""")
    op.execute(
        """CREATE INDEX ix_kb_claim_origins_claim_uuid ON kb_claim_origins (workspace_id, claim_uuid)"""
    )
    op.execute(
        """CREATE INDEX ix_kb_claim_origins_note_id ON kb_claim_origins (workspace_id, note_id)"""
    )
    op.execute(
        """CREATE INDEX ix_kb_claim_origins_workspace_id ON kb_claim_origins (workspace_id)"""
    )
    op.execute("""CREATE TABLE kb_terms (
    workspace_id UUID NOT NULL,
    id UUID NOT NULL,
    entity_id UUID NOT NULL,
    term TEXT NOT NULL,
    language TEXT,
    script TEXT,
    term_type TEXT NOT NULL,
    claim_uuid UUID NOT NULL,
    search_vector TSVECTOR,
    CONSTRAINT pk_kb_terms PRIMARY KEY (workspace_id, id),
    CONSTRAINT ck_kb_terms_0 CHECK (term_type IN ('alias', 'native_script', 'romanization', 'product_name', 'slang', 'hashtag')),
    CONSTRAINT fk_kb_term_claim FOREIGN KEY(workspace_id, claim_uuid, entity_id) REFERENCES kb_claims (workspace_id, id, subject_id) ON DELETE RESTRICT,
    CONSTRAINT uq_kb_terms_claim_uuid UNIQUE (workspace_id, claim_uuid),
    CONSTRAINT fk_kb_terms_workspace_id FOREIGN KEY(workspace_id) REFERENCES workspaces (id) ON DELETE RESTRICT,
    CONSTRAINT fk_kb_terms_entity_id FOREIGN KEY(workspace_id, entity_id) REFERENCES kb_entities (workspace_id, id) ON DELETE RESTRICT
)""")
    op.execute(
        """CREATE INDEX ix_kb_terms_entity_id ON kb_terms (workspace_id, entity_id)"""
    )
    op.execute(
        """CREATE INDEX ix_kb_terms_search ON kb_terms USING gin (search_vector)"""
    )
    op.execute("""CREATE INDEX ix_kb_terms_workspace_id ON kb_terms (workspace_id)""")
    install_triggers()


def downgrade() -> None:
    raise RuntimeError("Knowledge history is forward-only")


def install_triggers() -> None:
    op.execute("""
    DO $setup$
    DECLARE ext_schema text;
    BEGIN
        IF EXISTS (SELECT FROM pg_available_extensions WHERE name='unaccent') THEN
            CREATE EXTENSION IF NOT EXISTS unaccent;
        END IF;
        SELECT quote_ident(n.nspname) INTO ext_schema
        FROM pg_extension e JOIN pg_namespace n ON n.oid=e.extnamespace
        WHERE e.extname='unaccent';
        EXECUTE replace($ddl$
            CREATE FUNCTION kb_index_text() RETURNS trigger LANGUAGE plpgsql AS $body$
            DECLARE content text;
            BEGIN
                IF TG_TABLE_NAME='kb_terms' THEN
                    content := NEW.term;
                ELSE
                    content := concat_ws(' ',NEW.predicate,NEW.value,NEW.note);
                END IF;
                NEW.search_vector := to_tsvector('simple', FOLD_TEXT);
                RETURN NEW;
            END $body$
        $ddl$, 'FOLD_TEXT', coalesce(ext_schema || '.unaccent(content)', 'content'));
    END $setup$
    """)
    for table in ("kb_terms", "kb_claims"):
        op.execute(f"""CREATE TRIGGER kb_search BEFORE INSERT OR UPDATE ON {table}
            FOR EACH ROW EXECUTE FUNCTION kb_index_text()""")
    op.execute("""
        CREATE FUNCTION kb_check_measurement() RETURNS trigger LANGUAGE plpgsql
        SET search_path FROM CURRENT AS $body$
        BEGIN
            IF NEW.status IN ('confirmed','refuted') AND NOT EXISTS (
                SELECT FROM observations WHERE workspace_id=NEW.workspace_id
                AND id=NEW.observation_id AND quality_status='measured'
            ) THEN
                RAISE EXCEPTION 'Measured observation required' USING ERRCODE='23514';
            END IF;
            RETURN NEW;
        END $body$
    """)
    op.execute("""CREATE TRIGGER catalyst_evidence BEFORE INSERT OR UPDATE ON catalysts
        FOR EACH ROW EXECUTE FUNCTION kb_check_measurement()""")
