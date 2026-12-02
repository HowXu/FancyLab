import json
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from langchain_core.messages import AIMessage, ToolCall
from openai.types.chat import ChatCompletionMessage
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.api import router
from app.common.exception import ServiceException
from app.database import get_db
from app.models.equipment import Equipment
from app.models.lab import Lab
from app.schemas.agent import ChatRequest
from app.services import agent_service as agent
from app.services import graph_service
from app.utils.jwt_auth import get_current_user


def call(call_id, name, **args):
    return {
        "id": call_id,
        "type": "function",
        "function": {"name": name, "arguments": json.dumps(args)},
    }


def reply(**fields):
    message = ChatCompletionMessage.model_validate({"role": "assistant", **fields})
    return SimpleNamespace(choices=[SimpleNamespace(message=message)])


@pytest.fixture
def model(monkeypatch):
    client = Mock()
    monkeypatch.setattr(agent, "getClient", lambda: client)
    monkeypatch.setattr(agent.kb_service, "search", lambda _: "")
    return client.chat.completions.create


question = {"messages": [{"role": "user", "content": "光学室有哪些显微镜？"}]}


def test_chat_route_looks_up_lab_then_equipment(tmp_path, monkeypatch):
    engine = create_engine(f"sqlite:///{tmp_path / 'agent.sqlite'}")
    Lab.__table__.create(engine)
    Equipment.__table__.create(engine)
    with Session(engine) as db:
        db.add_all(
            [
                Lab(id=11, name="光学室"),
                Lab(id=12, name="旧光学室", status=0),
                Lab(id=13, name="材料室"),
            ]
        )
        db.add_all(
            [
                Equipment(id=21, lab_id=11, name="显微镜", quantity=3),
                Equipment(id=22, lab_id=11, name="支架"),
                Equipment(id=23, lab_id=13, name="备用显微镜"),
            ]
        )
        db.commit()

    def test_db():
        with Session(engine) as db:
            yield db

    app = FastAPI()
    app.include_router(router)
    app.dependency_overrides[get_db] = test_db
    chat_model = Mock()
    monkeypatch.setattr(graph_service, "ChatOpenAI", chat_model)
    model = chat_model.return_value.bind_tools.return_value.invoke
    model.side_effect = [
        AIMessage(content="", tool_calls=[
            ToolCall(id="lab", name="list_open_labs", args={"keywords": "光学"})
        ]),
        AIMessage(content="", tool_calls=[
            ToolCall(id="eq", name="list_lab_equipments", args={"lab_id": 11, "keywords": "显微镜"})
        ]),
        AIMessage(content="光学室登记了 3 台显微镜。"),
    ]
    try:
        with TestClient(app) as api:
            assert api.post("/api/agent/replies", json=question).status_code == 401
            model.assert_not_called()
            app.dependency_overrides[get_current_user] = lambda: object()
            response = api.post("/api/agent/replies", json=question)
        assert response.status_code == 200
        assert response.json()["data"] == {
            "role": "assistant",
            "content": "光学室登记了 3 台显微镜。",
        }
        assert model.call_count == 3
        history = model.call_args.args[0]
        assert [m.type for m in history] == ["system", "human", "ai", "tool", "ai", "tool"]
        assert "create_lab_reservation" in history[0].text
        for request, result in [(history[2], history[3]), (history[4], history[5])]:
            assert request.tool_calls[0]["id"] == result.tool_call_id
        labs, devices = [json.loads(history[i].text) for i in (3, 5)]
        assert labs["total"] == 1 and [lab["id"] for lab in labs["labs"]] == [11]
        assert devices["total"] == 1 and [
            (d["id"], d["quantity"]) for d in devices["equipments"]
        ] == [(21, 3)]
    finally:
        engine.dispose()


def test_tool_round_limit_forces_final_answer(model):
    model.side_effect = [
        reply(tool_calls=[call(str(i), "unknown")]) for i in range(3)
    ] + [reply(content="无法确认。")]
    assert agent.chat(Mock(), ChatRequest.model_validate(question)) == "无法确认。"
    assert [req.kwargs["tool_choice"] for req in model.call_args_list] == [
        "auto",
        "auto",
        "auto",
        "none",
    ]
    results = [m for m in model.call_args.kwargs["messages"] if m["role"] == "tool"]
    assert [m["tool_call_id"] for m in results] == ["0", "1", "2"]
    assert all("error" in json.loads(m["content"]) for m in results)


def test_custom_call_rejected_before_any_tool_executes(model, monkeypatch):
    run_tool = Mock()
    monkeypatch.setattr(agent, "run_tool", run_tool)
    model.return_value = reply(
        tool_calls=[
            call("a", "list_open_labs"),
            {"id": "b", "type": "custom", "custom": {"name": "other", "input": "x"}},
        ]
    )
    with pytest.raises(ServiceException, match="不支持的工具调用类型"):
        agent.chat(Mock(), ChatRequest.model_validate(question))
    run_tool.assert_not_called()


@pytest.mark.parametrize("args", ["{", "{}", '{"lab_id":"not-a-number"}'])
def test_invalid_equipment_arguments_return_tool_error(args):
    db = Mock()
    result = json.loads(agent.run_tool(db, "list_lab_equipments", args))
    assert result.get("error")
    db.query.assert_not_called()
