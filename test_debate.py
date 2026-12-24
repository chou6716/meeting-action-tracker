"""Offline checks for D3B through the real Flask endpoint."""
import json
import unittest
from unittest.mock import patch

import requests

import app


class DebateTests(unittest.TestCase):
    text = "Nina: I'll send it Friday. Omar: I'll take over."

    def vote(self, **overrides):
        return dict(index=0, verdict="keep", owner="Omar", deadline=None,
                    evidence=[self.text], challenge="Omar took over.") | overrides

    def run_case(self, respond, *, single=False, **settings):
        self.calls = []
        self.sol = []

        def extract(text, model, key):
            action = app.Action(task="Send it", owner="Nina" if model == app.MODELS[0] else "Omar",
                                deadline="Friday", evidence=[text])
            return app.Review(actions=[] if single and model == app.MODELS[0] else [action],
                              questions=[])

        def request(payload, model, key, **kwargs):
            data = json.loads(payload)
            if kwargs["name"] == "field_review":
                self.sol.append(data)
                return json.dumps(dict(decisions=[], links=[]))
            self.assertEqual(kwargs["name"], "targeted_debate")
            self.assertEqual(data["transcript"], self.text)
            self.assertEqual(model, app.MODELS[data["role"]])
            self.calls.append(data)
            return json.dumps(dict(votes=respond(data)))

        body = dict(transcript=self.text, model=app.MODELS[0], second_model=app.MODELS[1],
                    weighted_matching=True, review_model=app.reviewer.SOL) | settings
        with patch.dict("os.environ", OPENAI_API_KEY="offline"), patch("app.extract", extract), \
                patch("app.structured_request", request), patch("matching.embed_tasks", return_value={}), \
                patch("requests.post", side_effect=AssertionError("Network")):
            response = app.app.test_client().post("/extract", json=body)
        self.assertEqual(response.status_code, 200)
        return response.json

    def test_early_stop_preserves_original_votes_and_locked_deadline(self):
        result = self.run_case(lambda d: [self.vote()])
        card, = result["actions"]
        self.assertEqual(len(self.calls), 2)
        self.assertEqual(self.sol, [])
        self.assertEqual((card["owner"], card["deadline"]), ("Omar", "Friday"))
        self.assertEqual(card["agreement"]["owner"]["original"]["votes"], ["Nina", "Omar"])
        self.assertFalse(card["needs_review"])

    def test_exchange_and_third_round_consensus(self):
        def reply(d):
            if d["round"] > 1:
                self.assertEqual(d["peer_previous"]["0"]["challenge"], str(1 - d["role"]))
            return [self.vote(challenge=str(d["role"]),
                              owner="Nina" if d["round"] < 3 and d["role"] else "Omar")]
        result = self.run_case(reply, mandatory_review=True)
        self.assertEqual(result["debate"]["rounds"], 3)
        self.assertEqual(result["debate"]["remaining"], 0)
        self.assertTrue(result["actions"][0]["needs_review"])
        self.assertEqual(self.sol, [])

    def test_persistent_disagreement_escalates_after_three_rounds(self):
        result = self.run_case(lambda d: [self.vote(owner=("Nina", "Omar")[d["role"]])])
        self.assertEqual(result["debate"]["rounds"], 3)
        self.assertEqual(result["debate"]["status"], "limit")
        self.assertEqual(len(self.calls), 6)
        self.assertEqual(len(self.sol), 1)
        self.assertEqual(self.sol[0]["items"][0]["fields"], ["owner"])

    def test_bad_evidence_cannot_bypass_sol(self):
        result = self.run_case(lambda d: [self.vote(evidence=["invented"])])
        self.assertEqual(sorted(d["round"] for d in self.calls), [1, 1, 2, 2, 3, 3])
        self.assertEqual(result["debate"]["max_rounds"], 3)
        self.assertEqual(len(self.sol), 1)
        self.assertEqual(result["debate"]["status"], "limit")
        self.assertEqual(self.sol[0]["items"][0]["fields"], ["owner"])
        self.assertTrue(result["actions"][0]["needs_review"])

    def test_drop_only_one_sided(self):
        drop = lambda d: [self.vote(verdict="drop")]
        self.assertEqual(len(self.run_case(drop)["actions"]), 1)
        result = self.run_case(drop, single=True)
        self.assertEqual(result["actions"], [])
        self.assertEqual(result["debate"]["dropped"], 1)
        self.assertEqual(self.calls[0]["disputes"][0]["original"][0], {})

    def test_timeout_falls_through(self):
        def timeout(data):
            raise requests.Timeout()
        result = self.run_case(timeout)
        self.assertEqual(result["debate"]["status"], "unavailable")
        self.assertEqual(len(self.sol), 1)
        self.assertTrue(result["actions"][0]["needs_review"])

    def test_baseline_switch(self):
        result = self.run_case(None, targeted_debate=False)
        self.assertEqual(self.calls, [])
        self.assertEqual(len(self.sol), 1)
        self.assertNotIn("debate", result)
