from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.common.response import Response
from app.database import get_db
from app.models.user import User
from app.schemas.agent import ChatMessage, ChatRequest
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
