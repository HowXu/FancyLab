from datetime import datetime

from sqlalchemy.orm import Session

from app.common.exception import ServiceException
from app.models.equipment import Equipment
from app.models.lab import Lab
from app.models.reservation import Reservation
from app.models.user import User
from app.schemas.equipment import EquipmentStatus
from app.schemas.lab import LabStatus
from app.schemas.reservation import ReservationCreateRequest, ReservationStatus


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
