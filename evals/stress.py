"""Sequential synthetic benchmark. Live mode requires explicit opt-in and frozen fixtures."""
from collections import Counter
from contextlib import nullcontext
from hashlib import sha256
from pathlib import Path
import argparse
import csv
import json
import os
from unittest.mock import patch

from dotenv import dotenv_values
import app
from evals.repeat import run_case
from evals.stress_score import score, summarize
from evals.task_density import plan
from tracker_tracing import workflow, stage


def digest(case):
    return sha256(json.dumps(case, sort_keys=True).encode()).hexdigest()


def execute(case, key):
    audit = case["audit"]
    app.shadow.route_tokens(audit["input_tokens"])
    with workflow(key, enabled=True, synthetic=True) as tid:
        if not tid:
            raise RuntimeError("Benchmark requires tracing")
        # Reuse the outer workflow so post-inference metrics share the app's trace.
        with patch.object(app, "workflow", return_value=nullcontext(tid)):
            row = run_case(app.app.test_client(), case, 1, app.reviewer.SOL, True,
                           hybrid_model=app.dedup.MODEL)
        result = score(case, row)
        calls = row["calls"]
        unknown = sum(c["cost_usd"] is None for c in calls)
        known = sum(c["cost_usd"] or 0 for c in calls)
        out = row["output"]
        check = out.get("deduplication", {})
        policy = app.shadow.policy()
        cost = None if unknown else known
        metrics = dict(**result, **{k:audit[k] for k in ("complexity","distribution","segment","input_tokens")},
                       trace_id=tid, case=case["id"], status=row["status"], seconds=row["seconds"],
                       calls=len(calls), unpriced=unknown, known_usd=known, cost_usd=cost,
                       cost_per_card=cost/result["cards"] if cost is not None and result["cards"] else None,
                       cost_per_tp=cost/result["tp"] if cost is not None and result["tp"] else None,
                       bands=policy.assess(row["seconds"],cost),
                       tokens={key:sum((c.get("usage") or {}).get(key,0) for c in calls)
                               for key in ("input_tokens","output_tokens","prompt_tokens")},
                       cached_tokens=sum(((c.get("usage") or {}).get("input_tokens_details") or {}).get("cached_tokens",0) for c in calls),
                       stages=dict(Counter(c.get("stage") for c in calls)),
                       timeouts=sum(c.get("timeout",False) for c in calls),
                       rounds=out.get("debate",{}).get("rounds"), recovery=bool(out.get("recovery")),
                       removed=check.get("removed"), batches=check.get("batching",{}).get("batch_count"),
                       density=row["task_density"])
        with stage("Synthetic benchmark evaluation", **{k:v for k,v in metrics.items()
                    if k not in ("trace_id","case","status")}, http_status=row["status"]):
            pass
    return metrics, row


def report(rows, folder):
    report = {"overall":summarize(rows)}
    for key in ("segment","complexity","distribution","input_tokens","expected"):
        report[key] = {k:summarize([x for x in rows if x[key]==k]) for k in sorted({x[key] for x in rows})}
    (folder/"summary.json").write_text(json.dumps(report,indent=2), encoding="utf8")
    with (folder/"results.csv").open("w",encoding="utf8",newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)


def live(folder, dest, approved_digest):
    import agents.tracing as tracing
    manifest = (folder/"manifest.json").read_bytes()
    if sha256(manifest).hexdigest() != approved_digest:
        raise ValueError("Manifest changed")
    hashes = json.loads(manifest)
    fixtures = []
    for design in plan():
        key = 'synthetic-{input_tokens}-{expected_tasks}'.format(**design)
        case = json.loads((folder/(key+".json")).read_text(encoding="utf8"))
        if case["id"] != key or digest(case) != hashes[key] or any(
                case["audit"][k] != v for k,v in design.items()):
            raise ValueError("Fixture mismatch")
        fixtures.append(case)
    api_key = os.getenv("OPENAI_API_KEY") or dotenv_values(app.ROOT/".env").get("OPENAI_API_KEY")
    if not api_key:
        raise ValueError("No API key")
    dest.mkdir(parents=True, exist_ok=False)
    rows = []
    try:
        with (dest/"runs.jsonl").open("x", encoding="utf8") as stream:
            for case in fixtures:
                metrics, row = execute(case,api_key)
                print(json.dumps(dict(metrics=metrics,run=row)),file=stream,flush=True)
                rows.append(metrics)
                print(case["id"], metrics["status"], metrics["trace_id"],flush=True)
                if any(c.get("status") in (401,403,429) for c in row["calls"]):
                    break
    finally:
        tracing.get_trace_provider().force_flush()
        if rows:
            report(rows,dest)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--live",action="store_true",required=True)
    cli.add_argument("fixtures",type=Path)
    cli.add_argument("destination",type=Path)
    cli.add_argument("--manifest-sha256",required=True)
    args = cli.parse_args()
    live(args.fixtures,args.destination,args.manifest_sha256)
