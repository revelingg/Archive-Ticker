"""Google Trends adapters. One provider response defines one scale."""

import csv
import itertools
from calendar import monthrange
from collections import defaultdict
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from hashlib import sha256
from pathlib import Path
from typing import Protocol

from pydantic import BaseModel, Field, StrictBool, model_validator

from app.core.names import normalized
from app.providers.apify import Client


class Period(BaseModel):
    time: int
    value: list[int | None]
    hasData: list[StrictBool]
    isPartial: bool = False

    @model_validator(mode="after")
    def valid(self) -> "Period":
        if len(self.hasData) != len(self.value) or any(
            v is not None and not 0 <= v <= 100 for v in self.value
        ):
            raise ValueError("Invalid series")
        return self


class Query(BaseModel):
    query: str = Field(min_length=1, max_length=256)


class Timeline(BaseModel):
    interestOverTime_timelineData: list[Period] = Field(min_length=1)
    relatedQueries_top: list[Query] = []
    relatedQueries_rising: list[Query] = []


@dataclass(frozen=True)
class Point:
    start: datetime
    end: datetime
    term: str | None
    value: Decimal | None
    quality: str
    present: int
    total: int


@dataclass
class Batch:
    group: str
    data: Timeline
    terms: list[str]
    cost: Decimal | None = None


class Adapter[B, N](Protocol):
    capabilities: tuple[str, ...]

    def health_check(self) -> str: ...
    def collect(self, terms: list[str], backfill: bool) -> B: ...
    def validate(self, batch: B) -> None: ...
    def normalize(self, batch: B) -> N: ...


def _utc_today() -> date:
    return datetime.now(UTC).date()


def _history_range() -> str:
    today = _utc_today()
    year, month_index = divmod(today.year * 12 + today.month - 1 - 15, 12)
    month = month_index + 1
    start = date(year, month, min(today.day, monthrange(year, month)[1]))
    return f"{start} {today}"


class Trends:
    capabilities: tuple[str, ...] = ("backfill", "refresh", "related_queries")

    def __init__(self, client: Client):
        self.client = client

    def health_check(self) -> str:
        return self.client.health_check()

    def collect(self, terms: list[str], backfill: bool) -> Batch:
        if any("," in term for term in terms):
            raise ValueError("comma_in_term")
        window = (
            {"customTimeRange": _history_range()}
            if backfill
            else {"timeRange": "today 3-m"}
        )
        run, data, cost = self.client.run(
            "apify~google-trends-scraper",
            {
                "searchTerms": [", ".join(terms)],
                "isMultiple": True,
                "maxItems": self.client.options.max_items,
                "geo": "US",
                **window,
            },
        )
        return Batch(run, Timeline.model_validate(data), terms, cost)

    def validate(self, batch: Batch) -> None:
        rows = batch.data.interestOverTime_timelineData
        if (
            not batch.group
            or not 1 <= len(batch.terms) <= 5
            or len(set(map(normalized, batch.terms))) != len(batch.terms)
            or len({r.time for r in rows}) != len(rows)
            or any(len(r.value) != len(batch.terms) for r in rows)
        ):
            raise ValueError("Inconsistent comparison group")

    def normalize(self, batch: Batch) -> list[Point]:
        self.validate(batch)
        periods: dict[datetime, list[Period]] = defaultdict(list)
        for row in sorted(
            batch.data.interestOverTime_timelineData, key=lambda r: r.time
        ):
            periods[
                datetime.fromtimestamp(row.time, UTC).replace(
                    hour=0, minute=0, second=0
                )
            ].append(row)
        dates = list(periods)
        delta = min(
            (b - a for a, b in itertools.pairwise(dates)), default=timedelta(days=1)
        )
        points = []
        for day, rows in periods.items():
            monthly = delta.days >= 28 and day.day == 1
            if monthly:
                end = (day + timedelta(days=32)).replace(day=1)
            else:
                end = day + timedelta(days=7 if delta.days == 7 else 1)
            values = []
            period_partial = any(r.isPartial for r in rows) or (
                monthly and end > datetime.now(UTC)
            )
            incomplete = period_partial
            for i, term in enumerate(batch.terms):
                samples = [
                    Decimal(v) for r in rows if r.hasData[i] and (v := r.value[i])
                ]
                value = sum(samples, Decimal(0)) / len(samples) if samples else None
                partial = len(samples) < len(rows) or period_partial
                incomplete |= partial
                if value is not None:
                    values.append(value)
                points.append(
                    Point(
                        day,
                        end,
                        term,
                        value,
                        "insufficient"
                        if value is None
                        else "partial"
                        if partial
                        else "measured",
                        len(samples),
                        len(rows),
                    )
                )
            points.append(
                Point(
                    day,
                    end,
                    None,
                    sum(values, Decimal(0)) if values else None,
                    "insufficient"
                    if not values
                    else "partial"
                    if incomplete
                    else "measured",
                    len(values),
                    len(batch.terms),
                )
            )
        return points


class Csv(Trends):
    capabilities: tuple[str, ...] = ("import",)

    def __init__(self, path: Path | None, approved: bool = False):
        self.path = path
        self.approved = approved

    def health_check(self) -> str:
        return "ready" if self.approved and self.path else "disabled"

    def collect(self, terms: list[str], backfill: bool) -> Batch:
        if not self.approved or not self.path:
            raise PermissionError("disabled")
        raw = self.path.read_bytes()
        reader = csv.reader(raw.decode("utf-8-sig").splitlines())
        head = next(reader)
        allowed = {normalized(t): t for t in terms}
        if head[0] != "Time":
            raise ValueError("Invalid header")
        names = [allowed[normalized(t)] for t in head[1:]]
        rows = []
        for row in reader:
            if not row:
                continue
            stamp = datetime.fromisoformat(row[0])
            if not stamp.tzinfo:
                stamp = stamp.replace(tzinfo=UTC)
            values = [int(v) if v and v != "<1" else None for v in row[1:]]
            rows.append(
                Period(
                    time=int(stamp.timestamp()),
                    value=values,
                    hasData=[bool(v) for v in values],
                )
            )
        return Batch(
            sha256(raw).hexdigest(),
            Timeline(interestOverTime_timelineData=rows),
            names,
            Decimal(0),
        )
