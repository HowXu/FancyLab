from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.common.exception import ServiceException
from app.models.user import User
from app.schemas.auth import LoginRequest, LoginResponse, RegisterRequest
from app.schemas.user import UserResponse, UserRole, UserStatus
from app.services import redis_store
from app.utils.jwt import create_access_token
from app.utils.password import hash_password, verify_password

LOGIN_FAILURE = """
-- KEYS[1] 为计数键 INCR是++
local n = redis.call('INCR', KEYS[1])
-- ARGV[1]是窗口秒数
if n == 1 then redis.call('EXPIRE', KEYS[1], ARGV[1]) end
return n
"""


def login(db: Session, data: LoginRequest):
    key = (
        redis_store.PREFIX
        + "login-fail:"
        + redis_store.digest(data.username.strip().casefold())
    )
    failures = redis_store.call(redis_store.client.get, key)
    if failures is not None and int(failures) >= 5:
        raise HTTPException(status_code=429, detail="登录频繁,请稍后重试")

    user = db.query(User).filter(User.username == data.username).first()

    if not user or not verify_password(data.password, user.password):
        redis_store.call(redis_store.client.eval, LOGIN_FAILURE, 1, key, 60)
        raise ServiceException(message="Wrong account or password")

    if user.status != 1:
        raise ServiceException(message="The account is banned")

    token = create_access_token(user.id)
    redis_store.call(redis_store.client.delete, key)
    return LoginResponse(token=token, user=UserResponse.model_validate(user))


def register(db: Session, data: RegisterRequest):
    user = db.query(User).filter(User.username == data.username).first()

    if user:
        raise ServiceException(message="This account has been registered!")

    user = User(
        username=data.username,
        password=hash_password(data.password),
        name=data.name or data.username,
        role=UserRole.STUDENT,
        status=UserStatus.ACTIVE,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
