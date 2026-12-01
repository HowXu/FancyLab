from typing import cast

import chromadb
from chromadb.api.models.Collection import Collection
from chromadb.api.types import Embeddable
from chromadb.utils import embedding_functions

from app.config import BASE_DIR

_embedding_fn = embedding_functions.SentenceTransformerEmbeddingFunction(
    model_name="BAAI/bge-small-zh-v1.5"
)

DATA_DIR = BASE_DIR / "data"
KB_DIR = DATA_DIR / "kb"
CHROMA_DIR = DATA_DIR / "chroma"
client = chromadb.PersistentClient(path=str(CHROMA_DIR))
_collection: Collection = client.get_or_create_collection(
    name="lab_kb",
    embedding_function=cast(chromadb.EmbeddingFunction[Embeddable], _embedding_fn),
)


# never be None
def get_local_collection() -> Collection:
    global _collection
    KB_DIR.mkdir(parents=True, exist_ok=True)
    CHROMA_DIR.mkdir(parents=True, exist_ok=True)
    # 初始化
    if _collection.count() == 0:
        ids = []
        docs = []
        metas = []
        for path in sorted(KB_DIR.glob("*.md")):
            text = path.read_text(encoding="utf-8").strip()
            if not text:
                continue
            docs.append(text)
            ids.append(path.stem)
            metas.append({"source": path.name})
        if docs:
            _collection.add(ids=ids, documents=docs, metadatas=metas)
    return _collection


def local_search(keyword: str):
    col = get_local_collection()
    if col.count() == 0:
        return ""
    limit = min(5, col.count())
    res = col.query(query_texts=[keyword], n_results=limit)
    docs = (res.get("documents") or [[]])[0]
    metas = (res.get("metadatas") or [[]])[0]
    distances = (res.get("distances") or [[]])[0]

    score_parts = []
    for doc, meta, dis in zip(docs, metas, distances):
        # 官方的计算分数函数
        score = 1 / (1 + dis)
        name = meta.get("source") or ""
        score_parts.append({"score": score, "content": f"[{name}]\n{doc}"})
    score_parts.sort(key=lambda x: x["score"], reverse=True)
    final = [item["content"] for item in score_parts[:2]]
    return "\n\n".join(final)
