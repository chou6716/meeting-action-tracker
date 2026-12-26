import unittest
from unittest.mock import patch
import app
import extraction_cost as costs
from test_extraction import provider


class CostTests(unittest.TestCase):
    def test_estimate_boundaries(self):
        with patch("requests.post", side_effect=AssertionError("Provider access")):
            self.assertIsNone(costs.estimate(0))
            last = 0
            for n in range(1, 10002):
                r = costs.estimate(n)
                self.assertTrue(0 <= r["low"] < r["high"])
                self.assertGreaterEqual(r["high"], last)
                last = r["high"]
            self.assertGreater(costs.estimate(5000)["high"], costs.estimate(4999)["high"])

    def test_cost_is_opt_in(self):
        with app.app.test_client() as client, patch("shadow.count_tokens", return_value=2500):
            data = client.post("/token-count", json=dict(transcript="test", include_cost=True)).json
            self.assertEqual(data["cost_range_usd"], costs.estimate(2500))

    def test_complete_and_partial(self):
        ledger = costs.Ledger()
        ledger.begin("gpt-4.1-mini")(dict(input_tokens=1000, output_tokens=100))
        ledger.begin("gpt-4.1")(dict(input_tokens=1000, output_tokens=100,
                                      input_tokens_details=dict(cached_tokens=100)))
        ledger.begin("gpt-6.2-sol")(dict(input_tokens=1000, output_tokens=100))
        ledger.begin("gpt-6.1-terra")(dict(input_tokens=1000, output_tokens=100))
        ledger.begin("text-embedding-3-small")(dict(prompt_tokens=100))
        self.assertAlmostEqual(ledger.total(), .00056 + .00265 + .003 + .0015 + .000002)
        ledger.begin("gpt-4.1")
        self.assertIsNone(ledger.total())

    def test_invalid_usage(self):
        for usage in (None, {}, {"input_tokens": 10}, {"input_tokens": False, "output_tokens": 1},
                      {"input_tokens": 10, "output_tokens": -2},
                      {"input_tokens": 10, "output_tokens": 2, "total_tokens": 1},
                      {"input_tokens": 10, "output_tokens": 2, "input_tokens_details": {"cached_tokens": 15}}):
            self.assertIsNone(costs.priced_usage("gpt-4.1", usage))
        self.assertIsNone(costs.priced_usage("unknown", dict(input_tokens=10, output_tokens=1)))

    @patch.dict("os.environ", {"OPENAI_API_KEY": "offline-dummy"})
    @patch("shadow.count_tokens", return_value=100)
    def test_parallel_usage_and_no_carryover(self, count):
        def priced(url, **kwargs):
            response = provider(url, **kwargs)
            data = response.json()
            data["usage"] = (dict(prompt_tokens=100) if url.endswith("/embeddings") else
                             dict(input_tokens=1000, output_tokens=100))
            response.json = lambda: data
            return response

        data = dict(transcript="Tim: I'll send the memo to the client.",
                    model="gpt-4.1-mini", second_model="gpt-4.1", hybrid_model=None)
        with app.app.test_client() as client, patch("requests.post", side_effect=priced) as post:
            r = client.post("/extract", json=data)
            self.assertEqual(r.status_code, 200)
            self.assertEqual(post.call_count, 3)
            self.assertAlmostEqual(r.json["extraction_usd"], .003362)
            post.side_effect = provider
            self.assertIsNone(client.post("/extract", json=data).json["extraction_usd"])
