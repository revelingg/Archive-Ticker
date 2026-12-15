"""Synthetic __fixture data only. No Actor or credential is needed."""

import json
import sys
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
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


@pytest.fixture
def delivery(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    runs = ["fixtureA"]

    def run(self: Client, actor: str, inputs: dict) -> tuple[str, dict, Decimal]:
        assert inputs["geo"] == "US" and inputs["maxItems"] == 1
        assert inputs["isMultiple"] is True
        assert inputs["searchTerms"] == ["Dior Jeans, Dior Denim, Dior Denim Jeans"]
        assert inputs["timeRange"] in ("today 5-y", "today 3-m")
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
    assert [s["health"] for s in client.get("/api/v1/sources").json()["items"]] == [
        "never_run",
        "pending_approval",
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
    old = datetime.now(UTC) - timedelta(days=3)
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
