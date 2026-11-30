from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.common.response import Response
from app.database import get_db
from app.models.user import User
from app.schemas.equipment import (
    EquipmentCreateRequest,
    EquipmentUpdateRequest,
)
from app.services import equipment_service
from app.utils.jwt_auth import get_current_admin, get_current_user

router = APIRouter(prefix="/equipment", tags=["实验室设备信息接口"])


@router.get("/list")
def get_equipment_list(
    _: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    page: int = 1,
    page_size: int = 10,
    keywords: str | None = None,
    lab_id: int | None = None,
):
    res = equipment_service.get_equipment_page_list(
        db, page, page_size, keywords, lab_id
    )
    return Response.success(data=res)


@router.post("/create")
def create_equipment(
    _: Annotated[User, Depends(get_current_admin)],
    db: Annotated[Session, Depends(get_db)],
    data: EquipmentCreateRequest,
):
    res = equipment_service.create_equipment(db, data)
    return Response.success(data=res)


@router.put("/update/{equipment_id}")
def update_equipment(
    _: Annotated[User, Depends(get_current_admin)],
    db: Annotated[Session, Depends(get_db)],
    equipment_id: int,
    data: EquipmentUpdateRequest,
):
    res = equipment_service.update_equipment(db, equipment_id, data)
    return Response.success(data=res)


@router.delete("/delete/{equipment_id}")
def delete_equipment(
    _: Annotated[User, Depends(get_current_admin)],
    db: Annotated[Session, Depends(get_db)],
    equipment_id: int,
):
    equipment_service.delete_equipment(db, equipment_id)
    return Response.success()
