import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.api import router
from app.common.exception import (
    ServiceException,
    http_exception_handler,
    service_exception_handler,
)
from app.database import get_db
from app.models.lab import Lab
from app.models.user import User
from app.utils import jwt

BASE = "/api/lab"


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(
        jwt, "JWT_SECRET_KEY", "isolated-lab-test-key-not-for-production"
    )
    engine = create_engine(f"sqlite:///{tmp_path / 'lab.sqlite'}")
    User.__table__.create(engine)
    Lab.__table__.create(engine)
    with Session(engine) as db:
        for uid, role in [(1, "admin"), (2, "student")]:
            db.add(User(id=uid, username=role, name=role, role=role, password="unused"))
        db.add_all(
            [
                Lab(id=11, name="光学实验室", location="东楼"),
                Lab(id=12, name="材料实验室", location="光学中心"),
                Lab(id=13, name="电子实验室", location="西楼"),
            ]
        )
        db.commit()

    def test_db():
        with Session(engine) as db:
            yield db

    app = FastAPI()
    app.include_router(router)
    app.dependency_overrides[get_db] = test_db
    app.add_exception_handler(ServiceException, service_exception_handler)
    app.add_exception_handler(HTTPException, http_exception_handler)
    try:
        with TestClient(app) as api:
            api.headers["Authorization"] = f"Bearer {jwt.create_access_token(1)}"
            yield api
    finally:
        engine.dispose()


def success(response):
    assert response.status_code == 200
    body = response.json()
    assert body["code"] == 200, body
    return body["data"]


@pytest.mark.parametrize("actor", ["anonymous", "student"])
@pytest.mark.parametrize(
    ("method", "path", "payload"),
    [
        ("POST", "/create", {"name": "新实验室"}),
        ("PUT", "/update/11", {"name": "光学实验室", "capacity": 20}),
        ("DELETE", "/delete/11", None),
    ],
)
def test_lab_writes_require_admin(client, actor, method, path, payload):
    if actor == "anonymous":
        del client.headers["Authorization"]
    else:
        client.headers["Authorization"] = f"Bearer {jwt.create_access_token(2)}"
    response = client.request(method, BASE + path, json=payload)
    assert response.status_code == (401 if actor == "anonymous" else 200)
    assert response.json()["code"] == (401 if actor == "anonymous" else 403)


@pytest.mark.parametrize("path", ["/list?status=1", "/11"])
def test_lab_reads_require_login(client, path):
    del client.headers["Authorization"]
    assert client.get(BASE + path).status_code == 401


@pytest.mark.parametrize("uid", [1, 2], ids=["admin", "student"])
def test_get_lab_by_id(client, uid):
    client.headers["Authorization"] = f"Bearer {jwt.create_access_token(uid)}"
    lab = success(client.get(BASE + "/12"))
    assert (lab["id"], lab["name"], lab["location"], lab["status"]) == (
        12,
        "材料实验室",
        "光学中心",
        1,
    )


def test_unfiltered_lab_list_paginates_across_statuses(client):
    closed = success(
        client.post(BASE + "/create", json={"name": "关闭实验室", "status": 0})
    )
    page = success(client.get(BASE + "/list", params={"page_size": 2}))
    assert page["total"] == 4
    assert [(lab["id"], lab["status"]) for lab in page["list"]] == [
        (closed["id"], 0),
        (13, 1),
    ]


@pytest.mark.parametrize("status", [0, 1], ids=["closed", "open"])
def test_lab_list_filters_status(client, status):
    closed = success(
        client.post(BASE + "/create", json={"name": "关闭实验室", "status": 0})
    )
    client.headers["Authorization"] = f"Bearer {jwt.create_access_token(2)}"
    page = success(client.get(BASE + "/list", params={"status": status}))
    expected = [11, 12, 13] if status else [closed["id"]]
    assert page["total"] == len(expected)
    assert sorted(row["id"] for row in page["list"]) == expected


@pytest.mark.parametrize(
    ("params", "total", "ids"),
    [
        ({}, 3, [13, 12, 11]),
        ({"keywords": "光学"}, 2, [12, 11]),
        ({"keywords": "光学", "page": 2, "page_size": 1}, 2, [11]),
        ({"page": 2}, 3, []),
        ({"keywords": "不存在"}, 0, []),
    ],
)
def test_lab_list(client, params, total, ids):
    page = success(client.get(BASE + "/list", params={"status": 1, **params}))
    assert page["total"] == total
    assert [lab["id"] for lab in page["list"]] == ids


def test_create_and_delete_lab(client):
    created = success(client.post(BASE + "/create", json={"name": "新实验室"}))
    assert created["name"] == "新实验室"
    assert (created["capacity"], created["status"]) == (0, 1)
    assert success(
        client.get(BASE + "/list", params={"keywords": "新实验室", "status": 1})
    ) == {
        "total": 1,
        "list": [created],
    }
    assert success(client.delete(f"{BASE}/delete/{created['id']}")) is None
    remaining = success(client.get(BASE + "/list", params={"status": 1}))
    assert [lab["id"] for lab in remaining["list"]] == [13, 12, 11]


@pytest.mark.parametrize(
    "changes",
    [
        {"name": "光学实验室", "capacity": 20},
        {"capacity": 20, "status": 0},
        {"name": "激光实验室"},
    ],
    ids=["same-name", "omit-name", "rename"],
)
def test_update_lab_by_id(client, changes):
    before = success(client.get(BASE + "/list", params={"status": 1}))["list"]
    target = before[-1]
    updated = success(client.put(f"{BASE}/update/{target['id']}", json=changes))
    assert updated == {**target, **changes}
    assert success(client.get(f"{BASE}/{target['id']}")) == updated
    for lab in before[:-1]:
        assert success(client.get(f"{BASE}/{lab['id']}")) == lab


@pytest.mark.parametrize(
    ("method", "path", "payload", "message"),
    [
        ("GET", "/999", None, "实验室不存在"),
        ("POST", "/create", {"name": "光学实验室"}, "实验室已存在"),
        ("PUT", "/update/11", {"name": "材料实验室"}, "实验室已存在"),
        ("PUT", "/update/999", {"name": "光学实验室"}, "实验室不存在"),
        ("DELETE", "/delete/999", None, "实验室不存在"),
    ],
)
def test_lab_business_errors_leave_data_unchanged(
    client, method, path, payload, message
):
    before = success(client.get(BASE + "/list", params={"status": 1}))
    response = client.request(method, BASE + path, json=payload)
    assert response.status_code == 200
    assert response.json() == {"code": 500, "message": message, "data": None}
    assert success(client.get(BASE + "/list", params={"status": 1})) == before


@pytest.mark.parametrize(
    ("method", "path", "payload"),
    [
        ("GET", "/not-an-id", None),
        ("GET", "/list?status=2", None),
        ("POST", "/create", {}),
        ("PUT", "/update/11", {"status": 2}),
        ("PUT", "/update/not-an-id", {"capacity": 20}),
        ("DELETE", "/delete/not-an-id", None),
    ],
)
def test_lab_rejects_invalid_request(client, method, path, payload):
    assert client.request(method, BASE + path, json=payload).status_code == 422


@pytest.mark.parametrize(
    ("method", "path", "payload"),
    [
        ("PUT", "/update", {"capacity": 20}),
        ("DELETE", "/delete", None),
    ],
)
def test_query_id_cannot_replace_path_id(client, method, path, payload):
    response = client.request(method, BASE + path, params={"lab_id": 11}, json=payload)
    assert response.status_code == 405  # /{lab_id} 匹配这个路径，但仅支持 GET
