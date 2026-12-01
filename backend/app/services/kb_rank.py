"""Small-corpus retrieval. Rankings use indices into the same request's chunk list."""

import math
import re
from collections import Counter, defaultdict
from pathlib import Path


# 分片
def read_chunks(directory: Path) -> list[str]:
    docs = []
    for path in sorted(directory.glob("*.md")):
        headings: dict[int, str] = {}
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line:
                continue
            if title := re.fullmatch(r"(#{1,6})\s+(.+)", line):
                level = len(title[1])
                headings = {n: h for n, h in headings.items() if n < level}
                headings[level] = title[2]
                continue
            source = " / ".join([path.name, *headings.values()])
            rule = re.sub(r"^(?:[-*]|\d+[.)])\s+", "", line)
            for start in range(0, len(rule), 320):
                docs.append(f"[{source}]\n{rule[start : start + 320]}")
    return list(dict.fromkeys(docs))

# 分词辅助
def _tokens(text: str) -> list[str]:
    tokens = []
    for word in re.findall(r"[\u3400-\u9fff]+|[a-z0-9]+", text.lower()):
        if len(word) == 1 or word.isascii():
            tokens.append(word)
        else:
            tokens.extend(word[i : i + 2] for i in range(len(word) - 1))
    return tokens

# 关键词检索
def bm25(question: str, docs: list[str]) -> list[int]:
    terms = set(_tokens(question))
    counts = [Counter(_tokens(doc)) for doc in docs]
    avg = sum(c.total() for c in counts) / max(1, len(docs)) or 1
    scores: dict[int, float] = defaultdict(float)
    for term in sorted(terms):
        df = sum(term in c for c in counts)
        idf = math.log1p((len(docs) - df + 0.5) / (df + 0.5))
        for i, c in enumerate(counts):
            if tf := c[term]:
                scores[i] += (
                    idf * tf * 2.2 / (tf + 1.2 * (0.25 + 0.75 * c.total() / avg))
                )
    return sorted(scores, key=lambda i: (-scores[i], i))[:8]

# 合并关键词检索排行和语义检索相关性的排行
def rrf(*rankings: list[int]) -> list[int]:
    scores: dict[int, float] = defaultdict(float)
    for ranking in rankings:
        for place, i in enumerate(ranking, 1):
            scores[i] += 1 / (60 + place)
    return sorted(scores, key=lambda i: -scores[i])[:8]
