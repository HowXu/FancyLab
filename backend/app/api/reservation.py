from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.common.response import Response
from app.database import get_db
from app.models.user import User
from app.schemas.reservation import ReservationCreateRequest
from app.services import reservation_service
from app.utils.jwt_auth import get_current_user

router = APIRouter(prefix="/reservation", tags=["预约"])


@router.post('')
def create_reservation(
    cur: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    data: ReservationCreateRequest,
):
    reservation_service.create_reservation(db, cur, data)
    return Response.success()
