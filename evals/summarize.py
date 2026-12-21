"""Summarize a saved live run without calling the provider."""
from collections import Counter
import json
from pathlib import Path
from statistics import median
import sys


def summarize(rows):
    calls = [c for r in rows for c in r["calls"]]
    ok = [r for r in rows if r["status"] == 200]
    actions = [a for r in ok for a in r["output"]["actions"]]
    flags = [v["needs_review"] for a in actions for v in a["agreement"].values()]
    return {
        "requests": len(rows), "success": len(ok),
        "errors": dict(Counter(r["output"].get("error", "Unknown") for r in rows if r["status"] != 200)),
        "validation_reasons": dict(Counter(
            (f["model"] + " / " + f["reason"]) for r in rows
            for f in r.get("validation_failures", []))),
        "duplicates_removed": sum(r["output"].get("deduplication", {}).get("removed", 0) for r in ok),
        "possible_duplicate_groups": sum(r["output"].get("deduplication", {}).get("flagged_groups", 0) for r in ok),
        "recovered_tasks": sum(bool(a.get("validation_errors")) for a in actions),
        "manual_tasks": sum(bool(a.get("needs_review")) for a in actions),
        "reviewer_calls": sum(r["output"].get("reviewer", {}).get("status") in ("completed", "unavailable") for r in ok),
        "predicted_fields": sum(len(a.get("predictions", {})) for a in actions),
        "remaining_fields": sum(len(a.get("required_fields", [])) for a in actions),
        "task_errors": dict(Counter(reason for a in actions for reason in a.get("validation_errors", []))),
        "matching_warnings": sum(bool(r["output"].get("matching_warning")) for r in ok),
        "tasks": len(actions), "flagged": sum(flags), "fields": len(flags),
        "questions": sum(len(r["output"]["questions"]) for r in ok),
        "latency_median_s": median(r["seconds"] for r in rows) if rows else None,
        "calls": dict(Counter(c["model"] for c in calls)),
        "reported_tokens": sum((c.get("usage") or {}).get("total_tokens", 0) for c in calls),
        "estimated_usd": round(sum(c["cost_usd"] or 0 for c in calls), 6),
        "unpriced_calls": sum(c["cost_usd"] is None for c in calls),
    }


def report(folder):
    rows = [json.loads(line) for line in (folder / "runs.jsonl").read_text(encoding="utf8").splitlines()]
    config = json.loads((folder / "config.json").read_text(encoding="utf8"))
    result = {"planned": len(config["cases"]) * config["repeats"], "total": summarize(rows)}
    for case in config["cases"]:
        group = [r for r in rows if r["case"] == case["id"]]
        result[case["id"]] = summarize(group)
    (folder / "summary.json").write_text(json.dumps(result, indent=2), encoding="utf8")
    print(json.dumps(result["total"], indent=2))


if __name__ == "__main__":
    report(Path(sys.argv[1]))
