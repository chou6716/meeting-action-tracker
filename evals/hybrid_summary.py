"""Summarize saved duplicate-stage experiment arms without API calls."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path


def summarize(folders):
    totals = defaultdict(Counter)
    for folder in folders:
        for path in sorted(folder.glob("*.json")):
            row = json.loads(path.read_text(encoding="utf8"))
            labels = row["labels"]
            for mode, arm in row["arms"].items():
                groups = arm["groups"]
                if sorted(i for group in groups for i in group) != list(range(len(labels))):
                    raise ValueError("Incomplete card accounting")
                identities = [{labels[i] for i in group} for group in groups]
                # In these fixtures each false merge collapses two distinct references.
                correct = {labels[group[0]] for group in groups if labels[group[0]] >= 0}
                s = totals[mode]
                s.update(cases=1, expected=row["expected"], correct=len(correct), cards=len(groups),
                         remaining=sum(map(len, identities))-len(set(labels)),
                         false_merges=sum(len(group)>1 for group in identities),
                         review=sum(c["needs_review"] for c in arm["output"]["actions"]),
                         seconds=arm["seconds"], calls=len(arm["calls"]),
                         unpriced=sum(c["cost"] is None for c in arm["calls"]),
                         cost=sum(c["cost"] or 0 for c in arm["calls"]))
    for s in totals.values():
        s["precision"] = s["correct"]/s["cards"] if s["cards"] else None
        s["recall"] = s["correct"]/s["expected"] if s["expected"] else None
        s["mean_seconds"] = s["seconds"]/s["cases"]
    return totals


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folders", type=Path, nargs="+")
    print(json.dumps(summarize(parser.parse_args().folders), indent=2))
