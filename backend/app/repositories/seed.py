"""Seed the specification §3.1 catalog in one transaction."""

from datetime import UTC, datetime
from pathlib import Path
from typing import Literal
from unicodedata import normalize
from uuid import NAMESPACE_URL, UUID, uuid5

from pydantic import BaseModel, ConfigDict, TypeAdapter
from sqlalchemy import Connection, select
from sqlalchemy.dialects.postgresql import insert

from app.core.names import normalized, slug
from app.models.tables import (
    data_sources,
    entities,
    entity_aliases,
    entity_social_settings,
    users,
    workspace_members,
    workspaces,
)
from app.repositories.catalog import DEFAULT_NAME, OWNER_EMAIL, Catalog, resolve_context


def stable_id(key: str) -> UUID:
    return uuid5(NAMESPACE_URL, "archive-ticker:" + key)


def hashtag(name: str) -> str:
    folded = normalize("NFKD", name).encode("ascii", "ignore").decode()
    return "".join(c for c in folded.lower() if c.isalnum())


OWNER = stable_id("owner")
WORKSPACE = stable_id("default")


CATALOG_PATH = Path(__file__).parents[1] / "seed_data" / "catalog.json"


class SeedAlias(BaseModel):
    model_config = ConfigDict(extra="forbid")
    alias: str
    verification_status: Literal["verified", "unverified"]


class Designer(BaseModel):
    model_config = ConfigDict(extra="forbid")
    canonical_name: str
    entity_type: Literal["designer"]
    origin_country: str | None = None
    aliases: list[SeedAlias]


def load_catalog(path: Path) -> list[Designer]:
    """Validate all names in a single namespace before any database writes."""
    designers = TypeAdapter(list[Designer]).validate_json(path.read_bytes())
    if not designers:
        raise ValueError("Empty seed catalog")
    seen: dict[str, str] = {}
    for designer in designers:
        name = designer.canonical_name
        for term in [name, *(item.alias for item in designer.aliases)]:
            key = normalized(term)
            if not key:
                raise ValueError(f"Empty name or alias for {name!r}")
            if key in seen:
                raise ValueError(f"Duplicate {term!r} for {seen[key]!r} and {name!r}")
            seen[key] = name
    return designers


def seed(db: Connection, path: Path = CATALOG_PATH) -> None:
    designers = load_catalog(path)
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
    # Apply the slice defaults once to pre-M3 catalogs. Preserve later user edits.
    if path == CATALOG_PATH and not db.scalar(
        select(data_sources.c.id).where(
            data_sources.c.id == stable_id("apify_google_trends")
        )
    ):
        db.execute(
            entities.update()
            .where(
                entities.c.workspace_id == WORKSPACE,
                entities.c.origin == "seed",
                entities.c.id.in_(
                    [
                        stable_id(d.canonical_name)
                        for d in designers
                        if d.canonical_name != "Saint Laurent"
                    ]
                ),
            )
            .values(monitoring=False)
        )
    context = resolve_context(db)
    catalog = Catalog(db, context.workspace_id, context.user_id, write=True)
    for designer in designers:
        name = designer.canonical_name
        db.execute(
            insert(entities)
            .values(
                id=stable_id(name),
                workspace_id=WORKSPACE,
                canonical_name=name,
                slug=slug(name),
                entity_type=designer.entity_type,
                origin_country=designer.origin_country,
                monitoring=name == "Saint Laurent",
                status="active",
                origin="seed",
                created_at=now,
                updated_at=now,
            )
            .on_conflict_do_nothing(index_elements=["id"])
        )
        if designer.aliases:
            target = catalog.get(stable_id(name))
            for item in designer.aliases:
                db.execute(
                    insert(entity_aliases)
                    .values(
                        id=stable_id("alias:" + item.alias),
                        entity_id=target["id"],
                        alias=item.alias,
                        normalized_alias=normalized(item.alias),
                        verification_status=item.verification_status,
                    )
                    .on_conflict_do_nothing(index_elements=["id"])
                )

    if path != CATALOG_PATH:
        return
    target_id = stable_id("Dior Jeans")
    db.execute(
        insert(entities)
        .values(
            id=target_id,
            workspace_id=WORKSPACE,
            canonical_name="Dior Jeans",
            slug="dior-jeans",
            entity_type="garment",
            parent_entity_id=catalog.get(stable_id("Dior"))["id"],
            monitoring=True,
            status="active",
            origin="seed",
            created_at=now,
            updated_at=now,
        )
        .on_conflict_do_nothing(index_elements=["id"])
    )
    catalog.get(target_id)
    for alias in ("Dior Denim", "Dior Denim Jeans"):
        db.execute(
            insert(entity_aliases)
            .values(
                id=stable_id("alias:" + alias),
                entity_id=target_id,
                alias=alias,
                normalized_alias=normalized(alias),
                verification_status="unverified",
            )
            .on_conflict_do_nothing(index_elements=["id"])
        )
    for entity_id, name in db.execute(
        select(entities.c.id, entities.c.canonical_name).where(
            entities.c.workspace_id == WORKSPACE
        )
    ):
        tag = hashtag(name)
        legacy = "".join(c for c in name.lower() if c.isalnum())
        db.execute(
            insert(entity_social_settings)
            .values(
                workspace_id=WORKSPACE,
                entity_id=entity_id,
                search_query=name,
                instagram_hashtag=tag,
            )
            .on_conflict_do_nothing()
        )
        if legacy != tag:
            cfg = entity_social_settings
            db.execute(
                cfg.update()
                .where(
                    cfg.c.workspace_id == WORKSPACE,
                    cfg.c.entity_id == entity_id,
                    cfg.c.instagram_hashtag == legacy,
                )
                .values(instagram_hashtag=tag)
            )

    db.execute(
        data_sources.update()
        .where(data_sources.c.name == "apify_reddit", data_sources.c.enabled.is_(True))
        .values(enabled=False, updated_at=now)
    )
    for source, provider, url, approved in [
        (
            "apify_google_trends",
            "apify",
            "https://apify.com/apify/google-trends-scraper",
            True,
        ),
        (
            "apify_instagram",
            "apify",
            "https://apify.com/apify/instagram-hashtag-scraper",
            True,
        ),
        ("apify_tiktok", "apify", "https://apify.com/clockworks/tiktok-scraper", True),
        ("trends_csv", "csv", "https://trends.google.com", False),
    ]:
        db.execute(
            insert(data_sources)
            .values(
                id=stable_id(source),
                name=source,
                provider_type=provider,
                documentation_url=url,
                approval_status="approved" if approved else "pending",
                enabled=approved,
                expected_cadence_hours=168
                if source in ("apify_instagram", "apify_tiktok")
                else 24
                if approved
                else None,
                configuration_json={},
                created_at=now,
                updated_at=now,
            )
            .on_conflict_do_nothing(index_elements=["id"])
        )
