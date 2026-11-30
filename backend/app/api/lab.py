from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.common.response import Response
from app.database import get_db
from app.models.user import User
from app.schemas.lab import LabCreateRequest, LabStatus, LabUpdateRequest
from app.services import lab_service
from app.utils.jwt_auth import get_current_admin, get_current_user

router = APIRouter(prefix="/lab", tags=["实验室管理"])


@router.get("/list")
def get_lab_list(
    _: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    status: LabStatus | None = None,
    page: int = 1,
    page_size: int = 10,
    keywords: str | None = None,
):
    res = lab_service.get_lab_page_list(db, page, page_size, status, keywords)
    return Response.success(data=res)


@router.get("/{lab_id}")
def get_lab(
    _: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    lab_id: int,
):
    res = lab_service.get_lab(db, lab_id)
    return Response.success(data=res)


@router.post("/create")
def create_lab(
    _: Annotated[User, Depends(get_current_admin)],
    db: Annotated[Session, Depends(get_db)],
    data: LabCreateRequest,
):
    res = lab_service.create_lab(db, data)
    return Response.success(data=res)


@router.put("/update/{lab_id}")
def update_lab(
    _: Annotated[User, Depends(get_current_admin)],
    db: Annotated[Session, Depends(get_db)],
    lab_id: int,
    data: LabUpdateRequest,
):
    res = lab_service.update_lab(db, lab_id, data)
    return Response.success(data=res)


@router.delete("/delete/{lab_id}")
def delete_lab(
    _: Annotated[User, Depends(get_current_admin)],
    db: Annotated[Session, Depends(get_db)],
    lab_id: int,
):
    if lab_service.delete_lab(db, lab_id):
        return Response.success("删除成功")
