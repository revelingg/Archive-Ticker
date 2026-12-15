from datetime import datetime
from typing import Annotated, Literal, Self
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StrictBool,
    StringConstraints,
    field_validator,
    model_validator,
)

Name = Annotated[str, StringConstraints(pattern=r"^[^\x00]+$")]
Status = Literal["active", "pending", "archived"]
Origin = Literal["seed", "manual", "discovery"]


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class KeywordInput(Input):
    keyword: Name
    language: str = Field(
        default="en",
        pattern=r"^(?:[a-zA-Z]{2,8}|[ixIX](?:-[a-zA-Z0-9]{1,8}))(?:-[a-zA-Z0-9]{1,8})*$",
    )

    @field_validator("language")
    @classmethod
    def canonical_language(cls, value: str) -> str:
        return value.lower()


class AliasInput(Input):
    alias: Name


class Create(Input):
    canonical_name: Name
    entity_type: Name
    parent_entity_id: UUID | None = None
    category: Name | None = None
    description: Name | None = None
    aliases: list[Name] = Field(default_factory=list)
    keywords: list[KeywordInput] = Field(default_factory=list)
    monitoring: StrictBool = True


class Patch(Input):
    canonical_name: Name | None = None
    parent_entity_id: UUID | None = None
    category: Name | None = None
    description: Name | None = None
    status: Status | None = None
    monitoring: StrictBool | None = None

    @field_validator("canonical_name", "status", "monitoring")
    @classmethod
    def reject_null(cls, value: str | bool | None) -> str | bool:
        if value is None:
            raise ValueError("Cannot be null")
        return value

    @model_validator(mode="after")
    def validate_changes(self) -> Self:
        if not self.model_fields_set:
            raise ValueError("Supply at least one change")
        return self


class Filters(Input):
    limit: int = Field(default=50, ge=1, le=200)
    cursor: str | None = None
    sort: Literal["canonical_name", "-canonical_name", "created_at", "-created_at"] = (
        "canonical_name"
    )
    entity_type: list[Name] = Field(default_factory=list)
    status: list[Status] = Field(default_factory=list)
    monitoring: list[bool] = Field(default_factory=list)
    parent_id: list[UUID] = Field(default_factory=list)
    origin: list[Origin] = Field(default_factory=list)
    q: list[Name] = Field(default_factory=list)


class ErrorBody(BaseModel):
    code: str
    message: str
    details: list[dict[str, object]]
    request_id: str


class ErrorEnvelope(BaseModel):
    error: ErrorBody


class Health(BaseModel):
    status: Literal["ok"] = "ok"
    database: Literal["ok"] = "ok"
    version: str


class Parent(BaseModel):
    id: UUID
    canonical_name: str
    entity_type: str


class Summary(Parent):
    slug: str
    category: str | None
    origin: Origin
    parent: Parent | None


class ScoreSet(BaseModel):
    change_14d: float | None
    seasonal_context: Literal["seasonal", "unusual"] | None
    popularity: float | None
    velocity: float | None
    acceleration: float | None
    confidence: float | None
    confidence_band: Literal["low", "medium", "high"] | None
    label: Literal[
        "emerging",
        "rising",
        "accelerating",
        "stable",
        "cooling",
        "declining",
        "peaking",
        "fading",
        "insufficient_data",
    ]
    window_start: datetime
    window_end: datetime
    calculated_at: datetime
    score_version: str
    missing_signals: list[str]


class Item(Summary):
    status: str
    monitoring: bool
    latest_scores: ScoreSet | None = None


class Alias(BaseModel):
    id: UUID
    alias: str
    verification_status: str


class Keyword(BaseModel):
    id: UUID
    keyword: str
    language: str
    status: str
    monitoring: bool


class Relationship(BaseModel):
    type: str
    direction: Literal["incoming", "outgoing"]
    other: Summary
    confidence: float


class Freshness(BaseModel):
    last_collected_at: datetime | None = None
    expected_cadence_hours: float | None = None
    is_stale: bool | None = None


class Detail(Item):
    description: str | None
    aliases: list[Alias]
    relationships: list[Relationship]
    children: list[Summary]
    keywords: list[Keyword]
    freshness: Freshness = Field(default_factory=Freshness)


class Page(BaseModel):
    limit: int
    next_cursor: str | None


class Results(BaseModel):
    items: list[Item]
    page: Page
