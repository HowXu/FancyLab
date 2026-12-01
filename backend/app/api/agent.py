from typing import Annotated

from fastapi import APIRouter, Depends

from app.common.response import Response
from app.models.user import User
from app.schemas.agent import ChaeRequest, ChatMessage
from app.services import agent_service
from app.utils.jwt_auth import get_current_user

router = APIRouter(prefix="/agent", tags=["Agent问答"])

@router.post("/replies")
def chat(
        data: ChaeRequest,
        _: Annotated[User,Depends(get_current_user)]
):
    content = agent_service.chat(data)
    return Response.success(data=ChatMessage(role="assistant",content=content))
