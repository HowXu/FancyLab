from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.common.response import Response
from app.database import get_db
from app.models.user import User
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
