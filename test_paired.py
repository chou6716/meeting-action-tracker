"""Check that one shared pair of predictions exercises all three cutoffs."""
import unittest
from unittest.mock import patch

import matching
from evals.paired import compare
from test_extraction import provider


class ComparisonTests(unittest.TestCase):
    @patch.dict("os.environ", {"OPENAI_API_KEY": "offline-dummy"})
    @patch("requests.post", side_effect=provider)
    def test_paired_boundary_and_request_reuse(self, post):
        with patch("matching.cosine_similarity", return_value=0.80):
            results = compare({"transcript": "Tim: I'll send the memo to the client."})
        self.assertEqual(set(results), {"0.75", "0.80", "0.85"})
        for threshold in ("0.75", "0.80"):
            action, = results[threshold]["after"]["actions"]
            self.assertEqual(action["match"], {"method": "semantic", "similarity": 0.80})
        self.assertEqual(len(results["0.85"]["after"]["actions"]), 2)
        self.assertEqual(post.call_count, 4)  # 2 extractors, 1 embedding batch, 1 reviewer
        self.assertEqual(matching.SIMILARITY_THRESHOLD, 0.85)
