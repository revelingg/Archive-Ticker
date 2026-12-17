from collections.abc import Iterator
from datetime import date, datetime
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy import Connection

from app.core.database import engine
from app.core.errors import Problem
from app.repositories.catalog import Catalog, RequestContext, ping, resolve_context
from app.repositories.knowledge import Knowledge
from app.repositories.plans import decide
from app.schemas import trends as schemas
from app.schemas.catalog import (
    Alias,
    AliasInput,
    Create,
    Detail,
    ErrorEnvelope,
    Filters,
    Health,
    Keyword,
    KeywordInput,
    Patch,
    Results,
)
from app.schemas.knowledge import Detail as KnowledgeDetail
from app.schemas.knowledge import (
    RelationshipFilters,
    Relationships,
)
from app.schemas.metrics import Observations, Sources
from app.schemas.plans import Decision, Plan, Plans, Search
from app.services import catalog, knowledge, metrics, plans, trends

router = APIRouter(
    prefix="/api/v1",
    responses={
        code: {"model": ErrorEnvelope} for code in (400, 404, 409, 422, 500, 503)
    },
)


def connection() -> Iterator[Connection]:
    with engine().begin() as db:
        yield db


Database = Annotated[Connection, Depends(connection, scope="function")]


def current_context(db: Database) -> RequestContext:
    return resolve_context(db)


def catalog_repository(
    request: Request,
    db: Database,
    context: Annotated[RequestContext, Depends(current_context)],
) -> Catalog:
    return Catalog(
        db, context.workspace_id, context.user_id, write=request.method != "GET"
    )


Repo = Annotated[Catalog, Depends(catalog_repository)]


@router.get("/health")
def health(db: Database, request: Request) -> Health:
    ping(db)
    return Health(version=request.app.version)


@router.get("/entities")
def entities(repo: Repo, filters: Annotated[Filters, Query()]) -> Results:
    return catalog.page(repo, filters)


@router.post("/entities", status_code=201)
def create(repo: Repo, data: Create) -> Detail:
    return catalog.create(repo, data)


@router.get("/entities/{id}")
def detail(repo: Repo, id: UUID) -> Detail:
    return catalog.detail(repo, id)


@router.patch("/entities/{id}")
def patch(repo: Repo, id: UUID, data: Patch) -> Detail:
    return catalog.patch(repo, id, data)


@router.post("/entities/{id}/aliases", status_code=201)
def alias(repo: Repo, id: UUID, data: AliasInput) -> Alias:
    return catalog.add_alias(repo, id, data.alias)


@router.post("/entities/{id}/keywords", status_code=201)
def keyword(repo: Repo, id: UUID, data: KeywordInput) -> Keyword:
    return catalog.add_keyword(repo, id, data)


@router.get("/sources")
def sources(repo: Repo) -> Sources:
    return metrics.sources(repo)


@router.get("/entities/{id}/observations")
def observations(
    repo: Repo,
    id: UUID,
    start: Annotated[datetime | None, Query(alias="from")] = None,
    to: datetime | None = None,
    signal_family: str | None = None,
    metric_name: str | None = None,
    geography: str | None = None,
    language: str | None = None,
) -> Observations:
    return metrics.observations(
        repo,
        id,
        start,
        to,
        signal_family=signal_family,
        metric_name=metric_name,
        geography=geography,
        language=language,
    )


@router.get("/trends")
def trends_list(
    repo: Repo, filters: Annotated[schemas.TrendFilters, Query()]
) -> schemas.Trends:
    return trends.index(repo, filters)


@router.get("/trends/{entity_id}")
def trend(
    repo: Repo, entity_id: UUID, period: Literal["7d", "30d", "90d"] = "30d"
) -> schemas.TrendDetail:
    return trends.detail(repo, entity_id, period)


@router.get("/trends/{entity_id}/evidence")
def evidence(
    repo: Repo, entity_id: UUID, filters: Annotated[schemas.EvidenceFilters, Query()]
) -> schemas.Evidence:
    return trends.evidence(repo, entity_id, filters)


@router.get("/dashboard/overview")
def overview(repo: Repo) -> schemas.Overview:
    return trends.overview(repo)


@router.get("/reports/moving-now")
def report(repo: Repo) -> schemas.Report:
    return trends.report(repo)


@router.get("/kb/entities/{id}")
def knowledge_entity(repo: Repo, id: UUID) -> KnowledgeDetail:
    return knowledge.detail(Knowledge(repo), id)


@router.get("/kb/entities/{id}/relationships")
def knowledge_links(
    repo: Repo,
    id: UUID,
    as_of: str,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    cursor: str | None = None,
) -> Relationships:
    try:
        day = date.fromisoformat(as_of)
        if day.isoformat() != as_of:
            raise ValueError
    except ValueError:
        raise Problem(
            422, "Invalid date", {"field": "as_of", "issue": "Expected YYYY-MM-DD"}
        ) from None
    return knowledge.relationships(
        Knowledge(repo),
        RelationshipFilters(entity_id=id, as_of=day, cursor=cursor),
        limit,
    )


@router.get("/discovery/plans")
def list_plans(
    db: Database,
    context: Annotated[RequestContext, Depends(current_context)],
    filters: Annotated[Search, Query()],
) -> Plans:
    return plans.page(db, context.workspace_id, filters)


@router.patch("/discovery/plans/{id}")
def review_plan(
    id: UUID,
    body: Decision,
    db: Database,
    context: Annotated[RequestContext, Depends(current_context)],
) -> Plan:
    return decide(db, context.workspace_id, id, body.status)
