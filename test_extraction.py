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
    if body["text"]["format"]["name"] == "field_review":
        review = dict(decisions=[], links=[])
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

    def test_large_transcript_reaches_both_extractors(self, post):
        notes = "Tim: The historical report is complete.\n" * 3000
        self.assertGreater(len(notes.encode()), 100_000)
        with patch.object(app, "extract", return_value=app.Review(actions=[], questions=[])) as extract:
            response = self.client.post("/extract", json=dict(
                self.data, transcript=notes, second_model=app.MODELS[1]))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(extract.call_count, 2)
        for call in extract.call_args_list:
            self.assertEqual(call.args[0], notes.strip())
        post.assert_not_called()

    def test_bad_questions_do_not_discard_tasks_or_verified_questions(self, post):
        notes = "Tim: I\u2019ll  send the memo."
        quote = "I'll send the memo."
        good = dict(question="Which team?", passage=quote)
        payload = dict(actions=[dict(task="Send the memo", owner="Tim", deadline=None,
                                     evidence=[quote])], questions=[good])
        bad = [dict(good, question="  "), dict(good, passage=" "),
               dict(good, passage="fabricated text"), dict(good, passage=None), None]

        def answer(transcript, model, key, **kwargs):
            if model == app.reviewer.SOL:
                return json.dumps(dict(repairs=[]))
            return json.dumps(dict(payload, questions=bad + [good]) if model == app.MODELS[1]
                              else payload)

        with patch.object(app, "structured_request", side_effect=answer) as request:
            response = self.client.post("/extract", json=dict(self.data, transcript=notes,
                                        second_model=app.MODELS[1], weighted_matching=True))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(request.call_count, 3)
        result = response.get_json()
        self.assertEqual([a["task"] for a in result["actions"]], ["Send the memo"])
        self.assertEqual(result["questions"], [dict(good, passage=notes[5:])])
        self.assertEqual(result["question_warnings"], dict(missing_question=1, missing_passage=1,
                                                          unsupported_passage=1, invalid_format=2))
        self.assertNotIn("fabricated text", response.get_data(as_text=True))
        post.assert_not_called()

    def test_question_only_failure_is_visible_without_tasks(self, post):
        payload = dict(actions=[], questions=[dict(question="Agreed?", passage="wrong quote")])
        def respond(notes, model, key, **kwargs):
            return json.dumps(dict(repairs=[]) if model == app.reviewer.SOL else payload)

        with patch.object(app, "structured_request", side_effect=respond):
            result = self.client.post("/extract", json=dict(self.data, second_model=app.MODELS[1],
                                      weighted_matching=True, review_model=app.reviewer.SOL)).get_json()
        self.assertEqual(result["actions"], [])
        self.assertEqual(result["questions"], [])
        self.assertEqual(result["question_warnings"], {"unsupported_passage": 2})
        post.assert_not_called()

    def test_invalid_question_container_still_rejected(self, post):
        with self.assertRaises(app.ValidationError):
            app.validate_review('{"actions":[],"questions":null}', "Tim: No updates.")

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
        for call in post.call_args_list:
            self.assertEqual(call.kwargs["timeout"], (5, 30))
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
