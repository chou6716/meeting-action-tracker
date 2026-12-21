"""Repeat live development meetings through the Flask route. No holdout access."""
import argparse
from datetime import datetime, timezone
import hashlib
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

# Standard USD per million input, cached input and output tokens.
# https://developers.openai.com/api/docs/models/{model}
RATES = {"gpt-4.1-mini": (0.40, 0.10, 1.60), "gpt-4.1": (2, 0.50, 8),
         "text-embedding-3-small": (0.02, 0, 0)}


def measure(model, usage):
    if not usage or model not in RATES:
        return None
    inp = usage.get("input_tokens", usage.get("prompt_tokens"))
    if inp is None:
        return None
    cached = (usage.get("input_tokens_details") or {}).get("cached_tokens", 0)
    output = usage.get("output_tokens", 0)
    a, b, c = RATES[model]
    return ((inp - cached) * a + cached * b + output * c) / 1_000_000


def run_case(client, case, repetition):
    calls = []
    original = requests.post
    extract = app.extract
    failures = []

    def trace_extract(transcript, model, key):
        try:
            return extract(transcript, model, key)
        except ValueError as exc:
            # Avoid serializing full schema errors, which can include user input.
            safe = {"Missing task or evidence", "Unsupported evidence", "Unsupported deadline",
                    "Invalid review question", "Incomplete response", "Missing review"}
            reason = str(exc) if str(exc) in safe else type(exc).__name__
            failures.append({"model": model, "reason": reason})
            raise


    def measured_post(url, **kwargs):
        model = kwargs["json"]["model"]
        call = {"model": model, "cost_usd": None}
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
        finally:
            call["seconds"] = round(perf_counter() - start, 3)
            calls.append(call)

    start = perf_counter()
    # The CLI runs meetings sequentially. Both extractor threads share this recorder.
    with patch.object(requests, "post", measured_post), patch.object(app, "extract", trace_extract):
        response = client.post("/extract", json={
            "model": app.MODELS[0], "second_model": app.MODELS[1],
            "transcript": case["transcript"], "mandatory_review": False})
    return {"case": case["id"], "repeat": repetition, "status": response.status_code,
            "seconds": round(perf_counter() - start, 3), "calls": calls,
            "validation_failures": failures, "output": response.get_json()}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", required=True, action="store_true", help="Use paid API calls")
    parser.add_argument("--repeats", type=int, default=5)
    args = parser.parse_args()
    if args.repeats < 1:
        parser.error("Use at least one repetition")
    cases = json.loads((ROOT / "evals/cases.json").read_text(encoding="utf8"))
    folder = ROOT / "runs" / datetime.now(timezone.utc).strftime("repeat-%Y%m%dT%H%M%SZ")
    folder.mkdir(parents=True)
    config = {"models": app.MODELS, "embedding": matching.EMBEDDING_MODEL,
              "similarity": matching.SIMILARITY_THRESHOLD, "mandatory_review": False,
              "prompt_sha256": hashlib.sha256(app.INSTRUCTIONS.encode()).hexdigest(),
              "rates": RATES, "repeats": args.repeats, "cases": cases}
    (folder / "config.json").write_text(json.dumps(config, indent=2), encoding="utf8")
    print(folder, flush=True)
    with app.app.test_client() as client, (folder / "runs.jsonl").open("w", encoding="utf8") as log:
        for n in range(1, args.repeats + 1):
            for case in cases:
                row = run_case(client, case, n)
                print(json.dumps(row), file=log, flush=True)
                print(n, case["id"], row["status"], flush=True)
                if row["status"] == 503 or "HTTP 401" in row["output"].get("error", ""):
                    raise SystemExit("Check API configuration before retrying.")


if __name__ == "__main__":
    main()
