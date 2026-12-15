from datetime import date
from typing import Any
from uuid import UUID, uuid4

import sqlalchemy as sa

from app.core.errors import Problem
from app.models.tables import entities, metadata
from app.repositories.catalog import Catalog

tables = metadata.tables
nodes = tables["kb_entities"]
sources = tables["kb_sources"]
claims = tables["kb_claims"]
origins = tables["kb_claim_origins"]
terms = tables["kb_terms"]
citations = tables["kb_claim_citations"]
Data = dict[str, Any]


class Knowledge:
    def __init__(self, catalog: Catalog):
        self.db = catalog.db
        self.workspace = catalog.workspace_id
        self.user = catalog.user_id

    def scope(self, table: sa.Table) -> sa.ColumnElement[bool]:
        return table.c.workspace_id == self.workspace

    def find(self, table: sa.Table, **keys: Any) -> sa.RowMapping | None:
        return (
            self.db.execute(sa.select(table).where(self.scope(table)).filter_by(**keys))
            .mappings()
            .one_or_none()
        )

    def add(self, table: sa.Table, **data: Any) -> UUID:
        key = data.pop("id", uuid4())
        self.db.execute(
            table.insert().values(workspace_id=self.workspace, id=key, **data)
        )
        return key

    def register(self, key: UUID, kind: str, name: str, explicit: bool) -> None:
        designer = kind == "designer"
        if designer and not self.find(entities, id=key, entity_type="designer"):
            raise ValueError
        row = self.find(nodes, id=key)
        if row is None:
            self.add(
                nodes,
                id=key,
                kind=kind,
                canonical_name=None if designer else name,
                catalog_id=key if designer else None,
            )
        elif row.kind != kind:
            raise ValueError
        elif not designer and name != row.canonical_name:
            if not explicit:
                raise ValueError
            self.db.execute(
                nodes.update()
                .where(self.scope(nodes), nodes.c.id == key)
                .values(canonical_name=name)
            )

    def source(self, data: Data) -> UUID:
        row = self.find(sources, url=data["url"])
        if row is None:
            return self.add(sources, **data)
        if any(row[k] != v for k, v in data.items()):
            raise ValueError
        return row.id

    def record(
        self,
        origin: UUID,
        data: Data,
        fingerprint: str,
        refs: set[UUID],
        term: Data | None,
    ) -> bool:
        prior = self.find(origins, note_id=origin, claim_id=data["claim_id"])
        if prior:
            if prior.fingerprint != fingerprint:
                raise ValueError
            key = prior.claim_uuid
        else:
            duplicate = None
            if data["object_entity_id"]:
                fields = (
                    "subject_id",
                    "predicate",
                    "object_entity_id",
                    "valid_from",
                    "valid_to",
                    "from_precision",
                    "to_precision",
                )
                duplicate = (
                    self.db.execute(
                        sa.select(claims)
                        .where(self.active())
                        .filter_by(**{k: data[k] for k in fields})
                    )
                    .mappings()
                    .first()
                )
            if duplicate:
                key = duplicate.id
            else:
                key = self.add(claims, created_by=self.user, **data)
                if term:
                    self.add(
                        terms, entity_id=data["subject_id"], claim_uuid=key, **term
                    )
            self.add(
                origins,
                note_id=origin,
                claim_id=data["claim_id"],
                claim_uuid=key,
                fingerprint=fingerprint,
            )
        for source in refs:
            if not self.find(citations, claim_uuid=key, source_id=source):
                self.add(citations, claim_uuid=key, source_id=source)
        return prior is None

    def entity(self, key: UUID) -> Data:
        query = (
            sa.select(
                nodes.c.id,
                nodes.c.kind,
                sa.func.coalesce(
                    entities.c.canonical_name, nodes.c.canonical_name
                ).label("canonical_name"),
            )
            .select_from(nodes)
            .outerjoin(
                entities,
                sa.and_(self.scope(entities), entities.c.id == nodes.c.catalog_id),
            )
            .where(self.scope(nodes), nodes.c.id == key)
        )
        row = self.db.execute(query).mappings().first()
        if not row:
            raise Problem(404, "Entity not found")
        return dict(row)

    def active(self) -> sa.ColumnElement[bool]:
        newer = claims.alias()
        return sa.and_(
            self.scope(claims),
            ~sa.exists().where(
                newer.c.workspace_id == self.workspace,
                newer.c.supersedes_id == claims.c.id,
            ),
        )

    def vocabulary(self, key: UUID) -> list[Data]:
        query = (
            sa.select(terms)
            .join(claims, claims.c.id == terms.c.claim_uuid)
            .where(self.scope(terms), self.active(), terms.c.entity_id == key)
            .order_by(terms.c.term, terms.c.id)
        )
        return [dict(r) for r in self.db.execute(query).mappings()]

    def facts(
        self,
        key: UUID,
        day: date | None = None,
        after: tuple[str | date, UUID] | None = None,
        limit: int | None = None,
    ) -> list[Data]:
        c = claims.c
        query = sa.select(claims).where(self.active()).order_by(c.claim_id, c.id)
        if day is None:
            query = query.where(c.subject_id == key)
        else:
            query = query.where(
                c.object_entity_id.is_not(None),
                sa.or_(c.subject_id == key, c.object_entity_id == key),
                c.verification != "rejected",
                sa.or_(c.valid_from.is_(None), c.valid_from <= day),
                sa.or_(c.valid_to.is_(None), c.valid_to >= day),
            ).limit(limit)
            if after:
                query = query.where(sa.tuple_(c.claim_id, c.id) > after)
        rows = {r.id: dict(r, citations=[]) for r in self.db.execute(query).mappings()}
        if rows:
            links = (
                sa.select(
                    citations.c.claim_uuid,
                    citations.c.source_id,
                    sources.c.title,
                    sources.c.url,
                )
                .join(sources, sources.c.id == citations.c.source_id)
                .where(
                    self.scope(citations),
                    self.scope(sources),
                    citations.c.claim_uuid.in_(list(rows)),
                )
                .order_by(sources.c.id)
            )
            for link in self.db.execute(links).mappings():
                rows[link.claim_uuid]["citations"].append(dict(link))
        return list(rows.values())
