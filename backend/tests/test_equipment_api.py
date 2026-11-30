import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session

from app.api import router
from app.common.exception import (
    ServiceException,
    http_exception_handler,
    service_exception_handler,
)
from app.database import Base, get_db
from app.models.equipment import Equipment
from app.models.lab import Lab
from app.models.user import User
from app.utils import jwt

BASE = "/api/equipment"


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(
        jwt, "JWT_SECRET_KEY", "isolated-equipment-test-key-not-for-production"
    )
    engine = create_engine(f"sqlite:///{tmp_path / 'equipment.sqlite'}")

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(connection, _):
        connection.execute("PRAGMA foreign_keys=ON")

    Base.metadata.create_all(engine)
    with Session(engine) as db:
        for uid, role in [(1, "admin"), (2, "student")]:
            db.add(User(id=uid, username=role, name=role, role=role, password="unused"))
        db.add_all([Lab(id=11, name="光学室"), Lab(id=12, name="电子室")])
        db.add_all(
            [
                Equipment(id=21, lab_id=11, name="光学仪 A"),
                Equipment(id=22, lab_id=12, name="光学仪 B"),
                Equipment(id=23, lab_id=11, name="支架"),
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
        ("POST", "/create", {"lab_id": 11, "name": "设备"}),
        ("PUT", "/update/21", {"quantity": 5}),
        ("DELETE", "/delete/21", None),
    ],
)
def test_equipment_writes_require_admin(client, actor, method, path, payload):
    if actor == "anonymous":
        del client.headers["Authorization"]
    else:
        client.headers["Authorization"] = f"Bearer {jwt.create_access_token(2)}"
    response = client.request(method, BASE + path, json=payload)
    assert response.status_code == (401 if actor == "anonymous" else 200)
    assert response.json()["code"] == (401 if actor == "anonymous" else 403)


def test_equipment_list_requires_login(client):
    del client.headers["Authorization"]
    assert client.get(BASE + "/list").status_code == 401


def test_student_can_list_equipment(client):
    client.headers["Authorization"] = f"Bearer {jwt.create_access_token(2)}"
    page = success(client.get(BASE + "/list", params={"lab_id": 12}))
    assert [item["id"] for item in page["list"]] == [22]


@pytest.mark.parametrize(
    ("params", "total", "ids"),
    [
        ({}, 3, [23, 22, 21]),
        ({"keywords": "光学仪"}, 2, [22, 21]),
        ({"lab_id": 11}, 2, [23, 21]),
        ({"lab_id": 11, "keywords": "光学仪"}, 1, [21]),
        ({"keywords": "光学仪", "page": 2, "page_size": 1}, 2, [21]),
        ({"page": 2}, 3, []),
        ({"keywords": "无匹配"}, 0, []),
    ],
)
def test_equipment_list(client, params, total, ids):
    page = success(client.get(BASE + "/list", params=params))
    assert page["total"] == total
    assert [item["id"] for item in page["list"]] == ids
    names = {21: "光学室", 22: "电子室", 23: "光学室"}
    assert [item["lab_name"] for item in page["list"]] == [names[i] for i in ids]


def test_create_and_delete_equipment(client):
    payload = {"lab_id": 12, "name": "示波器"}
    created = success(client.post(BASE + "/create", json=payload))
    assert (created["name"], created["lab_id"], created["lab_name"]) == (
        "示波器",
        12,
        "电子室",
    )
    assert (created["quantity"], created["status"]) == (1, 1)
    assert success(client.get(BASE + "/list", params={"keywords": "示波器"})) == {
        "list": [created],
        "total": 1,
    }
    assert success(client.delete(f"{BASE}/delete/{created['id']}")) is None
    assert [row["id"] for row in success(client.get(BASE + "/list"))["list"]] == [
        23,
        22,
        21,
    ]


def test_update_moves_equipment_and_returns_lab_name(client):
    before = success(client.get(BASE + "/list"))["list"]
    changes = {"lab_id": 12, "quantity": 3, "status": 0}
    updated = success(client.put(BASE + "/update/21", json=changes))
    expected = {**before[-1], **changes, "lab_name": "电子室"}
    assert success(client.get(BASE + "/list"))["list"] == [*before[:-1], expected]
    assert updated == expected


@pytest.mark.parametrize(
    ("method", "path", "payload", "message"),
    [
        ("POST", "/create", {"lab_id": 11, "name": "支架"}, "实验室设备已存在"),
        (
            "POST",
            "/create",
            {"lab_id": 999, "name": "示波器"},
            "为不存在的实验室添加设备",
        ),
        ("PUT", "/update/21", {"name": "支架"}, "同一个实验室不能存在同名的设备"),
        ("PUT", "/update/21", {"lab_id": 999}, "实验室不存在"),
        ("PUT", "/update/999", {"quantity": 2}, "实验室设备不存在"),
        ("DELETE", "/delete/999", None, "实验室设备不存在"),
    ],
)
def test_business_errors_leave_equipment_unchanged(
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
        ("POST", "/create", {"name": "显微镜"}),
        ("POST", "/create", {"lab_id": 11}),
        ("PUT", "/update/21", {"status": 2}),
        ("DELETE", "/delete/not-an-id", None),
    ],
)
def test_invalid_request(client, method, path, payload):
    assert client.request(method, BASE + path, json=payload).status_code == 422
