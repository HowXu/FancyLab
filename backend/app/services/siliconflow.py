import hashlib
import math
from threading import Lock

import httpx

EMBED_MODEL = "BAAI/bge-large-zh-v1.5"
RERANK_MODEL = "BAAI/bge-reranker-v2-m3"


# rerank的重排序函数 
def rerank_order(rows: list, size: int) -> list[int]:
    scores: dict[int, float] = {}
    for row in rows:
        if not isinstance(row, dict):
            continue
        i, score = row.get("index"), row.get("relevance_score")
        if type(i) is not int or not 0 <= i < size:
            continue
        if (
            not isinstance(score, (float, int))
            or isinstance(score, bool)
            or not math.isfinite(score)
        ):
            continue
        scores[i] = max(scores.get(i, 0.0), min(1.0, max(0.0, score)))
    if not scores:
        raise ValueError("no valid rerank scores")
    return sorted((i for i in scores if scores[i] > 0), key=lambda i: (-scores[i], i))

# 封装硅基流动API
class SiliconFlow:
    def __init__(self, http: httpx.Client):
        self.http = http
        self._vectors: dict[bytes, list[float]] = {}
        self._lock = Lock()
    # 请求
    def _post(self, endpoint: str, payload: dict, field: str) -> list:
        response = self.http.post(endpoint, json=payload)
        response.raise_for_status()
        body = response.json()
        if not isinstance(body, dict) or not isinstance(body.get(field), list):
            raise ValueError(f"invalid {endpoint} response")
        return body[field]
    # 向量化查询
    def _embed(self, texts: list[str]) -> list[list[float]]:
        rows = self._post("embeddings", {"model": EMBED_MODEL, "input": texts}, "data")
        vectors = {}
        # 在这里解析API返回的内容并进行判断
        for row in rows:
            if not isinstance(row, dict):
                raise ValueError("invalid embedding record")
            i, v = row.get("index"), row.get("embedding")
            if type(i) is not int or not 0 <= i < len(texts) or i in vectors:
                raise ValueError("invalid embedding index")
            if (
                not isinstance(v, list)
                or not v
                or not all(type(x) in (int, float) and math.isfinite(x) for x in v)
            ):
                raise ValueError("invalid embedding")
            norm = math.hypot(*v)
            if not norm or not math.isfinite(norm):
                raise ValueError("invalid embedding norm")
            vectors[i] = [x / norm for x in v]
        if len(vectors) != len(texts):
            raise ValueError("incomplete embedding batch")
        return [vectors[i] for i in range(len(texts))]

    # 语义检索
    def dense_rank(self, question: str, docs: list[str]) -> list[int]:
        keys = [
            hashlib.sha256(f"{EMBED_MODEL}\0{doc}".encode()).digest() for doc in docs
        ]
        if not self._lock.acquire(timeout=1):
            raise TimeoutError("document index busy")
        try:
            missing = [i for i, k in enumerate(keys) if k not in self._vectors]
            for start in range(0, len(missing), 16):
                batch = missing[start : start + 16]
                for i, v in zip(
                    batch, self._embed([docs[i] for i in batch]), strict=True
                ):
                    self._vectors[keys[i]] = v
            self._vectors = {k: self._vectors[k] for k in keys}
            vectors = list(self._vectors.values())
        finally:
            self._lock.release()
        query = self._embed([question])[0]
        scores = [sum(a * b for a, b in zip(query, v, strict=True)) for v in vectors]
        return sorted(range(len(docs)), key=lambda i: -scores[i])[:8]
    # 重新计算评分
    def rerank(self, question: str, docs: list[str]) -> list[int]:
        rows = self._post(
            "rerank",
            {
                "model": RERANK_MODEL,
                "query": question,
                "documents": docs,
                "top_n": len(docs),
                "return_documents": False,
            },
            "results",
        )
        return rerank_order(rows, len(docs))
