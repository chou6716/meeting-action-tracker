import unittest
from unittest.mock import patch
import app
from normalization import prepare
from test_extraction import provider


class NormalizationTests(unittest.TestCase):
    def test_turns_and_negation(self):
        raw = "  Jo:\tDon\u2019t   send   \u201cA-1\u201d.\r\nBo:  OK!  "
        data = prepare(raw)
        self.assertEqual(data.text, "Jo: Don't send \"A-1\".\nBo: OK!")
        self.assertEqual(data.restore(data.text), raw.strip())
        self.assertEqual(prepare(data.text).text, data.text)

    @patch.dict("os.environ", {"OPENAI_API_KEY": "dummy"})
    @patch("requests.post", side_effect=provider)
    def test_shared_extractor_input(self, post):
        raw = "Tim:\tI\u2019ll  send the memo to the client."
        response = app.app.test_client().post("/extract", json=dict(
            transcript=raw, model=app.MODELS[0], second_model=app.MODELS[1]))
        self.assertEqual([c.kwargs["json"]["input"] for c in post.call_args_list[:2]],
                         ["Tim: I'll send the memo to the client."] * 2)
        self.assertEqual(response.get_json()["actions"][0]["evidence"], [raw])

    def test_restore_dates_questions_and_invalid_evidence(self):
        raw = "Tim:\tSend on June  3.\r\nJo:  Which  file?"
        with patch("app.structured_request", return_value=(
                '{"actions":[{"task":"Send","owner":"Tim","deadline":"June 3",'
                '"evidence":["Send on June 3.","Made up"]}],'
                '"questions":[{"question":"Which?","passage":"Which file?"}]}')):
            review = app.extractor_for(raw)(raw, "offline", "dummy")
        self.assertEqual(review.actions[0].deadline, "June  3")
        self.assertEqual(review.actions[0].evidence, ["Send on June  3."])
        self.assertEqual(review.actions[0]._issues, ["Unsupported evidence"])
        self.assertEqual(review.questions[0].passage, "Which  file?")
