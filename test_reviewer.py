import json
import unittest
from unittest.mock import patch
import requests
import app
from reviewer import SOL


@patch.dict("os.environ", {"OPENAI_API_KEY": "offline"})
class QuestionRecoveryTests(unittest.TestCase):
    notes = "Ira: Maybe we could publish the inventory ledger?\nSimone: No agreement on that yet."
    repair = dict(index=0, question="Should we publish the inventory ledger?",
                  passage="Maybe we could publish the inventory ledger?")

    def run_case(self, response, fields=False, model=SOL):
        notes = self.notes + ("\nIra: I'll file the memo." if fields else "")

        def extract(text, extractor, key):
            first = extractor == app.MODELS[0]
            actions = [dict(task="File the memo", owner="Ira" if first else "Simone",
                            deadline=None, evidence=["I'll file the memo."])] if fields else []
            question = dict(question="Publish?", passage="invented quote" if first else "")
            return app.validate_review(json.dumps(dict(actions=actions, questions=[question])), text)

        with patch("app.extract", extract), patch("app.structured_request") as request:
            if isinstance(response, Exception):
                request.side_effect = response
            else:
                request.return_value = json.dumps(response)
            r = app.app.test_client().post("/extract", json=dict(
                model=app.MODELS[0], second_model=app.MODELS[1], transcript=notes, review_model=model))
        self.assertEqual(r.status_code, 200)
        self.assertNotIn("invented quote", r.get_data(as_text=True))
        request.assert_called_once()
        payload = json.loads(request.call_args.args[0])
        self.assertEqual(payload["transcript"], notes)
        self.assertEqual(request.call_args.args[1], SOL)
        self.assertEqual("items" in payload, fields)
        self.assertEqual(len(payload["question_jobs"]), 2)
        self.assertEqual(payload["question_jobs"][0]["reason"], "unsupported_passage")
        return r.get_json()

    def test_question_only_deduplicates_verified_repair(self):
        result = self.run_case(dict(repairs=[self.repair, dict(self.repair, index=1)]))
        self.assertEqual(result["questions"], [dict(question=self.repair["question"],
                                                  passage=self.repair["passage"], predicted=True)])
        self.assertEqual(result["reviewer"]["question_review"],
                         dict(requested=2, repaired=2, unresolved=0))
        self.assertFalse(result["question_warnings"])

    def test_one_call_for_fields_and_questions(self):
        owner = dict(index=0, field="owner", decision="determined", value="Ira",
                     evidence=["Ira: I'll file the memo."], reason="Direct commitment.")
        result = self.run_case(dict(decisions=[owner], links=[], repairs=[
            self.repair, dict(self.repair, index=1, passage="unsupported")]), fields=True)
        self.assertEqual(result["actions"][0]["owner"], "Ira")
        self.assertEqual(len(result["questions"]), 1)
        self.assertEqual(result["question_warnings"], {"missing_passage": 1})

    def test_unverified_keeps_warning(self):
        for response in (dict(repairs=[self.repair, self.repair]),
                         dict(repairs=[dict(self.repair, passage=None, question=None)]),
                         dict(repairs=[dict(self.repair, index=8), dict(self.repair, question=" ")])):
            with self.subTest(response=response):
                result = self.run_case(response)
                self.assertEqual(result["questions"], [])
                self.assertEqual(result["manual_questions"], ["Publish?"])
                self.assertEqual(result["reviewer"]["question_review"]["unresolved"], 2)
                self.assertEqual(sum(result["question_warnings"].values()), 2)

    def test_real_quote_unrelated_repair_goes_to_human(self):
        row = dict(self.repair, question="Should we acquire a factory?")
        result = self.run_case(dict(repairs=[row]))
        self.assertFalse(result["questions"])
        self.assertEqual(result["manual_questions"], ["Publish?"])

    def test_question_recovery_independent_of_field_reviewer(self):
        for model in (None, app.MODELS[0]):
            self.assertTrue(self.run_case(dict(repairs=[]), model=model)["question_warnings"])


@patch.dict("os.environ", {"OPENAI_API_KEY": "offline"})
class StallTests(unittest.TestCase):
    notes = "Tim: I'll send the memo.\nJo: Could we publish it?"
    card = dict(task="Send the memo", owner="Tim", deadline=None, recipient=None,
                evidence=["Tim: I'll send the memo."])

    def run_stall(self, stalled, answer, *, wrapped=False):
        from urllib3.exceptions import ReadTimeoutError

        def extract(notes, model, key):
            if model in stalled:
                if wrapped:
                    raise requests.ConnectionError(ReadTimeoutError(None, None, "read timed out"))
                raise requests.ReadTimeout()
            return app.validate_review(json.dumps(dict(actions=[self.card], questions=[])), notes)

        with patch("app.extract", extract), patch("app.structured_request") as request:
            if isinstance(answer, Exception):
                request.side_effect = answer
            else:
                request.return_value = json.dumps(answer)
            response = app.app.test_client().post("/extract", json=dict(
                transcript=self.notes, model=app.MODELS[0], second_model=app.MODELS[1],
                weighted_matching=True, review_model=SOL))
        request.assert_called_once()
        self.assertEqual(request.call_args.args[1], SOL)
        self.assertEqual(request.call_args.kwargs["name"], "extraction_recovery")
        payload = json.loads(request.call_args.args[0])
        self.assertEqual(payload["transcript"], self.notes)
        self.assertEqual(payload["surviving_draft"] is None, len(stalled) == 2)
        return response

    def test_either_or_both_timeout(self):
        for failed in ([app.MODELS[0]], [app.MODELS[1]], app.MODELS):
            with self.subTest(failed=failed):
                response = self.run_stall(failed, dict(actions=[dict(self.card, uncertain_fields=[])],
                                                       questions=[], repairs=[]))
                self.assertEqual(response.status_code, 200)
                result = response.json
                self.assertEqual(len(result["recovery"]["stalled"]), len(failed))
                card, = result["actions"]
                self.assertEqual(card["agreement"], {})
                self.assertFalse(card["needs_review"])
                self.assertEqual(card["predictions"]["owner"]["value"], "Tim")

    def test_uncertain_or_unsupported_owner_is_withheld(self):
        for owner, fields in [("Tim", ["owner"]), ("Jo", [])]:
            draft = dict(self.card, owner=owner, uncertain_fields=fields)
            response = self.run_stall(app.MODELS, dict(actions=[draft], questions=[], repairs=[]),
                                      wrapped=True)
            card, = response.json["actions"]
            self.assertTrue(card["needs_review"])
            self.assertEqual(card["required_fields"], ["owner"])
            self.assertIsNone(card["owner"])

    def test_recovery_failure_stops_meeting(self):
        for response in [requests.ReadTimeout(), requests.ConnectionError(), {}, {"actions": []}]:
            r = self.run_stall([app.MODELS[0]], response)
            self.assertEqual(r.status_code, 502)
            self.assertEqual(r.json["code"], "SOL_FAILED")
            self.assertNotIn("actions", r.json)
            self.assertIn("System error", r.json["error"])

    def test_normal_sol_failure_stops_meeting(self):
        for fields in (True, False):
            def extract(notes, model, key):
                owner = "Tim" if model == app.MODELS[0] else "Jo"
                data = dict(actions=[dict(self.card, owner=owner)] if fields else [],
                            questions=[] if fields else [dict(question="Publish?", passage="bogus")])
                return app.validate_review(json.dumps(data), notes)

            with patch("app.extract", extract), patch("app.structured_request", side_effect=requests.Timeout()):
                response = app.app.test_client().post("/extract", json=dict(
                    transcript=self.notes, model=app.MODELS[0], second_model=app.MODELS[1],
                    review_model=SOL))
            self.assertEqual(response.status_code, 502)
            self.assertEqual(response.json["code"], "SOL_FAILED")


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

    def test_review_can_override_both_extractors(self):
        self.notes += "\nAva: I'll take over sending it instead.\nOmar: Agreed."
        result = self.run_review([self.decision(value="Ava",
            evidence=["Ava: I'll take over sending it instead.", "Omar: Agreed."],
            reason="Ava took over.")])
        self.assertEqual(result["owner"], "Ava")
        self.assertEqual(result["agreement"]["owner"]["votes"], ["Nina", "Omar"])
        self.assertFalse(result["needs_review"])

    def test_review_overrides_unanimous_flagged_field(self):
        result = self.run_review([self.decision()], same=True, invalid=True)
        self.assertEqual(result["agreement"]["owner"]["votes"], ["Nina", "Nina"])
        self.assertEqual(result["owner"], "Omar")
        self.assertEqual(result["required_fields"], ["task", "deadline"])

    def test_event_deadline_without_vote_hints(self):
        text = "Tim: I'll send the memo after the acquisition closes."
        due = "after the acquisition closes"
        def extract(notes, model, key):
            action = app.Action(task="Send memo", owner="Tim", evidence=[text],
                                deadline=due if model == app.MODELS[1] else None)
            return app.Review(actions=[action], questions=[])
        with patch.dict("os.environ", {"OPENAI_API_KEY": "offline"}), patch(
                "app.extract", extract), patch("app.structured_request") as request:
            request.return_value = json.dumps(dict(decisions=[self.decision(
                field="deadline", value=due, evidence=[text], reason="Explicit event.")]))
            response = app.app.test_client().post("/extract", json=dict(model=app.MODELS[0],
                second_model=app.MODELS[1], transcript=text, review_model=SOL))
            payload = json.loads(request.call_args.args[0])
            self.assertEqual(payload["transcript"], text)
            job, = payload["items"]
            self.assertEqual(job["fields"], ["deadline"])
            self.assertEqual(job["context"], dict(task="Send memo", owner="Tim", evidence=[text]))
            card, = response.json["actions"]
            self.assertEqual(card["deadline"], due)
            self.assertEqual(card["agreement"]["deadline"]["votes"], [None, due])
            self.assertFalse(card["needs_review"])

    def test_mandatory(self):
        self.assertTrue(self.run_review([self.decision()], mandatory=True)["needs_review"])
        self.assertTrue(self.run_review([], mandatory=True, same=True)["needs_review"])

    def test_unanimous_skips_review(self):
        self.assertFalse(self.run_review([], same=True)["needs_review"])

    def test_fallback(self):
        for rows in [[], [self.decision(evidence=["Invented"])],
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
