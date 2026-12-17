from datetime import datetime
from uuid import UUID

from pydantic import BaseModel

from app.schemas.catalog import Freshness


class Source(BaseModel):
    id: UUID
    name: str


class Run(BaseModel):
    status: str
    started_at: datetime
    finished_at: datetime | None
    error_summary: str | None


class SourceStatus(Source):
    provider_type: str
    approval_status: str
    enabled: bool
    health: str
    last_success_at: datetime | None
    last_run: Run | None
    freshness: Freshness


class Sources(BaseModel):
    items: list[SourceStatus]


class ObservationPoint(BaseModel):
    measured_at: datetime
    value: float | None
    display_index: float | None = None
    quality_status: str
    value_nature: str
    collected_at: datetime


class Series(BaseModel):
    source: Source
    metric_name: str
    signal_family: str
    unit: str
    geography: str | None
    language: str | None
    methodology_version: str
    window_seconds: int | None
    points: list[ObservationPoint]


class Observations(BaseModel):
    series: list[Series]
