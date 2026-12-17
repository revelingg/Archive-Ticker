from datetime import UTC, datetime
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Connection, func, select
from sqlalchemy.exc import OperationalError

from app.api.routes.catalog import connection, current_context
from app.main import app
from app.models import tables as t
from app.repositories.catalog import RequestContext
from app.repositories.seed import OWNER, WORKSPACE, seed, stable_id

BASE = "/api/v1/entities"
NUMBER = stable_id("Number (N)ine")
PROFILE = f"{BASE}/{NUMBER}"


def test_health_and_spec(client: TestClient) -> None:
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "ok", "version": app.version}
    paths = client.get("/api/v1/openapi.json").json()["paths"]
    assert sum(len(v) for v in paths.values()) == 18
    assert "get" in paths["/api/v1/discovery/plans"]
    assert "patch" in paths["/api/v1/discovery/plans/{id}"]
    for route in (
        "trends",
        "trends/{entity_id}",
        "trends/{entity_id}/evidence",
        "dashboard/overview",
        "reports/moving-now",
        "kb/entities/{id}",
        "kb/entities/{id}/relationships",
    ):
        assert "get" in paths["/api/v1/" + route]


def test_simulated_outage() -> None:
    def outage() -> None:
        raise OperationalError("fixture", {}, Exception("private diagnostic"))

    app.dependency_overrides[connection] = outage
    try:
        with TestClient(app) as test:
            response = test.get("/api/v1/health")
            assert response.status_code == 503
            error = response.json()["error"]
            assert error["details"] == [{"component": "database"}]
            assert error["code"] == "unavailable" and error["request_id"].startswith(
                "req_"
            )
            assert "private" not in response.text
    finally:
        app.dependency_overrides.clear()


def test_repeat_seed(client: TestClient, db: Connection) -> None:
    def ids() -> list[set[object]]:
        return [
            set(db.scalars(select(table.c.id)))
            for table in (
                t.users,
                t.workspaces,
                t.workspace_members,
                t.entities,
                t.entity_aliases,
                t.keywords,
            )
        ]

    before = ids()
    assert list(map(len, before)) == [1, 1, 1, 105, 57, 0]
    assert client.patch(PROFILE, json={"monitoring": False}).status_code == 200
    seed(db)
    assert ids() == before
    item = client.get(PROFILE).json()
    assert item["monitoring"] is False and item["origin"] == "seed"
    assert {
        a["alias"] for a in item["aliases"] if a["verification_status"] == "verified"
    } == {"N(N)", "Number Nine"}


@pytest.mark.parametrize(
    "query,name",
    [("slp", "Saint Laurent"), ("raf simmons", "Raf Simons"), ("ysl", "Saint Laurent")],
)
def test_seed_search(client: TestClient, query: str, name: str) -> None:
    rows = client.get(BASE, params={"q": query}).json()["items"]
    assert [row["id"] for row in rows] == [str(stable_id(name))]


def test_lifecycle(client: TestClient) -> None:
    payload = {
        "canonical_name": "Fixture collection",
        "entity_type": "collection",
        "parent_entity_id": str(NUMBER),
        "aliases": ["Fixture alternate"],
        "keywords": [{"keyword": "Test phrase"}],
    }
    response = client.post(BASE, json=payload)
    assert response.status_code == 201
    item = response.json()
    assert set(item) == {
        "id",
        "canonical_name",
        "slug",
        "entity_type",
        "category",
        "origin",
        "parent",
        "status",
        "monitoring",
        "description",
        "aliases",
        "relationships",
        "children",
        "keywords",
        "latest_scores",
        "freshness",
    }
    assert (
        item["parent"]["id"] == str(NUMBER)
        and item["monitoring"]
        and item["origin"] == "manual"
    )
    assert item["latest_scores"] is None and item["relationships"] == []
    assert item["freshness"] == dict.fromkeys(
        ["last_collected_at", "expected_cadence_hours", "is_stale"]
    )
    assert item["keywords"][0]["language"] == "en"
    assert client.get(PROFILE).json()["children"][0]["id"] == item["id"]
    path = f"{BASE}/{item['id']}"
    assert client.get(path).json() == item
    alias = client.post(path + "/aliases", json={"alias": "Second"})
    assert alias.status_code == 201 and alias.json()["alias"] == "Second"
    keyword = client.post(
        path + "/keywords", json={"keyword": "French", "language": "fr"}
    )
    assert keyword.status_code == 201 and keyword.json()["language"] == "fr"
    reused = client.post(PROFILE + "/keywords", json={"keyword": "TEST phrase"})
    assert (
        reused.status_code == 201 and reused.json()["id"] == item["keywords"][0]["id"]
    )
    assert (
        client.post(PROFILE + "/keywords", json={"keyword": "test phrase"}).status_code
        == 409
    )
    changed = client.patch(
        path,
        json={
            "category": "Fixture",
            "status": "archived",
            "canonical_name": "New",
            "monitoring": False,
        },
    )
    assert changed.status_code == 200 and changed.json()["canonical_name"] == "New"
    rows = client.get(
        BASE
        + f"?entity_type=designer&entity_type=collection&origin=manual&status=archived&monitoring=false&parent_id={NUMBER}&q=second"
    ).json()["items"]
    assert [r["id"] for r in rows] == [item["id"]]
    assert client.patch(path, json={"parent_entity_id": None}).json()["parent"] is None
    assert client.patch(path, json={"parent_entity_id": item["id"]}).status_code == 422


@pytest.mark.parametrize(
    "sort", ["canonical_name", "-canonical_name", "created_at", "-created_at"]
)
def test_keysets(client: TestClient, sort: str) -> None:
    params = {"sort": sort, "limit": "7"}
    rows = []
    for _ in range(15):
        result = client.get(BASE, params=params).json()
        rows.extend(result["items"])
        cursor = result["page"]["next_cursor"]
        if not cursor:
            break
        params["cursor"] = cursor
    assert cursor is None and len(rows) == len({row["id"] for row in rows}) == 105
    if sort.endswith("created_at"):
        assert [row["id"] for row in rows] == sorted(row["id"] for row in rows)
    else:
        assert (
            rows
            == client.get(BASE, params={"sort": sort, "limit": 200}).json()["items"]
        )
    assert client.get(BASE, params={**params, "q": "different"}).status_code == 400
    assert (
        client.get(
            BASE,
            params={
                **params,
                "sort": sort.lstrip("-") if sort.startswith("-") else "-" + sort,
            },
        ).status_code
        == 400
    )


def test_errors_and_rollback(client: TestClient, db: Connection) -> None:
    for query in [
        "sort=bogus",
        "cursor=bad",
        "limit=201",
        "monitoring=maybe",
        "parent_id=bad",
    ]:
        response = client.get(BASE + "?" + query)
        assert (
            response.status_code == 400
            and response.json()["error"]["code"] == "bad_request"
        )
    for path, data in [
        (BASE, {}),
        (PROFILE + "/aliases", {"alias": " "}),
        (PROFILE + "/keywords", {"keyword": "x", "language": "!"}),
    ]:
        response = client.post(path, json=data)
        assert response.status_code == 422 and response.json()["error"]["details"]
    for changes in [{"monitoring": None}, {"workspace_id": str(WORKSPACE)}, {}]:
        assert client.patch(PROFILE, json=changes).status_code == 422
    payload = {"entity_type": "designer", "canonical_name": "Fixture"}
    for value in ["number   NINE", "n(n)", "Number (N)INE"]:
        response = client.post(BASE, json={**payload, "canonical_name": value})
        assert response.status_code == 409
        assert response.json()["error"]["details"][0]["matches"] == [str(NUMBER)]
    assert (
        client.post(
            BASE, json={**payload, "canonical_name": "Comme des Garc\u0327ons"}
        ).status_code
        == 409
    )
    assert client.post(BASE, json={**payload, "aliases": ["N(N)"]}).status_code == 409
    assert (
        client.patch(PROFILE, json={"canonical_name": "Undercover"}).status_code == 409
    )
    assert (
        client.post(PROFILE + "/aliases", json={"alias": "Undercover"}).status_code
        == 409
    )
    assert (
        client.post(
            BASE,
            json={
                **payload,
                "aliases": ["Fixture alias"],
                "keywords": [{"keyword": "one"}, {"keyword": "ONE"}],
            },
        ).status_code
        == 409
    )
    assert client.get(BASE + "?q=fixture").json()["items"] == []
    assert db.scalar(select(func.count()).select_from(t.keywords)) == 0


def test_workspace_isolation(client: TestClient, db: Connection) -> None:
    # Deliberately inconsistent fixture links must never expose the other workspace.
    other, hidden, keyword = uuid4(), uuid4(), uuid4()
    now = datetime.now(UTC)
    db.execute(
        t.workspaces.insert().values(
            id=other,
            name="Fixture",
            owner_user_id=OWNER,
            created_at=now,
            updated_at=now,
        )
    )
    db.execute(
        t.entities.insert().values(
            id=hidden,
            workspace_id=other,
            canonical_name="Undercover",
            slug="undercover",
            parent_entity_id=NUMBER,
            entity_type="designer",
            status="active",
            monitoring=True,
            origin="manual",
            created_at=now,
            updated_at=now,
        )
    )
    db.execute(
        t.entity_aliases.insert().values(
            id=uuid4(),
            entity_id=hidden,
            alias="Hidden",
            normalized_alias="hidden",
            verification_status="verified",
        )
    )
    db.execute(
        t.keywords.insert().values(
            id=keyword,
            workspace_id=other,
            keyword="Private",
            normalized_keyword="private",
            language="en",
            status="active",
            monitoring=True,
            discovery_method="manual",
            created_at=now,
            updated_at=now,
        )
    )
    db.execute(
        t.keyword_entity_links.insert().values(
            id=uuid4(),
            entity_id=NUMBER,
            keyword_id=keyword,
            relationship_type="manual",
            confidence=1,
        )
    )
    db.execute(
        t.entity_relationships.insert().values(
            id=uuid4(),
            workspace_id=WORKSPACE,
            source_entity_id=NUMBER,
            target_entity_id=hidden,
            relationship_type="fixture",
            confidence=1,
        )
    )

    def assert_inaccessible(local: str, foreign: UUID) -> None:
        path = f"{BASE}/{foreign}"
        assert client.get(path).status_code == 404
        assert client.patch(path, json={"monitoring": False}).status_code == 404
        assert client.post(path + "/aliases", json={"alias": "New"}).status_code == 404
        assert (
            client.post(path + "/keywords", json={"keyword": "New"}).status_code == 404
        )
        assert (
            client.patch(local, json={"parent_entity_id": str(foreign)}).status_code
            == 404
        )
        assert (
            client.post(
                BASE,
                json={
                    "canonical_name": "New",
                    "entity_type": "collection",
                    "parent_entity_id": str(foreign),
                },
            ).status_code
            == 404
        )

    assert_inaccessible(PROFILE, hidden)
    detail = client.get(PROFILE).json()
    assert detail["children"] == detail["relationships"] == detail["keywords"] == []
    assert detail["parent"] is None
    assert len(client.get(BASE + "?limit=200").json()["items"]) == 105
    assert len(client.get(BASE + "?q=Undercover").json()["items"]) == 1
    assert client.get(BASE + "?q=Hidden").json()["items"] == []
    assert db.scalar(select(t.entities.c.monitoring).where(t.entities.c.id == hidden))
    assert db.scalar(select(func.count()).select_from(t.keywords)) == 1
    assert db.scalar(select(func.count()).select_from(t.entity_aliases)) == 58
    assert (
        client.post(PROFILE + "/aliases", json={"alias": "Hidden"}).status_code == 201
    )
    assert client.post(PROFILE + "/keywords", json={"keyword": "Private"}).json()[
        "id"
    ] != str(keyword)

    default_before = client.get(PROFILE).json()
    app.dependency_overrides[current_context] = lambda: RequestContext(OWNER, other)
    path = f"{BASE}/{hidden}"
    assert_inaccessible(path, NUMBER)
    assert [item["id"] for item in client.get(BASE).json()["items"]] == [str(hidden)]
    assert client.get(BASE + "?q=Number").json()["items"] == []
    detail = client.get(path).json()
    assert detail["parent"] is None
    assert detail["children"] == detail["relationships"] == detail["keywords"] == []
    assert client.patch(path, json={"monitoring": False}).status_code == 200
    assert (
        client.post(path + "/aliases", json={"alias": "Number Nine"}).status_code == 201
    )
    assert client.post(path + "/keywords", json={"keyword": "Private"}).json()[
        "id"
    ] == str(keyword)
    assert (
        client.post(
            BASE, json={"canonical_name": "Prada", "entity_type": "designer"}
        ).status_code
        == 201
    )
    del app.dependency_overrides[current_context]
    assert client.get(PROFILE).json() == default_before
    assert len(client.get(BASE + "?limit=200").json()["items"]) == 105


def test_inactive_owner(client: TestClient, db: Connection) -> None:
    db.execute(t.users.update().where(t.users.c.id == OWNER).values(is_active=False))
    assert client.get(BASE).status_code == 503


def test_visible_relationships(client: TestClient, db: Connection) -> None:
    other = stable_id("Undercover")
    db.execute(
        t.entity_relationships.insert().values(
            id=uuid4(),
            workspace_id=WORKSPACE,
            source_entity_id=NUMBER,
            target_entity_id=other,
            relationship_type="fixture",
            confidence=0.75,
        )
    )
    edge = client.get(PROFILE).json()["relationships"][0]
    assert edge["direction"] == "outgoing" and edge["other"]["id"] == str(other)
    assert edge["confidence"] == 0.75 and edge["type"] == "fixture"
    reverse = client.get(f"{BASE}/{other}").json()["relationships"][0]
    assert reverse["direction"] == "incoming" and reverse["other"]["id"] == str(NUMBER)


def test_unexpected_error_is_generic() -> None:
    def failure() -> None:
        raise RuntimeError("fixture diagnostic")

    app.dependency_overrides[connection] = failure
    try:
        with TestClient(app, raise_server_exceptions=False) as test:
            response = test.get(BASE)
            assert response.status_code == 500
            assert response.json()["error"]["code"] == "internal_error"
            assert "diagnostic" not in response.text
    finally:
        app.dependency_overrides.clear()
