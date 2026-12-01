from datetime import datetime

from sqlalchemy.orm import Session

from app.common.exception import ServiceException
from app.database import SessionLocal
from app.models.equipment import Equipment
from app.models.lab import Lab
from app.models.reservation import Reservation
from app.models.user import User
from app.schemas.equipment import EquipmentStatus
from app.schemas.lab import LabStatus
from app.schemas.reservation import ReservationCreateRequest, ReservationStatus
from app.schemas.user import UserRole


def create_reservation(db: Session, cur: User, data: ReservationCreateRequest):
    now = datetime.now()
    cur_date = now.strftime("%Y-%m-%d")
    cur_time = now.strftime("%H:%M")
    if data.date < cur_date:
        raise ServiceException("预约日期不能小于当前的日期")
    if data.end_time < data.start_time:
        raise ServiceException("预约的结束时间不能小于开始时间")

    if data.date == cur_date and data.start_time < cur_time:
        raise ServiceException("预约开始时间不能小于当前时间")

    lab = db.query(Lab).filter(Lab.id == data.lab_id).first()
    if not lab:
        raise ServiceException("实验室不存在")
    if lab.status != LabStatus.ACTIVE:
        raise ServiceException("实验室已经关闭")
    if lab.open_time and data.start_time < lab.open_time:
        raise ServiceException("预约事件不能早于实验室的开放时间")
    if lab.close_time and data.end_time > lab.close_time:
        raise ServiceException("预约事件不能晚于实验室关闭时间")

    if data.equipment_id:
        equipment = (
            db.query(Equipment).filter(Equipment.id == data.equipment_id).first()
        )
        if not equipment:
            raise ServiceException("实验室设备不存在")
        if equipment.lab_id != data.lab_id:
            raise ServiceException("设备不属于所选实验室")
        if equipment.status != EquipmentStatus.STABLE:
            raise ServiceException("实验室设备正在维修")

    query = db.query(Reservation).filter(
        Reservation.lab_id == data.lab_id,
        Reservation.date == data.date,
        Reservation.status.in_([ReservationStatus.INREVIEW, ReservationStatus.PASSED]),
        Reservation.start_time < data.end_time,
        Reservation.end_time > data.start_time,
    )

    if data.equipment_id:
        # 预约设备
        query = query.filter(Reservation.equipment_id == data.equipment_id)
    else:
        query = query.filter(Reservation.equipment_id.is_(None))  # 只预约实验室

    res = query.first()
    if res:
        raise ServiceException("已被预约")

    reservation_model = Reservation(
        user_id=cur.id,
        lab_id=data.lab_id,
        equipment_id=data.equipment_id,
        date=data.date,
        start_time=data.start_time,
        end_time=data.end_time,
        remark=data.remark,
        status=ReservationStatus.INREVIEW,
    )
    db.add(reservation_model)
    db.commit()


from sqlalchemy.orm import Session

from app.common.response import PageResponse
from app.models.user import User
from app.schemas.reservation import ReservationCreateRequest, ReservationResponse


def get_reservation_page_list(
    db: Session,
    current_user: User,
    page: int,
    page_size: int,
    status: int | None = None,
):
    """查询预约的记录"""
    query = db.query(Reservation)
    if current_user.role != UserRole.ADMIN:
        query = query.filter(Reservation.user_id == current_user.id)
    if status is not None:
        query = query.filter(Reservation.status == status)
    total = query.count()
    items = (
        query.order_by(Reservation.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    result = []
    for item in items:
        res = ReservationResponse.model_validate(item)
        res.user_name = item.user.name if item.user else None
        res.lab_name = item.lab.name if item.lab else None
        res.equipment_name = item.equipment.name if item.equipment else None
        res.type = "设备" if item.equipment_id else "实验室"
        result.append(res)

    return PageResponse(list=result, total=total)


def cancel_reservation(db: Session, current_user: User, reservation_id: int):
    """学生取消预约"""
    item = db.query(Reservation).filter(Reservation.id == reservation_id).first()
    if not item:
        raise ServiceException(message="预约记录不存在")
    if item.user_id != current_user.id:
        raise ServiceException(message="无权限", code=403)
    if item.status != 0:
        raise ServiceException(message="当前状态无法取消")
    item.status = 3
    db.commit()


def audit_reservation(db: Session, reservation_id: int, status: int):
    """管理员审核预约"""
    if status not in [1, 2]:
        raise ServiceException(message="审核状态错误")
    item = db.query(Reservation).filter(Reservation.id == reservation_id).first()
    if not item:
        raise ServiceException(message="预约记录不存在")
    if item.status != 0:
        raise ServiceException(message="当前状态不支持审核")
    item.status = status
    db.commit()


def expire_clean_reservation():
    db = SessionLocal()
    try:
        now = datetime.now()
        cur_date = now.strftime("%Y-%m-%d")
        cur_time = now.strftime("%H:%M")
        changed = False
        items = (
            db.query(Reservation)
            .filter(Reservation.status == ReservationStatus.INREVIEW)
            .all()
        )
        for item in items:
            if item.date < cur_date or (
                item.date == cur_date and item.end_time <= cur_time
            ):
                item.status = ReservationStatus.CANCELED
                changed = True
        if changed:
            db.commit()
    finally:
        db.close()


import asyncio


async def run_expire_scan():
    while True:
        expire_clean_reservation()
        await asyncio.sleep(1200)
