import hashlib
import logging
from contextlib import contextmanager
from functools import lru_cache
from threading import Lock
from typing import cast

import httpx

from app import config
from app.services.kb_rank import bm25, read_chunks, rrf
from app.services.siliconflow import SiliconFlow

KB_DIR = config.BASE_DIR / "data" / "kb"
_remote: SiliconFlow | None = None
_local_lock = Lock()
log = logging.getLogger(__name__)


# 半自动创建和清理释放的http客户端
@contextmanager
def retrieval_client():
    global _remote
    if config.KB_SEARCH_MODE == "local" or not config.FLOW_KEY:
        yield
        return
    with httpx.Client(
        base_url=config.FLOW_URL,
        headers={"Authorization": f"Bearer {config.FLOW_KEY}"},
        timeout=httpx.Timeout(5, connect=2, pool=1),
        limits=httpx.Limits(max_connections=16, max_keepalive_connections=8),
    ) as http:
        _remote = SiliconFlow(http)
        try:
            yield
        finally:
            _remote = None


# 使用python原生lru缓存collection
@lru_cache(maxsize=1)
def get_local_collection():
    import chromadb
    from chromadb.api.types import Embeddable, EmbeddingFunction
    from chromadb.utils.embedding_functions import SentenceTransformerEmbeddingFunction

    client = chromadb.PersistentClient(path=str(config.BASE_DIR / "data" / "chroma"))
    model = SentenceTransformerEmbeddingFunction(model_name="BAAI/bge-small-zh-v1.5")
    return client.get_or_create_collection(
        "lab_kb_rules", embedding_function=cast(EmbeddingFunction[Embeddable], model)
    )


# 预加载
def warmup():
    if config.KB_SEARCH_MODE != "local":
        return
    col = get_local_collection()
    if col.count() > 0:
        col.query(query_texts=["预热"], n_results=1)


def local_search(keyword: str) -> str:
    # 全部分片
    docs = read_chunks(KB_DIR)
    if not docs or not keyword.strip():
        return ""
    # 带锁且有缓存的本地rag知识库查询
    with _local_lock:
        col = get_local_collection()
        # 缓存查询
        stored = set(col.get(include=[])["ids"])
        # 当前知识库的指纹计算
        current = {hashlib.sha256(d.encode()).hexdigest(): d for d in docs}
        # 缺少的知识片段
        missing = [k for k in current if k not in stored]
        if missing:
            # 新增
            col.add(ids=missing, documents=[current[k] for k in missing])
        if stale := stored - current.keys():
            # 取差值，删除已经过时的内容
            col.delete(ids=list(stale))
        # 在这里启动查询
        found = col.query(query_texts=[keyword], n_results=min(2, len(docs)))
        return "\n\n".join((found.get("documents") or [[]])[0])


# search的统一封装 作为硅基流动API的兜底
def search(question: str) -> str:
    question = question.strip()
    if not question:
        return ""
    if config.KB_SEARCH_MODE == "local":
        return local_search(question)
    docs = read_chunks(KB_DIR)
    if not docs:
        return ""
    # 进行ranking
    ranking = bm25(question, docs)
    if _remote is not None:
        # 先进行嵌入API搜寻，再进行rerank
        stage = "embeddings"
        try:
            ranking = rrf(ranking, _remote.dense_rank(question, docs))
            stage = "rerank"
            order = _remote.rerank(question, [docs[i] for i in ranking])
            ranking = [ranking[i] for i in order]
        except (httpx.HTTPError, ValueError, TimeoutError) as exc:
            # Never log the Authorization header, question or document contents.
            status = (
                exc.response.status_code
                if isinstance(exc, httpx.HTTPStatusError)
                else type(exc).__name__
            )
            log.warning("KB %s unavailable (%s); using prior ranking", stage, status)
    return "\n\n".join(docs[i] for i in ranking[:2])
