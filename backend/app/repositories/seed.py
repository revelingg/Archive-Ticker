"""Seed the specification §3.1 catalog in one transaction."""

from datetime import UTC, datetime
from uuid import NAMESPACE_URL, UUID, uuid5

from sqlalchemy import Connection
from sqlalchemy.dialects.postgresql import insert

from app.core.names import normalized, slug
from app.models.tables import (
    entities,
    entity_aliases,
    users,
    workspace_members,
    workspaces,
)
from app.repositories.catalog import DEFAULT_NAME, OWNER_EMAIL, Catalog, resolve_context


def stable_id(key: str) -> UUID:
    return uuid5(NAMESPACE_URL, "archive-ticker:" + key)


OWNER = stable_id("owner")
WORKSPACE = stable_id("default")


DESIGNERS = [
    "Undercover",
    "Number (N)ine",
    "Comme des Garçons",
    "Junya Watanabe",
    "Issey Miyake",
    "Yohji Yamamoto",
    "Kapital",
    "Hysteric Glamour",
    "Neighborhood",
    "WTAPS",
    "Sacai",
    "Visvim",
    "Mastermind Japan",
    "Final Home",
    "Saint Laurent",
    "Balenciaga",
    "Rick Owens",
    "Raf Simons",
    "Maison Margiela",
    "Helmut Lang",
    "Ann Demeulemeester",
    "Dolce & Gabbana",
    "Dsquared2",
    "Prada",
    "Gucci",
    "Dior",
    "Jean Paul Gaultier",
    "Celine",
    "Chrome Hearts",
    "Julius",
    "Boris Bidjan Saberi",
]


def seed(db: Connection) -> None:
    now = datetime.now(UTC)
    db.execute(
        insert(users)
        .values(
            id=OWNER,
            email=OWNER_EMAIL,
            is_active=True,
            created_at=now,
            updated_at=now,
        )
        .on_conflict_do_nothing(index_elements=["id"])
    )
    db.execute(
        insert(workspaces)
        .values(
            id=WORKSPACE,
            owner_user_id=OWNER,
            name=DEFAULT_NAME,
            created_at=now,
            updated_at=now,
        )
        .on_conflict_do_nothing(index_elements=["id"])
    )
    db.execute(
        insert(workspace_members)
        .values(
            id=stable_id("membership"),
            user_id=OWNER,
            workspace_id=WORKSPACE,
            role="owner",
            created_at=now,
        )
        .on_conflict_do_nothing(index_elements=["id"])
    )
    context = resolve_context(db)
    catalog = Catalog(db, context.workspace_id, context.user_id, write=True)
    for name in DESIGNERS:
        db.execute(
            insert(entities)
            .values(
                id=stable_id(name),
                workspace_id=WORKSPACE,
                canonical_name=name,
                slug=slug(name),
                entity_type="designer",
                monitoring=True,
                status="active",
                origin="seed",
                created_at=now,
                updated_at=now,
            )
            .on_conflict_do_nothing(index_elements=["id"])
        )
    target = catalog.get(stable_id("Number (N)ine"))
    for alias in ("Number Nine", "N(N)"):
        db.execute(
            insert(entity_aliases)
            .values(
                id=stable_id("alias:" + alias),
                entity_id=target["id"],
                alias=alias,
                normalized_alias=normalized(alias),
                verification_status="verified",
            )
            .on_conflict_do_nothing(index_elements=["id"])
        )
