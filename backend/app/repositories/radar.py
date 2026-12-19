"""Scheduled search inputs and workspace-local retirement."""

from dataclasses import dataclass
from uuid import UUID

import sqlalchemy as sa

from app.core.names import normalized
from app.models import tables as t
from app.repositories.catalog import resolve_context
from app.repositories.plans import p
from app.repositories.seed import hashtag

type Inputs = dict[str, list[str]]


@dataclass
class Radar:
    workspace: UUID
    seed: UUID
    trends: Inputs
    instagram: Inputs
    tiktok: Inputs
    social: bool

    def batches(self, kind: str) -> list[Inputs]:
        if kind:
            inputs = self.tiktok if kind == "tiktok" else self.instagram
            return [{term: ids} for term, ids in inputs.items()]
        terms = list(self.trends)
        return [
            {term: self.trends[term] for term in terms[i : i + 5]}
            for i in range(0, len(terms), 5)
        ]


def radar(db: sa.Connection, slug: str) -> Radar:
    w = resolve_context(db).workspace_id
    e, a, c = t.entities, t.entity_aliases, t.entity_social_settings
    seed, name = db.execute(
        sa.select(e.c.id, e.c.canonical_name).where(
            e.c.workspace_id == w, e.c.slug == slug
        )
    ).one()
    settings = db.execute(
        sa.select(c).where(c.c.workspace_id == w, c.c.entity_id == seed)
    ).one_or_none()
    rows = db.execute(
        sa.select(p)
        .where(p.c.workspace_id == w, p.c.seed_id == seed, p.c.tier == "radar")
        .order_by(p.c.created_at, p.c.id)
    )
    excluded = set()
    approved: dict[str, tuple[str, list[str]]] = {}
    for row in rows:
        key = normalized(row.query)
        if row.requires_evidence or row.status in ("retired", "rejected"):
            excluded.add(key)
        elif row.status == "approved":
            approved.setdefault(key, (row.query, []))[1].append(str(row.id))
    result = Radar(w, seed, {}, {}, {}, settings is not None)
    for key, (term, ids) in approved.items():
        if key in excluded:
            continue
        result.trends[term] = ids
        if settings:
            result.tiktok[term] = ids
            result.instagram.setdefault(hashtag(term), []).extend(ids)
    if result.trends:
        return result
    aliases = db.scalars(
        sa.select(a.c.alias)
        .join(e, a.c.entity_id == e.c.id)
        .where(e.c.workspace_id == w, e.c.id == seed)
        .order_by(a.c.normalized_alias)
    )
    blocked = excluded.copy()
    for term in [name, *aliases]:
        if normalized(term) not in excluded:
            result.trends[term] = []
            excluded.add(normalized(term))
    if settings and result.trends:
        if normalized(settings.search_query) not in blocked:
            result.tiktok[settings.search_query] = []
        if settings.instagram_hashtag.lower() not in {hashtag(key) for key in blocked}:
            result.instagram[settings.instagram_hashtag] = []
    return result


def record_cycle(
    db: sa.Connection, plan: Radar, seen: set[str], failed: set[str], limit: int
) -> None:
    for ids in plan.trends.values():
        for uid in ids:
            if uid in failed:
                continue
            streak = sa.literal(0) if uid in seen else p.c.empty_cycles + 1
            retire = streak >= limit
            db.execute(
                p.update()
                .where(
                    p.c.workspace_id == plan.workspace,
                    p.c.seed_id == plan.seed,
                    p.c.id == UUID(uid),
                    p.c.status == "approved",
                    p.c.tier == "radar",
                    ~p.c.requires_evidence,
                )
                .values(
                    empty_cycles=streak,
                    status=sa.case((retire, "retired"), else_=p.c.status),
                    retirement_reason=sa.case((retire, "empty_cycles"), else_=None),
                )
            )
