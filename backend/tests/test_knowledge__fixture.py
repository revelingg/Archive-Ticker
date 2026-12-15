"""Synthetic vault only. PostgreSQL cases use the rolled-back migration fixture."""

from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

import pytest
import sqlalchemy as sa
from fastapi.testclient import TestClient
from sqlalchemy.dialects.postgresql import TSVECTOR
from sqlalchemy.ext.compiler import compiles

from app.models.tables import entities
from app.repositories.catalog import Catalog
from app.repositories.knowledge import (
    Knowledge,
    citations,
    claims,
    nodes,
    sources,
    tables,
    terms,
)
from app.repositories.seed import OWNER, WORKSPACE, stable_id
from app.services.vault import import_vault


@compiles(TSVECTOR, "sqlite")
def vector(*args: object, **kwargs: object) -> str:
    return "TEXT"


HEADER = """
## Claims
| claim_id | predicate | object | valid_from | valid_to | confidence | verification | sources | note |
|---|---|---|---|---|---|---|---|---|
"""
PERSON = stable_id("person:Fixture Artist")


@pytest.fixture
def vault(tmp_path: Path, db: sa.Connection) -> Path:
    (tmp_path / "Research progress.md").write_text("# Research progress\n")
    (tmp_path / "Index.md").write_text("---\ntitle: Index\n---\n")
    if db.dialect.name == "sqlite":
        for name, table in tables.items():
            if name.startswith(("kb_", "news_", "catalysts")):
                table.create(db)
    for folder in ("Sources", "Catalog", "People"):
        (tmp_path / folder).mkdir()
    for name in ("one", "two", "restricted", "missing"):
        access = {"restricted": "access: login", "missing": ""}.get(
            name, "access: public"
        )
        (tmp_path / f"Sources/{name}.md").write_text(
            f"""---
kind: source
publisher: Fixture
url: https://fixture.invalid/{name}
title: Synthetic
accessed_at: 2024-01-01
source_type: press
license: copyrighted
retention: indefinite
{access}
---
""",
            encoding="utf8",
        )
    brand = db.scalar(
        sa.select(entities.c.id)
        .where(
            entities.c.workspace_id == WORKSPACE, entities.c.entity_type == "designer"
        )
        .limit(1)
    )
    (tmp_path / "Catalog/brand.md").write_text(
        f"""---
entity_id: "{brand}"
---
"""
        + HEADER
        + r"""|brand-c0001|has_creative_director|[[People/artist\|Artist]] (Line)|2020|2020-02|high|single_source|[[Sources/one]]||
|brand-c0002|known_as|Unsourced|||low|unverified||type=alias|
|brand-c0003|known_as|Private|||low|unverified|[[Sources/restricted]]|type=alias|
|brand-c0004|owned_by|[[missing-node]]|||high|single_source|[[Sources/one]]||
|malformed|
|brand-c0005|known_as|Café|||high|single_source|[[Sources/one]]|type=alias;lang=fr;script=Latn; compare lang=en|
|brand-c0006|collaborated_with|[[artist|Alias]]|||high|single_source|[[Sources/one]]||
|brand-c0007|owned_by|[[artist]]|||low|rejected|[[Sources/one]]||
|brand-c0008|founded_in|Test|2019-02-29||low|unverified|[[Sources/one]]||
""",
        encoding="utf8",
    )
    (tmp_path / "People/artist.md").write_text(
        """---
kind: person
canonical_name: Fixture Artist
entity_id: ""
---
"""
        + HEADER
        + """|artist-c0001|creative_director_of|[[Catalog/brand]]|2020|2020-02|high|single_source|[[Sources/two]]||
""",
        encoding="utf8",
    )
    return tmp_path


def test_import(db: sa.Connection, vault: Path, client: TestClient) -> None:
    repo = Knowledge(Catalog(db, WORKSPACE, OWNER))
    catalog_before = db.execute(sa.select(entities).order_by(entities.c.id)).all()
    before = {p: p.read_bytes() for p in vault.rglob("*.md")}
    count, errors = import_vault(repo, vault, True)
    assert (count, len(errors)) == (5, 7)
    assert not repo.find(nodes, id=PERSON)
    assert import_vault(repo, vault) == (count, errors)
    assert import_vault(repo, vault) == (0, errors)
    assert before == {p: p.read_bytes() for p in vault.rglob("*.md")}
    assert not repo.find(sources, url="https://fixture.invalid/restricted")
    source = repo.find(sources, url="https://fixture.invalid/one")
    assert source and source.ai_processing == "unverified"
    assert (
        db.execute(sa.select(entities).order_by(entities.c.id)).all() == catalog_before
    )
    prefix = "/api/v1/kb/entities/"
    detail = client.get(prefix + str(PERSON)).json()
    assert len(detail["claims"]) == 1
    fact = detail["claims"][0]
    assert fact["predicate"] == "creative_director_of" and len(fact["citations"]) == 2
    assert fact["valid_from"] == "2020" and fact["valid_to"] == "2020-02"
    brand = prefix + fact["object_entity_id"]
    result = client.get(brand).json()
    term = result["terms"][0]
    assert term["language"] == "fr" and term["term"] == "Café"
    assert term["script"] == "Latn"
    assert result["claims"][0]["note"].endswith("; compare lang=en")
    assert term["claim_uuid"] == result["claims"][0]["id"]
    for path in (brand, prefix + str(PERSON)):
        url = path + "/relationships"
        for day, n in (
            ("2019-12-31", 1),
            ("2020-01-01", 2),
            ("2020-02-29", 2),
            ("2020-03-01", 1),
        ):
            assert len(client.get(url + "?as_of=" + day).json()["items"]) == n
        page = client.get(url + "?as_of=2020-02-29&limit=1").json()
        token = page["page"]["next_cursor"]
        assert (
            client.get(url + "?as_of=2020-02-29&cursor=" + token).json()["items"][0][
                "claim_id"
            ]
            == "brand-c0006"
        )
        assert client.get(url + "?as_of=2020-01-01&cursor=" + token).status_code == 400
        assert client.get(url + "?as_of=2020").status_code == 422
        assert client.get(url).status_code == 422
    assert client.get(prefix + str(uuid4())).status_code == 404
    second = uuid4()
    now = datetime.now(UTC)
    db.execute(
        tables["workspaces"]
        .insert()
        .values(
            id=second,
            owner_user_id=OWNER,
            name="Synthetic second",
            created_at=now,
            updated_at=now,
        )
    )
    db.execute(
        tables["workspace_members"]
        .insert()
        .values(
            id=uuid4(), workspace_id=second, user_id=OWNER, role="owner", created_at=now
        )
    )
    other = Knowledge(Catalog(db, second, OWNER))
    assert not other.facts(PERSON) and not other.find(nodes, id=PERSON)
    other.register(PERSON, "person", "Synthetic second", True)
    private = other.add(nodes, kind="item", canonical_name="Synthetic other item")
    assert client.get(prefix + str(private)).status_code == 404
    assert client.get(prefix + str(PERSON)).json() == detail
    assert other.entity(PERSON)["canonical_name"] == "Synthetic second"
    p = vault / "People/artist.md"
    p.write_text(p.read_text().replace("2020-02", "2020-03"))
    assert len(import_vault(repo, vault)[1]) == 8
    original = repo.find(claims, claim_id="brand-c0005")
    assert original
    repo.add(
        claims,
        **{
            k: v
            for k, v in original.items()
            if k not in {"id", "workspace_id", "supersedes_id", "claim_id"}
        },
        claim_id="brand-c0010",
        supersedes_id=original.id,
    )
    assert not client.get(brand).json()["terms"]
    if db.dialect.name == "postgresql":
        vector_text = db.scalar(sa.select(sa.cast(terms.c.search_vector, sa.Text)))
        accent = db.scalar(
            sa.text("SELECT EXISTS(SELECT FROM pg_extension WHERE extname='unaccent')")
        )
        assert ("'cafe'" if accent else "'café'") in str(vector_text)
        with pytest.raises(sa.exc.IntegrityError), db.begin_nested():
            db.execute(citations.update().values(excerpt="blocked", permission=True))
        with pytest.raises(sa.exc.IntegrityError), db.begin_nested():
            db.execute(terms.update().values(workspace_id=second))
