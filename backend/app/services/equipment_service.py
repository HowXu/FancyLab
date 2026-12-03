from sqlalchemy.orm import Session

from app.common.exception import ServiceException
from app.common.response import PageResponse
from app.models.equipment import Equipment
from app.models.lab import Lab
from app.schemas.equipment import (
    EquipmentCreateRequest,
    EquipmentResponse,
    EquipmentUpdateRequest,
)
from app.services import redis_store


def get_equipment_page_list(
    db: Session,
    page: int,
    page_size: int,
    keywords: str | None = None,
    lab_id: int | None = None,
):
    """分页模糊查询列表"""
    key = redis_store.page_key("equipment", page, page_size, keywords, lab_id)
    cached = redis_store.call(redis_store.client.get, key) if key else None
    if cached is not None:
        return PageResponse.model_validate_json(cached)
    # select * from equipment where name like '%计算机%';
    query = db.query(Equipment)
    if lab_id:
        query = query.filter(Equipment.lab_id == lab_id)
    if keywords:
        query = query.filter(Equipment.name.ilike(f"%{keywords}%"))
    total = query.count()
    items = (
        query.order_by(Equipment.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    result = []
    for item in items:
        res = EquipmentResponse.model_validate(item)
        res.lab_name = item.lab.name if item.lab else None
        result.append(res)
    result = PageResponse(list=result, total=total)
    if key:
        redis_store.call(redis_store.client.set, key, result.model_dump_json(), ex=45)
    return result


def create_equipment(db: Session, data: EquipmentCreateRequest):
    """新增"""
    l_exist = db.query(Lab).filter(Lab.id == data.lab_id).first()
    if not l_exist:
        raise ServiceException("为不存在的实验室添加设备")
    exist = db.query(Equipment).filter(Equipment.name == data.name).first()
    if exist:
        raise ServiceException(message="实验室设备已存在")
    equipment = Equipment(**data.model_dump())
    db.add(equipment)
    db.commit()
    db.refresh(equipment)
    redis_store.invalidate_pages("equipment")
    res = EquipmentResponse.model_validate(equipment)
    res.lab_name = equipment.lab.name if equipment.lab else None
    return res


def update_equipment(db: Session, equipment_id: int, data: EquipmentUpdateRequest):
    """更新"""
    equipment = db.query(Equipment).filter(Equipment.id == equipment_id).first()
    if not equipment:
        raise ServiceException(message="实验室设备不存在")
    payload = data.model_dump(exclude_none=True)
    lab_id = payload.get("lab_id", equipment.lab_id)
    name = payload.get("name", equipment.name)
    lab = db.query(Lab).filter(Lab.id == lab_id).first()
    if not lab:
        raise ServiceException(message="实验室不存在")
    exist = (
        db.query(Equipment)
        .filter(
            Equipment.lab_id == lab_id,
            Equipment.name == name,
            Equipment.id != equipment.id,
        )
        .first()
    )
    if exist:
        raise ServiceException(message="同一个实验室不能存在同名的设备")

    for filed, value in payload.items():
        setattr(equipment, filed, value)

    db.commit()
    redis_store.invalidate_pages("equipment")
    db.refresh(equipment)
    res = EquipmentResponse.model_validate(equipment)
    res.lab_name = equipment.lab.name if equipment.lab else None
    return res


def delete_equipment(db: Session, equipment_id: int):
    """删除"""
    equipment = db.query(Equipment).filter(Equipment.id == equipment_id).first()
    if not equipment:
        raise ServiceException(message="实验室设备不存在")
    db.delete(equipment)
    db.commit()
    redis_store.invalidate_pages("equipment")
