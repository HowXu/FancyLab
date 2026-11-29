from pydantic import BaseModel

from app.schemas.user import UserRole, UserStatus


class AdminUserUpdateRequest(BaseModel):
    name: str | None = None
    email: str | None = None
    phone: str | None = None
    avatar: str | None = None
    role: UserRole
    status: UserStatus


class AdminCreateUserRequest(BaseModel):
    username: str
    password: str
    name: str | None = None
    email: str | None = None
    phone: str | None = None
    avatar: str | None = None
    role: UserRole = UserRole.STUDENT
    status: UserStatus = UserStatus.ACTIVE
