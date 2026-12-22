"""Synthetic acceptance cases for partial action recovery."""
import json
import unittest
from unittest.mock import patch

import app
from evals.summarize import summarize


class RecoveryTests(unittest.TestCase):
    transcript = "Ava: Send the memo by Thursday."

    def action(self, **changes):
        return dict(task="Send the memo", owner="Ava", deadline="Thursday",
                    evidence=["Send the memo by Thursday."]) | changes

    def review(self, actions):
        return app.validate_review(json.dumps(dict(actions=actions, questions=[])), self.transcript)

    @patch.dict("os.environ", {"OPENAI_API_KEY": "offline-dummy"})
    def extract(self, first, second):
        def fake(transcript, model, key):
            return self.review(first if model == app.MODELS[0] else second)

        with patch("app.extract", fake), patch("requests.post", side_effect=AssertionError("Network")):
            response = app.app.test_client().post("/extract", json=dict(
                transcript=self.transcript, model=app.MODELS[0], second_model=app.MODELS[1]))
        self.assertEqual(response.status_code, 200)
        return response.get_json()

    @patch("matching.embed_tasks", side_effect=lambda texts, key: {
        t: [int(t == other) for other in texts] for t in texts
    })
    def test_nine_valid_one_bad_deadline(self, embed):
        items = [self.action(task=f"Send memo {i}") for i in range(10)]
        items[4]["deadline"] = "Friday"
        result = self.extract(items, items)
        embed.assert_called_once()
        self.assertEqual(len(result["actions"]), 10)
        manual, = [a for a in result["actions"] if a.get("needs_review")]
        self.assertEqual(manual["task"], "Send memo 4")
        self.assertIsNone(manual["deadline"])
        self.assertEqual(manual["validation_errors"], ["Unsupported deadline"])
        stats = summarize([dict(status=200, output=result, seconds=1, calls=[])])
        self.assertEqual((stats["manual_tasks"], stats["fields"], stats["flagged"]), (1, 30, 3))

    @patch("matching.embed_tasks", side_effect=lambda texts, key: {t: [1] for t in texts})
    def test_independent_reasons(self, embed):
        for changes, reasons in [
            ({"task": " "}, ["Missing task"]),
            ({"evidence": []}, ["Missing evidence"]),
            ({"task": "", "evidence": [], "deadline": "Friday"},
             ["Missing task", "Missing evidence", "Unsupported deadline"]),
        ]:
            with self.subTest(changes=changes):
                item, = self.extract([self.action(**changes)], [])["actions"]
                self.assertEqual(item["validation_errors"], reasons)
                self.assertTrue(item["needs_review"])
                self.assertEqual(item["match"]["method"], "unmatched")
                self.assertEqual(set(item["agreement"]), {"task", "owner", "deadline"})
                self.assertTrue(all(v["needs_review"] for v in item["agreement"].values()))

        embed.assert_called_once_with(["Send the memo"], "offline-dummy")

    def test_missing_keys_do_not_discard_neighbors(self):
        invalid = {"owner": None, "deadline": None}
        good = self.action()
        result = self.extract([invalid, good], [good])
        self.assertEqual(len(result["actions"]), 2)
        self.assertEqual(result["actions"][1]["validation_errors"], ["Missing task", "Missing evidence"])

    def test_one_invalid_counterpart(self):
        task, = self.extract([self.action(evidence=["Invented"])], [self.action()])["actions"]
        self.assertEqual(task["validation_errors"], ["Unsupported evidence"])
        self.assertEqual(task["evidence"], ["Send the memo by Thursday."])
        self.assertEqual(task["owner"], "Ava")

    def test_default_matches_flagged_paraphrase_before_review(self):
        with patch("matching.embed_tasks", side_effect=lambda texts, key: {t: [1] for t in texts}):
            result = self.extract([self.action(evidence=["Invented"])],
                                  [self.action(task="Email the memo")])
        card, = result["actions"]
        self.assertEqual(card["match"]["method"], "semantic")
        self.assertEqual(card["agreement"]["task"]["votes"], ["Send the memo", "Email the memo"])
        self.assertTrue(card["needs_review"])
        self.assertEqual(card["validation_errors"], ["Unsupported evidence"])

    def test_bad_envelope_still_fails(self):
        with self.assertRaises(ValueError):
            app.validate_review('{"actions": "invalid", "questions": []}', self.transcript)
