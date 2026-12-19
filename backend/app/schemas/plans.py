from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.catalog import Page

Precision = Literal["year", "month", "day"]


class Tenure(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    claim_id: str
    tenure_from: str
    from_precision: Precision
    tenure_to: str | None
    to_precision: Precision | None


class Choice(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    query: str
    family: Literal[
        "name", "name_era", "named_item", "creator_brand", "language_variant"
    ]
    tier: Literal["radar"]
    claim_ids: list[str]
    tenures: list[Tenure]
    requires_evidence: bool


class Batch(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    queries: list[Choice]


class Decision(BaseModel):
    model_config = ConfigDict(extra="forbid")
    status: Literal["approved", "rejected", "retired"]


class Plan(Choice):
    model_config = ConfigDict(strict=False)
    id: UUID
    seed: str
    model: str
    prompt_version: str
    created_at: datetime
    status: Literal["proposed", "approved", "rejected", "retired"]


class Search(BaseModel):
    model_config = ConfigDict(extra="forbid")
    seed: str = Field(min_length=1, pattern=r"^[^\W_]+(?:-[^\W_]+)*$")
    limit: int = Field(default=50, ge=1, le=200)
    cursor: str | None = None
    sort: Literal["-created_at"] = "-created_at"


class Plans(BaseModel):
    items: list[Plan]
    page: Page
