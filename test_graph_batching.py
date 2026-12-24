"""Deterministic batching and failure isolation. Never call a provider."""
from collections import Counter
from itertools import combinations
import json
import random
import unittest
from unittest.mock import patch

import requests

from batch_reconciliation import review_batches
from evals.batch_evals import fixed_vectors, run
from graph_batching import partition
from hybrid import Plan
from token_budget import Budget, LunaWindow


def payload(edges):
    return dict(transcript="Full meeting", candidate_pairs=edges, compound_pairs=edges[:1],
                replacement_pairs=edges[-1:],
                cards=[dict(id=i, task="Task") for i in sorted({v for e in edges for v in e})])


def answer(body, group=None):
    cards = json.loads(body)["cards"]
    return json.dumps(dict(distinct_ids=[c["id"] for c in cards if c["id"] not in (group or [])],
                           groups=[dict(ids=group, decision="merge", quote="Full meeting",
                                        reason="Restated")] if group else []))


class BatchTests(unittest.TestCase):
    def test_single_request_unchanged(self):
        data = payload([(0,1),(2,3)])
        batches, blocked, count = partition(data, Budget(2000, 0))
        self.assertEqual((batches, blocked, count), ([data], set(), 2))

    def test_edge_coverage_and_metadata(self):
        rng = random.Random(47)
        for n in range(4, 23):
            edges = [e for e in combinations(range(n), 2) if rng.random() < 0.35]
            if not edges:
                continue
            data = payload(edges)
            budget = Budget(1150, 100)
            batches, blocked, _ = partition(data, budget, max_batches=300)
            self.assertFalse(blocked)
            for key in ("candidate_pairs", "compound_pairs", "replacement_pairs"):
                self.assertEqual(Counter(data[key]), Counter(e for b in batches for e in b[key]))
            for b in batches:
                self.assertLessEqual(budget.required(b), budget.limit)
                self.assertEqual({i for e in b["candidate_pairs"] for i in e},
                                 {c["id"] for c in b["cards"]})
                self.assertEqual(b["transcript"], data["transcript"])

    def test_shared_card_cannot_be_removed_twice(self):
        data = payload([(0,1),(1,2)])
        def send(body):
            return answer(body, json.loads(body)["candidate_pairs"][0])
        info = {}
        groups, blocked = review_batches(data, Budget(450, 0), send, Plan, info)
        self.assertEqual(groups, [])
        self.assertEqual(blocked, {0,1,2})
        self.assertEqual(info["batching"]["conflicting_decisions"], 1)

    def test_conflict_review_can_resolve_subset(self):
        data = payload([(0,1),(1,2),(2,3),(3,4),(4,5)])
        def send(body):
            edges = json.loads(body)["candidate_pairs"]
            return answer(body, [2,3] if [2,3] in edges else [1,2] if [1,2] in edges else None)
        info = {}
        groups, blocked = review_batches(data, Budget(575,0), send, Plan, info)
        self.assertEqual(info["batching"]["conflict_calls"], 1)
        self.assertFalse(blocked)
        self.assertEqual([g.ids for g in groups], [[2,3]])

    def test_invalid_response_isolated(self):
        data = payload([(0,1),(2,3)])
        def send(body):
            if json.loads(body)["cards"][0]["id"] == 0:
                return '{"distinct_ids":[0,0],"groups":[]}'
            return answer(body, [2,3])
        info = {}
        groups, blocked = review_batches(data, Budget(450,0), send, Plan, info)
        self.assertEqual(blocked, {0,1})
        self.assertEqual(groups[0].ids, [2,3])
        self.assertEqual(info["batching"]["failure_counts"], {"invalid_plan":1})

    def test_timeout_retry_and_exhaustion(self):
        data = payload([(0,1)])
        for succeeds in (True, False):
            seen = []
            def send(body):
                seen.append(body)
                if succeeds and len(seen) == 2:
                    return answer(body)
                raise requests.Timeout()
            info = {}
            _, blocked = review_batches(data, Budget(2000,0), send, Plan, info)
            self.assertEqual(blocked, set() if succeeds else {0,1})
            self.assertEqual(len(seen), 2)
            self.assertEqual(info["batching"]["retry_count"], 1)

    def test_dynamic_window_and_safety_margin(self):
        self.assertEqual(LunaWindow().limit, 367_500)
        self.assertEqual(LunaWindow(100_003).limit, 35_001)
        for invalid in (0, -5, 1.1, True):
            with self.assertRaises(ValueError):
                LunaWindow(invalid)
        with self.assertRaises(ValueError):
            LunaWindow(margin_points=40)

    @patch("token_budget.local_encoding", return_value=None)
    def test_offline_fallback_and_exact_fit(self, _):
        pair = payload([(0, 1)])
        pair["transcript"] = "Meeting notes. " * 2000
        old = Budget.for_request(10_000, "prompt", Plan)
        self.assertEqual(partition(pair, old)[1], {0, 1})
        budget = Budget.for_request(LunaWindow(), "prompt", Plan)
        self.assertEqual(budget.estimator, "utf8_upper_bound")
        needed = budget.required(pair)
        self.assertLess(needed, budget.limit)
        for n, blocked in [(needed, set()), (needed - 1, {0, 1})]:
            window = LunaWindow((100 * n + 34) // 35)
            test = Budget.for_request(window, "prompt", Plan)
            self.assertEqual(test.limit, n)
            self.assertEqual(partition(pair, test)[1], blocked)

    @patch("token_budget.local_encoding")
    def test_estimate_includes_transcript_and_output(self, local):
        enc = local.return_value
        enc.name = "stub"
        enc.encode_ordinary.side_effect = lambda s: s.split()
        pair = payload([(0, 1)])
        pair["transcript"] = "Meeting notes <|endoftext|>"
        budget = Budget.for_request(LunaWindow(), "sample prompt", Plan)
        self.assertEqual(budget.estimator, "stub")
        self.assertEqual(budget.required(pair), budget.overhead +
                         len(json.dumps(pair, ensure_ascii=False).split()) + 2 * 96)
        self.assertIn(pair["transcript"], enc.encode_ordinary.call_args.args[0])

    def test_minimum_request_cannot_fit(self):
        data = payload([(0,1)])
        _, blocked, _ = partition(data, Budget(100,100))
        self.assertEqual(blocked, {0,1})

    def test_request_cap_preserves_unscheduled_ids(self):
        batches, blocked, _ = partition(payload([(0,1),(2,3)]), Budget(450,0), max_batches=1)
        self.assertEqual(len(batches), 1)
        self.assertEqual(blocked, {2,3})

    @patch("matching.embed_tasks", fixed_vectors)
    def test_graph_under_simulated_limit(self):
        for shape in ("independent","chain","star","mixed","dense"):
            with self.subTest(shape=shape):
                for mode in ("single","graph","capped"):
                    s = run(shape,8,mode,7000,"offline",False)
                    if mode == "capped" and s["peak"] > 7000:
                        self.assertEqual(s["flagged"],s["input_cards"])
                    else:
                        self.assertEqual((s["correct"],s["returned"],s["flagged"]), (8,8,0))
                    if mode == "graph":
                        self.assertLessEqual(s["peak"],7000)
