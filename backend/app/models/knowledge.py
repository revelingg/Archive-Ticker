"""Workspace-local knowledge graph and news evidence."""

from typing import Any

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import TSVECTOR

KINDS = (
    "designer person organization collection item aesthetic cultural_reference event"
)
PREDICATES = "founded_by founded_in based_in owned_by creative_director_of designer_of designed part_of signature_item collaborated_with known_as influenced_by worn_by associated_aesthetic succeeded launched"
TERMS = "alias native_script romanization product_name slang hashtag"
RIGHTS = "allowed denied unverified"


def field(name: str, typ: Any = sa.Text, optional: bool = False) -> sa.Column[Any]:
    return sa.Column(name, typ, nullable=optional)


def choices(name: str, values: str) -> sa.CheckConstraint:
    return sa.CheckConstraint(f"{name} IN {tuple(values.split())}")


def register(metadata: sa.MetaData) -> None:
    for parent in ("observations", "trend_scores"):
        metadata.tables[parent].append_constraint(
            sa.UniqueConstraint("workspace_id", "id", name=f"uq_{parent}_scope")
        )

    def table(name: str, *parts: Any, links: dict[str, str] | None = None) -> None:
        row = sa.Table(
            name,
            metadata,
            sa.Column(
                "workspace_id",
                sa.UUID,
                sa.ForeignKey("workspaces.id", ondelete="RESTRICT"),
                primary_key=True,
            ),
            sa.Column("id", sa.UUID, primary_key=True),
            *parts,
        )
        sa.Index(f"ix_{name}_workspace_id", row.c.workspace_id)
        for constraint in row.constraints:
            if isinstance(constraint, sa.UniqueConstraint):
                constraint.name = f"uq_{name}_{list(constraint.columns)[-1].name}"
        checks = sorted(
            (c for c in row.constraints if isinstance(c, sa.CheckConstraint)),
            key=lambda c: str(c.sqltext),
        )
        for number, check in enumerate(checks):
            check.name = f"ck_{name}_{number}"
        for column, target in (links or {}).items():
            row.append_constraint(
                sa.ForeignKeyConstraint(
                    ["workspace_id", column],
                    [target + ".workspace_id", target + ".id"],
                    name=f"fk_{name}_{column}",
                    ondelete="RESTRICT",
                )
            )
            sa.Index(f"ix_{name}_{column}", row.c.workspace_id, row.c[column])
        if "search_vector" in row.c:
            sa.Index(f"ix_{name}_search", row.c.search_vector, postgresql_using="gin")

    table(
        "kb_entities",
        field("kind"),
        choices("kind", KINDS),
        field("canonical_name", optional=True),
        field("catalog_id", sa.UUID, True),
        sa.CheckConstraint(
            "(kind='designer' AND catalog_id IS NOT NULL AND catalog_id=id AND canonical_name IS NULL) OR (kind<>'designer' AND catalog_id IS NULL AND canonical_name IS NOT NULL)"
        ),
        sa.UniqueConstraint("workspace_id", "kind", "canonical_name"),
        links={"catalog_id": "entities"},
    )
    table(
        "kb_sources",
        field("publisher"),
        field("url"),
        field("title"),
        field("language", optional=True),
        field("published_at", sa.Date, True),
        field("accessed_at", sa.Date),
        field("source_type"),
        field("licence"),
        field("commercial_use"),
        field("redistribution"),
        field("ai_processing"),
        *(
            choices(k, RIGHTS)
            for k in ("commercial_use", "redistribution", "ai_processing")
        ),
        field("retention"),
        choices("retention", "indefinite limited unverified"),
        field("retention_days", sa.Integer, True),
        sa.CheckConstraint(
            "(retention='limited')=(retention_days IS NOT NULL) AND retention_days>0"
        ),
        field("access"),
        sa.CheckConstraint("access='public'"),
        sa.Column(
            "excerpt_allowed", sa.Boolean, nullable=False, server_default=sa.false()
        ),
        sa.CheckConstraint(
            "NOT excerpt_allowed OR licence NOT IN ('unknown','unverified','')"
        ),
        sa.UniqueConstraint("workspace_id", "id", "excerpt_allowed"),
        sa.UniqueConstraint("workspace_id", "url"),
    )
    table(
        "kb_claims",
        field("claim_id"),
        field("subject_id", sa.UUID),
        field("predicate"),
        choices("predicate", PREDICATES),
        field("object_entity_id", sa.UUID, True),
        field("value_type", optional=True),
        field("value", optional=True),
        sa.CheckConstraint(
            "(object_entity_id IS NULL)=(value IS NOT NULL) AND (value IS NULL)=(value_type IS NULL)"
        ),
        field("valid_from", sa.Date, True),
        field("valid_to", sa.Date, True),
        field("from_precision", optional=True),
        field("to_precision", optional=True),
        *(choices(k + "_precision", "year month day") for k in ("from", "to")),
        sa.CheckConstraint(
            "(valid_from IS NULL)=(from_precision IS NULL) AND (valid_to IS NULL)=(to_precision IS NULL) AND valid_from<=valid_to"
        ),
        field("confidence"),
        choices("confidence", "high medium low"),
        field("verification"),
        choices(
            "verification", "unverified single_source corroborated disputed rejected"
        ),
        field("note", optional=True),
        field("created_by", sa.UUID),
        field("supersedes_id", sa.UUID, True),
        sa.CheckConstraint("supersedes_id<>id"),
        sa.UniqueConstraint("workspace_id", "supersedes_id"),
        sa.UniqueConstraint("workspace_id", "id", "subject_id"),
        sa.ForeignKeyConstraint(
            ["workspace_id", "created_by"],
            ["workspace_members.workspace_id", "workspace_members.user_id"],
            name="fk_kb_creator",
            ondelete="RESTRICT",
        ),
        field("search_vector", TSVECTOR, True),
        links={
            "subject_id": "kb_entities",
            "object_entity_id": "kb_entities",
            "supersedes_id": "kb_claims",
        },
    )
    table(
        "kb_claim_origins",
        field("note_id", sa.UUID),
        field("claim_id"),
        field("claim_uuid", sa.UUID),
        field("fingerprint"),
        sa.UniqueConstraint("workspace_id", "note_id", "claim_id"),
        links={"note_id": "kb_entities", "claim_uuid": "kb_claims"},
    )
    table(
        "kb_claim_citations",
        field("claim_uuid", sa.UUID),
        field("source_id", sa.UUID),
        field("excerpt", optional=True),
        field("permission", sa.Boolean, True),
        sa.CheckConstraint(
            "excerpt IS NULL OR (permission IS TRUE AND length(excerpt) BETWEEN 1 AND 240)"
        ),
        sa.ForeignKeyConstraint(
            ["workspace_id", "source_id", "permission"],
            ["kb_sources.workspace_id", "kb_sources.id", "kb_sources.excerpt_allowed"],
            name="fk_kb_excerpt",
            ondelete="RESTRICT",
        ),
        sa.UniqueConstraint("workspace_id", "claim_uuid", "source_id"),
        sa.Index(
            "uq_kb_excerpt",
            "workspace_id",
            "claim_uuid",
            unique=True,
            postgresql_where=sa.text("excerpt IS NOT NULL"),
            sqlite_where=sa.text("excerpt IS NOT NULL"),
        ),
        links={"claim_uuid": "kb_claims", "source_id": "kb_sources"},
    )
    table(
        "kb_terms",
        field("entity_id", sa.UUID),
        field("term"),
        field("language", optional=True),
        field("script", optional=True),
        field("term_type"),
        choices("term_type", TERMS),
        field("claim_uuid", sa.UUID),
        field("search_vector", TSVECTOR, True),
        sa.ForeignKeyConstraint(
            ["workspace_id", "claim_uuid", "entity_id"],
            ["kb_claims.workspace_id", "kb_claims.id", "kb_claims.subject_id"],
            name="fk_kb_term_claim",
            ondelete="RESTRICT",
        ),
        sa.UniqueConstraint("workspace_id", "claim_uuid"),
        links={"entity_id": "kb_entities"},
    )
    table(
        "news_items",
        field("source_id", sa.UUID),
        field("url"),
        field("title"),
        field("published_at", sa.DateTime(timezone=True)),
        field("language"),
        field("summary"),
        links={"source_id": "kb_sources"},
    )
    table(
        "news_mentions",
        field("news_id", sa.UUID),
        field("entity_id", sa.UUID),
        field("confidence"),
        choices("confidence", "high medium low"),
        sa.UniqueConstraint("workspace_id", "news_id", "entity_id"),
        links={"news_id": "news_items", "entity_id": "kb_entities"},
    )
    table(
        "catalysts",
        field("news_id", sa.UUID),
        field("hypothesis"),
        field("status"),
        choices("status", "open confirmed refuted expired"),
        field("observation_id", sa.UUID, True),
        field("score_id", sa.UUID, True),
        sa.CheckConstraint(
            "status NOT IN ('confirmed','refuted') OR observation_id IS NOT NULL"
        ),
        links={
            "news_id": "news_items",
            "observation_id": "observations",
            "score_id": "trend_scores",
        },
    )
