"""Offline release checks for repeated evaluations."""
from collections import Counter

from pydantic import BaseModel, ConfigDict, Field, ValidationError


class CostMetrics(BaseModel):
    # The summary also contains unrelated metrics, validated separately.
    model_config = ConfigDict(strict=True, allow_inf_nan=False, extra="ignore")

    estimated_usd: float = Field(ge=0)
    unpriced_calls: int = Field(ge=0)


def check_cost_coverage(total: dict) -> str:
    """Check reported pricing coverage only. Passing cannot approve a release."""
    try:
        metrics = CostMetrics.model_validate(total)
    except ValidationError:
        return "BLOCKED_INVALID_COST_METRICS"

    if metrics.unpriced_calls > 0:
        return "BLOCKED_INCOMPLETE_COST"

    return "CONTINUE"


def validate_evaluation(planned, actual, success):
    """Compare (meeting ID, repeat number) pairs independently of row order."""
    if not planned:
        return "BLOCKED_EMPTY_EVALUATION"

    if len(planned) != len(set(planned)):
        return "BLOCKED_DUPLICATE_PLANNED_EVALUATION"

    if Counter(planned) != Counter(actual):
        return "BLOCKED_EVALUATION_MISMATCH"

    if type(success) is not int or len(actual) != success:
        return "BLOCKED_EXECUTION_FAILURE"

    return "CONTINUE"


def check_evaluation_records(config, rows):
    """Use the runner's original plan and observed rows, before aggregation."""
    repeats = config["repeats"]
    if type(repeats) is not int or repeats < 1:
        return "BLOCKED_INVALID_PLAN"
    cases = [case.get("id") for case in config["cases"]]
    if any(not isinstance(case, str) or not case.strip() for case in cases):
        return "BLOCKED_INVALID_PLAN"

    planned = [(case, n) for case in cases for n in range(1, repeats + 1)]
    actual = []
    for row in rows:
        case, n = row.get("case"), row.get("repeat")
        if not isinstance(case, str) or type(n) is not int:
            return "BLOCKED_EVALUATION_MISMATCH"
        actual.append((case, n))
    success = sum(row.get("status") == 200 for row in rows)
    return validate_evaluation(planned, actual, success)


def check_precision_floor(precisions: list[float]) -> str:
    """One unrounded precision per scored run. No averaging across runs."""
    if not precisions:
        return "BLOCKED_INVALID_PRECISION"
    needs_review = False
    for value in precisions:
        if type(value) not in (int, float) or not 0 <= value <= 1:
            return "BLOCKED_INVALID_PRECISION"
        if value < 0.90:
            return "BLOCKED_PRECISION_FLOOR"
        if value < 0.95:
            needs_review = True
    return "REVIEW_REQUIRED" if needs_review else "CONTINUE"
