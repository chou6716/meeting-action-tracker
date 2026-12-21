"""Synthetic identity labels are fixed, including deliberate extractor mistakes."""
import json
import os
from pathlib import Path
import sys
from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app import Action
from matching import WEIGHTED_THRESHOLD, can_match, cosine_similarity, embed_tasks, weighted_score


def action(values):
    task, owner, deadline, recipient = values
    return Action(task=task, owner=owner, deadline=deadline, recipient=recipient, evidence=[])


def main():
    key = os.getenv("OPENAI_API_KEY") or dotenv_values(ROOT / ".env").get("OPENAI_API_KEY")
    pairs = json.loads((ROOT / "evals/weighted_pairs.json").read_text(encoding="utf8"))
    texts = list(dict.fromkeys(p[k][0] for p in pairs for k in ("a", "b")))
    vectors = embed_tasks(texts, key)
    for n, p in enumerate(pairs, 1):
        a, b = action(p["a"]), action(p["b"])
        score = cosine_similarity(vectors[a.task], vectors[b.task])
        weight, _ = weighted_score(a, b, score)
        p["raw"] = can_match(score)
        p["weighted"] = p["raw"] and weight >= WEIGHTED_THRESHOLD
        print(n, round(score, 4), round(weight, 4), p["same"], p["raw"], p["weighted"])
    for mode in ("raw", "weighted"):
        print(mode, "TP FP FN TN", [sum(p["same"] == x and p[mode] == y for p in pairs)
                                     for x,y in [(1,1),(0,1),(1,0),(0,0)]])


if __name__ == "__main__":
    main()
