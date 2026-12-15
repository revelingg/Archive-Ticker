"""Seed validation with synthetic collision fixtures."""

import json
from pathlib import Path

import pytest
from sqlalchemy import Connection, select

from app.models import tables as t
from app.repositories.seed import CATALOG_PATH, seed, stable_id


def test_catalog_contents(db: Connection) -> None:
    data = json.loads(CATALOG_PATH.read_bytes())
    data.append(
        {
            "canonical_name": "Dior Jeans",
            "aliases": [
                {"alias": a, "verification_status": "unverified"}
                for a in ("Dior Denim", "Dior Denim Jeans")
            ],
        }
    )
    assert set(db.execute(select(t.entities.c.id, t.entities.c.canonical_name))) == {
        (stable_id(d["canonical_name"]), d["canonical_name"]) for d in data
    }
    a = t.entity_aliases.c
    assert set(db.execute(select(a.entity_id, a.alias, a.verification_status))) == {
        (stable_id(d["canonical_name"]), item["alias"], item["verification_status"])
        for d in data
        for item in d["aliases"]
    }


@pytest.mark.parametrize("duplicate", ["shared   alias", "FIRST"])
def test_collision(empty_db: Connection, tmp_path: Path, duplicate: str) -> None:
    path = tmp_path / "fixture.json"
    path.write_text(
        json.dumps(
            [
                {
                    "canonical_name": name,
                    "entity_type": "designer",
                    "aliases": [{"alias": alias, "verification_status": "unverified"}],
                }
                for name, alias in [("First", "Shared Alias"), ("Second", duplicate)]
            ]
        )
    )
    with pytest.raises(ValueError, match="Duplicate.*First.*Second"):
        seed(empty_db, path)
    for table in (
        t.users,
        t.workspaces,
        t.workspace_members,
        t.entities,
        t.entity_aliases,
    ):
        assert empty_db.scalar(select(table.c.id)) is None
