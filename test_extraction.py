"""Exercise the Flask route through orchestration with offline provider responses."""

import json
import unittest
from unittest.mock import Mock, patch

import app
import orchestration


def provider(url, **kwargs):
    body = kwargs["json"]
    if url.endswith("/embeddings"):
        return Mock(json=lambda: {"data": [
            {"index": i, "embedding": [1, 0, 0, 0, 0] if i == 0 else [17, 10, 3, 1, 1]}
            for i in range(len(body["input"]))
        ]})
    task = "Send the memo to the client" if body["model"] == app.MODELS[0] else "Forward the client the memo"
    review = {"actions": [{
        "task": task, "owner": "Tim",
        "deadline": None, "evidence": [body["input"]],
    }], "questions": []}
    part = {"type": "output_text", "text": json.dumps(review)}
    return Mock(json=lambda: {"status": "completed", "output": [
        {"type": "message", "content": [part]},
    ]})


@patch.dict("os.environ", {"OPENAI_API_KEY": "dummy"})
@patch("requests.post", side_effect=provider)
class ExtractionTests(unittest.TestCase):
    def setUp(self):
        self.client = app.app.test_client()
        self.data = {"model": app.MODELS[0], "transcript": "Tim: I'll send the memo to the client."}

    def test_second_model_required(self, post):
        for extra in ({}, {"second_model": None}, {"second_model": ""}):
            self.assertEqual(self.client.post("/extract", json=self.data | extra).status_code, 400)
        post.assert_not_called()

    def test_exact_match_allows_agreed_unknown(self, post):
        self.data["second_model"] = app.MODELS[0]
        result = self.client.post("/extract", json=self.data).get_json()
        self.assertEqual(post.call_count, 2)
        action, = result["actions"]
        self.assertEqual(action["match"], {"method": "exact", "similarity": None})
        self.assertFalse(action["agreement"]["deadline"]["needs_review"])
        self.assertFalse(action["agreement"]["task"]["needs_review"])

    def mixed_reviews(self):
        def action(task):
            return app.Action(task=task, owner=None, deadline=None, evidence=["Send memo"])
        return [app.Review(actions=[action(exact), action(other)], questions=[])
                for exact, other in [("Send memo", "Call Ava"), ("send memo.", "Phone Ava")]]

    def test_mixed_batch_only_embeds_remaining_tasks(self, post):
        result = orchestration.compare_reviews(self.mixed_reviews(), "Send memo", key="dummy")
        self.assertEqual(post.call_args.kwargs["json"]["input"], ["Call Ava", "Phone Ava"])
        self.assertEqual([a["match"]["method"] for a in result["actions"]], ["exact", "semantic"])

    def test_one_sided_task_embedded_without_inventing_a_score(self, post):
        item = app.Action(task="Send memo", owner=None, deadline=None, evidence=["Send memo"])
        reviews = [app.Review(actions=items, questions=[]) for items in ([], [item])]
        result = orchestration.compare_reviews(reviews, "Send memo", key="dummy")
        self.assertEqual(post.call_args.kwargs["json"]["input"], ["Send memo"])
        self.assertEqual(result["actions"][0]["match"], {"method": "unmatched", "similarity": None})

    def test_embedding_failure_preserves_exact_pairs(self, post):
        with patch("matching.embed_tasks", side_effect=ValueError):
            result = orchestration.compare_reviews(self.mixed_reviews(), "Send memo", key="dummy")
        self.assertTrue(result["matching_warning"])
        self.assertEqual([a["match"]["method"] for a in result["actions"]],
                         ["exact", "unmatched", "unmatched"])

    def test_semantic_match_at_threshold(self, post):
        self.data["second_model"] = app.MODELS[1]
        result = self.client.post("/extract", json=self.data).get_json()
        self.assertEqual(post.call_count, 3)
        self.assertTrue(post.call_args.args[0].endswith("/embeddings"))
        self.assertEqual(post.call_args.kwargs["headers"]["Authorization"], "Bearer dummy")
        self.assertIsNone(result["matching_warning"])
        self.assertEqual(len(result["actions"]), 1)
        self.assertEqual(result["actions"][0]["match"], {"method": "semantic", "similarity": 0.85})

    def test_below_similarity_threshold_stays_separate(self, post):
        self.data["second_model"] = app.MODELS[1]
        with patch("matching.cosine_similarity", return_value=0.8499):
            result = self.client.post("/extract", json=self.data).get_json()
        self.assertEqual(len(result["actions"]), 2)
        self.assertTrue(all(a["match"]["method"] == "unmatched" for a in result["actions"]))

    def test_agreement_only_retains_quotes(self, post):
        self.data.update(second_model=app.MODELS[1], transcript="Tim: We discussed the memo.")
        result = self.client.post("/extract", json=self.data).get_json()
        action, = result["actions"]
        self.assertEqual(action["evidence"], [self.data["transcript"]])
        for field in action["agreement"].values():
            self.assertNotIn("sufficient_evidence", field)
            self.assertFalse(field["needs_review"])

    def test_mandatory_review_overrides_agreement(self, post):
        self.data.update(second_model=app.MODELS[0], mandatory_review=True)
        action, = self.client.post("/extract", json=self.data).get_json()["actions"]
        self.assertTrue(all(v["needs_review"] for v in action["agreement"].values()))

    def test_owner_disagreement_still_flagged(self, post):
        reviews = self.mixed_reviews()
        reviews[0].actions[0].owner = "Tim"
        reviews[1].actions[0].owner = "Tom"
        action = orchestration.compare_reviews(reviews, "Send memo", key="dummy")["actions"][0]
        self.assertTrue(action["agreement"]["owner"]["needs_review"])
        self.assertIsNone(action["owner"])
