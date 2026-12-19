"""Workspace-scoped collection writes and account-wide Apify reservations."""

from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from hashlib import sha256
from uuid import UUID, uuid4

from sqlalchemy import Connection, func, or_, select, update
from sqlalchemy.dialects.postgresql import insert

from app.core.names import normalized
from app.models import tables as t
from app.providers.social import SOURCES, Snapshot
from app.providers.trends import Batch, Point
from app.repositories.catalog import resolve_context
from app.repositories.radar import Inputs, radar
from app.repositories.seed import hashtag

e, a, s, r = t.entities, t.entity_aliases, t.data_sources, t.ingestion_runs
k, o, d = t.keywords, t.observations, t.keyword_discoveries


class DeliveryConflict(ValueError):
    """The provider reused an existing delivery key for different content."""


@dataclass
class Job:
    workspace: UUID
    source: UUID
    entity: UUID | None
    terms: list[str]
    run: UUID
    backfill: bool
    reason: str | None
    kind: str = ""
    provider_run_id: str | None = None

    inputs: Inputs = field(default_factory=dict)

    niche_window: str | None = None

    def provenance(self, term: str | None = None) -> dict[str, list[str]]:
        ids = (
            self.inputs[term]
            if term and self.inputs
            else [uid for group in self.inputs.values() for uid in group]
        )
        return {"plan_ids": ids} if ids else {}

    @property
    def request(self) -> dict[str, object]:
        data: dict[str, object] = {
            "entity_id": str(self.entity),
            "backfill": self.backfill,
        }
        if self.niche_window:
            del data["entity_id"]
            data["niche_window"] = self.niche_window
        if self.inputs:
            data["plan_inputs"] = self.inputs
        if self.kind:
            data.update(actor=self.kind, term=self.terms[0])
        if self.provider_run_id:
            data["provider_run_id"] = self.provider_run_id
        return data


def collection_cadence(db: Connection, hours: int) -> None:
    """Keep source freshness aligned with the enabled worker schedule."""
    db.execute(
        s.update()
        .where(s.c.name.in_(["apify_google_trends", *SOURCES]))
        .values(expected_cadence_hours=hours, updated_at=datetime.now(UTC))
    )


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
    kind: str = "",
    inputs: Inputs | None = None,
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
    if inputs:
        terms = list(inputs)
        if inputs not in radar(db, target).batches(kind):
            gate = "plan_changed"
        elif kind.startswith("ig_") and not terms[0].isalnum():
            gate = "invalid_hashtag"
        elif not all(term.strip() for term in terms):
            gate = "invalid_query"
    else:
        terms = (
            []
            if kind
            else [
                entity.canonical_name,
                *db.scalars(
                    select(a.c.alias)
                    .join(e, a.c.entity_id == e.c.id)
                    .where(e.c.workspace_id == w, e.c.id == entity.id)
                    .order_by(a.c.normalized_alias)
                ),
            ]
        )
    if kind and not inputs:
        cfg = t.entity_social_settings
        settings = db.execute(
            select(cfg).where(cfg.c.workspace_id == w, cfg.c.entity_id == entity.id)
        ).one_or_none()
        if kind.startswith("ig_"):
            terms = [
                settings.instagram_hashtag
                if settings
                else hashtag(entity.canonical_name)
            ]
            if not terms[0].isalnum():
                gate = "invalid_hashtag"
        else:
            terms = [settings.search_query if settings else entity.canonical_name]
            if not terms[0].strip():
                gate = "invalid_query"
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
        and request.get("actor", "") == kind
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
    elif name.startswith("apify_") and source.provider_type != "apify":
        reason = "invalid_source"
    elif source.provider_type == "apify" and not affordable(db, now, ceiling, budget):
        reason = "rate_limited"
    job = Job(
        w,
        source.id,
        entity.id,
        terms,
        uuid4(),
        not kind and "succeeded" not in statuses,
        reason,
        kind,
        inputs=inputs or {},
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
    if db.execute(statement).rowcount != 1:
        raise DeliveryConflict("Run already finalized")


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
                **job.provenance(p.term),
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
    rising = {normalized(q.query) for q in batch.data.relatedQueries_rising}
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
                id=uuid4(),
                discovery_id=discovery,
                source_record_id=record,
                is_rising=candidate in rising,
            )
        )
    return len(rows)


def launched(db: Connection, job: Job, run: str) -> None:
    job.provider_run_id = run
    if (
        db.execute(
            r.update()
            .where(
                r.c.workspace_id == job.workspace,
                r.c.id == job.run,
                r.c.status == "running",
            )
            .values(request_json={**job.request, "reserved": True})
        ).rowcount
        != 1
    ):
        raise DeliveryConflict("Already finalized")


def persist_social(db: Connection, job: Job, snapshot: Snapshot) -> int:
    lock(db)
    now = datetime.now(UTC)
    scope = {
        "workspace_id": job.workspace,
        "data_source_id": job.source,
        "ingestion_run_id": job.run,
        "collected_at": now,
        "created_at": now,
    }
    ids = []
    records = t.source_records
    for record in snapshot.records:
        key = record["external_id"]
        db.execute(
            insert(records)
            .values(
                **scope,
                **record,
                id=uuid4(),
                dedup_key=key,
                processing_status="processed",
            )
            .on_conflict_do_nothing()
        )
        ids.append(
            str(
                db.execute(
                    select(records.c.id).where(
                        records.c.workspace_id == job.workspace,
                        records.c.data_source_id == job.source,
                        records.c.external_id == key,
                    )
                ).scalar_one()
            )
        )
    for metric in snapshot.metrics:
        db.execute(
            o.insert().values(
                **scope,
                **{
                    **metric,
                    "metadata_json": {
                        **metric["metadata_json"],
                        **job.provenance(),
                        "record_ids": ids,
                    },
                },
                entity_id=job.entity,
                id=uuid4(),
                metric_unit="count",
                measured_at=now,
                methodology_version="social-v1",
                collection_key=str(job.run),
                revision=0,
            )
        )
    return len(snapshot.metrics)


def redact(
    db: Connection, deleted: UUID | None = None, now: datetime | None = None
) -> int:
    """Expire excerpts or immediately redact one confirmed provider deletion."""
    now = now or datetime.now(UTC)
    records = t.source_records
    c = records.c
    w = resolve_context(db).workspace_id
    stmt = (
        records.update()
        .where(
            c.workspace_id == w,
            c.data_source_id.in_(
                select(s.c.id).where(s.c.name.in_([*SOURCES, "apify_reddit"]))
            ),
        )
        .values(
            title=None,
            text_excerpt=None,
            excerpt_redacted_at=func.coalesce(c.excerpt_redacted_at, now),
        )
    )
    if deleted:
        stmt = stmt.where(c.id == deleted, c.source_status != "deleted").values(
            source_status="deleted"
        )
    else:
        stmt = stmt.where(
            c.excerpt_redacted_at.is_(None), c.collected_at <= now - timedelta(days=90)
        )
    return db.execute(stmt).rowcount


def pending_costs(db: Connection) -> list[tuple[UUID, UUID, str]]:
    """Find completed Apify reservations with a provider run ID."""
    w = resolve_context(db).workspace_id
    return [
        (w, row.id, provider_id)
        for row in db.execute(
            select(r.c.id, r.c.request_json)
            .join(s, r.c.data_source_id == s.c.id)
            .where(
                r.c.workspace_id == w,
                s.c.provider_type == "apify",
                r.c.status.in_(("succeeded", "failed")),
                r.c.request_json["reserved"].as_boolean().is_(True),
            )
        )
        if (provider_id := row.request_json.get("provider_run_id"))
    ]


def settle_cost(
    db: Connection, w: UUID, run: UUID, provider_id: str, cost: Decimal | None
) -> int:
    """Recheck the reservation under the admission lock before writing."""
    lock(db)
    conditions = (
        r.c.workspace_id == w,
        r.c.id == run,
        r.c.status.in_(("succeeded", "failed")),
        r.c.request_json["reserved"].as_boolean().is_(True),
        r.c.request_json["provider_run_id"].as_string() == provider_id,
    )
    stmt = update(r).where(*conditions)
    if cost is not None:
        request = db.scalar(select(r.c.request_json).where(*conditions))
        if not request:
            return 0
        stmt = stmt.values(
            cost_estimate=cost, request_json={**request, "reserved": False}
        )
    else:
        warnings = db.scalar(
            select(r.c.warnings_json).where(
                *conditions, r.c.finished_at <= datetime.now(UTC) - timedelta(days=1)
            )
        )
        if warnings is None or "settlement_pending" in warnings:
            return 0
        stmt = stmt.values(warnings_json=[*warnings, "settlement_pending"])
    return db.execute(stmt).rowcount


def stale(db: Connection) -> list[tuple[UUID, UUID, dict]]:
    w = resolve_context(db).workspace_id
    return [
        (w, row.id, row.request_json)
        for row in db.execute(
            select(r.c.id, r.c.request_json)
            .join(s, r.c.data_source_id == s.c.id)
            .where(
                r.c.workspace_id == w,
                s.c.provider_type == "apify",
                r.c.status == "running",
                r.c.started_at < datetime.now(UTC) - timedelta(minutes=30),
            )
        )
    ]


def settle_stale(
    db: Connection, w: UUID, run: UUID, request: dict, error: str, cost: Decimal | None
) -> int:
    lock(db)
    stmt = (
        r.update()
        .where(r.c.workspace_id == w, r.c.id == run, r.c.status == "running")
        .values(
            status="failed" if error else "succeeded",
            error_summary=error or None,
            finished_at=datetime.now(UTC),
        )
    )
    if cost is not None:
        stmt = stmt.values(
            cost_estimate=cost, request_json={**request, "reserved": False}
        )
    return db.execute(stmt).rowcount


def affordable(
    db: Connection, now: datetime, ceiling: Decimal | None, budget: Decimal
) -> bool:
    """Check account spend under the caller's admission lock."""
    # Only the total is shared across workspaces using the same provider account.
    start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    spend = db.execute(
        select(func.sum(r.c.cost_estimate), func.count(), func.count(r.c.cost_estimate))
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
    return not (
        ceiling is None or spend[1] != spend[2] or (spend[0] or 0) + ceiling > budget
    )
