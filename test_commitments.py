"""Offline regression tests for compound commitments and their boundaries."""
import json
from unittest import TestCase
from unittest.mock import Mock, patch

import app
import hybrid
import reviewer
from commitments import POLICY, shared_sentence
from test_reconciliation import card


class CommitmentTests(TestCase):
    cases = {c["id"]: c for c in json.loads(
        (app.ROOT / "evals" / "expanded.json").read_text(encoding="utf8"))}
    sample = cases["compound-shared-deadline"]
    text = sample["transcript"]
    task = sample["expected_actions"][0]["task"]
    parts = ["Review the financial report", "Book the conference room"]

    def split(self):
        return [card(t, owner="Bea", deadline="Tuesday", evidence=[self.text]) for t in self.parts]

    def test_policy_in_all_prompts(self):
        for prompt in (app.INSTRUCTIONS, reviewer.PROMPT, hybrid.PROMPT):
            self.assertIn(POLICY, prompt)
        for name in ("verbs", "numbered", "channels", "portals", "audiences", "editions"):
            self.assertEqual(len(self.cases[name]["expected_actions"]), 1)

    def test_separate_boundaries(self):
        for name in ("different-owners", "different-deadlines", "independent"):
            case = self.cases["compound-" + name]
            self.assertEqual(len(case["expected_actions"]), 2)
            cards = [card(**a, evidence=[case["transcript"]]) for a in case["expected_actions"]]
            self.assertIsNone(shared_sentence(cards, case["transcript"]))
        cards = self.split()
        for c in cards:
            c["deadline"] = None
            c["evidence"] = [self.cases["compound-no-deadline"]["transcript"]]
        self.assertTrue(shared_sentence(cards, cards[0]["evidence"][0]))

    @patch.dict("os.environ", {"OPENAI_API_KEY": "offline"})
    @patch("matching.embed_tasks", side_effect=AssertionError("Unexpected embedding"))
    def test_luna_combines_unrelated_actions_without_similarity(self, embed):
        def respond(*args, **kwargs):
            if kwargs["name"] == "meeting_review":
                self.assertIn(POLICY, kwargs["instructions"])
                return json.dumps(dict(actions=[dict(task=t, owner="Bea", deadline="Tuesday",
                    recipient=None, evidence=[self.text]) for t in self.parts], questions=[]))
            self.assertEqual(kwargs["name"], "semantic_duplicate_review")
            self.assertEqual(json.loads(args[0])["compound_pairs"], [[0, 1]])
            return json.dumps(dict(distinct_ids=[], groups=[dict(ids=[0, 1], decision="combine",
                quote=self.text, reason="One continuous commitment.")]))
        with patch("app.structured_request", side_effect=respond) as calls:
            response = app.app.test_client().post("/extract", json=dict(transcript=self.text,
                model=app.MODELS[0], second_model=app.MODELS[1], review_model=reviewer.SOL))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(calls.call_count, 3)
        item, = response.json["actions"]
        self.assertEqual(item["task"], self.task)
        self.assertEqual(item["deadline"], "Tuesday")
        self.assertEqual(len(item["merged_from"]), 2)
        self.assertFalse(item["needs_review"])

    def test_sol_consolidates_matching_task_decisions(self):
        cards = self.split()
        for c in cards:
            c["agreement"] = {"task": dict(confidence=0.5, votes=[c["task"]])}
        request = Mock(return_value=json.dumps(dict(decisions=[
            dict(index=i, field="task", value=self.task, decision="determined",
                 evidence=[self.text], reason="Both actions are one commitment.")
            for i in range(2)])))
        result = reviewer.review_flags(dict(actions=cards), self.text, reviewer.SOL,
            "offline", True, request, app.source_quote, self.text)
        item, = result["actions"]
        self.assertEqual(item["task"], self.task)
        self.assertTrue(item["needs_review"])
        self.assertEqual(len(item["merged_from"]), 2)

    def test_invalid_consolidation_preserves_both(self):
        request = Mock(return_value=json.dumps(dict(distinct_ids=[], groups=[
            dict(ids=[0, 1], decision="combine", quote="Invented.", reason="Unsupported.")])))
        result = hybrid.reconcile(dict(actions=self.split()), self.text, "offline", request)
        self.assertEqual(len(result["actions"]), 2)
        self.assertTrue(all(c["needs_review"] for c in result["actions"]))
