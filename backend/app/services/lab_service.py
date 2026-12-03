from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.common.exception import ServiceException
from app.common.response import PageResponse
from app.models.lab import Lab
from app.schemas.lab import LabCreateRequest, LabResponse, LabStatus, LabUpdateRequest
from app.services import redis_store


def get_lab_page_list(
    db: Session,
    page: int,
    page_size: int,
    status: LabStatus | None = None,
    keywords: str | None = None,
):
    key = redis_store.page_key("labs", page, page_size, status, keywords)
    cached = redis_store.call(redis_store.client.get, key) if key else None
    if cached is not None:
        return PageResponse.model_validate_json(cached)
    query = db.query(Lab)
    if status is not None:
        query = query.filter(Lab.status == status)
    if keywords:
        query = query.filter(
            or_(Lab.name.ilike(f"%{keywords}%"), Lab.location.ilike(f"%{keywords}%"))
        )
    total = query.count()
    items = (
        query.order_by(Lab.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    result = PageResponse(
        list=[LabResponse.model_validate(item) for item in items], total=total
    )
    if key:
        redis_store.call(redis_store.client.set, key, result.model_dump_json(), ex=45)
    return result


# redis缓存复用 get_lab是高频service
def get_lab(db: Session, lab_id: int):
    key = f"{redis_store.PREFIX}lab:{lab_id}"
    cached = redis_store.call(redis_store.client.get, key)
    if cached is not None:
        # 命中缓存 且这个缓存已经是合法的JSON
        return LabResponse.model_validate_json(cached)
    lab = db.query(Lab).filter(Lab.id == lab_id).first()
    if not lab:
        raise ServiceException("实验室不存在")
    result = LabResponse.model_validate(lab)
    redis_store.call(redis_store.client.set, key, result.model_dump_json(), ex=60)
    return result


def create_lab(db: Session, data: LabCreateRequest):
    exist = db.query(Lab).filter(Lab.name == data.name).first()
    if exist:
        raise ServiceException("实验室已存在")
    lab = Lab(**data.model_dump())
    db.add(lab)
    db.commit()
    redis_store.invalidate_pages("labs")
    db.refresh(lab)
    return LabResponse.model_validate(lab)


def update_lab(db: Session, lab_id: int, data: LabUpdateRequest):
    lab = db.query(Lab).filter(Lab.id == lab_id).first()
    if not lab:
        raise ServiceException("实验室不存在")
    payload = data.model_dump(exclude_none=True)
    if "name" in payload:
        exist = (
            db.query(Lab).filter(Lab.name == payload["name"], Lab.id != lab_id).first()
        )

        if exist:
            raise ServiceException("实验室已存在")
    for f, v in payload.items():
        setattr(lab, f, v)
    db.commit()
    db.refresh(lab)
    redis_store.invalidate_pages("equipment")
    redis_store.invalidate_pages("labs")
    redis_store.call(redis_store.client.delete, f"{redis_store.PREFIX}lab:{lab_id}")
    return LabResponse.model_validate(lab)


def delete_lab(db: Session, lab_id: int) -> bool:
    lab = db.query(Lab).filter(Lab.id == lab_id).first()
    if not lab:
        raise ServiceException("实验室不存在")
    db.delete(lab)
    db.commit()
    redis_store.invalidate_pages("equipment")
    redis_store.invalidate_pages("labs")
    redis_store.call(redis_store.client.delete, f"{redis_store.PREFIX}lab:{lab_id}")
    return True
