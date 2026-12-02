import json
from datetime import date
from unittest.mock import Mock

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from langchain_core.language_models.fake_chat_models import (
    FakeListChatModel,
    FakeMessagesListChatModel,
)
from langchain_core.messages import AIMessage, ToolCall

from app.api import router
from app.database import get_db
from app.models.user import User
from app.schemas.user import UserStatus
from app.services import graph_service
from app.utils.jwt_auth import get_current_user


@pytest.fixture
def api(monkeypatch):
    app = FastAPI()
    app.include_router(router)
    user = User(id=1, status=UserStatus.ACTIVE)
    db = Mock()
    db.get.return_value = user
    app.dependency_overrides[get_db] = lambda: db
    app.dependency_overrides[get_current_user] = lambda: user
    model = Mock()
    monkeypatch.setattr(graph_service, "ChatOpenAI", model)
    with TestClient(app) as client:
        yield client, model


def stream(client, content):
    payload = {"messages": [{"role": "user", "content": content}]}
    response = client.post("/api/agent/stream", json=payload)
    assert response.status_code == 200
    assert response.headers["content-type"].split(";")[0] == "text/event-stream"
    frames = response.text.split("\n\n")
    assert frames.pop() == ""
    assert all(frame.startswith("data: ") for frame in frames)
    return [json.loads(frame.removeprefix("data: ")) for frame in frames]


def test_stream_tokens_then_single_done(api):
    client, model = api
    model.return_value.bind_tools.return_value = FakeListChatModel(responses=["你好"])
    events = stream(client, "打个招呼")
    assert [e.get("content") for e in events if e["type"] == "token"] == ["你", "好"]
    assert [e["type"] for e in events] == ["status", "token", "token", "done"]


def test_stream_tool_start_then_end_with_result(api):
    client, model = api
    model.return_value.bind_tools.return_value = FakeMessagesListChatModel(responses=[
        AIMessage(content="", tool_calls=[ToolCall(id="date", name="get_today", args={})]),
        AIMessage(content="查询完毕"),
    ])
    events = stream(client, "今天几号？")
    tool_events = [e for e in events if e["type"].startswith("tool_")]
    assert [(e["type"], e["name"]) for e in tool_events] == [
        ("tool_start", "get_today"), ("tool_end", "get_today"),
    ]
    date.fromisoformat(tool_events[1]["preview"])


def test_stream_blank_message_returns_error_without_model_call(api):
    client, model = api
    assert stream(client, "  ") == [{"type": "error", "message": "请输入对话内容"}]
    model.assert_not_called()


def test_stream_model_failure_ends_with_error_not_done(api):
    client, model = api
    model.return_value.bind_tools.return_value = FakeListChatModel(
        responses=["你好"], error_on_chunk_number=1,
    )
    events = stream(client, "打个招呼")
    assert events[-1] == {"type": "error", "message": "大模型调用失败"}
    assert all(e["type"] != "done" for e in events)
