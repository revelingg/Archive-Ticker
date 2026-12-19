"""Synthetic __fixture data only. No Actor or credential is needed."""

import json
import sys
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from pathlib import Path
from uuid import uuid4

import httpx
import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import Connection, func, select

from app import worker
from app.models import tables as t
from app.providers.apify import Client, Options
from app.providers.trends import Batch, Csv, Timeline, Trends
from app.repositories.collection import Job, finish, monitored, reserve
from app.repositories.seed import seed, stable_id
from app.services.collection import collect

SOURCE = "apify_google_trends"
TARGET = "dior-jeans"
D = Decimal
o, r = t.observations, t.ingestion_runs
URL = f"/api/v1/entities/{stable_id('Dior Jeans')}/observations"
TOKEN = "synthetic-fixture-secret"


class FixtureEngine:
    def __init__(self, db: Connection):
        self.db = db

    @contextmanager
    def begin(self) -> Iterator[Connection]:
        with self.db.begin_nested():
            yield self.db


@pytest.fixture
def options(monkeypatch: pytest.MonkeyPatch) -> Options:
    for name in Options.model_fields:
        monkeypatch.delenv(name.upper(), raising=False)
    return Options(
        _env_file=None,  # type: ignore[call-arg]
        apify_live=True,
        apify_api_token=SecretStr(TOKEN),
        apify_margin_usd=D(".1"),
        apify_price_per_item_usd=D(".5"),
    )


@pytest.mark.parametrize(
    "backfill,window",
    [
        (True, {"customTimeRange": "2024-02-29 2025-05-31"}),
        (False, {"timeRange": "today 1-m"}),
    ],
)
def test_trends_window(
    monkeypatch: pytest.MonkeyPatch,
    options: Options,
    backfill: bool,
    window: dict[str, str],
) -> None:
    monkeypatch.setattr("app.providers.trends._utc_today", lambda: date(2025, 5, 31))

    def run(self: Client, actor: str, inputs: dict) -> tuple[str, dict, Decimal]:
        assert inputs == {
            "searchTerms": ["Fixture"],
            "isMultiple": True,
            "maxItems": 1,
            "geo": "US",
            **window,
        }
        rows = [
            {
                "time": int(datetime(2025, 5, day, tzinfo=UTC).timestamp()),
                "value": [12],
                "hasData": [True],
            }
            for day in (4, 11)
        ]
        return "fixture", {"interestOverTime_timelineData": rows}, D("0")

    monkeypatch.setattr(Client, "run", run)
    adapter = Trends(Client(options))
    points = adapter.normalize(adapter.collect(["Fixture"], backfill))
    assert len(points) == 4
    assert all(point.end - point.start == timedelta(days=7) for point in points)


@pytest.fixture
def delivery(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    monkeypatch.setattr("app.providers.trends._utc_today", lambda: date(2024, 1, 3))
    runs = ["fixtureA"]

    def run(self: Client, actor: str, inputs: dict) -> tuple[str, dict, Decimal]:
        assert inputs["geo"] == "US" and inputs["maxItems"] == 1
        assert inputs["isMultiple"] is True
        assert inputs["searchTerms"] == ["Dior Jeans, Dior Denim, Dior Denim Jeans"]
        assert (inputs.get("timeRange"), inputs.get("customTimeRange")) in (
            (None, "2022-10-03 2024-01-03"),
            ("today 1-m", None),
        )
        data = {
            "interestOverTime_timelineData": [
                {
                    "time": 1704067200,
                    "value": [0, 3, 0],
                    "hasData": [True, False, True],
                    "isPartial": True,
                },
                {"time": 1704153600, "value": [2, 4, 0], "hasData": [True, True, True]},
                {
                    "time": 1704240000,
                    "value": [10, 20, 30],
                    "hasData": [True, True, True],
                },
            ],
            "relatedQueries_top": [{"query": "Fixture Denim"}],
            "relatedQueries_rising": [{"query": "fixture denim"}],
        }
        self.cost = D(".1")
        return runs[0], data, self.cost

    monkeypatch.setattr(Client, "run", run)
    return runs


def test_slice_and_gates(
    db: Connection,
    client: TestClient,
    options: Options,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    seed(db)
    assert set(monitored(db)) == {TARGET, "saint-laurent"}
    assert db.scalar(
        select(t.entities.c.parent_entity_id).where(t.entities.c.slug == TARGET)
    ) == stable_id("Dior")
    assert [
        (s["name"], s["health"]) for s in client.get("/api/v1/sources").json()["items"]
    ] == [
        ("apify_google_trends", "never_run"),
        ("apify_instagram", "never_run"),
        ("apify_tiktok", "never_run"),
        ("trends_csv", "pending_approval"),
    ]
    options.apify_live = False

    def reject(*args: object, **kwargs: object) -> None:
        pytest.fail("unexpected network")

    monkeypatch.setattr(httpx.Client, "send", reject)
    tx = FixtureEngine(db).begin
    assert collect(tx, options, SOURCE, TARGET) == "skipped: live_disabled"
    assert collect(tx, options, SOURCE, "dior") == "skipped: not_monitored"
    assert collect(tx, options, "trends_csv", TARGET) == "skipped: disabled"
    with pytest.raises(PermissionError):
        Client(options).run("fixture", {})
    with pytest.raises(PermissionError):
        Csv(None).collect([], False)
    assert set(db.scalars(select(r.c.status))) == {"skipped"}


def test_cli_dry_run(
    db: Connection,
    options: Options,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture,
) -> None:
    options.apify_live = False
    monkeypatch.setattr(worker, "Options", lambda: options)
    monkeypatch.setattr(worker, "engine", lambda: FixtureEngine(db))
    monkeypatch.setattr(
        sys,
        "argv",
        ["app.worker", "collect", "--source", SOURCE, "--entity", TARGET, "--dry-run"],
    )
    assert worker.main() == 0
    assert "dry-run: 3 terms, backfill, live_disabled" in capsys.readouterr().out
    assert not db.scalar(select(func.count()).select_from(r))


def test_budget(db: Connection, client: TestClient) -> None:
    def admit(slug: str, price: str) -> Job:
        return reserve(db, SOURCE, slug, "ready", D(price), D(1))

    first = admit(TARGET, "0.6")
    assert first.reason is None
    assert admit("saint-laurent", "0.41").reason == "rate_limited"
    assert client.get("/api/v1/sources").json()["items"][0]["health"] == "rate_limited"
    second = admit("saint-laurent", "0.4")
    assert second.reason is None
    finish(db, first, None, error="collection_failed")
    finish(db, second, D(".1"))
    assert admit(TARGET, "0.31").reason == "rate_limited"
    assert admit(TARGET, "0.3").reason is None


def test_collection(
    db: Connection, client: TestClient, options: Options, delivery: list[str]
) -> None:
    tx = FixtureEngine(db).begin
    assert collect(tx, options, SOURCE, TARGET) == "succeeded: 12 observations"
    assert collect(tx, options, SOURCE, TARGET) == "succeeded: 0 observations"
    discovery = t.keyword_discoveries.c
    assert db.execute(select(discovery.status, discovery.evidence_count)).one() == (
        "pending",
        1,
    )
    assert db.scalar(select(func.count()).select_from(t.discovery_evidence)) == 1
    assert client.get("/api/v1/sources").json()["items"][0]["health"] == "healthy"
    params = {"from": "2024-01-01T00:00:00Z", "to": "2024-01-04T00:00:00Z"}

    def series() -> list:
        return client.get(URL, params=params).json()["series"]

    result = series()
    assert len(result) == 1
    assert [(p["value"], p["quality_status"]) for p in result[0]["points"]] == [
        (None, "insufficient"),
        (6, "partial"),
        (60, "measured"),
    ]
    assert [p["display_index"] for p in result[0]["points"]] == [None, 3, 20]
    assert db.scalar(select(o.c.metadata_json).where(o.c.metric_value == 6)) == {
        "components_present": 2,
        "components_total": 3,
    }
    delivery[0] = "fixtureB"
    assert collect(tx, options, SOURCE, TARGET) == "succeeded: 12 observations"
    assert db.scalar(select(discovery.evidence_count)) == 2
    assert len(series()) == 2
    params["to"] = "2024-01-03T00:00:00Z"
    assert len(series()[0]["points"]) == 2
    params["geography"] = "GB"
    assert series() == []
    assert client.get(f"/api/v1/entities/{uuid4()}/observations").status_code == 404


def test_selection(
    db: Connection, client: TestClient, options: Options, delivery: list[str]
) -> None:
    assert collect(FixtureEngine(db).begin, options, SOURCE, TARGET).startswith(
        "succeeded"
    )
    base = dict(db.execute(select(o).where(o.c.metric_value == 60)).mappings().one())
    stamp = datetime.now(UTC) + timedelta(hours=1)
    for i in [1, 2, 3]:
        new = {
            **base,
            "id": uuid4(),
            "collection_key": str(i),
            "collected_at": stamp + timedelta(minutes=i),
            "metric_value": i,
        }
        if i == 1:
            new.update(
                supersedes_id=base["id"],
                revision=1,
                collection_key=base["collection_key"],
            )
        if i == 3:
            new.update(keyword_id=db.scalar(select(t.keywords.c.id)))
        db.execute(o.insert().values(**new))
    data = client.get(
        URL, params={"from": "2024-01-03T00:00:00Z", "to": "2024-01-04T00:00:00Z"}
    ).json()
    assert [p["value"] for p in data["series"][0]["points"]] == [2]


def test_secret(
    db: Connection,
    options: Options,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    def fail(*args: object) -> None:
        raise RuntimeError(TOKEN)

    monkeypatch.setattr(Client, "run", fail)
    assert (
        collect(FixtureEngine(db).begin, options, SOURCE, TARGET)
        == "failed: collection_failed"
    )
    assert TOKEN not in repr(options) + caplog.text + repr(db.execute(select(r)).all())


def test_csv(tmp_path: Path) -> None:
    path = tmp_path / "synthetic__fixture.csv"
    path.write_text("Time,Sample\n2024-01-01T00:00:00Z,4\n2024-01-01T04:00:00Z,8\n")
    adapter = Csv(path, True)
    batch = adapter.collect(["Sample"], False)
    assert [p.value for p in adapter.normalize(batch)] == [6, 6]
    assert adapter.collect(["Sample"], False).group == batch.group
    path.write_text("Time,Sample\n2024-01-01,0\n2024-02-01,7\n")
    assert adapter.normalize(adapter.collect(["Sample"], False))[0].end.day == 1


def test_comma_rejected(db: Connection, options: Options, delivery: list[str]) -> None:
    db.execute(
        t.entities.update()
        .where(t.entities.c.slug == TARGET)
        .values(canonical_name="A, B")
    )
    assert (
        collect(FixtureEngine(db).begin, options, SOURCE, TARGET)
        == "skipped: comma_in_term"
    )
    with pytest.raises(ValueError, match="comma_in_term"):
        Trends(Client(options)).collect(["A, B"], True)


@pytest.mark.parametrize("poll_timeout", [True, False])
def test_timeout_abort(
    options: Options, monkeypatch: pytest.MonkeyPatch, poll_timeout: bool
) -> None:
    calls = []

    def send(
        self: httpx.Client, request: httpx.Request, **kwargs: object
    ) -> httpx.Response:
        calls.append((request.method, request.url.path))
        if request.url.path.endswith("/abort"):
            raise httpx.ConnectError("fixture abort failed")
        if poll_timeout and request.method == "GET":
            raise httpx.ReadTimeout("fixture poll timeout")
        return httpx.Response(
            200, json={"data": {"id": "fixture", "status": "RUNNING"}}, request=request
        )

    monkeypatch.setattr(httpx.Client, "send", send)
    monkeypatch.setattr("app.providers.apify.time.sleep", lambda _: None)
    client = Client(options)
    with pytest.raises(TimeoutError, match="Actor timeout"):
        client.run("fixture", {})
    assert calls[-1] == ("POST", "/v2/actor-runs/fixture/abort")
    assert len(calls) == (3 if poll_timeout else 62)
    assert client.cost is None


def test_transport(
    options: Options, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    requests = []

    def send(
        self: httpx.Client, request: httpx.Request, **kwargs: object
    ) -> httpx.Response:
        requests.append(request)
        assert TOKEN not in str(request.url)
        assert request.headers["Authorization"] == "Bearer " + TOKEN
        payload: object
        if request.method == "POST":
            assert request.url.params["maxItems"] == "1"
            assert D(request.url.params["maxTotalChargeUsd"]) == D(".6")
            assert json.loads(request.content) == {"geo": "US"}
            payload = {"data": {"id": "fixture", "status": "RUNNING"}}
        elif "actor-runs" in request.url.path:
            payload = {
                "data": {
                    "status": "SUCCEEDED",
                    "usageTotalUsd": ".02",
                    "pricingInfo": PRICING,
                    "chargedEventCounts": {"result": 1},
                    "defaultDatasetId": "dataset",
                }
            }
        else:
            payload = [{"sample": True}]
        return httpx.Response(200, json=payload, request=request)

    monkeypatch.setattr(httpx.Client, "send", send)
    monkeypatch.setattr("app.providers.apify.time.sleep", lambda _: None)
    assert Client(options).run("fixture", {"geo": "US"}) == (
        "fixture",
        {"sample": True},
        D(".02"),
    )
    assert len(requests) == 4 and TOKEN not in caplog.text


PRICING = {
    "pricingModel": "PAY_PER_EVENT",
    "pricingPerEvent": {
        "actorChargeEvents": {
            "result": {"eventPriceUsd": 0.006, "isPrimaryEvent": True},
            "apify-actor-start": {"eventPriceUsd": 0.00005, "isOneTimeEvent": True},
        }
    },
}


@pytest.mark.parametrize(
    "case,expected",
    [
        ("final", ".00605"),
        ("lag", None),
        ("error", None),
        ("earlier", ".009"),
        ("events", ".00705"),
        ("pricing", ".00605"),
    ],
)
def test_settlement(
    db: Connection,
    options: Options,
    monkeypatch: pytest.MonkeyPatch,
    case: str,
    expected: str | None,
) -> None:
    paths: list[str] = []

    def send(
        self: httpx.Client, request: httpx.Request, **kwargs: object
    ) -> httpx.Response:
        paths.append(request.url.path)
        payload: object
        if request.method == "POST":
            payload = {"data": {"id": "fixture", "status": "RUNNING"}}
        elif len(paths) == 2:
            payload = {
                "data": {
                    "status": "SUCCEEDED",
                    "defaultDatasetId": "fixture",
                    "usageTotalUsd": 0.009 if case == "earlier" else 0.00005,
                }
            }
        elif "datasets" in request.url.path:
            payload = [
                {
                    "interestOverTime_timelineData": [
                        {"time": 1704067200, "value": [1, 2, 3], "hasData": [True] * 3}
                    ]
                }
            ]
        elif case == "error":
            return httpx.Response(503, request=request)
        else:
            counts = {"result": int(case != "lag"), "apify-actor-start": 1}
            payload = {
                "data": {
                    "status": "SUCCEEDED",
                    "pricingInfo": PRICING,
                    "usageTotalUsd": 0.00605 if case == "final" else 0.00005,
                    "chargedEventCounts": counts,
                    "accountedChargedEventCounts": counts,
                    "eventUsage": {
                        "apify-actor-start": {"eventTotalUsd": 0.00005},
                        "result": {
                            "eventTotalUsd": {"events": 0.007, "final": 0.006}.get(
                                case, 0
                            )
                        },
                    },
                }
            }
        return httpx.Response(200, json=payload, request=request)

    monkeypatch.setattr(httpx.Client, "send", send)
    monkeypatch.setattr("app.providers.apify.time.sleep", lambda _: None)
    assert collect(FixtureEngine(db).begin, options, SOURCE, TARGET).startswith(
        "succeeded"
    )
    assert paths[1:] == [
        "/v2/actor-runs/fixture",
        "/v2/datasets/fixture/items",
        "/v2/actor-runs/fixture",
    ]
    row = db.execute(select(r)).one()
    assert row.status == "succeeded"
    assert row.cost_estimate == D(expected or ".6")
    assert row.request_json["reserved"] is (expected is None)


def test_scope_and_freshness(
    db: Connection, client: TestClient, options: Options, delivery: list[str]
) -> None:
    assert collect(FixtureEngine(db).begin, options, SOURCE, TARGET).startswith(
        "succeeded"
    )
    recent = datetime.now(UTC) - timedelta(days=20)
    db.execute(r.update().values(started_at=recent, finished_at=recent))
    assert client.get("/api/v1/sources").json()["items"][0]["health"] == "healthy"
    old = datetime.now(UTC) - timedelta(days=22)
    db.execute(r.update().values(started_at=old, finished_at=old))
    assert client.get("/api/v1/sources").json()["items"][0]["health"] == "delayed"
    other = uuid4()
    db.execute(
        t.workspaces.insert().values(
            id=other,
            name="fixture",
            owner_user_id=stable_id("owner"),
            created_at=old,
            updated_at=old,
        )
    )
    db.execute(o.update().values(workspace_id=other))
    db.execute(r.update().values(workspace_id=other))
    assert client.get("/api/v1/sources").json()["items"][0]["last_run"] is None
    assert client.get(URL, params={"from": "2024-01-01T00:00:00Z"}).json() == {
        "series": []
    }
    assert (
        client.get(
            URL, params={"from": "2024-01-01T00:00:00Z", "to": "2023-01-01T00:00:00Z"}
        ).status_code
        == 400
    )


def test_month_boundary(db: Connection) -> None:
    first = reserve(db, SOURCE, TARGET, "ready", D(".9"), D(1))
    finish(db, first, None, error="collection_failed")
    old = datetime.now(UTC) - timedelta(days=40)
    db.execute(r.update().values(started_at=old, finished_at=old))
    assert reserve(db, SOURCE, TARGET, "ready", D(".2"), D(1)).reason == "rate_limited"
    db.execute(
        r.update().where(r.c.id == first.run).values(request_json={"reserved": False})
    )
    assert reserve(db, SOURCE, TARGET, "ready", D(".2"), D(1)).reason is None


@pytest.mark.postgres
def test_admission_lock(postgres: Connection) -> None:
    seed(postgres)
    assert reserve(postgres, SOURCE, TARGET, "ready", D(".6"), D(1)).reason is None
    with postgres.engine.begin() as contender:
        assert contender.scalar(select(func.pg_try_advisory_xact_lock(731302))) is False


def test_conflicting_replay(
    db: Connection,
    options: Options,
    delivery: list[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    tx = FixtureEngine(db).begin
    assert collect(tx, options, SOURCE, TARGET).startswith("succeeded")
    original = Trends.collect

    def changed(self: Trends, terms: list[str], backfill: bool) -> Batch:
        batch = original(self, terms, backfill)
        batch.data.interestOverTime_timelineData[-1].value[0] = 99
        return batch

    monkeypatch.setattr(Trends, "collect", changed)
    assert collect(tx, options, SOURCE, TARGET) == "failed: delivery_conflict"
    assert db.scalar(select(func.count()).select_from(o)) == 12
    assert db.scalar(select(r.c.cost_estimate).where(r.c.status == "failed")) == D(".1")


def test_numeric_partial_and_order(options: Options) -> None:
    timeline = Timeline.model_validate(
        {
            "interestOverTime_timelineData": [
                {
                    "time": 1704672000,
                    "value": [80],
                    "hasData": [True],
                    "isPartial": True,
                },
                {"time": 1704067200, "value": [45], "hasData": [True]},
            ]
        }
    )
    points = Trends(Client(options)).normalize(Batch("group", timeline, ["Sample"]))
    assert [p.quality for p in points] == ["measured", "measured", "partial", "partial"]
    assert points[0].end == points[2].start
    assert points[0].end - points[0].start == timedelta(days=7)


def test_prior_seed(empty_db: Connection, tmp_path: Path) -> None:
    from app.repositories.seed import CATALOG_PATH

    prior = tmp_path / "catalog__fixture.json"
    prior.write_bytes(CATALOG_PATH.read_bytes())
    seed(empty_db, prior)
    empty_db.execute(t.entities.update().values(monitoring=True))
    seed(empty_db)
    assert set(monitored(empty_db)) == {TARGET, "saint-laurent"}
    empty_db.execute(
        t.entities.update().where(t.entities.c.slug == "dior").values(monitoring=True)
    )
    seed(empty_db)
    assert "dior" in monitored(empty_db)


@pytest.fixture
def social_options(options: Options) -> Options:
    for kind in ("ig_posts", "ig_details", "tiktok"):
        for setting in ("price_per_item", "margin", "start_fee"):
            setattr(options, f"apify_{kind}_{setting}_usd", D(".001"))
    return options


@pytest.fixture
def social_http(monkeypatch: pytest.MonkeyPatch) -> list[dict]:
    calls: list[dict] = []
    dropped = {
        field: "DROP_FIXTURE"
        for field in (
            "ownerUsername",
            "ownerFullName",
            "ownerId",
            "authorMeta",
            "username",
            "userId",
            "taggedUsers",
            "mentions",
            "detailedMentions",
            "latestComments",
            "firstComment",
            "musicMeta",
            "webVideoUrl",
            "mediaUrls",
        )
    }
    text = "safe @DROP_FIXTURE https://DROP_FIXTURE.invalid u/DROP_FIXTURE"
    item = {
        **dropped,
        "id": "post1",
        "shortCode": "safeCode",
        "caption": text,
        "text": text,
        "timestamp": "2026-01-02T00:00:00Z",
        "likesCount": 0,
        "commentsCount": -1,
        "playCount": 7,
        "diggCount": 4,
        "shareCount": 2,
        "commentCount": 1,
        "collectCount": 0,
    }

    def send(
        self: httpx.Client, request: httpx.Request, **kwargs: object
    ) -> httpx.Response:
        if request.url.host != "api.apify.com":
            return original(self, request)
        path = request.url.path
        if request.method == "POST":
            calls.append(json.loads(request.content))
            if "tiktok" in path:
                assert D(request.url.params["maxTotalChargeUsd"]) == D(".50")
            return httpx.Response(
                200,
                request=request,
                json={
                    "data": {
                        "id": f"fixture{len(calls)}",
                        "status": "SUCCEEDED",
                        "defaultDatasetId": "fixture",
                    }
                },
            )
        if path.endswith("/items"):
            last = calls[-1]
            rows = [item]
            if "hashtags" in last:
                rows.extend([item, {**item, "id": "post2", "likesCount": -1}])
            if "directUrls" in last:
                rows = [{"postsCount": 0}]
            if "searchQueries" in last:
                rows.extend([{"isAd": True}, {"isSponsored": True}])
            return httpx.Response(200, request=request, json=rows)
        return httpx.Response(
            200,
            request=request,
            json={
                "data": {
                    "pricingInfo": PRICING,
                    "chargedEventCounts": {"result": 3},
                    "usageTotalUsd": 0.019,
                }
            },
        )

    original = httpx.Client.send
    monkeypatch.setattr(httpx.Client, "send", send)
    return calls


def test_social_snapshots(
    db: Connection, client: TestClient, social_options: Options, social_http: list[dict]
) -> None:
    from app.repositories.collection import redact

    seed(db)
    tx = FixtureEngine(db).begin
    records = t.source_records
    for attempt in range(2):
        for source in ("apify_instagram", "apify_tiktok"):
            assert collect(tx, social_options, source, TARGET).startswith("succeeded")
        rows = db.execute(select(records)).all()
        assert len(rows) == 3
        assert {row.canonical_url for row in rows} == {
            None,
            "https://www.instagram.com/p/safeCode/",
        }
        if not attempt:
            assert all(row.text_excerpt == "safe" for row in rows)
            before = {row.id: row.collected_at for row in rows}
            assert redact(db, deleted=rows[0].id) == 1
            assert redact(db, deleted=rows[0].id) == 0
        else:
            assert before == {row.id: row.collected_at for row in rows}
            assert [x.text_excerpt for x in rows if x.source_status == "deleted"] == [
                None
            ]
    assert social_http == 2 * [
        {"hashtags": ["diorjeans"], "resultsType": "posts", "resultsLimit": 20},
        {
            "directUrls": ["https://www.instagram.com/explore/tags/diorjeans/"],
            "resultsType": "details",
            "resultsLimit": 3,
        },
        {
            "searchQueries": ["Dior Jeans"],
            "searchSection": "/video",
            "resultsPerPage": 20,
        },
    ]
    saved = str([db.execute(select(table)).all() for table in (records, o, r)])
    for bad in (
        "DROP_FIXTURE",
        "ownerUsername",
        "authorMeta",
        "latestComments",
        "taggedUsers",
        "mentions",
        "userId",
        "musicMeta",
        "mediaUrls",
        TOKEN,
    ):
        assert bad not in saved
    runs = db.execute(select(r)).all()
    assert len(runs) == 6 and all(
        x.cost_estimate == D(".019")
        and x.request_json["provider_run_id"]
        and not x.request_json["reserved"]
        for x in runs
    )
    points = db.execute(select(o)).all()
    assert len(points) == 20
    assert all(
        p.measured_at == p.collected_at and p.collection_key == str(p.ingestion_run_id)
        for p in points
    )
    assert {p.metric_name: p.metric_value for p in points} == {
        "instagram_posts_count": 2,
        "instagram_likes_sum": 0,
        "instagram_comments_sum": None,
        "instagram_hashtag_posts_total": None,
        "tiktok_videos_count": 1,
        "tiktok_plays_sum": 7,
        "tiktok_likes_sum": 4,
        "tiktok_comments_sum": 1,
        "tiktok_shares_sum": 2,
        "tiktok_saves_sum": 0,
    }
    likes = next(p for p in points if p.metric_name == "instagram_likes_sum")
    assert (
        likes.quality_status == "partial"
        and likes.metadata_json["components_present"] == 1
        and likes.metadata_json["sample_size"] == 2
    )
    assert all(p.quality_status == "unknown" for p in points if p.metric_value is None)
    series = client.get(URL).json()["series"]
    assert len(series) == 10 and all(
        len(s["points"]) == 2 and s["window_seconds"] is None for s in series
    )
    assert {
        s["name"]
        for s in client.get("/api/v1/sources").json()["items"]
        if s["health"] == "healthy"
    } == {"apify_instagram", "apify_tiktok"}


def test_social_budget(
    db: Connection, social_options: Options, social_http: list[dict]
) -> None:
    tx = FixtureEngine(db).begin
    social_options.apify_monthly_budget_usd = D(".499")
    assert (
        collect(tx, social_options, "apify_tiktok", TARGET) == "skipped: rate_limited"
    )
    social_options.apify_tiktok_start_fee_usd = D("0")
    assert social_options.ceiling("tiktok") is None
    social_options.apify_ig_posts_price_per_item_usd = D("0")
    assert "pricing_required" in collect(
        tx, social_options, "apify_instagram", TARGET, True
    )
    assert db.scalar(select(func.count()).select_from(r)) == 1
    social_options.apify_ig_posts_price_per_item_usd = D("1")
    assert (
        collect(tx, social_options, "apify_instagram", TARGET)
        == "skipped: rate_limited; succeeded: 1 observations"
    )
    assert len(social_http) == 1 and "directUrls" in social_http[0]
    assert (
        db.scalar(select(func.count()).select_from(r).where(r.c.status == "skipped"))
        == 2
    )


def test_empty_and_missing(social_options: Options) -> None:
    from app.providers.social import Social, excerpt

    adapter = Social(Client(social_options, "ig_details"))
    batches: list[list[dict]] = [[], [{}], [{"postsCount": 0}]]
    for batch in batches:
        point = adapter.normalize(batch).metrics[0]
        assert (
            point["metric_value"] is None
            and point["quality_status"] == "unknown"
            and point["value_nature"] == "raw"
        )
    assert adapter.normalize([{"postsCount": 45}]).metrics[0]["metric_value"] == 45
    assert excerpt("a" * 300) == "a" * 280


@pytest.mark.parametrize(
    "mode", ["offline", "missing", "success", "lag", "race", "failed"]
)
def test_reconcile(
    db: Connection, options: Options, mode: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    from app.repositories.collection import launched
    from app.services.collection import reconcile

    tx = FixtureEngine(db).begin
    job = reserve(db, SOURCE, TARGET, "ready", D(".6"), D("1"))
    if mode != "missing":
        launched(db, job, "fixture")
    assert reconcile(tx, options) == 0
    db.execute(r.update().values(started_at=datetime.now(UTC) - timedelta(hours=1)))

    def send(
        self: httpx.Client, request: httpx.Request, **kwargs: object
    ) -> httpx.Response:
        assert request.method == "GET" and request.url.path in (
            "/v2/actor-runs/fixture",
            "/v2/datasets/fixture",
        )
        if mode == "offline":
            raise httpx.ConnectError("fixture")
        if mode == "race" and "actor-runs" in request.url.path:
            finish(db, job, D(".2"))
        return httpx.Response(
            200,
            request=request,
            json={
                "data": {
                    "status": "FAILED" if mode == "failed" else "SUCCEEDED",
                    "pricingInfo": PRICING,
                    "defaultDatasetId": "fixture",
                    "itemCount": 1,
                    "chargedEventCounts": {"result": 0 if mode == "lag" else 1},
                }
            },
        )

    monkeypatch.setattr(httpx.Client, "send", send)
    assert reconcile(tx, options) == int(mode != "race")
    assert reconcile(tx, options) == 0
    row = db.execute(select(r)).one()
    assert row.status == (
        "failed" if mode in ("offline", "missing", "failed") else "succeeded"
    )
    assert row.cost_estimate == D(
        {"race": ".2", "success": ".00605", "failed": ".00605"}.get(mode, ".6")
    )
    assert row.request_json["reserved"] is (mode in ("lag", "offline", "missing"))
    assert db.scalar(select(func.count()).select_from(o)) == 0


@pytest.mark.parametrize(
    "mode", ["success", "failed", "lag", "missing", "offline", "dataset", "race"]
)
def test_deferred_cost(
    db: Connection, options: Options, mode: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    from app.repositories.collection import launched, settle_cost

    tx = FixtureEngine(db).begin
    job = reserve(db, "apify_tiktok", TARGET, "ready", D(".5"), D("1"), kind="tiktok")
    if mode != "missing":
        launched(db, job, "fixture")
    error = "collection_failed" if mode == "failed" else None
    finish(db, job, None, seen=0 if error else 40, error=error)
    assert (
        reserve(db, SOURCE, TARGET, "ready", D(".6"), D("1"), dry=True).reason
        == "rate_limited"
    )
    calls = []

    def send(
        self: httpx.Client, request: httpx.Request, **kwargs: object
    ) -> httpx.Response:
        assert not db.in_nested_transaction()
        assert mode != "missing" and request.method == "GET"
        calls.append(request.url.path)
        if mode == "offline" or (mode == "dataset" and "datasets" in request.url.path):
            raise httpx.ConnectError("fixture")
        if request.url.path == "/v2/datasets/fixture":
            return httpx.Response(
                200, request=request, json={"data": {"itemCount": 20}}
            )
        assert request.url.path == "/v2/actor-runs/fixture"
        if mode == "race":
            assert settle_cost(db, job.workspace, job.run, "fixture", D(".09")) == 1
        events = {
            "result": {"eventPriceUsd": ".003"},
            "apify-actor-start": {"eventPriceUsd": ".015"},
        }
        return httpx.Response(
            200,
            request=request,
            json={
                "data": {
                    "status": "FAILED" if error else "SUCCEEDED",
                    "defaultDatasetId": "fixture",
                    "pricingInfo": {"pricingPerEvent": {"actorChargeEvents": events}},
                    "chargedEventCounts": {
                        "result": 19 if mode == "lag" else 20,
                        "apify-actor-start": 1,
                    },
                }
            },
        )

    monkeypatch.setattr(httpx.Client, "send", send)
    if mode == "lag":
        assert worker.reconcile(tx, options) == 0
        assert db.scalar(select(r.c.warnings_json)) == []
    old = datetime.now(UTC) - timedelta(hours=25)
    db.execute(
        r.update().values(started_at=old, finished_at=old, warnings_json=["existing"])
    )
    assert worker.reconcile(tx, options) == int(mode in ("success", "failed", "lag"))
    before = len(calls)
    assert worker.reconcile(tx, options) == 0
    row = db.execute(select(r)).one()
    assert row.status == ("failed" if error else "succeeded")
    assert row.error_summary == error
    assert row.warnings_json == (
        ["existing", "settlement_pending"] if mode == "lag" else ["existing"]
    )
    if mode in ("success", "failed", "race"):
        assert len(calls) == before == 2
        assert row.cost_estimate == D(".09" if mode == "race" else ".075")
        assert row.request_json["reserved"] is False
        assert reserve(db, SOURCE, TARGET, "ready", D(".6"), D("1")).reason is None
    else:
        assert row.cost_estimate == D(".5") and row.request_json["reserved"]


def test_social_retention_and_scope(
    db: Connection,
    social_options: Options,
    social_http: list[dict],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from app.repositories.collection import redact

    tx = FixtureEngine(db).begin
    cfg = t.entity_social_settings
    db.execute(
        cfg.update()
        .where(cfg.c.entity_id == stable_id("Dior Jeans"))
        .values(search_query="Fixture query")
    )
    seed(db)
    assert collect(tx, social_options, "apify_tiktok", TARGET).startswith("succeeded")
    assert social_http[0]["searchQueries"] == ["Fixture query"]
    assert (
        collect(tx, social_options, "apify_instagram", TARGET).count("succeeded") == 2
    )
    records = t.source_records
    now = datetime.now(UTC)
    cutoff = now - timedelta(days=90)
    other = uuid4()
    db.execute(
        t.workspaces.insert().values(
            id=other,
            name="fixture",
            owner_user_id=stable_id("owner"),
            created_at=now,
            updated_at=now,
        )
    )
    db.execute(records.update().values(collected_at=cutoff))
    db.execute(
        records.update()
        .where(records.c.external_id == "post2")
        .values(workspace_id=other)
    )
    assert redact(db, now=now - timedelta(seconds=1)) == 0
    assert redact(db, now=now) == 2
    assert redact(db, now=now) == 0
    assert (
        db.scalar(select(records.c.text_excerpt).where(records.c.workspace_id == other))
        == "safe"
    )
    assert all(
        row.title is None and row.text_excerpt is None and row.excerpt_redacted_at
        for row in db.execute(select(records).where(records.c.workspace_id != other))
    )
    monkeypatch.setattr(worker, "engine", lambda: FixtureEngine(db))
    monkeypatch.setattr(worker, "Options", lambda: social_options)
    for cmd in ("redact", "reconcile"):
        monkeypatch.setattr(sys, "argv", ["app.worker", cmd])
        assert worker.main() == 0


def test_social_failure_and_cap(
    db: Connection, social_options: Options, monkeypatch: pytest.MonkeyPatch
) -> None:
    def send(
        self: httpx.Client, request: httpx.Request, **kwargs: object
    ) -> httpx.Response:
        raise httpx.ConnectError(TOKEN)

    monkeypatch.setattr(httpx.Client, "send", send)
    tx = FixtureEngine(db).begin
    social_options.apify_monthly_budget_usd = D(".50")
    assert (
        collect(tx, social_options, "apify_tiktok", TARGET)
        == "failed: collection_failed"
    )
    row = db.execute(select(r)).one()
    assert (
        row.cost_estimate == D(".50")
        and row.request_json["reserved"]
        and TOKEN not in str(row)
    )
    assert (
        collect(tx, social_options, "apify_tiktok", TARGET) == "skipped: rate_limited"
    )


@pytest.mark.parametrize(
    "cadence,days", [("biweekly", 14), ("weekly", 7), ("daily", 1)]
)
def test_schedule(
    db: Connection,
    monkeypatch: pytest.MonkeyPatch,
    options: Options,
    cadence: str,
    days: int,
) -> None:
    from importlib import import_module

    scheduler = import_module("apscheduler.schedulers.blocking").BlockingScheduler
    jobs: list = []
    monkeypatch.setattr(scheduler, "start", lambda self: jobs.extend(self.get_jobs()))
    monkeypatch.setattr(worker, "engine", lambda: FixtureEngine(db))
    monkeypatch.setattr(worker, "Options", lambda: options)
    monkeypatch.setattr(sys, "argv", ["app.worker", "schedule"])
    assert options.social_schedule == "biweekly"
    assert worker.main() == 0 and not jobs
    options.worker_schedule_enabled = True
    options.social_schedule = Options.model_validate(
        {"social_schedule": cadence}
    ).social_schedule
    assert worker.main() == 0
    cycle, expiry = jobs
    assert cycle.func is worker.collection_cycle
    assert expiry.func is worker.expire
    anchor = datetime(1970, 1, 5, 4, tzinfo=UTC)
    monday = anchor + timedelta(weeks=3000)
    assert expiry.trigger.get_next_fire_time(None, monday) == monday + timedelta(
        hours=22
    )
    assert cycle.trigger.start_date == anchor
    expected = monday + timedelta(days=days)
    assert cycle.trigger.get_next_fire_time(monday, monday) == expected
    assert (
        cycle.trigger.get_next_fire_time(None, expected - timedelta(hours=1))
        == expected
    )
    for source in (SOURCE, *worker.SOURCES):
        assert (
            db.scalar(
                select(t.data_sources.c.expected_cadence_hours).where(
                    t.data_sources.c.name == source
                )
            )
            == days * 24
        )


def test_collection_cycle(
    db: Connection, monkeypatch: pytest.MonkeyPatch, options: Options
) -> None:
    steps: list[tuple[str, str]] = []
    targets = [TARGET, "dior"]
    monkeypatch.setattr(worker, "engine", lambda: FixtureEngine(db))
    monkeypatch.setattr(
        worker, "reconcile", lambda *args: steps.append(("reconcile", ""))
    )
    monkeypatch.setattr(worker, "monitored", lambda db: targets)
    monkeypatch.setattr(
        worker, "scheduled", lambda *args: steps.append((args[2], args[3]))
    )
    monkeypatch.setattr(worker, "score", lambda db: steps.append(("score", "")))
    worker.collection_cycle(options)
    assert steps == [
        ("reconcile", ""),
        *((SOURCE, target) for target in targets),
        *(
            (source, target)
            for source in worker.SOURCES
            for target in targets
            if worker.radar(db, target).social
        ),
        ("score", ""),
    ]


def test_reseed_social_defaults(db: Connection) -> None:
    cfg = t.entity_social_settings
    sources = t.data_sources
    legacy = sources.c.name == "apify_reddit"
    assert db.scalar(select(sources.c.id).where(legacy)) is None
    template = dict(
        db.execute(select(sources).where(sources.c.name == "apify_tiktok"))
        .mappings()
        .one()
    )
    template.update(id=uuid4(), name="apify_reddit", enabled=True)
    db.execute(sources.insert().values(**template))

    target = cfg.c.entity_id == stable_id("Comme des Gar\u00e7ons")
    tag = select(cfg.c.instagram_hashtag).where(target)
    assert db.scalar(tag) == "commedesgarcons"
    db.execute(
        cfg.update().where(target).values(instagram_hashtag="commedesgar\u00e7ons")
    )
    seed(db)
    assert db.scalar(tag) == "commedesgarcons"
    db.execute(cfg.update().where(target).values(instagram_hashtag="customtag"))
    seed(db)
    assert db.scalar(tag) == "customtag"
    assert db.scalar(select(sources.c.enabled).where(legacy)) is False


def test_scheduled_radar(
    db: Connection, options: Options, monkeypatch: pytest.MonkeyPatch
) -> None:
    from app.repositories.plans import decide, p, save
    from app.repositories.seed import WORKSPACE
    from app.schemas.plans import Choice

    seed_id = stable_id("Dior Jeans")
    cfg = t.entity_social_settings
    assert list(worker.radar(db, TARGET).trends) == [
        "Dior Jeans",
        "Dior Denim",
        "Dior Denim Jeans",
    ]

    def choice(term: str, gated: bool = False) -> Choice:
        return Choice(
            query=term,
            family="name",
            tier="radar",
            requires_evidence=gated,
            claim_ids=[],
            tenures=[],
        )

    terms = [f"Fixture {i}" for i in range(6)]
    save(
        db,
        WORKSPACE,
        seed_id,
        [*map(choice, terms), choice("Dior Denim", True), choice("Fixture 0")],
        "fixture",
        "test",
    )
    plan = worker.radar(db, TARGET)
    assert len(plan.instagram["fixture0"]) == 2
    assert plan.tiktok == plan.trends
    db.execute(cfg.delete().where(cfg.c.entity_id == seed_id))
    assert not worker.radar(db, TARGET).social
    monkeypatch.setattr(worker, "engine", lambda: FixtureEngine(db))
    monkeypatch.setattr(worker, "monitored", lambda db: [TARGET])
    monkeypatch.setattr(worker, "run_score", lambda: None)
    calls: list[list[str]] = []
    mode = "empty"

    def run(self: Client, actor: str, inputs: dict) -> tuple[str, dict, Decimal]:
        group = inputs["searchTerms"][0].split(", ")
        calls.append(group)
        self.cost = D(".1")
        if mode == "fail":
            raise ValueError("fixture failure")
        values = [7 if term == terms[0] and mode == "hit" else 0 for term in group]
        return (
            str(uuid4()),
            {
                "interestOverTime_timelineData": [
                    {
                        "time": 1704067200,
                        "value": values,
                        "hasData": [True] * len(group),
                    }
                ]
            },
            self.cost,
        )

    monkeypatch.setattr(Client, "run", run)
    options.apify_monthly_budget_usd = D(".60")

    def streak() -> int:
        return int(
            db.execute(
                select(p.c.empty_cycles).where(p.c.query == terms[0]).limit(1)
            ).scalar_one()
        )

    worker.collection_cycle(options)
    assert calls == [terms[:5]] and streak() == 0
    assert db.scalar(select(func.count()).select_from(o)) == 6
    links = [m["plan_ids"] for m in db.scalars(select(o.c.metadata_json))]
    assert plan.trends[terms[0]] in links and max(map(len, links)) == 6
    options.apify_monthly_budget_usd = D("10")
    worker.collection_cycle(options)
    assert calls[1:] == [terms[:5], terms[5:]] and streak() == 1
    mode = "fail"
    worker.collection_cycle(options)
    assert streak() == 1
    mode = "hit"
    worker.collection_cycle(options)
    assert streak() == 0
    mode = "empty"
    worker.collection_cycle(options)
    assert (
        db.scalar(
            select(func.count())
            .select_from(p)
            .where(p.c.retirement_reason == "empty_cycles")
        )
        == 5
    )
    for uid in db.scalars(select(p.c.id).where(p.c.query == terms[0])).all():
        decide(db, WORKSPACE, uid, "retired")
    worker.record_cycle(db, plan, set(), set(), 1)
    assert streak() == 1
    assert list(worker.radar(db, TARGET).trends) == ["Dior Jeans", "Dior Denim Jeans"]


def test_radar_social(
    db: Connection, social_options: Options, social_http: list[dict]
) -> None:
    from app.repositories.plans import save
    from app.repositories.seed import WORKSPACE
    from app.schemas.plans import Choice

    choices = [
        Choice(
            query=term,
            family="name",
            tier="radar",
            requires_evidence=False,
            claim_ids=[],
            tenures=[],
        )
        for term in ("Fixture Denim", "FixtureDenim")
    ]
    save(db, WORKSPACE, stable_id("Dior Jeans"), choices, "fixture", "test")
    cycle = worker.Cycle(worker.radar(db, TARGET))
    ids = cycle.plan.instagram["fixturedenim"]
    social_options.apify_monthly_budget_usd = D("10")
    for source in worker.SOURCES:
        worker.scheduled(FixtureEngine(db).begin, social_options, source, TARGET, cycle)
    assert len(social_http) == 4
    assert social_http[0]["hashtags"] == ["fixturedenim"]
    assert [row["searchQueries"][0] for row in social_http[2:]] == [
        c.query for c in choices
    ]
    assert set(ids) == cycle.seen and not cycle.failed
    assert any(m["plan_ids"] == ids for m in db.scalars(select(o.c.metadata_json)))
    assert all(req["plan_inputs"] for req in db.scalars(select(r.c.request_json)))
