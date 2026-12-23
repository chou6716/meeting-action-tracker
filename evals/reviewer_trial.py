"""Compare field reviewers on fixed omissions. Only --live makes paid requests."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from contextvars import ContextVar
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
from evals.deadlines import MEMO, CUES, CONTROLS

MODELS = ("gpt-6.2-astra", "gpt-6-luna", "gpt-5.6-luna", reviewer.SOL)
TEXTS = [f"{MEMO} {cue}." for cue in CUES] + CONTROLS
active = ContextVar("review")
post = requests.post


def measured(url, **kwargs):
    row = active.get()
    assert kwargs["json"]["model"] == row["model"] and url.endswith("/responses")
    start = perf_counter()
    response = post(url, **kwargs)
    row.update(http=response.status_code, seconds=perf_counter()-start)
    if response.ok:
        row.update(usage=response.json()["usage"])
    else:
        error = response.json().get("error", {})
        row.update(error=error.get("code"), param=error.get("param"))
    return response


def evaluate(job):
    folder, model, i = job
    path = folder / f"{model}-{i}.json"
    if path.exists():
        return
    text = TEXTS[i]
    action = app.Action(task="Send the memo" if text.startswith(MEMO) else text,
                        owner="Tim", deadline=None, evidence=[text])
    draft = app.Review(actions=[action], questions=[])
    result = orchestration.compare_reviews([draft,draft], text)
    row = dict(model=model, index=i)
    active.set(row)
    reviewer.review_flags(result, text, model, os.environ["OPENAI_API_KEY"], False,
                          app.structured_request, app.source_quote, text.translate(app.QUOTE_MARKS))
    card, = result["actions"]
    row.update(status=result["reviewer"]["status"], deadline=card["deadline"], review=card["needs_review"])
    path.write_text(json.dumps(row), encoding="utf8")
    if row["status"] == "unavailable":
        print(model,i,row.get("http"),row.get("error"),row.get("param"),flush=True)
    return row["status"]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", action="store_true", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    if not args.output.isidentifier() or not os.getenv("OPENAI_API_KEY"):
        raise SystemExit("Set a run name and OPENAI_API_KEY")
    folder = ROOT / "runs" / args.output
    folder.mkdir(exist_ok=True)
    with patch.object(requests, "post", measured), ThreadPoolExecutor(4) as pool:
        for i in range(len(TEXTS)):
            jobs = [(folder, MODELS[(j+i)%4], i) for j in range(4)]
            states = list(pool.map(evaluate, jobs))
            print(i, states, flush=True)
            if i == 0 and "unavailable" in states:
                break


if __name__ == "__main__":
    main()
