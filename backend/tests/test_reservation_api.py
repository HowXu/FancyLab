from datetime import datetime

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.api import router
from app.common.exception import ServiceException, service_exception_handler
from app.database import Base, get_db
from app.models.equipment import Equipment
from app.models.lab import Lab
from app.models.reservation import Reservation
from app.models.user import User
from app.schemas.reservation import ReservationCreateRequest, ReservationStatus
from app.services import reservation_service
from app.utils import jwt

URL = "/api/reservations"


@pytest.fixture
def client(db, monkeypatch):
    monkeypatch.setattr(
        jwt, "JWT_SECRET_KEY", "isolated-reservation-test-key-not-for-production"
    )
    engine = db.get_bind()

    def test_db():
        with Session(engine) as session:
            yield session

    app = FastAPI()
    app.include_router(router)
    app.dependency_overrides[get_db] = test_db
    app.add_exception_handler(ServiceException, service_exception_handler)
    with TestClient(app) as api:
        api.headers["Authorization"] = f"Bearer {jwt.create_access_token(1)}"
        yield api


def test_requires_login(client):
    del client.headers["Authorization"]
    assert client.post(URL, json=booking().model_dump()).status_code == 401


def test_missing_required_fields(client):
    assert client.post(URL, json={"lab_id": 11}).status_code == 422


def submit(client, data):
    response = client.post(URL, json=data.model_dump())
    assert response.status_code == 200
    return response.json()


@pytest.fixture
def db(tmp_path, monkeypatch):
    class FixedClock(datetime):
        @classmethod
        def now(cls):
            return datetime(2030, 5, 10, 10, 0)

    monkeypatch.setattr(reservation_service, "datetime", FixedClock)
    engine = create_engine(f"sqlite:///{tmp_path / 'reservations.sqlite'}")
    Base.metadata.create_all(engine)
    try:
        with Session(engine) as session:
            session.add_all(
                [
                    User(
                        id=1,
                        username="student",
                        name="学生",
                        password="unused",
                        role="student",
                    ),
                    User(
                        id=2,
                        username="other",
                        name="同学",
                        password="unused",
                        role="student",
                    ),
                    Lab(id=11, name="光学室"),
                    Lab(
                        id=14, name="限时实验室", open_time="08:00", close_time="18:00"
                    ),
                    Lab(id=12, name="电子室"),
                    Lab(id=13, name="关闭实验室", status=0),
                    Equipment(id=21, lab_id=11, name="显微镜"),
                    Equipment(id=22, lab_id=11, name="备用显微镜"),
                    Equipment(id=23, lab_id=11, name="维修设备", status=0),
                    Equipment(id=24, lab_id=12, name="示波器"),
                ]
            )
            session.commit()
            yield session
    finally:
        engine.dispose()


def booking(**changes):
    return ReservationCreateRequest(
        **{
            "lab_id": 11,
            "date": "2030-05-11",
            "start_time": "10:00",
            "end_time": "11:00",
            **changes,
        }
    )


@pytest.mark.parametrize("equipment_id", [None, 21], ids=["lab", "equipment"])
def test_create_persists_pending_reservation(client, db, equipment_id):
    data = booking(
        equipment_id=equipment_id,
        remark="课程实验",
        start_time="08:00",
        end_time="18:00",
    )
    result = submit(client, data)
    assert result["code"] == 200 and result["data"] is None
    with Session(db.get_bind()) as reader:
        saved = reader.query(Reservation).one()
        assert saved.user_id == 1
        assert saved.status == ReservationStatus.INREVIEW
        assert {
            key: getattr(saved, key) for key in data.model_dump()
        } == data.model_dump()


@pytest.mark.parametrize(
    ("changes", "message"),
    [
        ({"date": "2030-05-09"}, "预约日期不能小于当前的日期"),
        ({"date": "2030-05-10", "start_time": "09:59"}, "预约开始时间不能小于当前时间"),
        ({"end_time": "09:00"}, "预约的结束时间不能小于开始时间"),
        ({"lab_id": 14, "start_time": "07:59"}, "预约事件不能早于实验室的开放时间"),
        ({"lab_id": 14, "end_time": "18:01"}, "预约事件不能晚于实验室关闭时间"),
        ({"lab_id": 99}, "实验室不存在"),
        ({"lab_id": 13}, "实验室已经关闭"),
        ({"equipment_id": 99}, "实验室设备不存在"),
        ({"equipment_id": 23}, "实验室设备正在维修"),
    ],
)
def test_invalid_booking_is_not_saved(client, db, changes, message):
    assert submit(client, booking(**changes)) == {
        "code": 500,
        "message": message,
        "data": None,
    }
    assert db.query(Reservation).count() == 0


def test_booking_within_opening_hours(client):
    result = submit(client, booking(lab_id=14))
    assert result["code"] == 200, result


def test_equipment_must_belong_to_requested_lab(client, db):
    result = submit(client, booking(lab_id=11, equipment_id=24))
    assert result["code"] != 200, result
    assert db.query(Reservation).count() == 0


@pytest.mark.parametrize(
    ("equipment_id", "status", "changes", "conflicts"),
    [
        (None, ReservationStatus.INREVIEW, {"start_time": "10:30"}, True),
        (
            21,
            ReservationStatus.PASSED,
            {"start_time": "09:30", "end_time": "10:30"},
            True,
        ),
        (
            21,
            ReservationStatus.INREVIEW,
            {"start_time": "11:00", "end_time": "12:00"},
            False,
        ),
        (None, ReservationStatus.PASSED, {"equipment_id": 21}, False),
        (21, ReservationStatus.PASSED, {"equipment_id": 22}, False),
        (None, ReservationStatus.PASSED, {"lab_id": 12}, False),
        (21, ReservationStatus.INREVIEW, {"date": "2030-05-12"}, False),
        (None, ReservationStatus.REJECTED, {}, False),
        (21, ReservationStatus.CANCELED, {}, False),
    ],
    ids=[
        "pending-lab-overlap",
        "approved-equipment-overlap",
        "adjacent",
        "lab-vs-equipment",
        "other-equipment",
        "other-lab",
        "other-date",
        "rejected",
        "canceled",
    ],
)
def test_time_slot_conflicts(client, db, equipment_id, status, changes, conflicts):
    original = booking(equipment_id=equipment_id)
    db.add(Reservation(user_id=2, status=status, **original.model_dump()))
    db.commit()
    data = original.model_copy(update=changes)
    result = submit(client, data)
    if conflicts:
        assert result == {"code": 500, "message": "已被预约", "data": None}
        assert db.query(Reservation).count() == 1
    else:
        assert result["code"] == 200, result
        assert db.query(Reservation).count() == 2
