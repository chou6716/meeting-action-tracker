import json
import unittest
from unittest.mock import Mock, patch

import requests
import app
from dedup import MODEL, check_duplicates
from test_reconciliation import card


class DuplicateTests(unittest.TestCase):
    quote = "Ash: Thanks, Dee. I'll archive the training notes."

    def archive(self, **changes):
        return card(**(dict(task="Archive the training notes", owner="Ash", deadline=None,
                            evidence=[self.quote], recipient=None, needs_review=True,
                            required_fields=["deadline"]) | changes))

    def plan(self, **changes):
        group = dict(ids=[0, 1], decision="merge", quote=self.quote, reason="One commitment.")
        return json.dumps(dict(distinct_ids=[], groups=[group | changes]))

    def check(self, answer, **changes):
        request = Mock()
        if isinstance(answer, Exception):
            request.side_effect = answer
        else:
            request.return_value = answer
        result = dict(actions=[self.archive(), self.archive(**changes)])
        return check_duplicates(result, self.quote, "dummy", request)

    def test_keeps_merged_sources_and_confirmation(self):
        merged, = self.check(self.plan(), task="Archive notes received from Dee", mandatory=True)["actions"]
        self.assertEqual(len(merged["merged_from"]), 2)
        self.assertTrue(merged["needs_review"] and merged["mandatory"])
        self.assertEqual(merged["required_fields"], ["deadline"])

    def test_uncertain_or_unsupported(self):
        for answer in [self.plan(decision="review"), self.plan(quote="Invented source here.")]:
            cards = self.check(answer)["actions"]
            self.assertEqual(len(cards), 2)
            self.assertTrue(all(c["possible_duplicate"] for c in cards))

    def test_conflicts(self):
        for changes in [dict(owner="Dee"), dict(deadline="Friday"), dict(evidence=[]),
                        dict(required_fields=["owner"]), dict(owner=None)]:
            self.assertEqual(len(self.check(self.plan(), **changes)["actions"]), 2)

    def test_recipient_guard(self):
        for recipient, count in [("Sales", 2), (None, 1)]:
            result = dict(actions=[self.archive(recipient="Finance"), self.archive(recipient=recipient)])
            check_duplicates(result, self.quote, "dummy", Mock(return_value=self.plan()))
            self.assertEqual(len(result["actions"]), count)
            if count == 1:
                self.assertIsNone(result["actions"][0]["recipient"])

    def test_invalid_plan_or_timeout_retains_all(self):
        for answer in [requests.Timeout(), "{}", self.plan(ids=[0,0]), self.plan(ids=[0,2]),
                       self.plan(ids=[1]), '{"distinct_ids":[1],"groups":[]}']:
            result = self.check(answer)
            self.assertEqual(result["deduplication"]["status"], "unavailable")
            self.assertEqual(len(result["actions"]), 2)
            self.assertTrue(all(c["possible_duplicate"] for c in result["actions"]))

    def test_small_meeting_skips_call(self):
        request = Mock()
        for actions in [[], [self.archive()]]:
            check_duplicates(dict(actions=actions), self.quote, "dummy", request)
        request.assert_not_called()

    @patch.dict("os.environ", {"OPENAI_API_KEY": "dummy"})
    def test_route_all_cards_after_review(self):
        items = [self.archive(), self.archive()]
        with patch("app.extract_pair", return_value=dict(actions=items)), patch(
                "app.structured_request", return_value=self.plan()) as request:
            response = app.app.test_client().post("/extract", json=dict(
                transcript=self.quote, model=app.MODELS[0], second_model=app.MODELS[1],
                review_model=app.reviewer.SOL, hybrid_model=None))
        self.assertEqual(response.status_code, 200)
        request.assert_not_called()
        self.assertEqual(response.json["deduplication"]["method"], "jaccard")
        self.assertEqual(response.json["actions"][0]["merge_score"], 1.0)
        self.assertEqual(response.json["deduplication"]["removed"], 1)
