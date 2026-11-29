from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.common.response import Response
from app.database import get_db
from app.models.user import User
from app.schemas.admin import AdminCreateUserRequest, AdminUserUpdateRequest
from app.services import admin_service
from app.utils.jwt_auth import get_current_admin

router = APIRouter(prefix="/admin", tags=["管理员接口"])


@router.get("/list")
def get_user_list(
    cur: Annotated[User, Depends(get_current_admin)],
    db: Annotated[Session, Depends(get_db)],
    page: int = 1,
    page_size: int = 10,
    keywords: str | None = None,
):
    res = admin_service.get_user_page_list(db, page, page_size, keywords)
    return Response.success(data=res)


@router.post("/new")
def create_user(
    data: AdminCreateUserRequest,
    cur: Annotated[User, Depends(get_current_admin)],
    db: Annotated[Session, Depends(get_db)],
):
    res = admin_service.create_user(db, data)
    return Response.success(data=res)


@router.put("/update/{user_id}")
def update_user(
    user_id: int,
    data: AdminUserUpdateRequest,
    cur: Annotated[User, Depends(get_current_admin)],
    db: Annotated[Session, Depends(get_db)],
):
    res = admin_service.update_user(db, user_id, data)
    return Response.success(data=res)


@router.delete("/delete/{user_id}")
def delete_user(
    user_id: int,
    cur: Annotated[User, Depends(get_current_admin)],
    db: Annotated[Session, Depends(get_db)],
):
    res = admin_service.delete_user(db, user_id, cur)
    return Response.success()
