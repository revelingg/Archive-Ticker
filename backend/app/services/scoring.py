"""Deterministic v0 comparisons within a single normalization batch."""

from calendar import monthrange
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, timedelta
from itertools import pairwise
from statistics import median
from typing import Any

from sqlalchemy.engine import RowMapping

from app.services.metrics import utc

VERSION = "v0"
DAY = timedelta(days=1)
SEARCH = "search_interest"
WEIGHTS = {SEARCH: 1, "social_discussion": 1, "video_attention": 1}
MIN_COVERAGE = 0.5
MIN_PEERS = 5
PARTIAL_WEIGHT = 0.5
RISING, FADING, PEAK = 55, 45, 80
MEDIUM, HIGH = 30, 70
SEASONAL_BAND = 5
SOCIAL_REASON = "social: sample coverage unverified"
DRIVER_LIMIT = 10


@dataclass(frozen=True)
class Sample:
    id: str
    at: datetime
    collected: datetime
    value: float
    partial: bool


def band(confidence: float | None) -> str | None:
    if confidence is None:
        return None
    return "high" if confidence >= HIGH else "medium" if confidence >= MEDIUM else "low"


def label(
    velocity: float | None, previous: float | None, popularity: float | None
) -> str:
    if velocity is None:
        return "insufficient_data"
    if velocity >= RISING:
        return "rising"
    if velocity <= FADING:
        return "fading"
    if (
        previous is not None
        and previous >= RISING
        and popularity is not None
        and popularity >= PEAK
    ):
        return "peaking"
    return "stable"


def change(new: float | None, old: float | None) -> float | None:
    if old is None or old <= 0 or new is None:
        return None
    return 200 * (new - old) / (new + old)


def compare(points: list[Sample], end: datetime, step: int = 1) -> dict[str, Any]:
    """Each UTC date contributes once regardless of collection frequency."""
    used = [p for p in points if end - 30 * DAY <= p.at < end]

    def window(a: int, b: int) -> tuple[float | None, int, float]:
        days: dict[object, list[Sample]] = defaultdict(list)
        for p in used:
            if end - a * DAY <= p.at < end - b * DAY:
                days[p.at.date()].append(p)
        groups = days.values()
        quality = sum(
            min(PARTIAL_WEIGHT if p.partial else 1.0 for p in group) for group in groups
        )
        level = (
            median(median(p.value for p in group) for group in groups)
            if len(groups) * step >= (a - b) * MIN_COVERAGE
            else None
        )
        return level, len(groups), quality

    old, n, q = window(28, 14)
    new, m, r = window(14, 0)
    level, count, _ = window(30, 0)
    return {
        "baseline": old,
        "current": new,
        "level": level,
        "counts": [n, m],
        "level_count": count,
        "change": change(new, old),
        "quality": "partial"
        if any(p.partial for p in used)
        else "measured"
        if used
        else "insufficient",
        "coverage": min(1, (q + r) * step / 28),
        "input_ids": sorted(p.id for p in used),
        "collected": max((p.collected.isoformat() for p in used), default=None),
    }


def seasonal(points: list[Sample], end: datetime, step: int) -> dict[str, Any] | None:
    month = end.month - 1 or 12
    year = end.year - 1 - int(end.month == 1)
    gate = end.replace(
        year=year, month=month, day=min(end.day, monthrange(year, month)[1])
    )
    if not points or min(p.at for p in points) > gate:
        return None
    current = compare(points, end, step)
    prior = compare(points, end - 364 * DAY, step)
    a, b = current["change"], prior["change"]
    level = change(current["level"], prior["level"])
    if a is None or b is None or level is None:
        return None
    delta = (a - b) / 4
    repeats = abs(delta) <= SEASONAL_BAND and (a * b > 0 or a == b == 0)
    return {
        "context": "seasonal" if repeats else "unusual",
        "level_change": level,
        "velocity_delta": delta,
        "current": current,
        "prior": prior,
        "step_days": step,
    }


def analyze(rows: list[RowMapping], end: datetime) -> dict[str, Any]:
    batches: dict[tuple[Any, ...], list[Sample]] = defaultdict(list)
    for row in rows:
        if (
            row.signal_family != SEARCH
            or row.metric_name != "trends_interest_index"
            or row.quality_status not in ("measured", "partial")
        ):
            continue
        if row.time_window_end is None:
            continue
        span = row.time_window_end - row.time_window_start
        if span not in (DAY, 7 * DAY):
            continue
        key = (
            row.data_source_id,
            row.metric_unit,
            row.geography,
            row.language,
            row.methodology_version,
            span.days,
            row.source_record_id or row.ingestion_run_id,
        )
        batches[key].append(
            Sample(
                str(row.id),
                utc(row.measured_at),
                utc(row.collected_at),
                float(row.metric_value),
                row.quality_status == "partial",
            )
        )
    result = compare([], end)
    weekly = None
    daily_supported = False
    season = None
    best = (-1, -1)
    for key, points in sorted(
        batches.items(),
        key=lambda pair: max((p.collected, p.id) for p in pair[1]),
        reverse=True,
    ):
        if season is None:
            season = seasonal(points, end, key[5])
            if season:
                season["source_id"] = str(key[0])
        if key[5] == 7:
            if weekly is None:
                slots = [p for p in points if end - 28 * DAY <= p.at < end]
                dates = sorted({p.at.date() for p in slots})
                if len(dates) == 4 and all(
                    b - a == 7 * DAY for a, b in pairwise(dates)
                ):
                    candidate = compare(slots, end, 7)
                    if candidate["change"] is not None:
                        candidate.update(
                            source_id=str(key[0]), coverage=candidate["coverage"] / 7
                        )
                        weekly = candidate
            continue
        data = compare(points, end)
        daily_supported |= min(data["counts"]) >= 7
        rank = (int(data["change"] is not None), int(data["level"] is not None))
        if data["input_ids"] and rank > best:
            best = rank
            result = data
            result["source_id"] = str(key[0])
            result["peer_group"] = [
                str(key[0]),
                key[1],
                key[2],
                key[3],
                key[4].split(":")[0],
            ]
    result.update(basis="daily", step_days=1)
    if not daily_supported and weekly is not None:
        for field in ("level", "level_count", "peer_group"):
            weekly[field] = result.get(field)
        if result["level"] is not None:
            weekly["level_input_ids"] = result["input_ids"]
        result = weekly
        result.update(basis="weekly", step_days=7)
    result["season"] = season
    return result


def calculate(
    data: dict[str, Any],
    peers: list[dict[str, Any]],
    previous: float | None,
    drivers: list[str],
) -> dict[str, Any]:
    levels = [
        p["level"]
        for p in peers
        if p["level"] is not None and p.get("peer_group") == data.get("peer_group")
    ]
    popularity = (
        100 * sum(x <= data["level"] for x in levels) / len(levels)
        if len(levels) >= MIN_PEERS and data["level"] is not None
        else None
    )
    eligible = {SEARCH: data} if data["change"] is not None else {}
    total = sum(WEIGHTS[k] for k in eligible)
    weights = {k: WEIGHTS[k] / total for k in eligible}
    delta = (
        sum(weights[k] * v["change"] for k, v in eligible.items()) if eligible else None
    )
    velocity = 50 + delta / 4 if delta is not None else None
    confidence = (
        100 * sum(v["coverage"] for v in eligible.values()) / len(WEIGHTS)
        if eligible
        else None
    )
    acceleration = (
        velocity - previous if previous is not None and velocity is not None else None
    )
    trend = label(velocity, previous, popularity)
    missing = {k: SOCIAL_REASON for k in WEIGHTS if k != SEARCH}
    if not eligible:
        missing[SEARCH] = "insufficient_coverage_or_nonpositive_baseline"
    reasons = ", ".join(dict.fromkeys(missing.values()))
    movement = (
        f"{delta:+.2f}% over prior 14 days"
        if delta is not None
        else "no supported comparison"
    )
    components = {
        "search_interest": data if delta is not None else {**data, "season": None},
        "social_discussion": None,
        "video_attention": None,
        "missing_reasons": {
            k: ("sample_coverage_unverified" if k != SEARCH else v)
            for k, v in missing.items()
        },
        "weights": weights,
        "change_14d": delta,
        "drivers": drivers,
        "previous_velocity": previous,
        "peer_count": len(levels),
        "confidence_band": band(confidence),
    }
    if data["level"] is not None and len(levels) < MIN_PEERS:
        components["popularity_reason"] = "insufficient_peers"
        reasons += ", popularity: insufficient_peers"
    return {
        "popularity_score": popularity,
        "velocity_score": velocity,
        "confidence_score": confidence,
        "acceleration_score": acceleration,
        "trend_label": trend,
        "missing_signals_json": missing,
        "component_scores_json": components,
        "explanation_summary": f"{trend}: {movement}. {reasons}.",
    }
