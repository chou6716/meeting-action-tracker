"""Repeat live development meetings through the Flask route. No holdout access."""
import argparse
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys
import subprocess
from time import perf_counter
from unittest.mock import patch

import requests

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import app
import shadow
import dedup
import matching
import reviewer
from evals.task_density import comparison
from evals.routing import AGREEMENT_THRESHOLD

# Standard USD per million input, cached input and output tokens.
# https://developers.openai.com/api/docs/models/{model}
RATES = {"gpt-6.1-terra": (1, 0.05, 5),
         "gpt-6-luna": (0.10, 0.01, 0.50), "gpt-4.1-mini": (0.40, 0.10, 1.60), "gpt-4.1": (2, 0.50, 8),
         reviewer.SOL: (2, 0.10, 10), "text-embedding-3-small": (0.02, 0, 0)}


def measure(model, usage):
    if not usage or model not in RATES:
        return None
    inp = usage.get("input_tokens", usage.get("prompt_tokens"))
    if inp is None:
        return None
    cached = (usage.get("input_tokens_details") or {}).get("cached_tokens", 0)
    output = usage.get("output_tokens", 0)
    a, b, c = RATES[model]
    total = (inp - cached) * a + cached * b + output * c
    if model == reviewer.SOL:
        details = usage.get("input_tokens_details") or {}
        writes = details.get("cache_write_tokens_details") or {}
        total += 0.50 * writes.get("ttl_30m_tokens", 0) + 3 * writes.get("ttl_12h_tokens", 0)
    if model == "gpt-6-luna":
        if inp > 272_000:
            total = (2 * ((inp - cached) * a + cached * b) + 1.5 * output * c)
        writes = (usage.get("input_tokens_details") or {}).get("cache_write_tokens_details") or {}
        total += 0.025 * sum(writes.values())
    return total / 1_000_000


def development_cases(mvp=False):
    names = ["cases.json", "expanded.json"] if mvp else ["cases.json"]
    cases = []
    for name in names:
        cases.extend(json.loads((ROOT / "evals" / name).read_text(encoding="utf8")))
    if len({case["id"] for case in cases}) != len(cases):
        raise ValueError("Repeated development meeting ID")
    return cases


def run_case(client, case, repetition, review_model=None, weighted=False, *, hybrid_model=None):
    baseline = {}
    compare = app.extract_pair

    def capture(*args, **kwargs):
        result = compare(*args, **kwargs)
        if review_model:
            baseline.update(deepcopy(result))
        return result

    calls = []
    original = requests.post
    extract = app.extract
    failures = []

    def trace_extract(transcript, model, key):
        try:
            return extract(transcript, model, key)
        except ValueError as exc:
            # Avoid serializing full schema errors, which can include user input.
            safe = {"Unsupported deadline",
                    "Invalid review question", "Incomplete response", "Missing review"}
            reason = str(exc) if str(exc) in safe else type(exc).__name__
            failures.append({"model": model, "reason": reason})
            raise


    def measured_post(url, **kwargs):
        model = kwargs["json"]["model"]
        stage_name = kwargs["json"].get("text", {}).get("format", {}).get("name", "embedding")
        call = {"model": model, "cost_usd": None, "stage": stage_name}
        start = perf_counter()
        try:
            response = original(url, **kwargs)
            call["status"] = response.status_code
            if response.ok:
                payload = response.json()
                call["usage"] = payload.get("usage")
                call["version"] = payload.get("model")
                call["cost_usd"] = measure(model, call["usage"])
            return response
        except requests.Timeout:
            call["timeout"] = True
            raise
        finally:
            call["seconds"] = round(perf_counter() - start, 3)
            calls.append(call)

    start = perf_counter()
    # The CLI runs meetings sequentially. Both extractor threads share this recorder.
    with (patch.object(requests, "post", measured_post),
          patch.object(app, "extract", trace_extract), patch.object(app, "extract_pair", capture)):
        response = client.post("/extract", json={
            "model": app.MODELS[0], "second_model": app.MODELS[1],
            "transcript": case["transcript"], "hybrid_model": hybrid_model, "mandatory_review": False,
            "review_model": review_model, "weighted_matching": weighted})
    output = response.get_json()
    telemetry = output.get("density")
    benchmark = comparison(
        telemetry["input_tokens"],
        len(case["expected_actions"]) if "expected_actions" in case else None,
        len(output["actions"]) if response.status_code == 200 else None,
    ) if telemetry else None
    return {"task_density": benchmark, "case": case["id"], "repeat": repetition, "status": response.status_code,
            "seconds": round(perf_counter() - start, 3), "calls": calls,
            "baseline": baseline, "validation_failures": failures, "output": output}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", required=True, action="store_true", help="Use paid API calls")
    parser.add_argument("--repeats", type=int, default=5)
    parser.add_argument("--weighted", action="store_true")
    parser.add_argument("--reviewer", choices=[reviewer.SOL, *app.MODELS])
    parser.add_argument("--mvp", action="store_true", help="Full development set with the browser MVP defaults")
    args = parser.parse_args()
    if args.mvp:
        if args.reviewer and args.reviewer != reviewer.SOL:
            parser.error("--mvp uses Sol for field review")
        args.weighted = True
        args.reviewer = reviewer.SOL
    hybrid_model = dedup.MODEL if args.mvp else None
    if args.repeats < 1:
        parser.error("Use at least one repetition")
    cases = development_cases(args.mvp)
    folder = ROOT / "runs" / datetime.now(timezone.utc).strftime("repeat-%Y%m%dT%H%M%SZ")
    folder.mkdir(parents=True)
    config = {"weighted": args.weighted, "reviewer": args.reviewer, "models": app.MODELS, "embedding": matching.EMBEDDING_MODEL,
              "agreement_threshold": AGREEMENT_THRESHOLD,
              "similarity": matching.SIMILARITY_THRESHOLD, "mandatory_review": False,
              "review_prompt_sha256": hashlib.sha256(reviewer.PROMPT.encode()).hexdigest(),
              "prompt_sha256": hashlib.sha256(app.INSTRUCTIONS.encode()).hexdigest(),
              "rates": RATES, "repeats": args.repeats, "cases": cases}
    if args.mvp:
        window = app.luna_window()
        config.update(revision=subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
            hybrid_model=hybrid_model, graph_budget=window.limit,
            graph_context_tokens=window.context_tokens,
            graph_percent=window.percent,
            debate_rounds={p.name: p.rounds for p in (shadow.small, shadow.large)},
            suite="mvp-development")
    (folder / "config.json").write_text(json.dumps(config, indent=2), encoding="utf8")
    print(folder, flush=True)
    with app.app.test_client() as client, (folder / "runs.jsonl").open("w", encoding="utf8") as log:
        for n in range(1, args.repeats + 1):
            for case in cases:
                row = run_case(client, case, n, args.reviewer, args.weighted, hybrid_model=hybrid_model)
                print(json.dumps(row), file=log, flush=True)
                print(n, case["id"], row["status"], flush=True)
                if row["status"] == 503 or "HTTP 401" in row["output"].get("error", ""):
                    raise SystemExit("Check API configuration before retrying.")


if __name__ == "__main__":
    main()
