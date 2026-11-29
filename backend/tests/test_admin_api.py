import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.api import admin, auth
from app.common.exception import (
    ServiceException,
    http_exception_handler,
    service_exception_handler,
)
from app.database import get_db
from app.models.user import User
from app.utils import jwt
from app.utils.password import hash_password

LIST_URL = "/api/admin/list"
TEST_PASSWORD = "test-only-password"


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(
        jwt, "JWT_SECRET_KEY", "isolated-admin-test-key-not-for-production"
    )
    engine = create_engine(f"sqlite:///{tmp_path / 'users.sqlite'}")
    User.__table__.create(engine)
    password = hash_password(TEST_PASSWORD)
    with Session(engine) as db:
        for username, name, role in [
            ("manager", "管理员", "admin"),
            ("lab-alice", "爱丽丝", "student"),
            ("bob", "Lab 助理", "student"),
            ("carol", "卡萝", "student"),
        ]:
            db.add(User(username=username, name=name, role=role, password=password))
        db.commit()

    def test_db():
        with Session(engine) as db:
            yield db

    app = FastAPI()
    app.include_router(auth.router, prefix="/api")
    app.include_router(admin.router, prefix="/api")
    app.dependency_overrides[get_db] = test_db
    app.add_exception_handler(ServiceException, service_exception_handler)
    app.add_exception_handler(HTTPException, http_exception_handler)
    try:
        with TestClient(app) as api:
            yield api
    finally:
        engine.dispose()


def login(client, username):
    response = client.post(
        "/api/auth/login", json={"username": username, "password": TEST_PASSWORD}
    )
    assert response.status_code == 200 and response.json()["code"] == 200
    return {"Authorization": f"Bearer {response.json()['data']['token']}"}


def test_list_requires_login(client):
    response = client.get(LIST_URL)
    assert response.status_code == 401
    assert response.json()["data"] is None


def test_student_cannot_list_users(client):
    response = client.get(LIST_URL, headers=login(client, "bob"))
    assert response.status_code == 200  # ServiceException 通过业务码表示无权限
    assert response.json() == {"code": 403, "message": "无权限访问", "data": None}


@pytest.mark.parametrize(
    ("params", "total", "usernames"),
    [
        ({}, 4, ["carol", "bob", "lab-alice", "manager"]),
        ({"keywords": "lab"}, 2, ["bob", "lab-alice"]),
        ({"keywords": "lab", "page_size": 1, "page": 2}, 2, ["lab-alice"]),
        ({"keywords": "lab", "page_size": 1, "page": 3}, 2, []),
        ({"keywords": "not-found"}, 0, []),
    ],
    ids=[
        "default-list",
        "username-or-name",
        "second-page",
        "past-last-page",
        "no-matches",
    ],
)
def test_admin_list(client, params, total, usernames):
    response = client.get(LIST_URL, params=params, headers=login(client, "manager"))
    assert response.status_code == 200
    body = response.json()
    assert body["code"] == 200
    page = body["data"]
    assert isinstance(page, dict), "列表应返回含 list 和 total 的对象，而不是 null"
    assert page["total"] == total
    assert [row["username"] for row in page["list"]] == usernames
    assert all("password" not in row for row in page["list"])


NEW_URL = "/api/admin/new"
NEW_USER = {"username": "new-student", "password": TEST_PASSWORD, "name": "新学生"}
UPDATE = {"name": "新昵称", "role": "admin", "status": 0}


def success(response):
    assert response.status_code == 200
    body = response.json()
    assert body["code"] == 200, body
    return body["data"]


def find_users(client, headers, username):
    return success(
        client.get(LIST_URL, headers=headers, params={"keywords": username})
    )["list"]


def test_admin_create_update_delete(client):
    headers = login(client, "manager")
    created = success(client.post(NEW_URL, headers=headers, json=NEW_USER))
    assert created["username"] == NEW_USER["username"]
    assert created["name"] == NEW_USER["name"]
    assert (created["role"], created["status"]) == ("student", 1)
    assert "password" not in created
    login(client, NEW_USER["username"])  # 创建时存入的密码能通过真实登录校验
    uid = created["id"]

    updated = success(
        client.put(f"/api/admin/update/{uid}", headers=headers, json=UPDATE)
    )
    assert updated == {**created, **UPDATE}
    assert find_users(client, headers, NEW_USER["username"]) == [updated]

    assert success(client.delete(f"/api/admin/delete/{uid}", headers=headers)) is None
    assert find_users(client, headers, NEW_USER["username"]) == []


def test_create_with_only_required_fields(client):
    headers = login(client, "manager")
    body = {"username": "minimal", "password": TEST_PASSWORD}
    created = success(client.post(NEW_URL, headers=headers, json=body))
    assert created["username"] == body["username"]


@pytest.mark.parametrize(
    ("method", "path", "payload", "message"),
    [
        ("POST", NEW_URL, {**NEW_USER, "username": "bob"}, "账号已存在"),
        ("PUT", "/api/admin/update/999", UPDATE, "用户不存在"),
        ("DELETE", "/api/admin/delete/999", None, "用户不存在"),
    ],
)
def test_admin_write_business_errors(client, method, path, payload, message):
    response = client.request(
        method, path, headers=login(client, "manager"), json=payload
    )
    assert response.status_code == 200
    assert response.json() == {"code": 500, "message": message, "data": None}


def test_admin_cannot_delete_self(client):
    headers = login(client, "manager")
    [manager] = find_users(client, headers, "manager")
    response = client.delete(f"/api/admin/delete/{manager['id']}", headers=headers)
    assert response.status_code == 200
    assert response.json() == {
        "code": 500,
        "message": "不能删除当前登录的账号",
        "data": None,
    }
    assert find_users(client, headers, "manager") == [manager]


@pytest.mark.parametrize(
    ("method", "path", "payload"),
    [
        ("POST", NEW_URL, NEW_USER),
        ("PUT", "/api/admin/update/2", UPDATE),
        ("DELETE", "/api/admin/delete/2", None),
    ],
)
@pytest.mark.parametrize("actor", [None, "bob"], ids=["anonymous", "student"])
def test_write_requires_admin(client, actor, method, path, payload):
    headers = login(client, actor) if actor else {}
    response = client.request(method, path, headers=headers, json=payload)
    assert response.status_code == (200 if actor else 401)
    assert response.json()["code"] == (403 if actor else 401)


@pytest.mark.parametrize(
    ("path", "method", "payload"),
    [
        (NEW_URL, "POST", {**NEW_USER, "role": "invalid"}),
        ("/api/admin/update/2", "PUT", {**UPDATE, "status": 9}),
    ],
)
def test_write_rejects_invalid_enums(client, path, method, payload):
    response = client.request(
        method, path, headers=login(client, "manager"), json=payload
    )
    assert response.status_code == 422
