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
