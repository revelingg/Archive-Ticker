from datetime import UTC, datetime
from decimal import Decimal
from typing import Any
from uuid import UUID, uuid4

import sqlalchemy as sa

from app.core.errors import Problem
from app.models.tables import entities as e
from app.models.tables import entity_aliases as a
from app.models.tables import keyword_entity_links as link
from app.models.tables import keywords as k
from app.models.tables import metadata
from app.schemas.plans import Choice, Plan

p, calls, claims, nodes = [
    metadata.tables[n]
    for n in ("search_plans", "planner_calls", "kb_claims", "kb_entities")
]


def facts(db: sa.Connection, w: UUID, slug: str) -> tuple[UUID, list[dict[str, Any]]]:
    seed = db.execute(
        sa.select(e.c.id, e.c.canonical_name).where(
            e.c.workspace_id == w,
            e.c.slug == slug,
            e.c.origin == "seed",
            e.c.status == "active",
            e.c.entity_type == "designer",
        )
    ).one_or_none()
    if not seed:
        raise ValueError("Skipped: no active seed facts")
    result: list[dict[str, Any]] = [
        {"ref": f"catalog:name:{seed.id}", "kind": "name", "term": seed.canonical_name}
    ]
    aliases = (
        sa.select(a.c.id, a.c.alias)
        .join(e, a.c.entity_id == e.c.id)
        .where(e.c.workspace_id == w, e.c.id == seed.id, a.c.source_record_id.is_(None))
    )
    keywords = (
        sa.select(k.c.id, k.c.keyword)
        .join(link, k.c.id == link.c.keyword_id)
        .where(
            k.c.workspace_id == w,
            link.c.entity_id == seed.id,
            k.c.status == "active",
            k.c.discovery_method.in_(["manual", "seed"]),
        )
    )
    for kind, stmt in (("alias", aliases), ("keyword", keywords)):
        for uid, term in db.execute(stmt.order_by(stmt.selected_columns.id)):
            result.append({"ref": f"catalog:{kind}:{uid}", "kind": kind, "term": term})
    c = claims.c
    newer = claims.alias()
    outgoing = c.subject_id == seed.id
    other = sa.case((outgoing, c.object_entity_id), else_=c.subject_id)
    stmt2 = (
        sa.select(claims, nodes.c.canonical_name, nodes.c.kind)
        .outerjoin(nodes, sa.and_(nodes.c.workspace_id == w, nodes.c.id == other))
        .where(
            c.workspace_id == w,
            sa.or_(outgoing, c.object_entity_id == seed.id),
            c.verification != "rejected",
            ~sa.exists().where(
                newer.c.workspace_id == w, newer.c.supersedes_id == c.id
            ),
        )
        .order_by(c.id)
    )
    for r in db.execute(stmt2):
        if r.predicate not in {
            "known_as",
            "creative_director_of",
            "signature_item",
            "designed",
            "part_of",
            "based_in",
            "founded_in",
            "collaborated_with",
            "founded_by",
            "designer_of",
            "worn_by",
            "launched",
        }:
            continue
        term = r.canonical_name or r.value
        if not term:
            continue
        result.append(
            {
                "ref": str(r.id),
                "kind": r.predicate,
                "term": term,
                "node": r.kind,
                "incoming": r.object_entity_id == seed.id,
                "start": str(r.valid_from) if r.valid_from else None,
                "end": str(r.valid_to) if r.valid_to else None,
                "precision": [r.from_precision, r.to_precision],
                "verification": r.verification,
            }
        )
    return seed.id, result


def reserve(db: sa.Connection, model: str, amount: Decimal, cap: Decimal) -> UUID:
    if db.dialect.name == "postgresql":
        db.execute(sa.text("LOCK TABLE planner_calls IN SHARE ROW EXCLUSIVE MODE"))
    elif db.dialect.name == "sqlite":
        db.execute(calls.update().where(sa.false()).values(usd=0))
    now = datetime.now(UTC)
    used = db.scalar(
        sa.select(sa.func.sum(calls.c.usd)).where(
            calls.c.created_at
            >= now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        )
    ) or Decimal(0)
    if used + amount > cap:
        raise ValueError("OpenAI monthly budget exhausted")
    uid = uuid4()
    db.execute(calls.insert().values(id=uid, model=model, created_at=now, usd=amount))
    return uid


def release_refusal(
    db: sa.Connection, uid: UUID, *, historical_model: str | None = None
) -> None:
    """Release a pending reservation only on confirmed refusal."""
    statement = calls.update().where(
        calls.c.id == uid,
        calls.c.input_tokens.is_(None),
        calls.c.output_tokens.is_(None),
    )
    if historical_model is not None:
        statement = statement.where(
            calls.c.model == historical_model,
            calls.c.usd == Decimal("0.4223072"),
            calls.c.created_at >= datetime(2026, 12, 17, tzinfo=UTC),
            calls.c.created_at < datetime(2026, 12, 18, tzinfo=UTC),
        )
    result = db.execute(statement.values(input_tokens=0, output_tokens=0, usd=0))
    if result.rowcount != 1:
        raise ValueError("No matching pending planner reservation")


def settle(
    db: sa.Connection, uid: UUID, inputs: int, outputs: int, cost: Decimal
) -> None:
    db.execute(
        calls.update()
        .where(calls.c.id == uid)
        .values(input_tokens=inputs, output_tokens=outputs, usd=cost)
    )


def save(
    db: sa.Connection,
    w: UUID,
    seed: UUID,
    choices: list[Choice],
    model: str,
    version: str,
) -> None:
    for choice in choices:
        automatic = choice.tier == "radar" and not choice.requires_evidence
        db.execute(
            p.insert().values(
                **choice.model_dump(),
                workspace_id=w,
                id=uuid4(),
                seed_id=seed,
                created_at=datetime.now(UTC),
                status="approved" if automatic else "proposed",
                auto_policy="radar-v1" if automatic else None,
                model=model,
                prompt_version=version,
            )
        )


def read(
    db: sa.Connection,
    w: UUID,
    slug: str | None = None,
    limit: int = 1,
    cutoff: datetime | None = None,
    after: tuple[str | datetime, UUID] | None = None,
    uid: UUID | None = None,
) -> list[Plan]:
    stmt = (
        sa.select(p, e.c.slug)
        .join(e, sa.and_(e.c.workspace_id == w, e.c.id == p.c.seed_id))
        .where(p.c.workspace_id == w)
    )
    if slug is not None:
        stmt = stmt.where(e.c.slug == slug)
    if uid:
        stmt = stmt.where(p.c.id == uid)
    if cutoff:
        stmt = stmt.where(p.c.created_at <= cutoff)
    if after:
        stmt = stmt.where(sa.tuple_(p.c.created_at, p.c.id) < after)
    rows = db.execute(stmt.order_by(p.c.created_at.desc(), p.c.id.desc()).limit(limit))
    return [
        Plan.model_validate(
            {
                key: getattr(row, key if key != "seed" else "slug")
                for key in Plan.model_fields
            }
        )
        for row in rows
    ]


def decide(db: sa.Connection, w: UUID, uid: UUID, status: str) -> Plan:
    allowed = p.c.status == "proposed"
    if status == "retired":
        allowed = p.c.status.in_(("approved", "proposed"))
    elif status == "rejected":
        allowed = sa.or_(
            allowed, sa.and_(p.c.status == "approved", p.c.auto_policy.is_not(None))
        )
    changed = db.execute(
        p.update()
        .where(p.c.workspace_id == w, p.c.id == uid, allowed)
        .values(
            status=status, retirement_reason="manual" if status == "retired" else None
        )
    )
    items = read(db, w, uid=uid)
    if not items:
        raise Problem(404, "Plan not found")
    if not changed.rowcount:
        raise Problem(409, "Plan already reviewed")
    return items[0]
