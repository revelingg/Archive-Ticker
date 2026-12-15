from datetime import date
from uuid import UUID

from pydantic import BaseModel

from app.schemas.catalog import Page


class Entity(BaseModel):
    id: UUID
    kind: str
    canonical_name: str


class Citation(BaseModel):
    source_id: UUID
    title: str
    url: str


class Claim(BaseModel):
    id: UUID
    claim_id: str
    subject_id: UUID
    predicate: str
    object_entity_id: UUID | None
    value_type: str | None
    value: str | None
    valid_from: str | None
    valid_to: str | None
    confidence: str
    verification: str
    note: str | None
    citations: list[Citation]


class Term(BaseModel):
    term: str
    language: str | None
    script: str | None
    term_type: str
    claim_uuid: UUID


class Detail(BaseModel):
    entity: Entity
    claims: list[Claim]
    terms: list[Term]


class Relationships(BaseModel):
    items: list[Claim]
    page: Page


class RelationshipFilters(BaseModel):
    entity_id: UUID
    as_of: date
    cursor: str | None
    sort: str = "claim_id"
