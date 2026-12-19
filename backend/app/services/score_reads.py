from datetime import UTC, datetime, timedelta
from uuid import UUID

from sqlalchemy import RowMapping

from app.repositories import scores
from app.repositories.catalog import Catalog
from app.schemas.catalog import Freshness, ScoreSet
from app.services.metrics import utc
from app.services.scoring import DAY, SEARCH, SOCIAL, VERSION

GRACE = 1.5


def histories(
    repo: Catalog, cutoff: datetime, ids: list[UUID] | None = None
) -> dict[UUID, list[RowMapping]]:
    """Keep only the newest calculation per comparable window, newest window first."""
    result: dict[UUID, list[RowMapping]] = {}
    for version in (VERSION, "v0"):
        for row in scores.history(repo, version, cutoff, ids=ids):
            if row.time_window_end - row.time_window_start != 14 * DAY:
                continue
            group = result.setdefault(row.entity_id, [])
            if (
                not group
                or group[-1].score_version != version
                or group[-1].time_window_end != row.time_window_end
            ):
                group.append(row)
    return result


def score_set(row: RowMapping) -> ScoreSet:
    data = row.component_scores_json
    season = data[SEARCH].get("season")
    return ScoreSet(
        popularity=row.popularity_score,
        velocity=row.velocity_score,
        acceleration=row.acceleration_score,
        confidence=row.confidence_score,
        confidence_band=data["confidence_band"],
        label=row.trend_label,
        seasonal_context=season["context"] if season else None,
        change_14d=data["change_14d"],
        window_start=utc(row.time_window_start),
        window_end=utc(row.time_window_end),
        calculated_at=utc(row.calculated_at),
        score_version=row.score_version,
        missing_signals=sorted(row.missing_signals_json),
    )


def freshness(row: RowMapping, sources: dict[str, RowMapping]) -> Freshness:
    data = row.component_scores_json[SEARCH]
    season = data.get("season")
    if season and (
        not data["collected"] or season["current"]["collected"] > data["collected"]
    ):
        data = {**season["current"], "source_id": season["source_id"]}
    components = row.component_scores_json
    if SOCIAL in components["weights"]:
        for source_id, platform in components[SOCIAL]["platforms"].items():
            if not data["collected"] or platform["collected"] > data["collected"]:
                data = {**platform, "source_id": source_id}
    source = sources.get(data.get("source_id", ""))
    if not source or not data["collected"]:
        return Freshness()
    stamp = datetime.fromisoformat(data["collected"])
    cadence = source.expected_cadence_hours
    return Freshness(
        last_collected_at=stamp,
        expected_cadence_hours=cadence,
        is_stale=datetime.now(UTC) - stamp > timedelta(hours=float(cadence) * GRACE)
        if cadence
        else None,
    )
