import json
from typing import Annotated

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.common.response import Response
from app.database import get_db
from app.models.user import User
from app.schemas.agent import ChatMessage, ChatRequest
from app.schemas.user import UserStatus
from app.services import agent_service, graph_service
from app.utils.jwt_auth import get_current_user

router = APIRouter(prefix="/agent", tags=["Agent问答"])


@router.post("/replies")
def chat(
    data: ChatRequest,
    cur: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    content = graph_service.run_agent(db, cur, data)
    # content = agent_service.chat(db, data)
    return Response.success(data=ChatMessage(role="assistant", content=content))


def _sse_line(payload: dict) -> str:
    # 拼一条SSE帧
    return f"data: {json.dumps(payload, ensure_ascii=False)}\n\n"


@router.post("/stream")
async def chat_stream(
    data: ChatRequest,
    cur: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    user_id = cur.id

    async def event_gen():
        stream_user = db.get(User, user_id)
        if stream_user is None or stream_user.status != UserStatus.ACTIVE:
            yield _sse_line({"type": "error", "message": "用户不存在或已被禁用"})
            return
        async for event in graph_service.stream_agent(db, stream_user, data):
            yield _sse_line(event)

    return StreamingResponse(
        event_gen(),
        media_type="text/event-stream",
        headers={
            "cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
