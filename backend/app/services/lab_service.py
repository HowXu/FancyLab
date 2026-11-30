from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.common.exception import ServiceException
from app.common.response import PageResponse
from app.models.lab import Lab
from app.schemas.lab import LabCreateRequest, LabResponse, LabStatus, LabUpdateRequest


def get_lab_page_list(
    db: Session,
    page: int,
    page_size: int,
    status: LabStatus | None = None,
    keywords: str | None = None,
):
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
    return PageResponse(
        list=[LabResponse.model_validate(item) for item in items], total=total
    )


def get_lab(db: Session, lab_id: int):
    lab = db.query(Lab).filter(Lab.id == lab_id).first()
    if not lab:
        raise ServiceException("实验室不存在")
    return LabResponse.model_validate(lab)


def create_lab(db: Session, data: LabCreateRequest):
    exist = db.query(Lab).filter(Lab.name == data.name).first()
    if exist:
        raise ServiceException("实验室已存在")
    lab = Lab(**data.model_dump())
    db.add(lab)
    db.commit()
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
    return LabResponse.model_validate(lab)


def delete_lab(db: Session, lab_id: int) -> bool:
    lab = db.query(Lab).filter(Lab.id == lab_id).first()
    if not lab:
        raise ServiceException("实验室不存在")
    db.delete(lab)
    db.commit()
    return True
