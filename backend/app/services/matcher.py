"""Hybrid workaround lookup: vector similarity (pgvector) + text/error-signature matching.

Embeddings are a deterministic local hashed bag-of-words (offline, free, reproducible).
Swap `embed` for a Gemini embedding call if you want semantic embeddings.
"""
import hashlib
import math
import re
from dataclasses import dataclass

from app.schemas.models import Match

DIM = 256
_TOK = re.compile(r"[A-Za-z0-9_.\-]{3,}")


def tokens(text: str) -> list[str]:
    return [t.lower() for t in _TOK.findall(text)]


def embed(text: str) -> list[float]:
    vec = [0.0] * DIM
    for t in tokens(text):
        vec[int(hashlib.md5(t.encode()).hexdigest(), 16) % DIM] += 1.0
    vec = [math.log1p(v) for v in vec]
    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [v / norm for v in vec]


def cosine(a: list[float], b: list[float]) -> float:
    return sum(x * y for x, y in zip(a, b))


@dataclass
class KBEntry:
    id: int
    title: str
    bucket: str
    status: str
    error_signature: str
    summary: str
    workaround: str | None
    vector_score: float = 0.0


def text_score(query: str, entry: KBEntry, error_codes: list[str]) -> float:
    q = set(tokens(query))
    r = set(tokens(f"{entry.title} {entry.error_signature} {entry.summary}"))
    overlap = len(q & r) / len(r) if r else 0.0
    sig = entry.error_signature.lower()
    hit = 1.0 if (sig and sig in query.lower()) or any(c.lower() in sig for c in error_codes if c) else 0.0
    return min(1.0, 0.5 * min(1.0, overlap * 2) + 0.5 * hit)


def find_matches(repo, query: str, error_codes: list[str], k: int = 5, min_score: float = 0.15) -> list[Match]:
    out: list[Match] = []
    for e in repo.search(embed(query), 25):
        ts = text_score(query, e, error_codes)
        score = 0.6 * max(0.0, e.vector_score) + 0.4 * ts
        if score >= min_score:
            out.append(Match(id=e.id, title=e.title, bucket=e.bucket, status=e.status, score=round(score, 3),
                             vector_score=round(e.vector_score, 3), text_score=round(ts, 3), workaround=e.workaround))
    return sorted(out, key=lambda m: m.score, reverse=True)[:k]
