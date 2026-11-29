from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.common.response import Response
from app.database import get_db
from app.models.user import User
from app.schemas.user import PasswordUpdateRequest, UserResponse, UserUpdateRequest
from app.services import user_service
from app.utils.jwt_auth import get_current_user

router = APIRouter(prefix="/me", tags=["用户接口"])


@router.get("/info")
def get_user_info(current_user: Annotated[User, Depends(get_current_user)]):
    return {
        "code": 200,
        "message": "Ok",
        "data": UserResponse.model_validate(current_user),
    }


@router.put("/update")
def update_user_info(
    data: UserUpdateRequest,
    cur: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    res = user_service.update_user_info(db, cur, data)
    return Response.success(data=res)

@router.post("/password")
def update_password(
    data: PasswordUpdateRequest,
    cur: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    user_service.update_password(db, cur, data)
    return Response.success("密码修改成功")
