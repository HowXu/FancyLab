from enum import IntEnum, StrEnum

from pydantic import BaseModel, ConfigDict


class UserRole(StrEnum):
    STUDENT = "student"
    ADMIN = "admin"


class UserStatus(IntEnum):
    ACTIVE = 1
    BANNED = 0


class UserResponse(BaseModel):
    id: int
    username: str
    name: str
    role: UserRole
    phone: str | None = None
    email: str | None = None
    avatar: str | None = None
    status: UserStatus

    model_config = ConfigDict(from_attributes=True)


# 实际上后端是可以通用一种UserUpdateRequest schema的 但是我希望admin是专用的
class UserUpdateRequest(BaseModel):
    name: str | None = None
    email: str | None = None
    phone: str | None = None
    avatar: str | None = None

class PasswordUpdateRequest(BaseModel):
    old_password: str
    new_password: str

