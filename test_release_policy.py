import unittest

from evals.release_policy import evaluate
from evals.summarize import summarize

SHA = "a" * 40


def benchmark(**changes):
    return dict({
        "revision": SHA, "meetings": 100, "expected_per_round": 200, "repeats": 3,
        "requests": 300, "success": 300, "evaluation_integrity": "CONTINUE",
        "sample_and_coverage_verified": True,
        "estimated_usd": 6, "unpriced_calls": 0, "latency_p95_s": 15,
        "rounds": [dict(predicted=200, matched=190, flagged=10, duplicates=6) for _ in range(3)]
    }, **changes)


class PolicyTests(unittest.TestCase):
    def test_inclusive_pass(self):
        self.assertEqual(evaluate(benchmark(), SHA)["decision"], "APPROVED")

    def test_soft_limits(self):
        report = benchmark(estimated_usd=6.001, latency_p95_s=15.01)
        result = evaluate(report, SHA)
        self.assertEqual(result["decision"], "REVIEW_REQUIRED")
        self.assertEqual(result["review"], ["COST_PER_MEETING", "P95_LATENCY"])

    def test_review_boundaries(self):
        report = benchmark()
        for r in report["rounds"]:
            r.update(matched=180, flagged=20, duplicates=10)
        result = evaluate(report, SHA)
        self.assertEqual(result["decision"], "REVIEW_REQUIRED")
        self.assertEqual(len(result["review"]), 5)

    def test_collect_failures_and_keep_warnings(self):
        report = benchmark(latency_p95_s=16)
        for r in report["rounds"]:
            r.update(matched=179, flagged=21, duplicates=11)
        result = evaluate(report, SHA)
        self.assertEqual(result["decision"], "BLOCKED")
        self.assertEqual(len(result["blocked"]), 5)
        self.assertEqual(result["review"], ["P95_LATENCY"])

    def test_good_average_cannot_hide_run(self):
        report = benchmark()
        for r, count in zip(report["rounds"], [200, 200, 184]):
            r.update(matched=count, duplicates=0)
        self.assertEqual(evaluate(report, SHA)["review"], ["INDIVIDUAL_PRECISION"])
        report["rounds"][2]["matched"] = 179
        self.assertEqual(evaluate(report, SHA)["blocked"], ["INDIVIDUAL_PRECISION"])

    def test_invalid_evidence(self):
        for key, value in [("estimated_usd", None), ("latency_p95_s", None),
                           ("latency_p95_s", float("nan")), ("rounds", []),
                           ("revision", "b"*40), ("unpriced_calls", 1), ("success", 299),
                           ("requests", 301), ("sample_and_coverage_verified", False),
                           ("evaluation_integrity", "BLOCKED"), ("repeats", 4)]:
            with self.subTest(key=key):
                self.assertEqual(evaluate(benchmark(**{key: value}), SHA)["decision"], "BLOCKED")
        report = benchmark()
        report["rounds"][0]["duplicates"] = 12
        self.assertEqual(evaluate(report, SHA)["decision"], "BLOCKED")

    def test_nearest_rank(self):
        rows = [dict(seconds=i, status=200, calls=[], output=dict(actions=[], questions=[]))
                for i in range(20, 0, -1)]
        self.assertEqual(summarize(rows)["latency_p95_s"], 19)
        self.assertIsNone(summarize([])["latency_p95_s"])
        rows[0].pop("seconds")
        self.assertIsNone(summarize(rows)["latency_p95_s"])
