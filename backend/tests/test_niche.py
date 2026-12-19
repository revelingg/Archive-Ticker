"""Synthetic Actor responses only."""

from contextlib import nullcontext
from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid4

import pytest
from sqlalchemy import Connection, select

from app.models.tables import ingestion_runs as r
from app.models.tables import observations as o
from app.providers.apify import Client, Options
from app.providers.social import Item
from app.repositories.knowledge import nodes
from app.repositories.niche import vocabulary
from app.repositories.seed import WORKSPACE, seed
from app.services.niche import cycle, lexical


def test_era() -> None:
    brand, first, next_person, item = [uuid4() for _ in range(4)]
    match = lexical(
        {
            brand: [("Dior", "brand")],
            first: [("H\u00e9di", "person")],
            next_person: [("Kris", "alias")],
            item: [("\u30c7\u30cb\u30e0", "jp"), ("AB-123", "code")],
        },
        [(first, brand, 2000, 2007, "a"), (next_person, brand, 2007, 2018, "b")],
    )
    assert match("other brand 2010 diorama AB-1234") == {}
    assert match("#DIOR 2010 \u30c7\u30cb\u30e0\u3092 AB-123") == {
        brand: ["brand"],
        next_person: ["b"],
        item: ["jp", "code"],
    }
    assert match("hedi Dior 2007")[first] == ["person"]
    assert first not in match("Kris Dior 2010")


@pytest.mark.postgres
def test_cycle(postgres: Connection, monkeypatch: pytest.MonkeyPatch) -> None:
    seed(postgres)
    item = uuid4()
    postgres.execute(
        nodes.insert().values(
            id=item, workspace_id=WORKSPACE, kind="item", canonical_name="AB-123"
        )
    )
    assert vocabulary(postgres, uuid4()) == ({}, set(), [])

    calls = []

    def run(self: Client, actor: str, inputs: Item) -> tuple[str, list[Item], Decimal]:
        calls.append(inputs)
        if self.kind == "tiktok":
            return "fixture", [], Decimal(".01")
        base = {
            "timestamp": "2026-12-10T00:00:00Z",
            "ownerUsername": "private",
            "caption": "private #Dior AB-123",
        }
        return (
            "fixture",
            [
                {**base, "id": "1"},
                {**base, "id": "2", "originalPostId": "1"},
                {**base, "id": "3", "caption": "other"},
            ],
            Decimal(".01"),
        )

    monkeypatch.setattr(Client, "run_items", run)
    config = Options.model_validate(
        {
            "niche_enabled": True,
            "apify_live": True,
            "apify_api_token": "fixture",
            "apify_monthly_budget_usd": 0,
            **{
                f"apify_{actor}_{key}_usd": ".001"
                for actor in ("ig_posts", "tiktok")
                for key in ("price_per_item", "start_fee", "margin")
            },
        }
    )

    def execute() -> dict[str, str]:
        return cycle(
            lambda: nullcontext(postgres), config, datetime(2026, 12, 14, tzinfo=UTC)
        )

    assert execute()["ig_posts"] == "rate_limited" and not calls
    config.apify_monthly_budget_usd = Decimal(19)
    assert execute()["ig_posts"] == "recent=2/500 popular=0/100"
    assert execute()["ig_posts"] == "already_collected"
    assert (
        len(calls) == 6
        and calls[0]["hashtags"] == ["archivefashion"]
        and calls[3]["searchQueries"] == ["#archivefashion"]
    )
    rows = postgres.execute(select(o)).all()
    assert any(
        row.kb_entity_id == item and row.metric_value == Decimal(".5") for row in rows
    )

    assert any(
        row.metric_value == Decimal(".5")
        and row.quality_status == "partial"
        and row.metadata_json["mentions"] == 1
        for row in rows
    )
    assert any(
        row.metric_value is None and row.quality_status == "insufficient"
        for row in rows
    )
    assert "private" not in str([row.metadata_json for row in rows]) + str(
        postgres.execute(select(r)).all()
    )
