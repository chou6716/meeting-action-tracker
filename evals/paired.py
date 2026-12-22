"""Paired development experiment. Each worker runs multiple paths with shared model responses."""
from concurrent.futures import ProcessPoolExecutor
from copy import deepcopy
from functools import partial
from datetime import datetime, timezone
import argparse
import json
from pathlib import Path
import sys
from time import perf_counter
from unittest.mock import patch
import requests

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import app
import matching
import orchestration
import reviewer
from jaccard import reconcile
from evals.repeat import measure


def noisy(text):
    return text.replace("'", "\u2019").replace(" ", "  ").replace(":  ", ":\t").replace("\n", "\r\n")


def compare(case, weighted_trial=False, normalization_trial=False, routing_trial=False):
    cache = {}
    original = requests.post
    results = {}
    modes = [(0.80, False), (0.80, True)] if weighted_trial else [(t, False) for t in (0.75, 0.80, 0.85)]
    modes = [(t, w, True) for t, w in modes]
    if normalization_trial:
        modes = [(t, True, norm) for norm in (False, True) for t in (0.80, 0.85)]
    if routing_trial:
        modes = [(matching.SIMILARITY_THRESHOLD, True, True)] * 2
    for index, (threshold, weighted, norm) in enumerate(modes):
        proposed = not routing_trial or index == 1
        counts = {}

        def record(reviews, *args, **kwargs):
            items = [a for r in reviews for a in r.actions]
            counts["inputs"] = len(items)
            counts["issues"] = sum(bool(a._issues) for a in items)
            return compare_reviews(reviews, *args, **kwargs)

        compare_reviews = partial(orchestration.compare_reviews, match_all=proposed)
        calls = []

        def shared(url, **kwargs):
            body = kwargs["json"]
            signature = (url, json.dumps(body, sort_keys=True))
            if signature not in cache:
                start = perf_counter()
                response = original(url, **kwargs)
                elapsed = perf_counter() - start
                cache[signature] = response, elapsed
            response, elapsed = cache[signature]
            usage = response.json().get("usage") if response.ok else None
            calls.append(dict(model=body["model"], seconds=elapsed, cost=measure(body["model"], usage)))
            return response

        with (patch.object(requests, "post", shared),
              patch.object(orchestration, "compare_reviews", record),
              patch.object(matching, "SIMILARITY_THRESHOLD", threshold),
              patch.object(app, "extractor_for", app.extractor_for if norm else lambda _: app.extract),
              patch.object(app, "reconcile", lambda result: result),
              app.app.test_client() as client):
            response = client.post("/extract", json=dict(transcript=case["transcript"],
                hybrid_model=None, weighted_matching=weighted, model=app.MODELS[0], second_model=app.MODELS[1], review_model=reviewer.SOL))
        output = response.get_json()
        label = "weighted" if weighted else f"{threshold:.2f}"
        if normalization_trial:
            label = ("nltk" if norm else "raw") + f"-{threshold:.2f}"
        if routing_trial:
            label = "proposed" if proposed else "baseline"
        results[label] = dict(counts=counts, calls=calls, status=response.status_code, before=output,
            after=reconcile(deepcopy(output)) if response.status_code == 200 else None)
    return results


def replay(folder):
    """Recheck saved outputs with current reconciliation, keeping model results fixed."""
    rows = [json.loads(f.read_text(encoding="utf8")) for f in sorted(folder.glob("[0-9]*-*.json"))]
    if not rows:
        raise SystemExit("No paired trials found")
    for threshold in sorted(rows[0]):
        trials = [row[threshold] for row in rows]
        before = [t["before"] for t in trials if t["status"] == 200]
        after = [reconcile(deepcopy(draft)) for draft in before]
        cost = sum(c["cost"] or 0 for t in trials for c in t["calls"])
        print(threshold, len(before), "valid drafts of", len(rows), "estimated USD", round(cost, 5))
        for stage, outputs in (("before", before), ("after", after)):
            cards = [a for o in outputs for a in o["actions"]]
            print(stage, len(cards), "cards,", sum(a["needs_review"] for a in cards),
                  "requiring review,", sum(a.get("possible_duplicate", False) for a in cards),
                  "possible duplicates")


def main():
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--live", action="store_true")
    mode.add_argument("--replay", type=Path)
    trial = parser.add_mutually_exclusive_group()
    trial.add_argument("--normalization", action="store_true", help="Compare raw and normalized noisy inputs at 0.80 and 0.85 with weighting")
    trial.add_argument("--routing", action="store_true", help="Test matching before routing validation errors")
    trial.add_argument("--weighted", action="store_true", help="Compare 0.80 with and without the additional weighted check")
    parser.add_argument("--suite", choices=["cases", "expanded", "development"], default="cases")
    parser.add_argument("--repeats", type=int, default=5)
    args = parser.parse_args()
    if args.repeats < 1:
        parser.error("At least one repetition is required")
    if args.replay:
        return replay(args.replay)
    suites = ["cases", "expanded"] if args.suite == "development" else [args.suite]
    cases = [case for suite in suites for case in
             json.loads((ROOT / "evals" / (suite + ".json")).read_text(encoding="utf8"))]
    if args.normalization:
        for case in cases:
            case["transcript"] = noisy(case["transcript"])
    folder = ROOT / "runs" / datetime.now(timezone.utc).strftime("paired-%Y%m%dT%H%M%SZ")
    folder.mkdir(parents=True)
    (folder / "config.json").write_text(json.dumps(dict(cases=cases, repeats=args.repeats, routing_trial=args.routing, weighted=args.weighted or args.normalization or args.routing, normalization_trial=args.normalization,
        models=app.MODELS, reviewer=reviewer.SOL), indent=2), encoding="utf8")
    print(folder, flush=True)
    with ProcessPoolExecutor(max_workers=3) as pool:
        jobs = [(n, c["id"], pool.submit(compare, c, args.weighted, args.normalization, args.routing)) for n in range(1, args.repeats + 1) for c in cases]
        for n, name, future in jobs:
            result = future.result()
            (folder / f"{n}-{name}.json").write_text(json.dumps(result, indent=2), encoding="utf8")
            print(n, name, [v["status"] for v in result.values()], flush=True)


if __name__ == "__main__":
    main()
