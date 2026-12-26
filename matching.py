"""Match normalized text first, then score remaining pairs with embeddings."""

from math import isfinite, sqrt

import requests
import extraction_cost

from tracker_tracing import stage

EMBEDDING_MODEL = "text-embedding-3-small"
SIMILARITY_THRESHOLD = 0.85
WEIGHTED_THRESHOLD = 0.80
WEIGHTS = {"task": 50, "owner": 20, "deadline": 15, "recipient": 15}


def weighted_score(left, right, similarity):
    """Only compare known attributes. Missing values give neither credit nor penalty."""
    signals = {"task": similarity}
    for field in ("owner", "deadline", "recipient"):
        a, b = (task_key(getattr(item, field) or "") for item in (left, right))
        if field == "recipient":
            a, b = (v.removeprefix("the ") for v in (a, b))
        if field == "deadline":
            a, b = (v.removeprefix("by ").removeprefix("on ") for v in (a, b))
        if a and b:
            signals[field] = int(a == b)
    points = sum(WEIGHTS[f] * value for f, value in signals.items())
    return points / sum(WEIGHTS[f] for f in signals), signals


def task_key(text):
    return " ".join(text.casefold().split()).rstrip(".")


def cosine_similarity(first, second):
    if not first or len(first) != len(second):
        raise ValueError("Invalid embedding dimensions")
    denominator = sqrt(sum(x*x for x in first) * sum(y*y for y in second))
    score = sum(x*y for x, y in zip(first, second)) / denominator if denominator else 0
    if not isfinite(score):
        raise ValueError("Invalid embedding score")
    return max(-1.0, min(1.0, score))


def embed_tasks(texts, key):
    with stage("Task embeddings", model=EMBEDDING_MODEL, texts=len(texts)):
        return _embed_tasks(texts, key)


def _embed_tasks(texts, key):
    record_cost = extraction_cost.begin(EMBEDDING_MODEL)
    response = requests.post(
        "https://api.openai.com/v1/embeddings",
        headers={"Authorization": f"Bearer {key}"},
        json={"model": EMBEDDING_MODEL, "input": texts, "encoding_format": "float"},
        timeout=(5, 30),
    )
    response.raise_for_status()
    payload = response.json()
    record_cost(payload.get("usage"))
    rows = sorted(payload["data"], key=lambda row: row["index"])
    if [row["index"] for row in rows] != list(range(len(texts))):
        raise ValueError("Missing embeddings")
    return {text: row["embedding"] for text, row in zip(texts, rows)}


def can_match(similarity):
    return similarity >= SIMILARITY_THRESHOLD


def semantic_candidates(first, second, key):
    """Embed every distinct task, among the remaining predictions."""
    texts = list(dict.fromkeys(first + second))
    if not texts:
        return {}
    vectors = embed_tasks(texts, key)
    return {(a, b): score for a in first for b in second
            if can_match(score := cosine_similarity(vectors[a], vectors[b]))}
