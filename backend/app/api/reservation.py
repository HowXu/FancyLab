from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.common.response import Response
from app.database import get_db
from app.models.user import User
from app.schemas.reservation import ReservationCreateRequest
from app.services import reservation_service
from app.utils.jwt_auth import get_current_admin, get_current_user

router = APIRouter(prefix="/reservations", tags=["预约"])


@router.post("")
def create_reservation(
    cur: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    data: ReservationCreateRequest,
):
    reservation_service.create_reservation(db, cur, data)
    return Response.success()


from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.schemas.reservation import AuditReservationRequest, ReservationCreateRequest


@router.get("")
def get_reservation_page_list(
    cur: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    page: int = 1,
    page_size: int = 10,
    status: int | None = None,
):
    res = reservation_service.get_reservation_page_list(
        db, cur, page, page_size, status
    )
    return Response.success(data=res)


@router.put("/{reservation_id}/cancellation")
def cancel_reservation(
    cur: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    reservation_id: int,
):
    reservation_service.cancel_reservation(db, cur, reservation_id)
    return Response.success()


@router.put("/{reservation_id}/review")
def audit_reservation(
    _: Annotated[User, Depends(get_current_admin)],
    db: Annotated[Session, Depends(get_db)],
    reservation_id: int,
    data: AuditReservationRequest,
):
    reservation_service.audit_reservation(db, reservation_id, data.status)
    return Response.success()
