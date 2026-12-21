"""Precision-first task matching using one batched embedding request."""

from math import isfinite, sqrt

import requests

EMBEDDING_MODEL = "text-embedding-3-small"
SIMILARITY_THRESHOLD = 0.80
ACTION_ALIASES = {"email": "send", "revise": "update"}


def task_key(text):
    return " ".join(text.casefold().split()).rstrip(".")


def task_signature(text):
    verb, _, remainder = task_key(text).partition(" ")
    return ACTION_ALIASES.get(verb, verb), remainder


def cosine_similarity(first, second):
    if not first or len(first) != len(second):
        raise ValueError("Invalid embedding dimensions")
    denominator = sqrt(sum(x*x for x in first) * sum(y*y for y in second))
    score = sum(x*y for x, y in zip(first, second)) / denominator if denominator else 0
    if not isfinite(score):
        raise ValueError("Invalid embedding score")
    return max(-1.0, min(1.0, score))


def embed_tasks(texts, key):
    response = requests.post(
        "https://api.openai.com/v1/embeddings",
        headers={"Authorization": f"Bearer {key}"},
        json={"model": EMBEDDING_MODEL, "input": texts, "encoding_format": "float"},
        timeout=(5, 30),
    )
    response.raise_for_status()
    rows = sorted(response.json()["data"], key=lambda row: row["index"])
    if [row["index"] for row in rows] != list(range(len(texts))):
        raise ValueError("Missing embeddings")
    return {text: row["embedding"] for text, row in zip(texts, rows)}


def can_match(first, second, similarity):
    if task_key(first) == task_key(second):
        return True
    return (similarity >= SIMILARITY_THRESHOLD
            and task_signature(first) == task_signature(second))


def semantic_candidates(first, second, key):
    """Return scores for conservative, non-exact candidate pairs."""
    candidates = [(a, b) for a in first for b in second
                  if task_key(a) != task_key(b) and task_signature(a) == task_signature(b)]
    if not candidates:
        return {}
    needed = list(dict.fromkeys(text for pair in candidates for text in pair))
    vectors = embed_tasks(needed, key)
    return {(a, b): score for a, b in candidates
            if can_match(a, b, score := cosine_similarity(vectors[a], vectors[b]))}
