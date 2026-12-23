"""Offline transformer cosine comparison using the same card-level merge policy."""
import argparse
from collections import Counter
from copy import deepcopy
from itertools import combinations
import json
from pathlib import Path
from statistics import median
import sys
from time import perf_counter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import numpy as np
import psutil
import spacy
import torch

import jaccard

THRESHOLD = 0.70


def pool(doc):
    # Give each token equal weight even if it has several wordpieces.
    layer = doc._.trf_data.last_hidden_layer_state
    lengths = layer.lengths
    data = layer.dataXd
    if len(lengths) != len(doc) or sum(lengths) != len(data):
        raise ValueError("Unexpected transformer alignment")
    cursor, tokens = 0, []
    for token, length in zip(doc, lengths):
        if length and not token.is_space and not token.is_punct:
            tokens.append(data[cursor:cursor+length].mean(axis=0))
        cursor += length
    if not tokens:
        return None
    vector = np.mean(tokens, axis=0)
    norm = np.linalg.norm(vector)
    if not np.isfinite(norm) or norm == 0:
        raise ValueError("Invalid transformer vector")
    return vector / norm


def score(nlp, cards):
    vectors = [pool(doc) for doc in nlp.pipe([c["task"] for c in cards])]
    def cosine(i, j):
        a, b = vectors[i], vectors[j]
        if a is None or b is None:
            return 0.0
        return float(np.clip(np.dot(a, b), -1, 1))
    return cosine


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("snapshot", type=Path)
    parser.add_argument("--conditional", type=Path)
    args = parser.parse_args()
    torch.set_num_threads(4)
    spacy.require_cpu()
    start = perf_counter()
    nlp = spacy.load("en_core_web_trf", enable=["transformer"])
    assert nlp.pipe_names == ["transformer"]
    vec = pool(nlp("Archive the signed agreement."))
    print("spaCy", spacy.__version__, nlp.meta["version"], "dimensions", len(vec),
          "load and warmup seconds", round(perf_counter()-start, 3), flush=True)
    all_stats, probes = {}, []
    files = sorted(args.snapshot.glob("*.json"))
    if not files:
        raise ValueError("Missing benchmark inputs")
    for path in files:
        row = json.loads(path.read_text(encoding="utf8"))
        arms = row["arms"]
        if args.conditional:
            more = json.loads((args.conditional / path.name).read_text(encoding="utf8"))
            assert more["labels"] == row["labels"]
            arms.update(more["arms"])
        labels = row["labels"]
        cards = arms["none"]["output"]["actions"]
        assert len(cards) == len(labels)
        for name in ("jaccard70","jaccard80","spacy"):
            source = deepcopy(cards)
            result = dict(actions=source)
            start = perf_counter()
            if name == "spacy":
                if len(cards) >= 2:
                    cosine = score(nlp, cards)
                    for i,j in combinations(range(len(cards)),2):
                        probes.append((path.stem,i,j,cosine(i,j),labels[i]==labels[j]))
                    jaccard.reconcile_scored(result,THRESHOLD,cosine,method="spacy")
            else:
                jaccard.reconcile(result,threshold=0.70 if name=="jaccard70" else 0.80)
            seconds = perf_counter()-start
            ids = {id(c):i for i,c in enumerate(source)}
            groups = [[ids[id(x)] for x in card.get("merged_from",[card])] for card in result["actions"]]
            if name=="jaccard80":
                assert groups==arms["jaccard"]["groups"]
            arms[name]=dict(groups=groups,output=result,seconds=seconds)
        for mode,arm in arms.items():
            if mode=="jaccard":
                continue
            groups = arm["groups"]
            assert sorted(i for group in groups for i in group)==list(range(len(cards)))
            sets = [{labels[i] for i in g} for g in groups]
            false = sum(len(group)>1 for group in sets)
            remain = sum(map(len,sets))-len(set(labels))
            correct = len({labels[g[0]] for g in groups if labels[g[0]]>=0})
            out = arm["output"]
            if mode=="spacy" and (false or remain):
                print("error",path.stem,groups,"false",false,"remaining",remain)
            for tag in (("all", "probes") if path.stem.startswith("probe-") else ("all", "saved", path.stem.split("-")[0])):
                s = all_stats.setdefault((tag,mode),Counter())
                s.update(n=1,expected=row["expected"],correct=correct,cards=len(groups),
                         false=false,remaining=remain,review=sum(c["needs_review"] for c in out["actions"]),
                         flags=sum(bool(c.get("possible_duplicate")) for c in out["actions"]),
                         seconds=arm["seconds"])
    print("scope mode inputs expected correct cards false_merges remaining_duplicates review flagged_cards precision recall mean_ms")
    for (tag,name),s in all_stats.items():
        print(tag,name,*[s[k] for k in "n expected correct cards false remaining review flags".split()],
              round(100*s["correct"]/s["cards"],2),round(100*s["correct"]/s["expected"],2),
              round(1000*s["seconds"]/s["n"],3))
    for same in (True,False):
        values=[v for _,_,_,v,y in probes if y==same]
        print("same",same,"pairs",len(values),"flagged",sum(x>=THRESHOLD for x in values),
              "min/median/max",min(values),median(values),max(values))
    for name,i,j,v,_ in probes:
        if name.startswith("probe-") or "new-restated" in name:
            print(name,i,j,round(v,5))
    print("Resident MiB",round(psutil.Process().memory_info().rss/2**20))


if __name__=="__main__":
    main()
