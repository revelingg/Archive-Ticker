"""Short transactions around a network-free admission check and atomic persistence."""

from collections.abc import Callable
from contextlib import AbstractContextManager
from decimal import Decimal
from pathlib import Path

import httpx
from sqlalchemy import Connection

from app.providers.apify import Client, Options
from app.providers.social import SOURCES, Social
from app.providers.trends import Adapter, Csv, Trends
from app.repositories.collection import (
    DeliveryConflict,
    Job,
    finish,
    launched,
    pending_costs,
    persist,
    persist_social,
    reserve,
    settle_cost,
    settle_stale,
    stale,
)

Transaction = Callable[[], AbstractContextManager[Connection]]


def collect(
    transaction: Transaction,
    options: Options,
    source: str,
    target: str,
    dry: bool = False,
    path: Path | None = None,
) -> str:
    if source in SOURCES:
        results = [
            _one(transaction, options, source, target, dry, path, kind)
            for kind in SOURCES[source]
        ]
        return "; ".join(results)
    return _one(transaction, options, source, target, dry, path, "")


def _snapshot[B, N](adapter: Adapter[B, N], job: Job) -> N:
    return adapter.normalize(adapter.collect(job.terms, job.backfill))


def _one(
    transaction: Transaction,
    options: Options,
    source: str,
    target: str,
    dry: bool,
    path: Path | None,
    kind: str,
) -> str:
    def remember(run: str) -> None:
        with transaction() as db:
            launched(db, job, run)

    client = Client(options, kind, remember)
    adapter = (
        Social(client)
        if kind
        else {"apify_google_trends": Trends(client), "trends_csv": Csv(path)}[source]
    )
    with transaction() as db:
        job = reserve(
            db,
            source,
            target,
            adapter.health_check(),
            options.ceiling(kind) if source.startswith("apify_") else Decimal(0),
            options.apify_monthly_budget_usd,
            dry,
            kind,
        )
    if dry and kind:
        return f"dry-run: {kind}, {job.reason or 'ready'}"
    if dry:
        return f"dry-run: {len(job.terms)} terms, {'backfill' if job.backfill else 'refresh'}, {job.reason or 'ready'}"
    if job.reason:
        return "skipped: " + job.reason
    try:
        if isinstance(adapter, Social):
            snapshot = _snapshot(adapter, job)
            with transaction() as db:
                count = persist_social(db, job, snapshot)
                finish(db, job, client.cost, count, count)
            return f"succeeded: {count} observations"
        batch = adapter.collect(job.terms, job.backfill)
        points = adapter.normalize(batch)
        with transaction() as db:
            count = persist(db, job, batch, points)
            finish(db, job, batch.cost, count, len(points))
        return f"succeeded: {count} observations"
    except Exception as exc:  # noqa: BLE001 - record failures without exposing provider payloads
        reason = (
            "delivery_conflict"
            if isinstance(exc, DeliveryConflict)
            else "collection_failed"
        )
        if isinstance(exc, httpx.HTTPStatusError):
            reason = {
                401: "auth_required",
                403: "auth_required",
                429: "rate_limited",
            }.get(exc.response.status_code, reason)
        try:
            with transaction() as db:
                finish(db, job, client.cost, error=reason)
        except DeliveryConflict:
            return "failed: delivery_conflict"
        return "failed: " + reason


def settle(transaction: Transaction, options: Options) -> int:
    """Retry billing for completed runs without dispatch or ingestion."""
    with transaction() as db:
        jobs = pending_costs(db)
    count = 0
    client = Client(options)
    for workspace, run, provider_id in jobs:
        try:
            error, cost = client.inspect_run(provider_id, require_dataset=True)
        except (httpx.HTTPError, ValueError, TypeError, KeyError, AttributeError):
            continue
        if error != "stale_run":
            with transaction() as db:
                count += settle_cost(db, workspace, run, provider_id, cost)
    return count


def reconcile(transaction: Transaction, options: Options) -> int:
    """Retry completed reservations and recover stale runs."""
    count = settle(transaction, options)
    with transaction() as db:
        jobs = stale(db)
    for workspace, run, request in jobs:
        error, cost = "stale_run", None
        if provider_id := request.get("provider_run_id"):
            try:
                error, cost = Client(options).inspect_run(provider_id)
            except (httpx.HTTPError, ValueError, TypeError, KeyError, AttributeError):
                pass
        with transaction() as db:
            count += settle_stale(db, workspace, run, request, error, cost)
    return count
