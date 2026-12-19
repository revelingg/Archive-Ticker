"""Scoped niche vocabulary, admissions and append-only shares."""

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from uuid import UUID, uuid4

from sqlalchemy import Connection, select, true

from app.repositories.collection import (
    Job,
    a,
    affordable,
    e,
    lock,
    o,
    r,
    resolve_context,
    s,
)
from app.repositories.knowledge import claims, nodes

type Vocabulary = dict[UUID, list[tuple[str, str]]]
type Tenure = tuple[UUID, UUID, int, int | None, str]


def vocabulary(db: Connection, w: UUID) -> tuple[Vocabulary, set[UUID], list[Tenure]]:
    names: Vocabulary = {
        key: [(name, str(key))]
        for key, name in db.execute(
            select(e.c.id, e.c.canonical_name).where(
                e.c.workspace_id == w, e.c.status == "active"
            )
        )
    }
    catalog = set(names)
    for key, name, ref in db.execute(
        select(a.c.entity_id, a.c.alias, a.c.id)
        .join(e, a.c.entity_id == e.c.id)
        .where(e.c.workspace_id == w)
    ):
        if key in names:
            names[key].append((name, str(ref)))
    for key, name in db.execute(
        select(nodes.c.id, nodes.c.canonical_name).where(
            nodes.c.workspace_id == w,
            nodes.c.kind.in_(["person", "collection", "item", "organization"]),
        )
    ):
        names[key] = [(name, str(key))]
    newer = claims.alias()
    current = select(claims).where(
        claims.c.workspace_id == w,
        claims.c.verification.in_(["single_source", "corroborated"]),
        ~select(newer.c.id)
        .where(newer.c.workspace_id == w, newer.c.supersedes_id == claims.c.id)
        .exists(),
    )
    tenures: list[Tenure] = []
    for c in db.execute(current):
        if c.subject_id not in names:
            continue
        if c.predicate == "known_as" and c.value:
            names[c.subject_id].append((c.value, str(c.id)))
        if (
            c.predicate == "creative_director_of"
            and c.valid_from
            and c.object_entity_id in names
        ):
            tenures.append(
                (
                    c.subject_id,
                    c.object_entity_id,
                    c.valid_from.year,
                    c.valid_to.year if c.valid_to else None,
                    str(c.id),
                )
            )
    return names, catalog, tenures


def admit(
    db: Connection,
    name: str,
    kind: str,
    tag: str,
    end: datetime,
    ceiling: Decimal,
    budget: Decimal,
    first: bool,
) -> Job | str:
    lock(db)
    w = resolve_context(db).workspace_id
    source = db.execute(select(s).where(s.c.name == name)).one()
    if (
        not source.enabled
        or source.approval_status != "approved"
        or source.provider_type != "apify"
    ):
        return "disabled"
    window = end.isoformat()
    if db.scalar(
        select(r.c.id).where(
            r.c.workspace_id == w,
            r.c.data_source_id == source.id,
            r.c.request_json["niche_window"].as_string() == window,
            true() if first else r.c.request_json["term"].as_string() == tag,
            r.c.status.in_(["running", "succeeded"]),
        )
    ):
        return "already_collected"
    now = datetime.now(UTC)
    if not affordable(db, now, ceiling, budget):
        return "rate_limited"
    job = Job(
        w, source.id, None, [tag], uuid4(), False, None, kind, niche_window=window
    )
    db.execute(
        r.insert().values(
            id=job.run,
            workspace_id=w,
            data_source_id=source.id,
            started_at=now,
            status="running",
            records_seen=0,
            records_inserted=0,
            records_skipped=0,
            cost_estimate=ceiling,
            request_json={**job.request, "reserved": True},
            warnings_json=[],
        )
    )
    return job


type Matches = dict[str, dict[UUID, list[str]]]


def persist(
    db: Connection,
    job: Job,
    end: datetime,
    names: Vocabulary,
    catalog: set[UUID],
    posts: Matches,
    tags: list[str],
    truncated: bool,
) -> None:
    lock(db)
    size = len(posts)
    now = datetime.now(UTC)
    summary = {
        "sample_size": size,
        "shortfall": 500 - size,
        "popular_shortfall": 100,
        "coverage": False,
        "truncated": truncated,
        "tags": tags,
    }
    db.execute(
        r.update()
        .where(r.c.workspace_id == job.workspace, r.c.id == job.run)
        .values(warnings_json=[summary])
    )
    rows = []
    for key in names:
        evidence = {pid: m[key] for pid, m in posts.items() if key in m}
        rows.append(
            {
                "id": uuid4(),
                "workspace_id": job.workspace,
                "entity_id": key if key in catalog else None,
                "kb_entity_id": None if key in catalog else key,
                "data_source_id": job.source,
                "ingestion_run_id": job.run,
                "metric_name": "niche_share",
                "metric_value": Decimal(len(evidence)) / size if size else None,
                "metric_unit": "fraction",
                "measured_at": end,
                "collected_at": now,
                "created_at": now,
                "time_window_start": end - timedelta(days=7),
                "time_window_end": end,
                "methodology_version": "niche-v1",
                "signal_family": "social_discussion",
                "value_nature": "sampled",
                "quality_status": "partial" if size else "insufficient",
                "metadata_json": {
                    "mentions": len(evidence),
                    "sample_size": size,
                    "evidence": evidence,
                },
                "collection_key": f"niche:{key}",
                "revision": 0,
            }
        )
    if rows:
        db.execute(o.insert(), rows)
