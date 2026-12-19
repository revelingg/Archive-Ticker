"""Synthetic scoring fixtures. No provider requests."""

from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Connection, select

from app.models import tables as t
from app.providers.social import Snapshot
from app.providers.trends import Batch, Point, Timeline
from app.repositories.catalog import resolve_context
from app.repositories.collection import finish, persist, persist_social, reserve
from app.schemas.trends import TrendRow
from app.services.score_job import score
from app.services.scoring import DAY, Sample, band, calculate, compare, label, seasonal
from app.services.trends import bucket

END = datetime(2026, 12, 15, tzinfo=UTC)
BASE = "/api/v1"


def sample(age: int, value: float, partial: bool = False) -> Sample:
    return Sample(str(age), END - age * DAY, END, value, partial)


def test_windows() -> None:
    old = [sample(i, 10) for i in range(15, 29)]
    recent = [sample(i, 20) for i in range(1, 15)]
    data = compare(old + recent + [sample(0, 100), sample(29, 100)], END)
    assert data["counts"] == [14, 14] and "0" not in data["input_ids"]
    assert data["change"] == pytest.approx(200 / 3)
    assert compare(old + recent[:6], END)["change"] is None
    assert compare(old[:7] + recent[:7], END)["change"] == data["change"]
    assert compare(old + recent[:-1] + [sample(14, 10000)], END)["current"] == 20
    zero = [sample(i, 0) for i in range(1, 29)]
    assert compare(old + zero[:14], END)["change"] == -200
    assert compare(zero, END)["change"] is None
    partial = compare(old + [sample(i, 20, True) for i in range(1, 15)], END)
    assert partial["quality"] == "partial"
    result = calculate(partial, [partial], 60, [])
    assert result["confidence_score"] == 37.5 and result[
        "acceleration_score"
    ] == pytest.approx(20 / 3)
    assert label(55, None, None) == "rising" and label(45, None, None) == "fading"
    assert label(50, 55, 80) == "peaking" and label(50, 55, 79) == "stable"
    assert [band(i) for i in (None, 29, 30, 70)] == [None, "low", "medium", "high"]


def test_seasonal_gate() -> None:
    pattern = [
        sample(offset + i, 20 if i <= 14 else 10)
        for offset in (0, 364)
        for i in range(1, 31)
    ]
    assert seasonal(pattern, END, 1) is None
    repeat = seasonal([*pattern, sample(395, 10)], END, 1)
    assert repeat and repeat["context"] == "seasonal" and repeat["level_change"] == 0
    unusual = seasonal(pattern[:30] + [sample(i, 15) for i in range(365, 401)], END, 1)
    assert unusual and unusual["context"] == "unusual"


def test_weekly_context_requires_daily_comparison() -> None:
    weekly = seasonal([sample(i, 10) for i in range(7, 407, 7)], END, 7)
    assert weekly and weekly["context"] == "seasonal"
    for days in (0, 28):
        data = compare([sample(i, 10) for i in range(1, days + 1)], END)
        data["season"] = weekly
        result = calculate(data, [data], None, [])
        context = result["component_scores_json"]["search_interest"]["season"]
        assert context == (weekly if days else None)


def test_popularity_requires_five_comparable_levels() -> None:
    data = compare([sample(i, 10) for i in range(1, 29)], END)
    peers = [data, {"level": None}, {"level": 12, "peer_group": ["other"]}]
    peers.extend({"level": n} for n in (1, 2, 3))
    result = calculate(data, peers, 60, [])
    assert result["component_scores_json"]["peer_count"] == 4
    assert result["popularity_score"] is None and result["trend_label"] == "stable"
    result = calculate(data, [*peers, {"level": 11}], 60, [])
    assert result["popularity_score"] == 80 and result["trend_label"] == "peaking"
    assert "popularity_reason" not in result["component_scores_json"]


def test_scored_api(db: Connection, client: TestClient) -> None:
    assert score(db) == 0
    assert client.get(BASE + "/reports/moving-now").json()["cycle_end"] is None
    assert client.get(BASE + "/dashboard/overview").json()["lead"] is None
    now = datetime.now(UTC)
    job = reserve(
        db, "apify_google_trends", "dior-jeans", "ready", Decimal(0), Decimal(1)
    )
    term = job.terms[0]
    timeline = Timeline.model_validate(
        {
            "interestOverTime_timelineData": [
                {"time": 1704153600, "value": [10], "hasData": [True]}
            ],
            "relatedQueries_top": [{"query": "Fixture query"}, {"query": "Only top"}],
            "relatedQueries_rising": [{"query": "fixture query"}],
        }
    )
    points = [
        Point(
            now - i * DAY,
            now - (i - 1) * DAY,
            subject,
            Decimal(10 if i >= 14 else 20),
            "measured",
            1,
            1,
        )
        for subject in (None, term)
        for i in range(30)
    ]
    persist(db, job, Batch("fixture", timeline, [term]), points)
    finish(db, job, Decimal(0), 60, 60)
    db.execute(
        t.keywords.update().where(t.keywords.c.keyword == term).values(monitoring=True)
    )
    social = reserve(
        db, "apify_tiktok", "dior-jeans", "ready", Decimal(0), Decimal(1), kind="tiktok"
    )
    records = [
        {
            "external_id": str(i),
            "published_at": now - age * DAY,
            "text_excerpt": f"fixture {i}",
            "raw_metadata_json": counts,
        }
        for i, (age, counts) in enumerate(
            [
                (10, {"playCount": 100}),
                (1, {"diggCount": 30}),
                (2, {"playCount": 0, "diggCount": 999}),
            ]
        )
    ]
    persist_social(
        db,
        social,
        Snapshot(
            records,
            [
                {
                    "signal_family": "video_attention",
                    "metric_name": "tiktok_plays_sum",
                    "metric_value": 100,
                    "quality_status": "measured",
                    "value_nature": "sampled",
                    "metadata_json": {"capped": True},
                }
            ],
        ),
    )
    finish(db, social, Decimal(0), 1, 1)
    assert score(db) >= 3 and score(db) == 0
    s = t.trend_scores
    assert (
        db.scalar(
            select(s.c.velocity_score).where(
                s.c.keyword_id.is_not(None), s.c.velocity_score.is_not(None)
            )
        )
        is not None
    )
    index = BASE + "/trends"
    path = f"{index}/{job.entity}"
    data = client.get(index + "?limit=1").json()
    row = data["items"][0]
    assert row["entity"]["id"] == str(job.entity)
    assert row["change_14d"] == row["scores"]["change_14d"] == pytest.approx(200 / 3)
    assert (
        row["scores"]["acceleration"] is row["change_7d"] is row["change_30d"] is None
    )
    assert row["contributing_signals"] == ["search_interest"]
    assert row["freshness"]["last_collected_at"]
    cursor = data["page"]["next_cursor"]
    assert (
        client.get(index, params={"cursor": cursor}).json()["items"][0]["scores"][
            "label"
        ]
        == "insufficient_data"
    )
    assert (
        client.get(index, params={"cursor": cursor, "sort": "confidence"}).status_code
        == 400
    )
    assert client.get(index + "?label=rising&signal_family=search_interest").json()[
        "items"
    ] == [row]
    detail = client.get(path).json()
    assert detail["history"] == [detail["current"]] == [row["scores"]]
    assert detail["components"]["video_attention"] is None
    assert detail["current"]["popularity"] is None
    assert detail["components"]["peer_count"] == 1
    assert detail["components"]["popularity_reason"] == "insufficient_peers"
    assert "missing_weeks" in detail["explanation_summary"]
    assert client.get(path + "?period=14d").status_code == 400
    assert (
        client.get(f"{BASE}/entities/{job.entity}").json()["latest_scores"]
        == row["scores"]
    )
    overview = client.get(BASE + "/dashboard/overview").json()
    assert (
        overview["lead"] == row and overview["ticker"] == [] and overview["data_as_of"]
    )
    report = client.get(BASE + "/reports/moving-now").json()
    drivers = report["buy_or_source"][0]["drivers"]
    assert [d["excerpt"] or d["title"] for d in drivers] == [
        "fixture 1",
        "Fixture query",
        "fixture 0",
    ]
    evidence = client.get(path + "/evidence").json()["items"]
    assert len(evidence) == 4 and evidence[-1]["title"] == "Fixture query"
    assert all(
        set(item)
        == {
            "source",
            "title",
            "excerpt",
            "excerpt_withheld",
            "url",
            "published_at",
            "collected_at",
            "match_confidence",
        }
        for item in evidence
    )
    trend = TrendRow.model_validate(row)
    trend.scores.confidence_band = "low"
    assert bucket(trend) == "watch"
    trend.scores.label = "fading"
    assert bucket(trend) == "peaking_or_fading"
    trend.scores.label = "stable"
    assert bucket(trend) is None
    trend.change_7d = 1
    assert bucket(trend) == "watch"
    db.execute(
        t.source_records.update()
        .where(t.source_records.c.external_id == "1")
        .values(source_status="deleted")
    )
    assert len(client.get(path + "/evidence").json()["items"]) == 3
    db.execute(
        t.source_records.update()
        .where(t.source_records.c.external_id == "0")
        .values(excerpt_redacted_at=now)
    )
    redacted = client.get(path + "/evidence?limit=2").json()
    assert (
        redacted["items"][1]["excerpt_withheld"]
        and redacted["items"][1]["excerpt"] is None
    )
    tail = client.get(
        path + "/evidence", params={"cursor": redacted["page"]["next_cursor"]}
    ).json()
    assert [item["title"] for item in tail["items"]] == ["Fixture query"]
    # Older recalculations cannot displace current or affect a prior page cutoff.
    original = dict(
        db.execute(select(s).where(s.c.entity_id == job.entity)).mappings().one()
    )
    for age, velocity in [(31, 30), (14, 40), (14, 45)]:
        prior = {
            **original,
            "id": uuid4(),
            "calculated_at": now - (50 - velocity) * DAY / 24,
            "velocity_score": velocity,
            "time_window_start": original["time_window_start"] - age * DAY,
            "time_window_end": original["time_window_end"] - age * DAY,
        }
        db.execute(s.insert().values(**prior))
    assert score(db) == 1 and score(db) == 0
    updated = client.get(index).json()["items"][0]
    assert updated["change_7d"] == pytest.approx(updated["scores"]["velocity"] - 45)
    assert updated["scores"]["acceleration"] == updated["change_7d"]
    assert updated["change_30d"] == pytest.approx(updated["scores"]["velocity"] - 30)
    assert len(client.get(path).json()["history"]) == 2
    assert len(client.get(path + "?period=90d").json()["history"]) == 3
    assert len(client.get(path + "?period=7d").json()["history"]) == 1
    db.execute(
        t.observations.update()
        .where(
            t.observations.c.entity_id == job.entity,
            t.observations.c.keyword_id.is_(None),
            t.observations.c.signal_family == "search_interest",
        )
        .values(quality_status="stale")
    )
    assert score(db) == 1
    pinned = client.get(index, params={"cursor": cursor}).json()["items"]
    assert len(pinned) == 1 and pinned[0]["entity"]["id"] != str(job.entity)
    stale = client.get(path).json()["current"]
    assert (
        stale["label"] == "insufficient_data"
        and stale["velocity"] is stale["confidence"] is stale["popularity"] is None
    )
    other = uuid4()
    db.execute(
        t.workspaces.insert().values(
            id=other,
            name="Fixture",
            owner_user_id=resolve_context(db).user_id,
            created_at=now,
            updated_at=now,
        )
    )
    db.execute(s.update().where(s.c.entity_id == job.entity).values(workspace_id=other))
    assert client.get(path).json()["current"] is None
    assert client.get(path + "/evidence").json()["items"] == []
    assert client.get(BASE + "/reports/moving-now").json()["buy_or_source"] == []


def test_weekly_fallback() -> None:
    from types import SimpleNamespace
    from typing import Any

    from app.services.scoring import analyze

    def row(age: int, step: int = 7, batch: int = 1, baseline: int = 10) -> Any:
        at = END - age * DAY
        return SimpleNamespace(
            id=age,
            measured_at=at,
            collected_at=END,
            time_window_start=at,
            time_window_end=at + step * DAY,
            quality_status="partial" if age == 1 else "measured",
            signal_family="search_interest",
            metric_name="trends_interest_index",
            metric_value=baseline if age > 14 else 20,
            data_source_id=1,
            metric_unit="index",
            geography=None,
            language=None,
            methodology_version="fixture",
            source_record_id=batch,
        )

    weeks = [row(i) for i in (22, 15, 8, 1)]
    daily = [row(i, 1) for i in range(1, 29)]
    data = analyze(weeks, END)
    result = calculate(data, [], None, [])
    assert data["basis"] == "weekly" and data["step_days"] == 7
    assert result["component_scores_json"]["change_14d"] == pytest.approx(200 / 3)
    assert result["confidence_score"] == pytest.approx(100 * 3.5 / 56)
    mixed = analyze(weeks + daily, END)
    assert mixed["basis"] == "daily"
    assert (
        calculate(mixed, [], None, [])["confidence_score"] > result["confidence_score"]
    )
    assert analyze(weeks + daily[:6], END)["basis"] == "weekly"
    for rows in (
        weeks[:-1],
        weeks[:-1] + [row(2)],
        weeks[:-1] + [row(1, batch=2)],
        [row(i, baseline=0) for i in (22, 15, 8, 1)],
        weeks + [row(i, 1, baseline=0) for i in range(1, 29)],
    ):
        assert analyze(rows, END)["change"] is None


def test_alias_scale() -> None:
    from app.services.metrics import _display_index

    metric = "trends_interest_index"
    assert _display_index(metric, 168, {"components_present": 2}) == 84
    for count in (None, False, 0, -1, "2", 1):
        assert _display_index(metric, 168, {"components_present": count}) is None
    assert _display_index(metric, 70, {}) is None


def test_social_windows() -> None:
    from types import SimpleNamespace
    from typing import Any

    from app.services.scoring import niche

    def weeks(source: int, new: int, size: int = 400) -> list[Any]:
        return [
            SimpleNamespace(
                id=i,
                data_source_id=source,
                signal_family="social_discussion",
                metric_name="niche_share",
                time_window_end=END - (1 + i * 7) * DAY,
                time_window_start=END - (8 + i * 7) * DAY,
                collected_at=END,
                methodology_version="niche-v1",
                quality_status="measured",
                metric_value=(10 if i >= 2 else new) / size,
                warnings_json=[{"tags": ["fixture"], "coverage": True}],
                metadata_json={"sample_size": size, "mentions": 10 if i >= 2 else new},
            )
            for i in range(4)
        ]

    def search(new: int) -> dict[str, Any]:
        return compare([sample(i, 10 if i > 14 else new) for i in range(1, 29)], END)

    for a, b in [(10, 20), (20, 10), (20, 20)]:
        result = calculate(search(a), [], None, [], niche(weeks(1, b, 100), END))
        assert result["trend_label"] == "rising"
        assert result["component_scores_json"]["weights"] == pytest.approx(
            {"search_interest": 0.6, "social_discussion": 0.4}
        )
        assert result["confidence_score"] == 69
    rows = weeks(1, 20)
    validated = niche(rows, END)
    assert validated["percent_change"] == 100
    assert calculate(search(5), [], None, [], validated)["velocity_score"] == 50
    assert calculate(search(10), [], None, [], validated)["confidence_score"] == 100
    assert niche(rows + weeks(2, 5, 100), END)["change"] == 0
    assert niche(weeks(1, 0), END)["change"] == -200
    assert niche(rows[1:], END)["reason"] == "missing_weeks"
    assert niche(rows + weeks(2, 10)[1:], END)["reason"] == "basis_changed"
    rows[0].metadata_json["sample_size"] = 800
    assert niche(rows, END)["platforms"]["1"]["current"] == 40 / 1200
    rows[0].warnings_json[0]["tags"] = ["different"]
    assert niche(rows, END)["reason"] == "basis_changed"
    rows[0].warnings_json = []
    assert niche(rows, END)["reason"] == "unknown_basis"
    rows = weeks(1, 20)
    for r in rows[2:]:
        r.metadata_json["mentions"] = 0
    assert niche(rows, END)["reason"] == "nonpositive_baseline"
    rows[0].metadata_json["sample_size"] = 0
    assert niche(rows, END)["reason"] == "empty_sample"


def test_niche_score(db: Connection, client: TestClient) -> None:
    from app.repositories import niche, scores
    from app.repositories.catalog import Catalog

    now = datetime.now(UTC)
    end = now.replace(hour=0, minute=0, second=0, microsecond=0) - now.weekday() * DAY
    for index, i in enumerate([3, 2, 1, 0, 0]):
        job = reserve(
            db,
            "apify_tiktok",
            "dior-jeans",
            "ready",
            Decimal(0),
            Decimal(1),
            kind="tiktok",
        )
        entity = job.entity
        assert entity
        posts = {
            str(k): {entity: ["fixture"]} if k == 0 or (i < 2 and k == 1) else {}
            for k in range(4)
        }
        if index == 3:
            posts["1"] = {}
        niche.persist(
            db,
            job,
            end - i * 7 * DAY,
            {entity: []},
            {entity},
            posts,
            ["fixture"],
            False,
        )
        if index == 3:
            db.execute(
                t.observations.update()
                .where(t.observations.c.ingestion_run_id == job.run)
                .values(collection_key="fixture-first")
            )
        finish(db, job, Decimal(0))
    context = resolve_context(db)
    repo = Catalog(db, context.workspace_id, context.user_id)
    assert not scores.inputs(repo, now)
    assert score(db) > 0 and score(db) == 0
    row = client.get(BASE + "/trends?signal_family=social_discussion").json()["items"][
        0
    ]
    assert row["scores"]["confidence"] == 25 and row["scores"]["score_version"] == "v1"
    assert (
        row["freshness"]["last_collected_at"] and len(row["contributing_sources"]) == 1
    )
    assert client.get(BASE + "/reports/moving-now").json()["watch"]
    s = t.trend_scores
    original = dict(
        db.execute(select(s).where(s.c.entity_id == entity)).mappings().one()
    )
    db.execute(
        s.insert().values(
            **{
                **original,
                "id": uuid4(),
                "score_version": "v0",
                "time_window_end": original["time_window_end"] - 14 * DAY,
                "time_window_start": original["time_window_start"] - 14 * DAY,
            }
        )
    )
    detail = client.get(f"{BASE}/trends/{entity}").json()
    assert [r["score_version"] for r in detail["history"]] == ["v0", "v1"]
    assert detail["components"]["weights"] == {"social_discussion": 1}
    assert detail["components"]["social_discussion"]["percent_change"] == 100
    assert (
        client.get(BASE + "/trends?signal_family=social_discussion").json()["items"][0][
            "change_7d"
        ]
        is None
    )
