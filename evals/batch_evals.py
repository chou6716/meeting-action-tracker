"""Controlled duplicate-stage benchmark. Offline by default, paid duplicate review with --live."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
import json
import os
from pathlib import Path
import sys
import time
from unittest.mock import patch

import requests

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import app
import hybrid
from evals.repeat import measure
from token_budget import Budget


def scenario(shape, n=12):
    cards, lines, labels, pairs = [], [], {}, []
    for i in range(n):
        ticket = 410 + i
        line = f"Lee: I'll close support ticket {ticket} by Friday."
        lines.append(line)
        copies = 1 if shape == "star" and i > 0 else 2
        for task in (f"Close support ticket {ticket}", f"Resolve helpdesk case {ticket}")[:copies]:
            labels[task] = ticket
            cards.append(dict(task=task, owner="Lee", deadline="Friday", recipient=None,
                              mandatory=False, evidence=[line], predictions={}, agreement={},
                              required_fields=[], needs_review=False))
        if copies == 2:
            pairs.append((len(cards)-2, len(cards)-1))
    if shape == "chain":
        pairs += [(i, i+1) for i in range(1, len(cards)-1, 2)]
    if shape == "star":
        pairs += [(0, i) for i in range(2, len(cards))]
    if shape == "dense":
        pairs = list(hybrid.combinations(range(len(cards)), 2))
    if shape == "mixed":
        pairs += [(i, i+2) for i in range(0, len(cards)-2, 2)]
    links = [dict(keep=i, other=j, kind="duplicate") for i,j in pairs]
    return dict(actions=cards, reviewer=dict(links=links)), "\n".join(lines), labels


def fixed_vectors(texts, key):
    # Non-candidates have orthogonal embeddings. Explicit links fix the graph.
    return {s: [int(s == t) for t in texts] for s in texts}


def run(shape, n, mode, limit, key, live):
    draft, text, labels = scenario(shape, n)
    budget = Budget.for_request(limit, hybrid.PROMPT, hybrid.Plan)
    usage = []
    sizes = []

    def send(body, model, credential, **kw):
        payload = json.loads(body)
        sizes.append(budget.required(payload))
        if mode == "capped" and sizes[-1] > limit:
            raise ValueError("Simulated context rejection")
        if live:
            stats = {}
            raw = app._structured_request(body, model, credential, kw["instructions"],
                                          kw["schema"], kw["name"], stats)
            usage.append(stats)
            return raw
        # Offline oracle isolates partitioning from model quality.
        groups, seen = [], set()
        for a, b in payload["candidate_pairs"]:
            left, right = (draft["actions"][j] for j in (a,b))
            if labels[left["task"]] == labels[right["task"]]:
                groups.append(dict(ids=[a,b], decision="merge", quote=left["evidence"][0],
                                   reason="Same ticket."))
                seen.update([a,b])
        return json.dumps(dict(groups=groups, distinct_ids=[
            c["id"] for c in payload["cards"] if c["id"] not in seen]))

    start = time.perf_counter()
    result = hybrid.reconcile(deepcopy(draft), text, key, send,
                              graph_budget=limit if mode == "graph" else None)
    elapsed = time.perf_counter() - start
    cards = result["actions"]
    correct, bad = set(), 0
    for c in cards:
        refs = {labels[m["task"]] for m in c.get("merged_from", [c])}
        if len(refs) == 1:
            correct.update(refs)
        else:
            bad += 1
    check = result["deduplication"]
    return dict(shape=shape, mode=mode, expected=n, correct=len(correct), returned=len(cards),
                input_cards=len(draft["actions"]), pairs=len(check["pairs"]),
                wrong_merges=bad, flagged=sum(c["needs_review"] for c in cards),
                status=check["status"], calls=len(sizes), peak=max(sizes, default=0),
                input_tokens=sum(s["input_tokens"] for s in usage),
                output_tokens=sum(s["output_tokens"] for s in usage),
                usd=sum(measure(app.dedup.MODEL,s) for s in usage),
                seconds=round(elapsed,4), **{k:v for k,v in check.get("batching",{}).items()
                                             if k != "calls"})


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", action="store_true")
    parser.add_argument("--limit", type=int, default=7000)
    args = parser.parse_args()
    key = os.getenv("OPENAI_API_KEY") if args.live else "offline"
    if not key:
        raise SystemExit("Set OPENAI_API_KEY to run live.")
    def compare(job):
        shape, n = job
        for mode in ("single","capped","graph"):
            if args.live and mode == "capped":
                continue
            print(json.dumps(run(shape,n,mode,args.limit,key,args.live)), flush=True)
    with patch("matching.embed_tasks", fixed_vectors), ThreadPoolExecutor(3) as pool:
        list(pool.map(compare, [("independent",12),("chain",12),("star",16),
                                ("mixed",12),("dense",8)]))


if __name__ == "__main__":
    main()
