from datetime import UTC, datetime, timedelta
from uuid import UUID

from app.core.errors import Problem
from app.repositories import metrics
from app.repositories.catalog import Catalog
from app.schemas.catalog import Freshness
from app.schemas.metrics import (
    ObservationPoint,
    Observations,
    Run,
    Series,
    Source,
    Sources,
    SourceStatus,
)


def utc(stamp: datetime) -> datetime:
    return stamp.astimezone(UTC) if stamp.tzinfo else stamp.replace(tzinfo=UTC)


def sources(repo: Catalog) -> Sources:
    items = []
    for row in metrics.sources(repo):
        success = utc(row.last_success_at) if row.last_success_at else None
        cadence = row.expected_cadence_hours
        stale = (
            (datetime.now(UTC) - success) > timedelta(hours=float(cadence) * 1.5)
            if success and cadence
            else None
        )
        if row.approval_status == "pending":
            health = "pending_approval"
        elif not row.enabled:
            health = "disabled"
        elif row.error_summary in ("rate_limited", "auth_required"):
            health = row.error_summary
        elif row.status == "failed":
            health = "failed"
        elif not success:
            health = "never_run"
        else:
            health = "delayed" if stale else "healthy"
        last = (
            Run(
                status=row.status,
                started_at=utc(row.started_at),
                finished_at=utc(row.finished_at) if row.finished_at else None,
                error_summary=row.error_summary,
            )
            if row.status
            else None
        )
        items.append(
            SourceStatus(
                id=row.id,
                name=row.name,
                provider_type=row.provider_type,
                approval_status=row.approval_status,
                enabled=row.enabled,
                health=health,
                last_success_at=success,
                last_run=last,
                freshness=Freshness(
                    last_collected_at=success,
                    expected_cadence_hours=cadence,
                    is_stale=stale,
                ),
            )
        )
    return Sources(items=items)


def _display_index(
    metric: str, value: float | None, metadata: dict[str, object]
) -> float | None:
    if metric != "trends_interest_index" or value is None:
        return None
    count = metadata.get("components_present")
    if type(count) is not int or count <= 0:
        return None
    mean = float(value) / count
    return mean if 0 <= mean <= 100 else None


def observations(
    repo: Catalog,
    entity: UUID,
    start: datetime | None,
    end: datetime | None,
    **filters: str | None,
) -> Observations:
    end = end or datetime.now(UTC)
    start = start or end - timedelta(days=90)
    if not start.tzinfo or not end.tzinfo or start >= end:
        raise Problem(400, "Expected an increasing timestamp range with time zones")
    groups: dict[tuple[object, ...], Series] = {}
    for row in metrics.observations(repo, entity, utc(start), utc(end), filters):
        window = (
            int((row.time_window_end - row.time_window_start).total_seconds())
            if row.time_window_start
            else None
        )
        key = (
            row.data_source_id,
            row.metric_name,
            row.metric_unit,
            row.signal_family,
            row.geography,
            row.language,
            row.methodology_version,
            window,
        )
        if key not in groups:
            groups[key] = Series(
                source=Source(id=row.data_source_id, name=row.name),
                metric_name=row.metric_name,
                signal_family=row.signal_family,
                unit=row.metric_unit,
                geography=row.geography,
                language=row.language,
                methodology_version=row.methodology_version,
                window_seconds=window,
                points=[],
            )
        points = groups[key].points
        if not points or points[-1].measured_at != utc(row.measured_at):
            points.append(
                ObservationPoint(
                    measured_at=utc(row.measured_at),
                    value=row.metric_value,
                    display_index=_display_index(
                        row.metric_name, row.metric_value, row.metadata_json
                    ),
                    quality_status=row.quality_status,
                    value_nature=row.value_nature,
                    collected_at=utc(row.collected_at),
                )
            )
    return Observations(series=list(groups.values()))
