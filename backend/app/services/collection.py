"""Short transactions around a network-free admission check and atomic persistence."""

from collections.abc import Callable
from contextlib import AbstractContextManager
from decimal import Decimal
from pathlib import Path

import httpx
from sqlalchemy import Connection

from app.providers.apify import Client, Options
from app.providers.trends import Adapter, Csv, Trends
from app.repositories.collection import DeliveryConflict, finish, persist, reserve

Transaction = Callable[[], AbstractContextManager[Connection]]


def collect(
    transaction: Transaction,
    options: Options,
    source: str,
    target: str,
    dry: bool = False,
    path: Path | None = None,
) -> str:
    client = Client(options)
    registry: dict[str, Adapter] = {
        "apify_google_trends": Trends(client),
        "trends_csv": Csv(path),
    }
    adapter = registry[source]
    with transaction() as db:
        job = reserve(
            db,
            source,
            target,
            adapter.health_check(),
            options.ceiling() if source == "apify_google_trends" else Decimal(0),
            options.apify_monthly_budget_usd,
            dry,
        )
    if dry:
        return f"dry-run: {len(job.terms)} terms, {'backfill' if job.backfill else 'refresh'}, {job.reason or 'ready'}"
    if job.reason:
        return "skipped: " + job.reason
    try:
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
        with transaction() as db:
            finish(db, job, client.cost, error=reason)
        return "failed: " + reason
