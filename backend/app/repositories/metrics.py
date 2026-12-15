from datetime import datetime
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.engine import RowMapping

from app.models.tables import data_sources as s
from app.models.tables import ingestion_runs as r
from app.models.tables import observations as o
from app.repositories.catalog import Catalog


def observations(
    repo: Catalog,
    entity: UUID,
    start: datetime,
    end: datetime,
    filters: dict[str, str | None],
) -> list[RowMapping]:
    repo.get(entity)
    newer = o.alias()
    superseded = (
        select(newer.c.id)
        .where(
            newer.c.workspace_id == repo.workspace_id, newer.c.supersedes_id == o.c.id
        )
        .exists()
    )
    query = (
        select(o, s.c.name)
        .join(s, o.c.data_source_id == s.c.id)
        .where(
            o.c.workspace_id == repo.workspace_id,
            o.c.entity_id == entity,
            o.c.keyword_id.is_(None),
            o.c.measured_at >= start,
            o.c.measured_at < end,
            ~superseded,
        )
    )
    for field, value in filters.items():
        if value is not None:
            query = query.where(o.c[field] == value)
    return list(
        repo.db.execute(
            query.order_by(o.c.measured_at, o.c.collected_at.desc(), o.c.id.desc())
        ).mappings()
    )


def sources(repo: Catalog) -> list[RowMapping]:
    scope = r.c.workspace_id == repo.workspace_id
    latest = (
        select(r.c.id)
        .where(scope, r.c.data_source_id == s.c.id)
        .order_by(r.c.started_at.desc(), r.c.id.desc())
        .limit(1)
        .correlate(s)
        .scalar_subquery()
    )
    success = (
        select(func.max(r.c.finished_at))
        .where(scope, r.c.data_source_id == s.c.id, r.c.status == "succeeded")
        .correlate(s)
        .scalar_subquery()
    )
    query = (
        select(
            s,
            r.c.status,
            r.c.started_at,
            r.c.finished_at,
            r.c.error_summary,
            success.label("last_success_at"),
        )
        .outerjoin(r, r.c.id == latest)
        .order_by(s.c.name)
    )
    return list(repo.db.execute(query).mappings())
