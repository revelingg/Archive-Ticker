"""Workspace-scoped reads and append-only score persistence."""

from datetime import datetime
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import RowMapping, func, select

from app.models import tables as t
from app.repositories.catalog import Catalog

s, o, r = t.trend_scores, t.observations, t.ingestion_runs
records, links, d = t.source_records, t.discovery_evidence, t.keyword_discoveries
sources = t.data_sources


def cycle(repo: Catalog) -> datetime | None:
    return repo.db.scalar(
        select(func.max(r.c.finished_at)).where(
            r.c.workspace_id == repo.workspace_id, r.c.status == "succeeded"
        )
    )


def subjects(repo: Catalog, keyword: bool) -> list[UUID]:
    table = t.keywords if keyword else t.entities
    return list(
        repo.db.scalars(
            select(table.c.id).where(
                table.c.workspace_id == repo.workspace_id,
                table.c.monitoring,
                table.c.status == "active",
            )
        )
    )


def inputs(repo: Catalog, end: datetime) -> list[RowMapping]:
    newer = o.alias()
    replacement_run = r.alias()
    query = (
        select(o, r.c.warnings_json)
        .join(r, r.c.id == o.c.ingestion_run_id)
        .where(
            o.c.workspace_id == repo.workspace_id,
            r.c.workspace_id == repo.workspace_id,
            r.c.status == "succeeded",
            r.c.finished_at <= end,
            (o.c.measured_at < end)
            | ((o.c.metric_name == "niche_share") & (o.c.measured_at == end)),
            o.c.collected_at <= end,
            (o.c.metric_name != "niche_share")
            | (
                o.c.entity_id.is_not(None)
                & o.c.keyword_id.is_(None)
                & (o.c.data_source_id == r.c.data_source_id)
                & (o.c.metric_unit == "fraction")
            ),
            ~select(newer.c.id)
            .join(replacement_run, replacement_run.c.id == newer.c.ingestion_run_id)
            .where(
                newer.c.workspace_id == repo.workspace_id,
                newer.c.supersedes_id == o.c.id,
                replacement_run.c.workspace_id == repo.workspace_id,
                replacement_run.c.status == "succeeded",
                replacement_run.c.finished_at <= end,
                newer.c.collected_at <= end,
            )
            .exists(),
        )
        .order_by(o.c.collected_at.desc(), o.c.id.desc())
    )
    return list(repo.db.execute(query).mappings())


def history(
    repo: Catalog,
    version: str,
    cutoff: datetime,
    keyword: bool = False,
    ids: list[UUID] | None = None,
) -> list[RowMapping]:
    column = s.c.keyword_id if keyword else s.c.entity_id
    query = select(s).where(
        s.c.workspace_id == repo.workspace_id,
        s.c.score_version == version,
        s.c.calculated_at <= cutoff,
        s.c.entity_id.is_(None) if keyword else s.c.keyword_id.is_(None),
    )
    if ids is not None:
        query = query.where(column.in_(ids))
    return list(
        repo.db.execute(
            query.order_by(
                s.c.time_window_end.desc(), s.c.calculated_at.desc(), s.c.id.desc()
            )
        ).mappings()
    )


def append(repo: Catalog, **values: Any) -> None:
    repo.db.execute(
        s.insert().values(workspace_id=repo.workspace_id, id=uuid4(), **values)
    )


def entities(repo: Catalog, ids: list[UUID]) -> list[RowMapping]:
    return list(
        repo.db.execute(
            repo.visible.where(t.entities.c.id.in_(ids)).order_by(t.entities.c.id)
        ).mappings()
    )


def source_info(repo: Catalog) -> dict[str, RowMapping]:
    return {str(row.id): row for row in repo.db.execute(select(sources)).mappings()}


def posts(repo: Catalog, ids: set[UUID]) -> list[RowMapping]:
    query = (
        select(records, sources.c.name)
        .join(sources, records.c.data_source_id == sources.c.id)
        .join(r, r.c.id == records.c.ingestion_run_id)
        .where(
            records.c.workspace_id == repo.workspace_id,
            records.c.id.in_(ids),
            records.c.source_status == "active",
            r.c.workspace_id == repo.workspace_id,
            r.c.status == "succeeded",
        )
    )
    return list(repo.db.execute(query).mappings())


def queries(
    repo: Catalog, entity: UUID, ids: set[UUID], *, by_link: bool = False
) -> list[RowMapping]:
    query = (
        select(
            links.c.id,
            d.c.id.label("candidate"),
            d.c.candidate_text,
            records.c.data_source_id,
            records.c.collected_at,
            sources.c.name,
        )
        .select_from(links)
        .join(d, links.c.discovery_id == d.c.id)
        .join(records, links.c.source_record_id == records.c.id)
        .join(sources, records.c.data_source_id == sources.c.id)
        .join(r, r.c.id == records.c.ingestion_run_id)
        .where(
            d.c.workspace_id == repo.workspace_id,
            d.c.related_entity_id == entity,
            links.c.is_rising,
            records.c.workspace_id == repo.workspace_id,
            records.c.source_status == "active",
            r.c.workspace_id == repo.workspace_id,
            r.c.status == "succeeded",
            (links.c.id if by_link else records.c.id).in_(ids),
        )
    )
    return list(
        repo.db.execute(
            query.order_by(records.c.collected_at.desc(), links.c.id)
        ).mappings()
    )
