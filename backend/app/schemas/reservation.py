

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
