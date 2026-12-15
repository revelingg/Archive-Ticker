from datetime import UTC, datetime
from typing import Any, NamedTuple
from uuid import UUID, uuid4

from sqlalchemy import Connection, RowMapping, and_, literal, or_, select

from app.core.errors import Problem
from app.core.names import normalized
from app.models.tables import entities as e
from app.models.tables import entity_aliases as a
from app.models.tables import entity_relationships as r
from app.models.tables import keyword_entity_links as links
from app.models.tables import keywords as k
from app.models.tables import users as u
from app.models.tables import workspace_members as m
from app.models.tables import workspaces as w
from app.schemas.catalog import Filters


class RequestContext(NamedTuple):
    user_id: UUID
    workspace_id: UUID


OWNER_EMAIL = "owner@localhost.invalid"
DEFAULT_NAME = "Default"


def resolve_context(db: Connection) -> RequestContext:
    """Require a unique active owner membership for the local catalog."""
    rows = db.execute(
        select(u.c.id, w.c.id)
        .select_from(w)
        .join(u, w.c.owner_user_id == u.c.id)
        .join(m, and_(m.c.workspace_id == w.c.id, m.c.user_id == u.c.id))
        .where(
            w.c.name == DEFAULT_NAME,
            u.c.email == OWNER_EMAIL,
            u.c.is_active,
            m.c.role == "owner",
        )
        .limit(2)
    ).all()
    if len(rows) != 1:
        raise Problem(503, "Default catalog unavailable")
    return RequestContext(*rows[0])


def ping(db: Connection) -> None:
    db.execute(select(literal(1)))


class Catalog:
    def __init__(
        self, db: Connection, workspace_id: UUID, user_id: UUID, *, write: bool = False
    ):
        self.db = db
        self.workspace_id = workspace_id
        self.user_id = user_id
        # Serialize competing name, alias and link checks within this workspace.
        if write:
            lock = select(w.c.id).where(w.c.id == workspace_id).with_for_update()
            if db.scalar(lock) is None:
                raise Problem(503, "Catalog unavailable")
        self.scope = e.c.workspace_id == self.workspace_id
        parent = e.alias("parent")
        self.visible = (
            select(
                e,
                parent.c.id.label("visible_parent"),
                parent.c.canonical_name.label("parent_name"),
                parent.c.entity_type.label("parent_type"),
            )
            .outerjoin(
                parent,
                and_(
                    parent.c.id == e.c.parent_entity_id,
                    parent.c.workspace_id == self.workspace_id,
                ),
            )
            .where(self.scope)
        )

    def get(self, id: UUID) -> RowMapping:
        row = self.db.execute(self.visible.where(e.c.id == id)).mappings().one_or_none()
        if row is None:
            raise Problem(404, "Entity not found")
        return row

    def matches(
        self,
        terms: list[str],
        *,
        partial: bool = False,
        exclude_name: UUID | None = None,
    ) -> list[UUID]:
        # Canonical names retain original spelling. Use the same Unicode rules as aliases.
        names = select(e.c.id, e.c.canonical_name).where(self.scope)
        if exclude_name:
            names = names.where(e.c.id != exclude_name)
        aliases = select(e.c.id, a.c.normalized_alias).join_from(e, a).where(self.scope)
        keys = {normalized(term) for term in terms}
        found = set()
        for id, name in self.db.execute(names.union_all(aliases)):
            key = normalized(name)
            if any(term in key for term in keys) if partial else key in keys:
                found.add(id)
        return sorted(found)

    def page(
        self, f: Filters, after: tuple[str | datetime, UUID] | None
    ) -> list[RowMapping]:
        query = self.visible
        for name in ("entity_type", "status", "monitoring", "origin"):
            values = getattr(f, name)
            if values:
                query = query.where(e.c[name].in_(values))
        if f.parent_id:
            query = query.where(
                e.c.parent_entity_id.in_(
                    select(e.c.id)
                    .where(self.scope, e.c.id.in_(f.parent_id))
                    .correlate(None)
                )
            )
        if f.q:
            query = query.where(e.c.id.in_(self.matches(f.q, partial=True)))
        sort = e.c[f.sort.lstrip("-")]
        desc = f.sort.startswith("-")
        if after:
            value, id = after
            query = query.where(
                or_(
                    sort < value if desc else sort > value,
                    and_(sort == value, e.c.id > id),
                )
            )
        order = sort.desc() if desc else sort.asc()
        return list(
            self.db.execute(
                query.order_by(order.nulls_last(), e.c.id).limit(f.limit + 1)
            ).mappings()
        )

    def children(self, id: UUID) -> list[RowMapping]:
        return list(
            self.db.execute(
                self.visible.where(e.c.parent_entity_id == id).order_by(e.c.id)
            ).mappings()
        )

    def relationships(self, id: UUID) -> list[RowMapping]:
        edge = or_(
            and_(r.c.source_entity_id == id, r.c.target_entity_id == e.c.id),
            and_(r.c.target_entity_id == id, r.c.source_entity_id == e.c.id),
        )
        query = (
            self.visible.join(r, edge)
            .where(r.c.workspace_id == self.workspace_id)
            .add_columns(r.c.relationship_type, r.c.source_entity_id, r.c.confidence)
        )
        return list(self.db.execute(query.order_by(r.c.id)).mappings())

    def aliases(self, id: UUID) -> list[RowMapping]:
        query = (
            select(a).join_from(a, e).where(self.scope, e.c.id == id).order_by(a.c.id)
        )
        return list(self.db.execute(query).mappings())

    def keywords(self, id: UUID) -> list[RowMapping]:
        query = (
            select(k)
            .join_from(k, links)
            .join(e, links.c.entity_id == e.c.id)
            .where(self.scope, k.c.workspace_id == self.workspace_id, e.c.id == id)
            .order_by(k.c.id)
        )
        return list(self.db.execute(query).mappings())

    def find_keyword(self, key: str, language: str) -> RowMapping | None:
        query = select(k).where(
            k.c.workspace_id == self.workspace_id,
            k.c.normalized_keyword == key,
            k.c.language == language,
        )
        return self.db.execute(query).mappings().one_or_none()

    def slug_exists(self, value: str) -> bool:
        return (
            self.db.scalar(select(e.c.id).where(self.scope, e.c.slug == value))
            is not None
        )

    def create(self, id: UUID, **values: Any) -> None:
        now = datetime.now(UTC)
        self.db.execute(
            e.insert().values(
                id=id,
                workspace_id=self.workspace_id,
                created_at=now,
                updated_at=now,
                status="active",
                origin="manual",
                **values,
            )
        )

    def update(self, id: UUID, changes: dict[str, Any]) -> None:
        self.db.execute(
            e.update()
            .where(self.scope, e.c.id == id)
            .values(**changes, updated_at=datetime.now(UTC))
        )

    def insert_alias(self, id: UUID, name: str) -> RowMapping:
        self.get(id)
        stmt = a.insert().values(
            id=uuid4(),
            entity_id=id,
            alias=name,
            normalized_alias=normalized(name),
            verification_status="unverified",
        )
        return self.db.execute(stmt.returning(a)).mappings().one()

    def insert_keyword(self, name: str, language: str) -> RowMapping:
        now = datetime.now(UTC)
        stmt = k.insert().values(
            id=uuid4(),
            workspace_id=self.workspace_id,
            keyword=name,
            normalized_keyword=normalized(name),
            language=language,
            status="active",
            monitoring=True,
            discovery_method="manual",
            created_by_user_id=self.user_id,
            created_at=now,
            updated_at=now,
        )
        return self.db.execute(stmt.returning(k)).mappings().one()

    def link(self, id: UUID, keyword_id: UUID) -> None:
        self.get(id)
        if not self.db.scalar(
            select(k.c.id).where(
                k.c.id == keyword_id, k.c.workspace_id == self.workspace_id
            )
        ):
            raise Problem(404, "Keyword not found")
        self.db.execute(
            links.insert().values(
                id=uuid4(),
                keyword_id=keyword_id,
                entity_id=id,
                relationship_type="manual",
                confidence=1,
            )
        )
