import json
import unittest
from unittest.mock import patch
import requests
import app
from reviewer import SOL


class ReviewerTests(unittest.TestCase):
    notes = "Nina: I'll send it.\nOmar: I'll take over sending it."

    def decision(self, **changes):
        return dict(index=0, field="owner", decision="determined", value="Omar",
                    evidence=["Omar: I'll take over sending it."], reason="Omar accepts.") | changes

    @patch.dict("os.environ", {"OPENAI_API_KEY": "offline"})
    def run_review(self, decisions, mandatory=False, same=False, invalid=False):
        def extract(notes, model, key):
            task = dict(task="Send it", deadline=None, evidence=[self.notes],
                        owner="Nina" if same or model == app.MODELS[0] else "Omar")
            if invalid:
                task["deadline"] = "Friday"
            return app.validate_review(json.dumps(dict(actions=[task], questions=[])), notes)

        with patch("app.extract", extract), patch("app.structured_request") as request:
            if isinstance(decisions, Exception):
                request.side_effect = decisions
            else:
                request.return_value = json.dumps(dict(decisions=decisions))
            result = app.app.test_client().post("/extract", json=dict(
                model=app.MODELS[0], second_model=app.MODELS[1], transcript=self.notes,
                review_model=SOL, mandatory_review=mandatory))
            self.assertEqual(result.status_code, 200)
            self.assertEqual(request.call_count, 0 if same and not invalid else 1)
            return result.json["actions"][0]

    def test_targets_only_disagreement(self):
        action = self.run_review([self.decision(), self.decision(field="task", value="Invented")])
        self.assertEqual(action["owner"], "Omar")
        self.assertEqual(action["agreement"]["owner"]["confidence"], 0.5)
        self.assertEqual(action["agreement"]["owner"]["votes"], ["Nina", "Omar"])
        self.assertEqual(list(action["predictions"]), ["owner"])
        self.assertFalse(action["needs_review"])
        self.assertEqual(action["task"], "Send it")

    def test_mandatory(self):
        self.assertTrue(self.run_review([self.decision()], mandatory=True)["needs_review"])
        self.assertTrue(self.run_review([], mandatory=True, same=True)["needs_review"])

    def test_unanimous_skips_review(self):
        self.assertFalse(self.run_review([], same=True)["needs_review"])

    def test_fallback(self):
        for rows in [[], requests.Timeout(), [self.decision(evidence=["Invented"])],
                     [self.decision(value="Sam")], [self.decision(decision="undetermined")],
                     [self.decision(), self.decision()], [self.decision(value=5)]]:
            with self.subTest(rows=rows):
                action = self.run_review(rows)
                self.assertEqual(action["required_fields"], ["owner"])
                self.assertIsNone(action["owner"])

    def test_partial_validation_recovery(self):
        action = self.run_review([self.decision(), self.decision(field="deadline", value=5)], invalid=True)
        self.assertEqual(action["required_fields"], ["task", "deadline"])
        self.assertEqual(action["owner"], "Omar")
