from pydantic import BaseModel


class ChatMessage(BaseModel):
    role: str
    content: str


class ChaeRequest(BaseModel):
    messages: list[ChatMessage]
