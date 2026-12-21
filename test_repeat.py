import unittest
from unittest.mock import patch
import app
from evals.repeat import measure, run_case
from evals.summarize import summarize
from test_extraction import provider


class RepeatTests(unittest.TestCase):
    def test_usage(self):
        usage = {"input_tokens": 100, "input_tokens_details": {"cached_tokens": 20}, "output_tokens": 5}
        self.assertAlmostEqual(measure("gpt-4.1", usage), 210 / 1_000_000)
        self.assertAlmostEqual(measure("text-embedding-3-small", {"prompt_tokens": 50}), 1e-6)
        self.assertIsNone(measure("gpt-4.1", None))

    @patch.dict("os.environ", {"OPENAI_API_KEY": "offline-dummy"})
    @patch("requests.post", side_effect=provider)
    def test_end_to_end_offline(self, post):
        with app.app.test_client() as client:
            row = run_case(client, {"id": "example", "transcript": "Tim: I'll send the memo."}, 1)
        self.assertEqual(row["status"], 200)
        self.assertEqual(len(row["calls"]), 3)
        self.assertNotIn("offline-dummy", str(row))
        failed = dict(status=502, output={"error": "validation"}, calls=[], seconds=1)
        result = summarize([row, failed])
        self.assertEqual(result["success"], 1)
        self.assertEqual(result["errors"], {"validation": 1})
        self.assertEqual(result["fields"], 3)

    @patch.dict("os.environ", {"OPENAI_API_KEY": "offline-dummy"})
    @patch("app.extract", side_effect=ValueError("Unsupported deadline"))
    def test_validation_diagnostics(self, extract):
        with app.app.test_client() as client:
            row = run_case(client, {"id": "example", "transcript": "Test"}, 1)
        self.assertEqual(row["status"], 502)
        self.assertEqual({v["model"] for v in row["validation_failures"]}, set(app.MODELS))
        self.assertTrue(all(v["reason"] == "Unsupported deadline" for v in row["validation_failures"]))
