from operator import or_

from sqlalchemy.orm import Session

from app.common.exception import ServiceException
from app.common.response import PageResponse
from app.models.user import User
from app.schemas.admin import AdminCreateUserRequest, AdminUserUpdateRequest
from app.schemas.user import UserResponse
from app.utils.password import hash_password


def get_user_page_list(
    db: Session, page: int, page_size: int, keywords: str | None = None
):
    # select * from users where username like "xx" or name like "xx"
    query = db.query(User)
    if keywords:
        query = query.filter(
            or_(User.username.ilike(f"%{keywords}%"), User.name.ilike(f"%{keywords}%"))
        )
    total = query.count()
    items = (
        query.order_by(User.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )

    return PageResponse(
        list=[UserResponse.model_validate(item) for item in items], total=total
    )


def create_user(db: Session, data: AdminCreateUserRequest):
    exist = db.query(User).filter(User.username == data.username).first()
    if exist:
        raise ServiceException("账号已存在")
    user = User(
        username=data.username,
        password=hash_password(data.password),
        name=data.name or data.username,
        role=data.role,
        email=data.email,
        phone=data.phone,
        avatar=data.avatar,
        status=data.status,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return UserResponse.model_validate(user)


def update_user(db: Session, user_id: int, data: AdminUserUpdateRequest):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise ServiceException("用户不存在")
    payload = data.model_dump(exclude_none=True)
    for field, value in payload.items():
        setattr(user, field, value)
    db.commit()
    db.refresh(user)
    return UserResponse.model_validate(user)


def delete_user(db: Session, user_id: int, cur: User):
    if user_id == cur.id:
        raise ServiceException("不能删除当前登录的账号")
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise ServiceException("用户不存在")
    db.delete(user)
    db.commit()
    return True
