"""Offline MiniLM threshold sweep on fixed, labeled development predictions."""
import argparse
from collections import Counter, defaultdict
from copy import deepcopy
from itertools import combinations
import json
from pathlib import Path
from statistics import median
import sys
from time import perf_counter

# Direct script launches otherwise shadow the third-party tokenizers package.
if sys.path and Path(sys.path[0]).resolve() == Path(__file__).resolve().parent:
    sys.path.pop(0)

import numpy as np
import psutil
import torch
import sentence_transformers as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import jaccard

CUTOFFS = (0.70, 0.75, 0.80, 0.85, 0.90)


def encode(model, cards):
    if len(cards) < 2:
        return None
    vectors = model.encode([c["task"] for c in cards], normalize_embeddings=True,
                           convert_to_numpy=True, show_progress_bar=False)
    if vectors.shape != (len(cards), 384) or not np.allclose(np.linalg.norm(vectors, axis=1), 1):
        raise ValueError("Unexpected MiniLM embedding")
    return np.clip(vectors @ vectors.T, -1, 1)


def evaluate(rows, model, verbose):
    stats = defaultdict(Counter)
    groups_by_case = {}
    durations = []
    for name, row in rows:
        cards = row["arms"]["none"]["output"]["actions"]
        labels = row["labels"]
        assert len(cards) == len(labels)
        start = perf_counter()
        scores = encode(model, cards)
        encode_time = perf_counter() - start
        pairs = [(i,j,float(scores[i,j]),labels[i] == labels[j])
                 for i,j in combinations(range(len(cards)),2)]
        if verbose and (name.startswith("probe-") or name.endswith("new-restated")):
            print(name,[(i,j,round(score,5)) for i,j,score,_ in pairs])
        for threshold in CUTOFFS:
            original = deepcopy(cards)
            start = perf_counter()
            out = jaccard.reconcile_scored(dict(actions=original), threshold,
                lambda i,j: float(scores[i,j]), method="minilm")
            elapsed = encode_time + perf_counter() - start
            if threshold == 0.70:
                durations.append(elapsed)
            ids = {id(c): i for i,c in enumerate(original)}
            groups = [[ids[id(x)] for x in c.get("merged_from",[c])] for c in out["actions"]]
            assert sorted(i for g in groups for i in g) == list(range(len(cards)))
            groups_by_case[name,threshold] = groups
            represented = [{labels[i] for i in g} for g in groups]
            false = sum(len(g)>1 for g in represented)
            left = sum(map(len, represented))-len(set(labels))
            correct = len({labels[g[0]] for g in groups if labels[g[0]]>=0})
            if verbose and (false or left):
                print(threshold,name,"incorrect merges",false,"remaining",left)
            scopes = ("all","probes") if name.startswith("probe-") else ("all","saved",name.split("-")[0])
            for scope in scopes:
                stats[scope,threshold].update(
                    n=1,expected=row["expected"],correct=correct,cards=len(groups),wrong=false,
                    left=left,review=sum(c["needs_review"] for c in out["actions"]),
                    true_flags=sum(s>=threshold and y for _,_,s,y in pairs),
                    false_flags=sum(s>=threshold and not y for _,_,s,y in pairs),
                    duplicates=sum(y for _,_,_,y in pairs),pairs=len(pairs))
    return stats, groups_by_case, durations


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("snapshot",type=Path)
    parser.add_argument("model",type=Path)
    args = parser.parse_args()
    rows = [(f.stem,json.loads(f.read_text(encoding="utf8"))) for f in sorted(args.snapshot.glob("*.json"))]
    if not rows:
        parser.error("Provide the original development snapshot with labeled input cards.")
    torch.set_num_threads(4)
    start = perf_counter()
    model = st.SentenceTransformer(str(args.model.resolve()),device="cpu",local_files_only=True)
    model.eval()
    model.encode(["warmup"],show_progress_bar=False)
    print("sentence-transformers",st.__version__,"dimension",model.get_embedding_dimension(),
          "load and warmup seconds",round(perf_counter()-start,3))
    stats, first, timing = evaluate(rows,model,True)
    check, second, timing2 = evaluate(rows,model,False)
    assert first == second and stats == check
    for cutoff in CUTOFFS:
        changed = 0
        for name, row in rows:
            source = deepcopy(row["arms"]["none"]["output"]["actions"])
            ids = {id(c):i for i,c in enumerate(source)}
            out = jaccard.reconcile(dict(actions=source), threshold=0.70)
            groups = [[ids[id(x)] for x in c.get("merged_from", [c])] for c in out["actions"]]
            changed += groups != first[name,cutoff]
        print(cutoff, "inputs with grouping changes vs Jaccard 0.70", changed)
    print("scope cutoff n expected correct cards remaining wrong review true_flags false_flags duplicates pairs precision recall f1")
    for (name,threshold),s in sorted(stats.items()):
        print(name,threshold,*[s[k] for k in "n expected correct cards left wrong review true_flags false_flags duplicates pairs".split()],
              *[round(x*100,2) for x in (s["correct"]/s["cards"],s["correct"]/s["expected"],
                  2*s["correct"]/(s["cards"]+s["expected"]))])
    print("repeat verified, mean ms per input",*[round(1000*sum(t)/len(t),3) for t in (timing,timing2)],
          "median ms", round(1000*median(timing+timing2),3),"resident MiB",round(psutil.Process().memory_info().rss/2**20))


if __name__ == "__main__":
    main()
