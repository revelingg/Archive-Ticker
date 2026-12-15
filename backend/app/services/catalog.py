from datetime import UTC, datetime
from uuid import UUID, uuid4

from sqlalchemy import RowMapping

from app.core.errors import Problem, duplicate
from app.core.names import normalized, slug
from app.repositories import scores
from app.repositories.catalog import Catalog
from app.schemas.catalog import (
    Alias,
    Create,
    Detail,
    Filters,
    Freshness,
    Item,
    Keyword,
    KeywordInput,
    Page,
    Parent,
    Patch,
    Relationship,
    Results,
    Summary,
)
from app.services import cursors, score_reads


def summary(row: RowMapping) -> Summary:
    parent = None
    if row["visible_parent"]:
        parent = Parent(
            id=row["visible_parent"],
            canonical_name=row["parent_name"],
            entity_type=row["parent_type"],
        )
    return Summary.model_validate({**row, "parent": parent})


def item(row: RowMapping) -> Item:
    return Item(
        **summary(row).model_dump(), status=row["status"], monitoring=row["monitoring"]
    )


def page(repo: Catalog, f: Filters) -> Results:
    after, cutoff = cursors.decode(f)
    rows = repo.page(f, after)
    cursor = None
    if len(rows) > f.limit:
        rows.pop()
        last = rows[-1]
        cursor = cursors.encode(f, last[f.sort.lstrip("-")], last["id"], cutoff)
    items = [item(row) for row in rows]
    history = score_reads.histories(repo, cutoff, [i.id for i in items])
    for entry in items:
        if entry.id in history:
            entry.latest_scores = score_reads.score_set(history[entry.id][0])
    return Results(items=items, page=Page(limit=f.limit, next_cursor=cursor))


def detail(repo: Catalog, id: UUID) -> Detail:
    row = repo.get(id)
    result = item(row)
    history = score_reads.histories(repo, datetime.now(UTC), [id]).get(id, [])
    if history:
        result.latest_scores = score_reads.score_set(history[0])
    return Detail(
        **result.model_dump(),
        freshness=score_reads.freshness(history[0], scores.source_info(repo))
        if history
        else Freshness(),
        description=row["description"],
        aliases=[Alias.model_validate(a) for a in repo.aliases(id)],
        keywords=[Keyword.model_validate(k) for k in repo.keywords(id)],
        children=[summary(c) for c in repo.children(id)],
        relationships=[
            Relationship(
                type=r["relationship_type"],
                direction="outgoing" if r["source_entity_id"] == id else "incoming",
                other=summary(r),
                confidence=r["confidence"],
            )
            for r in repo.relationships(id)
        ],
    )


def add_alias(repo: Catalog, id: UUID, name: str) -> Alias:
    repo.get(id)
    if matches := repo.matches([name]):
        raise duplicate("alias", matches)
    return Alias.model_validate(repo.insert_alias(id, name))


def add_keyword(repo: Catalog, id: UUID, data: KeywordInput) -> Keyword:
    repo.get(id)
    row = repo.find_keyword(normalized(data.keyword), data.language)
    if row is None:
        row = repo.insert_keyword(data.keyword, data.language)
    elif any(existing["id"] == row["id"] for existing in repo.keywords(id)):
        raise duplicate("keyword", [row["id"]])
    repo.link(id, row["id"])
    return Keyword.model_validate(row)


def create(repo: Catalog, data: Create) -> Detail:
    if data.parent_entity_id:
        repo.get(data.parent_entity_id)
    if matches := repo.matches([data.canonical_name]):
        raise duplicate("canonical_name", matches)
    if data.aliases and (matches := repo.matches(data.aliases)):
        raise duplicate("aliases", matches)
    id = uuid4()
    value = slug(data.canonical_name)
    if repo.slug_exists(value):
        value = f"{value}-{id}"
    repo.create(id, slug=value, **data.model_dump(exclude={"aliases", "keywords"}))
    for alias in data.aliases:
        add_alias(repo, id, alias)
    for keyword in data.keywords:
        add_keyword(repo, id, keyword)
    return detail(repo, id)


def patch(repo: Catalog, id: UUID, data: Patch) -> Detail:
    repo.get(id)
    if data.parent_entity_id == id:
        raise Problem(
            422,
            "Invalid parent",
            {"field": "parent_entity_id", "issue": "self reference"},
        )
    if data.parent_entity_id:
        repo.get(data.parent_entity_id)
    if data.canonical_name and (
        matches := repo.matches([data.canonical_name], exclude_name=id)
    ):
        raise duplicate("canonical_name", matches)
    repo.update(id, data.model_dump(exclude_unset=True))
    return detail(repo, id)
