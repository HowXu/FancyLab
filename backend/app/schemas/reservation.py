from enum import IntEnum

from pydantic import BaseModel


class ReservationStatus(IntEnum):
    INREVIEW = 0
    PASSED = 1
    REJECTED = 2
    CANCELED = 3


class ReservationCreateRequest(BaseModel):
    lab_id: int
    equipment_id: int | None = None
    date: str
    start_time: str
    end_time: str
    remark: str | None = None


from pydantic import BaseModel, ConfigDict


class ReservationResponse(BaseModel):
    id: int
    user_id: int
    user_name: str | None = None
    lab_id: int
    lab_name: str | None = None
    equipment_id: int | None = None
    equipment_name: str | None = None
    type: str | None = None
    date: str
    start_time: str
    end_time: str
    remark: str | None = None
    status: ReservationStatus

    model_config = ConfigDict(from_attributes=True)


class AuditReservationRequest(BaseModel):
    status: ReservationStatus  #  1 | 2
