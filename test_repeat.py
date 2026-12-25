import unittest
from unittest.mock import patch
import app
from evals.repeat import development_cases, measure, run_case
from evals.summarize import summarize
from test_extraction import provider


class RepeatTests(unittest.TestCase):
    def test_mvp_meetings(self):
        self.assertEqual(len(development_cases()), 6)
        cases = development_cases(True)
        self.assertEqual(len(cases), 48)
        self.assertEqual(sum(len(case["expected_actions"]) for case in cases), 59)

    @patch.dict("os.environ", {"OPENAI_API_KEY": "offline-dummy"})
    @patch("requests.post", side_effect=provider)
    def test_graph_route(self, post):
        with app.app.test_client() as client, patch.object(
                app.hybrid, "reconcile", side_effect=lambda reviewed, *a, **kw: reviewed
        ) as reconcile, patch.object(app, "debate") as debate:
            row = run_case(client, {"id": "example", "transcript": "Tim: I'll send the memo."},
                           1, "gpt-6.2-sol", True, hybrid_model="gpt-6.1-terra")
        self.assertEqual(row["status"], 200)
        debate.assert_called_once()
        self.assertEqual(reconcile.call_args.args[4], "gpt-6.1-terra")
        self.assertEqual(reconcile.call_args.kwargs["graph_budget"].limit, app.app.config["LUNA_CONTEXT_TOKENS"] * 35 // 100)

    def test_terra_pricing(self):
        usage = dict(input_tokens=100, input_tokens_details=dict(cached_tokens=20), output_tokens=5)
        self.assertAlmostEqual(measure("gpt-6.1-terra", usage), 106 / 1_000_000)

    def test_luna_long_context_pricing(self):
        for tokens, factor in [(272000, 1), (272001, 2)]:
            usage = dict(input_tokens=tokens, input_tokens_details=dict(cached_tokens=100), output_tokens=40)
            cost = factor * ((tokens - 100) * 0.10 + 1) + (20 if factor == 1 else 30)
            self.assertAlmostEqual(measure("gpt-6-luna", usage), cost / 1_000_000)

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
