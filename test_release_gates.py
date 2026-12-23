import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from evals.release_gates import check_cost_coverage, check_precision_floor, validate_evaluation
from evals.summarize import report, summarize


class CostCoverageTests(unittest.TestCase):
    def test_valid_estimate(self):
        for cost in (0, 0.25, 100.0):
            with self.subTest(cost=cost):
                total = {"estimated_usd": cost, "unpriced_calls": 0, "tasks": 5}
                self.assertEqual(check_cost_coverage(total), "CONTINUE")

    def test_partial_estimate_from_summarizer(self):
        total = summarize([{
            "status": 200, "seconds": 1, "output": {"actions": [], "questions": []},
            "calls": [{"model": "mock", "cost_usd": cost} for cost in (0.004, None, 0.003)],
        }])
        self.assertEqual(total["estimated_usd"], 0.007)
        self.assertEqual(check_cost_coverage(total), "BLOCKED_INCOMPLETE_COST")

    def test_invalid_metrics(self):
        for total in [
            {}, {"unpriced_calls": 0}, {"estimated_usd": 0.1},
            *({"estimated_usd": x, "unpriced_calls": 0}
              for x in (None, -1, "0.3", float("nan"), float("inf"))),
            *({"estimated_usd": 0.2, "unpriced_calls": x}
              for x in (None, -1, False, 0.5, "0")),
        ]:
            with self.subTest(total=total):
                self.assertEqual(check_cost_coverage(total), "BLOCKED_INVALID_COST_METRICS")


class IntegrityTests(unittest.TestCase):
    def test_plan_and_execution(self):
        a, b = ("A", 1), ("A", 2)
        for planned, actual, success, expected in [
            ([], [], 0, "BLOCKED_EMPTY_EVALUATION"),
            ([a, a], [a, a], 2, "BLOCKED_DUPLICATE_PLANNED_EVALUATION"),
            ([a, b], [a, a], 2, "BLOCKED_EVALUATION_MISMATCH"),
            ([a, b], [a], 1, "BLOCKED_EVALUATION_MISMATCH"),
            ([a], [a, b], 2, "BLOCKED_EVALUATION_MISMATCH"),
            ([a, b], [a, b], 1, "BLOCKED_EXECUTION_FAILURE"),
            ([a, b], [b, a], 2, "CONTINUE"),
        ]:
            with self.subTest(expected=expected, actual=actual):
                self.assertEqual(validate_evaluation(planned, actual, success), expected)

    def test_saved_summary(self):
        with TemporaryDirectory() as directory:
            folder = Path(directory)
            config = {"cases": [{"id": "A"}], "repeats": 2}
            (folder / "config.json").write_text(json.dumps(config))
            row = {"case": "A", "status": 200, "seconds": 1,
                   "calls": [{"model": "mock", "cost_usd": 0.01}],
                   "output": {"actions": [], "questions": []}}
            for repeats, expected in [([2, 1], "CONTINUE"), ([1, 1], "BLOCKED_EVALUATION_MISMATCH")]:
                lines = [json.dumps(dict(row, repeat=n)) for n in repeats]
                (folder / "runs.jsonl").write_text("\n".join(lines))
                report(folder)
                total = json.loads((folder / "summary.json").read_text())["total"]
                self.assertEqual(total["evaluation_integrity"], expected)
                self.assertEqual(total["cost_coverage"], "CONTINUE")


class PrecisionTests(unittest.TestCase):
    def test_floor(self):
        self.assertEqual(check_precision_floor([1, 0.95]), "CONTINUE")
        for value in (0.89999, 0.89, 0):
            self.assertEqual(check_precision_floor([1, value, 1]), "BLOCKED_PRECISION_FLOOR")

    def test_review_range(self):
        for scores in ([0.90], [0.90001], [0.94999], [0.98, 0.97, 0.92], [0.90, 0.95]):
            self.assertEqual(check_precision_floor(scores), "REVIEW_REQUIRED")

    def test_review_cannot_hide_a_block(self):
        for scores in ([0.90, 0.89], [0.89, 0.90], [0.94, 0.89]):
            self.assertEqual(check_precision_floor(scores), "BLOCKED_PRECISION_FLOOR")
        self.assertEqual(check_precision_floor([0.90, None]), "BLOCKED_INVALID_PRECISION")

    def test_missing_or_invalid(self):
        for scores in ([], [None], [True], ["0.95"], [float("nan")], [1.05], [-1]):
            self.assertEqual(check_precision_floor(scores), "BLOCKED_INVALID_PRECISION")
