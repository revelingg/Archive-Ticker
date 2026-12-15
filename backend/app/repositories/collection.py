"""Workspace-scoped collection writes and account-wide Apify reservations."""

from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal
from hashlib import sha256
from uuid import UUID, uuid4

from sqlalchemy import Connection, func, or_, select, update
from sqlalchemy.dialects.postgresql import insert

from app.core.names import normalized
from app.models import tables as t
from app.providers.trends import Batch, Point
from app.repositories.catalog import resolve_context

e, a, s, r = t.entities, t.entity_aliases, t.data_sources, t.ingestion_runs
k, o, d = t.keywords, t.observations, t.keyword_discoveries


class DeliveryConflict(ValueError):
    """The provider reused an existing delivery key for different content."""


@dataclass
class Job:
    workspace: UUID
    source: UUID
    entity: UUID
    terms: list[str]
    run: UUID
    backfill: bool
    reason: str | None

    @property
    def request(self) -> dict[str, object]:
        return {"entity_id": str(self.entity), "backfill": self.backfill}


def monitored(db: Connection) -> list[str]:
    w = resolve_context(db).workspace_id
    return list(
        db.scalars(
            select(e.c.slug).where(
                e.c.workspace_id == w, e.c.monitoring, e.c.status == "active"
            )
        )
    )


def lock(db: Connection) -> None:
    if db.dialect.name == "postgresql":
        db.execute(select(func.pg_advisory_xact_lock(731302)))


def reserve(
    db: Connection,
    name: str,
    target: str,
    gate: str,
    ceiling: Decimal | None,
    budget: Decimal,
    dry: bool = False,
) -> Job:
    w = resolve_context(db).workspace_id
    if not dry:
        lock(db)
    source = db.execute(select(s).where(s.c.name == name)).one()
    try:
        match = e.c.id == UUID(target)
    except ValueError:
        match = e.c.slug == target
    entity = db.execute(select(e).where(e.c.workspace_id == w, match)).one()
    terms = [
        entity.canonical_name,
        *db.scalars(
            select(a.c.alias)
            .join(e, a.c.entity_id == e.c.id)
            .where(e.c.workspace_id == w, e.c.id == entity.id)
            .order_by(a.c.normalized_alias)
        ),
    ]
    now = datetime.now(UTC)
    prior = db.execute(
        select(r.c.request_json, r.c.status).where(
            r.c.workspace_id == w,
            r.c.data_source_id == source.id,
            r.c.status.in_(["running", "queued", "succeeded"]),
        )
    ).all()
    statuses = {
        status
        for request, status in prior
        if request.get("entity_id") == str(entity.id)
    }
    reason = None
    if source.approval_status != "approved" or not source.enabled:
        reason = "disabled"
    elif not entity.monitoring or entity.status != "active":
        reason = "not_monitored"
    elif len(terms) > 5:
        reason = "too_many_terms"
    elif name == "apify_google_trends" and any("," in term for term in terms):
        reason = "comma_in_term"
    elif statuses.intersection({"running", "queued"}):
        reason = "in_flight"
    elif gate != "ready":
        reason = gate
    elif name == "apify_google_trends" and source.provider_type != "apify":
        reason = "invalid_source"
    elif source.provider_type == "apify":
        # Only the total is shared across workspaces using the same provider account.
        start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        spend = db.execute(
            select(
                func.sum(r.c.cost_estimate), func.count(), func.count(r.c.cost_estimate)
            )
            .join(s, r.c.data_source_id == s.c.id)
            .where(
                s.c.provider_type == "apify",
                r.c.status != "skipped",
                or_(
                    r.c.started_at >= start,
                    r.c.finished_at >= start,
                    r.c.status.in_(["queued", "running"]),
                    r.c.request_json["reserved"].as_boolean().is_(True),
                ),
            )
        ).one()
        if (
            ceiling is None
            or spend[1] != spend[2]
            or (spend[0] or 0) + ceiling > budget
        ):
            reason = "rate_limited"
    job = Job(
        w, source.id, entity.id, terms, uuid4(), "succeeded" not in statuses, reason
    )
    if not dry:
        db.execute(
            r.insert().values(
                id=job.run,
                workspace_id=w,
                data_source_id=source.id,
                started_at=now,
                finished_at=now if reason else None,
                status="skipped" if reason else "running",
                records_seen=0,
                records_inserted=0,
                records_skipped=0,
                error_summary=reason,
                cost_estimate=0 if reason else ceiling,
                request_json={
                    **job.request,
                    "reserved": not reason and source.provider_type == "apify",
                },
                warnings_json=[],
            )
        )
    return job


def finish(
    db: Connection,
    job: Job,
    actual: Decimal | None,
    count: int = 0,
    seen: int = 0,
    error: str | None = None,
) -> None:
    lock(db)
    statement = (
        update(r)
        .where(
            r.c.workspace_id == job.workspace,
            r.c.id == job.run,
            r.c.status == "running",
        )
        .values(
            status="failed" if error else "succeeded",
            finished_at=datetime.now(UTC),
            error_summary=error,
            records_seen=seen,
            records_inserted=count,
            records_skipped=seen - count,
        )
    )
    if actual is not None:
        statement = statement.values(
            cost_estimate=actual, request_json={**job.request, "reserved": False}
        )
    db.execute(statement)


def persist(db: Connection, job: Job, batch: Batch, points: list[Point]) -> int:
    lock(db)
    now = datetime.now(UTC)
    scope = {
        "workspace_id": job.workspace,
        "data_source_id": job.source,
        "ingestion_run_id": job.run,
        "created_at": now,
        "collected_at": now,
    }
    record = uuid4()
    key = f"{job.entity}:{batch.group}"
    digest = sha256(batch.data.model_dump_json().encode()).hexdigest()
    result = db.execute(
        insert(t.source_records)
        .values(
            **scope,
            id=record,
            dedup_key=key,
            content_hash=digest,
            raw_metadata_json={"comparison_group": batch.group, "terms": batch.terms},
            processing_status="processed",
        )
        .on_conflict_do_nothing()
        .returning(t.source_records.c.id)
    )
    if result.scalar_one_or_none() is None:
        prior = t.source_records.c
        stored = db.execute(
            select(prior.content_hash, prior.raw_metadata_json).where(
                prior.workspace_id == job.workspace,
                prior.data_source_id == job.source,
                prior.dedup_key == key,
            )
        ).one()
        if (
            stored.content_hash != digest
            or stored.raw_metadata_json["terms"] != batch.terms
        ):
            raise DeliveryConflict("Conflicting delivery")
        return 0
    ids = {}
    for term in batch.terms:
        norm = normalized(term)
        db.execute(
            insert(k)
            .values(
                id=uuid4(),
                workspace_id=job.workspace,
                keyword=term,
                normalized_keyword=norm,
                language="en",
                status="active",
                monitoring=False,
                discovery_method="import",
                created_at=now,
                updated_at=now,
            )
            .on_conflict_do_nothing()
        )
        ids[term] = db.execute(
            select(k.c.id).where(
                k.c.workspace_id == job.workspace,
                k.c.normalized_keyword == norm,
                k.c.language == "en",
            )
        ).scalar_one()
    rows = [
        dict(
            **scope,
            id=uuid4(),
            source_record_id=record,
            entity_id=job.entity,
            keyword_id=ids.get(p.term) if p.term else None,
            metric_name="trends_interest_index",
            metric_value=p.value,
            metric_unit="index",
            measured_at=p.start,
            time_window_start=p.start,
            time_window_end=p.end,
            geography="US",
            language="en",
            methodology_version="trends-v1:" + batch.group,
            signal_family="search_interest",
            value_nature="normalized",
            quality_status=p.quality,
            metadata_json={
                "components_present": p.present,
                "components_total": p.total,
            },
            collection_key=key,
            revision=0,
        )
        for p in points
    ]
    db.execute(o.insert(), rows)
    seen = set(map(normalized, job.terms))
    compact = {"".join(c for c in term if c.isalnum()) for term in seen}
    for query in batch.data.relatedQueries_top + batch.data.relatedQueries_rising:
        candidate = normalized(query.query)
        if not candidate or candidate in seen:
            continue
        seen.add(candidate)
        kind = (
            "alias"
            if "".join(c for c in candidate if c.isalnum()) in compact
            else "keyword"
        )
        existing = db.scalar(
            select(d.c.id)
            .where(
                d.c.workspace_id == job.workspace,
                d.c.related_entity_id == job.entity,
                d.c.normalized_candidate == candidate,
                d.c.candidate_type == kind,
            )
            .limit(1)
        )
        discovery = existing or uuid4()
        if existing:
            db.execute(
                d.update()
                .where(d.c.workspace_id == job.workspace, d.c.id == existing)
                .values(evidence_count=d.c.evidence_count + 1)
            )
        else:
            db.execute(
                d.insert().values(
                    id=discovery,
                    workspace_id=job.workspace,
                    candidate_text=query.query,
                    normalized_candidate=candidate,
                    candidate_type=kind,
                    first_seen_at=now,
                    data_source_id=job.source,
                    related_entity_id=job.entity,
                    source_record_id=record,
                    evidence_count=1,
                    confidence=0,
                    status="pending",
                    discovery_reason="Trends related query",
                    created_at=now,
                )
            )
        db.execute(
            t.discovery_evidence.insert().values(
                id=uuid4(), discovery_id=discovery, source_record_id=record
            )
        )
    return len(rows)
