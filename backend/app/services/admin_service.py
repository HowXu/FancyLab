from operator import or_

from sqlalchemy.orm import Session

from app.common.response import PageResponse
from app.models.user import User
from app.schemas.user import UserResponse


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
