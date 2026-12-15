from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, Field

from app.schemas.catalog import Freshness, Input, Page, ScoreSet, Summary
from app.schemas.metrics import Source, SourceStatus


class Paging(Input):
    limit: int = Field(default=50, ge=1, le=200)
    cursor: str | None = None


class TrendFilters(Paging):
    sort: Literal[
        "velocity",
        "-velocity",
        "acceleration",
        "-acceleration",
        "confidence",
        "-confidence",
        "popularity",
        "-popularity",
        "change_7d",
        "-change_7d",
        "calculated_at",
        "-calculated_at",
    ] = "-velocity"
    entity_type: list[str] = Field(default_factory=list)
    label: list[str] = Field(default_factory=list)
    confidence_band: list[Literal["low", "medium", "high"]] = Field(
        default_factory=list
    )
    signal_family: list[str] = Field(default_factory=list)
    related_to: list[UUID] = Field(default_factory=list)


class EvidenceFilters(Paging):
    sort: Literal["-published_at", "-collected_at"] = "-published_at"


class EvidenceItem(BaseModel):
    source: Source
    title: str | None
    excerpt: str | None
    excerpt_withheld: bool
    url: str | None
    published_at: datetime | None
    collected_at: datetime
    match_confidence: float | None = None


class TrendRow(BaseModel):
    entity: Summary
    scores: ScoreSet
    change_7d: float | None
    change_14d: float | None
    change_30d: float | None
    contributing_signals: list[str]
    contributing_sources: list[Source]
    freshness: Freshness


class ReportRow(TrendRow):
    drivers: list[EvidenceItem]


class Report(BaseModel):
    cycle_end: datetime | None = None
    buy_or_source: list[ReportRow] = Field(default_factory=list)
    watch: list[ReportRow] = Field(default_factory=list)
    peaking_or_fading: list[ReportRow] = Field(default_factory=list)


class Overview(BaseModel):
    lead: TrendRow | None
    most_accelerated: list[TrendRow]
    highest_confidence_emerging: list[TrendRow] = Field(default_factory=list)
    ticker: list[dict[str, Any]] = Field(default_factory=list)
    new_discoveries_count: int | None = None
    unread_alerts: list[dict[str, Any]] = Field(default_factory=list)
    sources: list[SourceStatus]
    data_as_of: datetime | None


class TrendDetail(BaseModel):
    entity: Summary
    current: ScoreSet | None
    history: list[ScoreSet]
    components: dict[str, Any]
    explanation_summary: str | None
    related: list[Summary]
    freshness: Freshness


class Trends(BaseModel):
    items: list[TrendRow]
    page: Page


class Evidence(BaseModel):
    items: list[EvidenceItem]
    page: Page
