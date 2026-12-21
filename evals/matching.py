"""Run the labeled task-pair evaluation with real embeddings."""

import json
import os
from pathlib import Path
import sys

from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from matching import can_match, cosine_similarity, embed_tasks, task_key


def main():
    key = os.getenv("OPENAI_API_KEY") or dotenv_values(ROOT / ".env").get("OPENAI_API_KEY")
    if not key:
        raise SystemExit("Configure OPENAI_API_KEY locally.")
    pairs = json.loads((ROOT / "evals/task_pairs.json").read_text(encoding="utf-8"))
    texts = list(dict.fromkeys(pair[field] for pair in pairs for field in ("a", "b")))
    vectors = embed_tasks(texts, key)
    exact, embedding, expected = [], [], []
    for pair in pairs:
        a, b = pair["a"], pair["b"]
        score = cosine_similarity(vectors[a], vectors[b])
        match = can_match(score)
        exact.append(task_key(a) == task_key(b))
        embedding.append(match)
        expected.append(pair["match"])
        print(f"{score:.3f} | {match!s:5} | {pair['match']!s:5} | {a} / {b}")
    for name, predictions in (("Exact", exact), ("Embedding", embedding)):
        tp = sum(a and b for a, b in zip(predictions, expected))
        fp = sum(a and not b for a, b in zip(predictions, expected))
        fn = sum(not a and b for a, b in zip(predictions, expected))
        print(f"{name}: TP={tp}, FP={fp}, FN={fn}, precision={tp/(tp+fp):.1%}, recall={tp/(tp+fn):.1%}")


if __name__ == "__main__":
    main()
