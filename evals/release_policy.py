"""Offline release policy for a reviewed, aggregate-only benchmark report."""
import argparse
from fractions import Fraction
import json
import os
from pathlib import Path
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from evals.release_gates import check_precision_floor


Count = Annotated[int, Field(ge=0)]
Positive = Annotated[int, Field(gt=0)]


class StrictRecord(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid", allow_inf_nan=False)


class Round(StrictRecord):
    predicted: Positive
    matched: Count
    flagged: Count
    duplicates: Count


class Benchmark(StrictRecord):
    revision: str = Field(pattern=r"^[0-9a-f]{40}$")
    meetings: Positive
    expected_per_round: Positive
    repeats: Positive
    requests: Positive
    success: Count
    sample_and_coverage_verified: Literal[True]
    evaluation_integrity: Literal["CONTINUE"]
    estimated_usd: float = Field(ge=0)
    unpriced_calls: Count
    latency_p95_s: float = Field(ge=0)
    rounds: list[Round] = Field(min_length=1)


def evaluate(data, revision):
    """Trust reviewed counts only for the requested revision. No provider calls."""
    try:
        report = Benchmark.model_validate(data)
    except ValidationError:
        return {"decision": "BLOCKED", "blocked": ["INVALID_REPORT"]}

    invalid = []
    if report.revision != revision:
        invalid.append("REVISION_MISMATCH")
    if report.repeats != len(report.rounds) or report.requests != report.meetings * report.repeats:
        invalid.append("INCOMPLETE_PLAN")
    if report.success != report.requests:
        invalid.append("EXECUTION_ERRORS")
    if report.unpriced_calls:
        invalid.append("INCOMPLETE_COST")
    if any(r.matched > report.expected_per_round or r.matched + r.duplicates > r.predicted
           or r.flagged > r.predicted for r in report.rounds):
        invalid.append("INVALID_COUNTS")
    if invalid:
        return {"decision": "BLOCKED", "blocked": invalid}

    blocked, review = [], []
    precision = [Fraction(r.matched, r.predicted) for r in report.rounds]
    average = sum(precision) / report.repeats
    cards = sum(r.predicted for r in report.rounds)
    recall = Fraction(sum(r.matched for r in report.rounds), report.expected_per_round * report.repeats)
    flagged = Fraction(sum(r.flagged for r in report.rounds), cards)
    duplicates = Fraction(sum(r.duplicates for r in report.rounds), cards)
    cost = report.estimated_usd / report.requests

    individual = check_precision_floor([float(p) for p in precision])
    if individual.startswith("BLOCKED"):
        blocked.append("INDIVIDUAL_PRECISION")
    elif individual == "REVIEW_REQUIRED":
        review.append("INDIVIDUAL_PRECISION")

    for name, value in (("AVERAGE_PRECISION", average), ("RECALL", recall)):
        if value * 100 < 90:
            blocked.append(name)
        elif value * 100 < 95:
            review.append(name)

    for name, value, limit, maximum in (("HUMAN_REVIEW", flagged, 5, 10),
                                        ("DUPLICATES", duplicates, 3, 5)):
        if value * 100 > maximum:
            blocked.append(name)
        elif value * 100 > limit:
            review.append(name)

    if Fraction(str(report.estimated_usd)) * 100 > 2 * report.requests:
        review.append("COST_PER_MEETING")
    if report.latency_p95_s > 15:
        review.append("P95_LATENCY")

    return {
        "decision": "BLOCKED" if blocked else "REVIEW_REQUIRED" if review else "APPROVED",
        "blocked": blocked, "review": review,
        "metrics": {"average_precision": float(average), "worst_precision": float(min(precision)),
                    "recall": float(recall), "human_review": float(flagged),
                    "duplicate_rate": float(duplicates), "cost_per_meeting_usd": cost,
                    "latency_p95_s": report.latency_p95_s},
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--revision", required=True)
    parser.add_argument("--report", type=Path, help="Otherwise read REVIEWED_METRICS from the environment")
    args = parser.parse_args()
    try:
        raw = args.report.read_text(encoding="utf8") if args.report else os.environ["REVIEWED_METRICS"]
        result = evaluate(json.loads(raw), args.revision)
    except (KeyError, OSError, ValueError):
        result = {"decision": "BLOCKED", "blocked": ["UNREADABLE_REPORT"]}
    message = json.dumps(result, indent=2)
    print(message)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf8") as summary:
            summary.write("## Release policy for reviewed metrics\n\n```json\n" + message + "\n```\n")
    return {"APPROVED": 0, "REVIEW_REQUIRED": 2, "BLOCKED": 1}[result["decision"]]


if __name__ == "__main__":
    raise SystemExit(main())
