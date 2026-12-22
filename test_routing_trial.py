"""Controlled comparisons with fixed predictions, similarities and reviewer output."""
import json
import unittest
from unittest.mock import Mock, patch

import app
from evals.paired import compare
from orchestration import compare_reviews
from reviewer import review_flags, SOL
from test_extraction import provider


class RoutingTrialTests(unittest.TestCase):
    notes = "Ava: I'll send the memo by Thursday."

    def review(self, task, **changes):
        action = dict(task=task, owner="Ava", deadline="Thursday", evidence=[self.notes]) | changes
        return app.validate_review(json.dumps(dict(actions=[action], questions=[])), self.notes)

    def match(self, a, b, trial=True, score=0.85):
        with patch("matching.embed_tasks", side_effect=lambda texts, key: {t:[1] for t in texts}), patch(
                "matching.cosine_similarity", return_value=score):
            return compare_reviews([a, b], self.notes, key="offline", weighted=True, match_all=trial)

    def finish(self, result, decisions=(), model=SOL, mandatory=False):
        request = Mock(return_value=json.dumps(dict(decisions=decisions)))
        return review_flags(result, self.notes, model, "offline", mandatory, request,
                            app.source_quote, self.notes)

    def test_invalid_paraphrase_can_pair_but_cannot_auto_pass(self):
        a = self.review("Send memo", evidence=["Invented"])
        b = self.review("Email memo")
        self.assertEqual(len(self.match(a, b, False)["actions"]), 2)
        card, = self.finish(self.match(a, b), model=None)["actions"]
        self.assertEqual(card["match"]["method"], "semantic")
        self.assertEqual(card["validation_errors"], ["Unsupported evidence"])
        self.assertEqual(card["evidence"], [self.notes])
        self.assertTrue(card["needs_review"])
        self.assertEqual(len(card["required_fields"]), 3)
        self.assertTrue(all(v["confidence"] == 1 and v["needs_review"] for v in card["agreement"].values()))

    def test_invalid_deadline_reviewed_even_when_both_are_null_after_validation(self):
        a = self.review("Send memo", deadline="Friday")
        result = self.match(a, a)
        card, = self.finish(result, [dict(index=0, field="deadline", decision="determined",
            value="Thursday", evidence=[self.notes], reason="Explicit deadline.")])["actions"]
        self.assertEqual(card["match"]["method"], "exact")
        self.assertEqual(card["agreement"]["deadline"]["votes"], [None, None])
        self.assertEqual(card["predictions"]["deadline"]["value"], "Thursday")
        self.assertTrue(card["needs_review"])
        self.assertEqual(card["required_fields"], ["task", "owner"])

    def test_missing_task_remains_unmatched(self):
        a = self.review("")
        with patch("matching.embed_tasks") as embed:
            result = compare_reviews([a, a], self.notes, key="offline", match_all=True)
            embed.assert_not_called()
        self.assertEqual(len(result["actions"]), 2)
        for card in self.finish(result)["actions"]:
            self.assertTrue(card["needs_review"])
            self.assertEqual(card["match"]["method"], "unmatched")

    def test_other_gates_still_reject(self):
        a = self.review("Send memo", evidence=[])
        b = self.review("Email memo")
        for candidate, score in [(b, 0.8499), (self.review("Email memo", owner="Bo"), 0.86)]:
            cards = self.finish(self.match(a, candidate, score=score))["actions"]
            self.assertEqual(len(cards), 2)
            self.assertTrue(all(c["needs_review"] for c in cards))

    def test_ambiguous_paraphrases_remain_separate(self):
        a = self.review("Send memo", evidence=[])
        b = self.review("Email memo")
        b.actions.append(self.review("Forward memo").actions[0])
        cards = self.finish(self.match(a, b))["actions"]
        self.assertEqual(len(cards), 3)
        self.assertTrue(all(c["match"]["method"] == "unmatched" for c in cards))

    @patch.dict("os.environ", {"OPENAI_API_KEY": "offline"})
    @patch("requests.post", side_effect=provider)
    def test_paired_runner_reuses_identical_requests(self, post):
        rows = compare({"transcript": self.notes}, routing_trial=True)
        # Both mock extractors missed Thursday. One Sol request is shared across arms.
        self.assertEqual(post.call_count, 4)
        jobs = [call.kwargs["json"] for call in post.call_args_list
                if call.kwargs["json"]["model"] == SOL]
        self.assertEqual(len(jobs), 1)
        self.assertEqual(json.loads(jobs[0]["input"])["items"][0]["fields"], ["deadline"])
        self.assertEqual(rows["baseline"]["after"], rows["proposed"]["after"])
        self.assertEqual(rows["proposed"]["counts"], dict(inputs=2, issues=0))
