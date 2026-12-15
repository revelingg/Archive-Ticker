from uuid import UUID

from app.repositories.knowledge import Data, Knowledge
from app.schemas.catalog import Page
from app.schemas.knowledge import (
    Claim,
    Detail,
    Entity,
    RelationshipFilters,
    Relationships,
    Term,
)
from app.services import cursors


def claim(row: Data) -> Claim:
    for side in ("from", "to"):
        key = "valid_" + side
        if row[key]:
            length = {"year": 4, "month": 7, "day": 10}[row[side + "_precision"]]
            row[key] = row[key].isoformat()[:length]
    return Claim.model_validate(row)


def detail(repo: Knowledge, key: UUID) -> Detail:
    return Detail(
        entity=Entity.model_validate(repo.entity(key)),
        claims=[claim(row) for row in repo.facts(key)],
        terms=[Term.model_validate(row) for row in repo.vocabulary(key)],
    )


def relationships(
    repo: Knowledge, filters: RelationshipFilters, limit: int
) -> Relationships:
    repo.entity(filters.entity_id)
    after, cutoff = cursors.decode(filters)
    rows = repo.facts(filters.entity_id, filters.as_of, after, limit + 1)
    items = [claim(row) for row in rows[:limit]]
    cursor = None
    if len(rows) > limit:
        cursor = cursors.encode(filters, items[-1].claim_id, items[-1].id, cutoff)
    return Relationships(items=items, page=Page(limit=limit, next_cursor=cursor))
