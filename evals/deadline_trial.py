"""Paired development test. Use --detector-only offline or --live for paid calls. No holdout or trace export."""
from concurrent.futures import ThreadPoolExecutor
from contextvars import ContextVar
import hashlib
import json
import os
from pathlib import Path
import sys
from time import perf_counter
from unittest.mock import patch

import requests

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import app
import reviewer
import orchestration
import deadline_cues
from evals.deadlines import MEMO, CUES, CONTROLS
from evals.repeat import measure

current = ContextVar("trial")
original_post = requests.post
original_extract = app.extract


def post(url, **kwargs):
    state = current.get()
    body = kwargs["json"]
    sig = hashlib.sha256((url + json.dumps(body, sort_keys=True)).encode()).hexdigest()
    cache = state["cache"]
    reused = sig in cache
    if not reused:
        start = perf_counter()
        response = original_post(url, **kwargs)
        elapsed = perf_counter() - start
        cache[sig] = response, elapsed
    response, seconds = cache[sig]
    cost = measure(body["model"], response.json().get("usage")) if response.ok else None
    state["calls"].append(dict(model=body["model"], status=response.status_code, seconds=seconds,
                               reused=reused, usd=cost))
    return response


def extract(text, model, key):
    state = current.get()
    if not state["fixed"]:
        return original_extract(text, model, key)
    # Controlled omissions isolate the deadline decision from task detection.
    return app.Review(actions=[app.Action(task="Send the memo" if text.startswith(MEMO) else text, owner="Tim", deadline=None,
                          evidence=[text])], questions=[])


def cue(text, evidence):
    state = current.get()
    start = perf_counter()
    source = deadline_cues.deadline_source(text, evidence) if state["mode"] == "regex" else None
    state["checks"].append([source, perf_counter()-start])
    return source is not None


def trial(job):
    path, case, fixed = job
    if path.exists():
        return
    cache, rows = {}, {}
    for mode in ["regex", "skip"]:
        state = dict(cache=cache, calls=[], checks=[], fixed=fixed, mode=mode)
        current.set(state)
        with app.app.test_client() as client:
            start = perf_counter()
            response = client.post("/extract", json=dict(transcript=case["transcript"],
                model=app.MODELS[0], second_model=app.MODELS[1], weighted_matching=True,
                review_model=reviewer.SOL))
            elapsed = perf_counter()-start
        rows[mode] = dict(status=response.status_code, output=response.get_json(),
                          seconds=elapsed, calls=state["calls"], checks=state["checks"])
    path.write_text(json.dumps(rows), encoding="utf8")
    print(path.stem, rows["regex"]["status"], flush=True)


def detector_only():
    """Repeat the controlled cases with the field reviewer disabled and network blocked."""
    probes = [f"{MEMO} {item}." for item in CUES] + CONTROLS
    with patch.dict(os.environ, OPENAI_API_KEY="offline"), \
         patch.object(requests, "post", side_effect=AssertionError("Unexpected provider call")), \
         patch.object(app, "extract", extract), \
         patch.object(orchestration, "has_deadline_cue", cue), app.app.test_client() as client:
        mode = "regex"
        flags = []
        elapsed = 0
        for text in probes:
            state = dict(fixed=True, mode=mode, checks=[])
            token = current.set(state)
            try:
                start = perf_counter()
                response = client.post("/extract", json=dict(
                    transcript=text, model=app.MODELS[0], second_model=app.MODELS[1],
                    weighted_matching=True, review_model=None))
                elapsed += perf_counter() - start
            finally:
                current.reset(token)
            assert response.status_code == 200
            card, = response.json["actions"]
            assert card["deadline"] is None
            assert response.json["reviewer"]["status"] == "skipped"
            assert card["needs_review"] == bool(state["checks"][0][0])
            flags.append(card["needs_review"])
        tp = sum(flags[:len(CUES)])
        fp = sum(flags[len(CUES):])
        print(mode, dict(positives=tp, false_flags=fp, missed=len(CUES)-tp,
                         review=sum(flags), filled=0, calls=0,
                         mean_warm_ms=round(1000 * elapsed / len(flags), 2)))
def main():
    import argparse
    parser = argparse.ArgumentParser()
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument("--live", action="store_true")
    modes.add_argument("--detector-only", action="store_true")
    parser.add_argument("--output")
    args = parser.parse_args()
    if args.detector_only:
        return detector_only()
    if not args.output:
        parser.error("--live requires --output")
    if not os.getenv("OPENAI_API_KEY"):
        raise SystemExit("Set OPENAI_API_KEY")
    dest = ROOT / "runs" / args.output
    if dest.parent != ROOT / "runs" or not args.output.isidentifier():
        raise SystemExit("Use a new run name without path separators")
    dest.mkdir(exist_ok=False)
    cases = sum([json.loads((ROOT / "evals" / f).read_text(encoding="utf8"))
                 for f in ["cases.json", "expanded.json"]], [])
    probes = [f"{MEMO} {item}." for item in CUES]+CONTROLS
    jobs = [(dest / f"dev{i}.json", c, False) for i,c in enumerate(cases)]
    jobs += [(dest / f"probe{i}.json", dict(transcript=t), True) for i,t in enumerate(probes)]
    with patch.object(requests, "post", post), patch.object(app, "extract", extract), \
         patch.object(orchestration, "has_deadline_cue", cue), ThreadPoolExecutor(4) as pool:
        list(pool.map(trial, jobs))


if __name__ == "__main__":
    main()
