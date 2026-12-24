import unittest

import density
from evals.task_density import plan, summarize_density


class DensityTests(unittest.TestCase):
    def test_empty_and_unavailable_are_distinct(self):
        self.assertEqual(density.measure(200, 0), dict(
            tasks=0, tokens_per_task=None, tasks_per_1k_tokens=0))
        self.assertIsNone(density.measure(200, None)["tasks_per_1k_tokens"])

    def test_no_leak_between_requests(self):
        first, second = {}, {}
        with density.tracking(first, 200, "standard"):
            density.record("final", 10)
        with self.assertRaises(ValueError), density.tracking(second, 5000, "extended"):
            raise ValueError()
        self.assertEqual(first["density"]["stages"]["final"]["tokens_per_task"], 20)
        final = second["density"]["stages"]["final"]
        self.assertEqual(final["status"], "failed")
        self.assertIsNone(final["tasks"])

    def test_pool_only_paired_successes(self):
        cases = [{"id": "a", "expected_actions": [{}]}, {"id": "b", "expected_actions": []}]
        def row(key, n, count, status=200):
            return dict(case=key, status=status, output=dict(actions=[{}] * count,
                        density=dict(input_tokens=n, segment="standard")))
        rows = [row("a", 100, 2), row("b", 200, 0), row("a", 500, 0, 502),
                row("unlabeled", 500, 5), dict(status=502, output={})]
        summary = summarize_density(rows, cases)
        self.assertEqual(summary["missing_telemetry"], 1)
        group = summary["standard"]
        self.assertEqual((group["paired"], group["failed"]), (2, 1))
        self.assertEqual(group["pooled"]["expected_tokens_per_task"], 300)
        self.assertEqual(group["pooled"]["extracted_tokens_per_task"], 150)
        self.assertIsNone(summary["extended"]["pooled"])

    def test_grid(self):
        rows = list(plan())
        self.assertEqual(len(rows), 62)
        self.assertEqual(sum(r["segment"] == "standard" for r in rows), 26)
        self.assertTrue(all(r["extracted_tasks"] is None for r in rows))
        self.assertTrue(any(r["input_tokens"] == 200 and r["expected_tasks"] == 10 for r in rows))

    def test_balanced_assignments(self):
        from collections import Counter
        rows = list(plan())
        for field, levels in (("complexity", 3), ("distribution", 5)):
            for key in ("source", "segment", "expected_tasks", "input_tokens"):
                for value in {r[key] for r in rows}:
                    group = [r[field] for r in rows if r[key] == value]
                    counts = Counter(group)
                    self.assertEqual(len(counts), min(levels, len(group)))
                    self.assertLessEqual(max(counts.values()) - min(counts.values()), 1)
        pairs = Counter((r["complexity"], r["distribution"]) for r in rows)
        self.assertEqual(len(pairs), 15)
        self.assertEqual(sorted(pairs.values()), [4] * 13 + [5] * 2)
