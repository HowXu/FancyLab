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
        ("GET", "/list", None),
        ("POST", "/create", {"name": "新实验室"}),
        ("PUT", "/update/11", {"name": "光学实验室", "capacity": 20}),
        ("DELETE", "/delete/11", None),
    ],
)
def test_lab_requires_admin(client, actor, method, path, payload):
    if actor == "anonymous":
        del client.headers["Authorization"]
    else:
        client.headers["Authorization"] = f"Bearer {jwt.create_access_token(2)}"
    response = client.request(method, BASE + path, json=payload)
    assert response.status_code == (401 if actor == "anonymous" else 200)
    assert response.json()["code"] == (401 if actor == "anonymous" else 403)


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
    page = success(client.get(BASE + "/list", params=params))
    assert page["total"] == total
    assert [lab["id"] for lab in page["list"]] == ids


def test_create_and_delete_lab(client):
    created = success(client.post(BASE + "/create", json={"name": "新实验室"}))
    assert created["name"] == "新实验室"
    assert (created["capacity"], created["status"]) == (0, 1)
    assert success(client.get(BASE + "/list", params={"keywords": "新实验室"})) == {
        "total": 1,
        "list": [created],
    }
    assert success(client.delete(f"{BASE}/delete/{created['id']}")) is None
    remaining = success(client.get(BASE + "/list"))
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
    before = success(client.get(BASE + "/list"))["list"]
    target = before[-1]
    updated = success(client.put(f"{BASE}/update/{target['id']}", json=changes))
    assert updated == {**target, **changes}
    assert success(client.get(BASE + "/list"))["list"] == [*before[:-1], updated]


@pytest.mark.parametrize(
    ("method", "path", "payload", "message"),
    [
        ("POST", "/create", {"name": "光学实验室"}, "实验室已存在"),
        ("PUT", "/update/11", {"name": "材料实验室"}, "实验室已存在"),
        ("PUT", "/update/999", {"name": "光学实验室"}, "实验室不存在"),
        ("DELETE", "/delete/999", None, "实验室不存在"),
    ],
)
def test_lab_business_errors_leave_data_unchanged(
    client, method, path, payload, message
):
    before = success(client.get(BASE + "/list"))
    response = client.request(method, BASE + path, json=payload)
    assert response.status_code == 200
    assert response.json() == {"code": 500, "message": message, "data": None}
    assert success(client.get(BASE + "/list")) == before


@pytest.mark.parametrize(
    ("method", "path", "payload"),
    [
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
    assert response.status_code == 404
