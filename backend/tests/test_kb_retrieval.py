import json

import httpx
import pytest

from app.services import kb_rank as rank
from app.services import kb_service as kb
from app.services.siliconflow import SiliconFlow, rerank_order


def test_rule_chunks_keep_source_and_heading(tmp_path):
    (tmp_path / "规则.md").write_text(
        "# 预约\n## 取消\n- 本人可取消待审核预约。\n- 已通过不能取消。\n",
        encoding="utf8",
    )
    docs = rank.read_chunks(tmp_path)
    assert len(docs) == 2
    assert all("规则.md" in d and "取消" in d for d in docs)
    assert rank.bm25("已通过", docs)[0] == 1
    assert rank.bm25("xyz", docs) == []


def test_rrf_rewards_agreement():
    assert rank.rrf([0, 1], [2, 1]) == [1, 0, 2]


def test_rerank_validates_indices_and_clamps_before_sorting():
    rows = [
        {"index": i, "relevance_score": s}
        for i, s in [
            (1, 2),
            (0, 9),
            (2, -3),
            (3, float("nan")),
            (-1, 1),
            (99, 1),
            (0, None),
        ]
    ]
    # Both 0 and 1 clamp to 1: preserve RRF order. Negative scores are not evidence.
    assert rerank_order(rows, 4) == [0, 1]


@pytest.fixture
def corpus(tmp_path, monkeypatch):
    (tmp_path / "规则.md").write_text(
        "# 设备\n- 维修不能预约。\n- 本人可取消待审核预约。", encoding="utf8"
    )
    monkeypatch.setattr(kb, "KB_DIR", tmp_path)
    monkeypatch.setattr(kb.config, "KB_SEARCH_MODE", "remote")
    return tmp_path


def test_remote_pipeline_cache_and_refresh(corpus, monkeypatch):
    batches = []

    def handler(req):
        payload = json.loads(req.content)
        if req.url.path.endswith("embeddings"):
            texts = payload["input"]
            batches.append(texts)
            assert payload["model"] == "BAAI/bge-large-zh-v1.5"
            return httpx.Response(
                200,
                json={
                    "data": [
                        {"index": i, "embedding": [float("取消" in t), 1]}
                        for i, t in reversed(list(enumerate(texts)))
                    ]
                },
            )
        assert payload["model"] == "BAAI/bge-reranker-v2-m3"
        i = next(i for i, d in enumerate(payload["documents"]) if "取消" in d)
        return httpx.Response(
            200, json={"results": [{"index": i, "relevance_score": 0.9}]}
        )

    with httpx.Client(
        base_url="https://test.invalid/v1/", transport=httpx.MockTransport(handler)
    ) as http:
        monkeypatch.setattr(kb, "_remote", SiliconFlow(http))
        assert "取消" in kb.search("去不了了")
        assert "取消" in kb.search("临时有事")
        (corpus / "补充.md").write_text("请联系管理员。", encoding="utf8")
        assert "取消" in kb.search("不能参加")
    assert [len(batch) for batch in batches if batch[0].startswith("[")] == [2, 1]


@pytest.mark.parametrize("failure", ["embeddings", "rerank"])
def test_upstream_failure_still_returns_rules(corpus, monkeypatch, failure):
    def handler(req):
        if req.url.path.endswith(failure):
            return httpx.Response(429)
        inputs = json.loads(req.content)["input"]
        return httpx.Response(
            200,
            json={
                "data": [{"index": i, "embedding": [1.0]} for i in range(len(inputs))]
            },
        )

    with httpx.Client(
        base_url="https://test.invalid/v1/", transport=httpx.MockTransport(handler)
    ) as http:
        monkeypatch.setattr(kb, "_remote", SiliconFlow(http))
        assert "维修" in kb.search("设备维修")


def test_no_key_or_no_documents(corpus, monkeypatch):
    monkeypatch.setattr(kb, "_remote", None)
    assert "取消" in kb.search("取消")
    assert not kb.search(" ")
    (corpus / "规则.md").unlink()
    assert not kb.search("预约")


def test_remote_warmup_does_not_load_local_dependencies(corpus, monkeypatch):
    monkeypatch.setattr(kb, "get_local_collection", lambda: pytest.fail("local model loaded"))
    kb.warmup()


def test_local_mode_does_not_open_remote_client(corpus, monkeypatch):
    monkeypatch.setattr(kb.config, "KB_SEARCH_MODE", "local")
    monkeypatch.setattr(kb, "local_search", lambda q: "local:" + q)
    with kb.retrieval_client():
        assert kb._remote is None
        assert kb.search("预约") == "local:预约"


def test_http_client_reused_and_closed(corpus, monkeypatch):
    monkeypatch.setattr(kb.config, "FLOW_KEY", "test")
    with kb.retrieval_client():
        service = kb._remote
        assert service is not None
        assert not service.http.is_closed
        assert kb._remote is service
    assert kb._remote is None and service.http.is_closed


def test_chat_retrieves_only_last_question_and_keeps_evidence_out_of_system(
    monkeypatch,
):
    from unittest.mock import Mock
    from app.schemas.agent import ChatRequest
    from app.services import agent_service

    retrieval = Mock(return_value="[预约规则.md] 只有本人待审核预约可取消。")
    monkeypatch.setattr(kb, "search", retrieval)
    client = Mock()
    client.chat.completions.create.return_value.choices = [
        Mock(message=Mock(content="不能。", tool_calls=None))
    ]
    monkeypatch.setattr(agent_service, "getClient", lambda: client)
    req = ChatRequest.model_validate(
        {
            "messages": [
                {"role": "user", "content": "怎么预约？"},
                {"role": "assistant", "content": "从实验室列表提交。"},
                {"role": "user", "content": "已通过还能取消吗？"},
            ]
        }
    )
    assert agent_service.chat(Mock(), req) == "不能。"
    retrieval.assert_called_once_with("已通过还能取消吗？")
    history = client.chat.completions.create.call_args.kwargs["messages"]
    assert [m["role"] for m in history] == ["system", "user", "assistant", "user"]
    assert json.loads(history[-1]["content"]) == {
        "问题": "已通过还能取消吗？",
        "参考资料": retrieval.return_value,
    }
