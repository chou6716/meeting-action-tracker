"""Offline checks for the two missing deadline votes policy."""
import json
import unittest
from unittest.mock import Mock, patch

import app
import reviewer
from deadline_cues import deadline_display, deadline_source, has_deadline_cue
from orchestration import compare_reviews


class DeadlineTests(unittest.TestCase):
    memo = "Tim: I'll send the memo to the client"

    def route(self, transcript, decisions=(), model=reviewer.SOL):
        action = app.Action(task="Send the memo", owner="Tim", deadline=None, evidence=[self.memo])
        draft = app.Review(actions=[action], questions=[])
        result = compare_reviews([draft, draft], transcript)
        request = Mock(return_value=json.dumps(dict(decisions=decisions)))
        reviewer.review_flags(result, transcript, model, "offline", False, request,
                              app.source_quote, transcript)
        return result["actions"][0], request

    def test_no_date_or_unrelated_date(self):
        for text in [self.memo + ".", self.memo + ".\nAva: I will file the report on Monday."]:
            card, request = self.route(text)
            request.assert_not_called()
            field = card["agreement"]["deadline"]
            self.assertIsNone(field["confidence"])
            self.assertEqual(field["completeness"], 0)
            self.assertFalse(card["needs_review"])

    def test_missed_deadline_only(self):
        text = self.memo + " by Thursday."
        decision = dict(index=0, field="deadline", decision="determined", value="Thursday",
                        evidence=[text], reason="Explicit due date")
        card, request = self.route(text, [decision])
        request.assert_called_once()
        self.assertEqual(json.loads(request.call_args.args[0])["items"][0]["fields"], ["deadline"])
        self.assertEqual(card["predictions"]["deadline"]["value"], "Thursday")
        self.assertIsNone(card["agreement"]["deadline"]["confidence"])
        self.assertFalse(card["needs_review"])

    def test_unresolved_or_disabled(self):
        for model in [None, reviewer.SOL]:
            card, request = self.route(self.memo + " by Thursday.", model=model)
            self.assertEqual(request.call_count, int(bool(model)))
            self.assertIsNone(card["deadline"])
            self.assertTrue(card["needs_review"])
            self.assertEqual(card["required_fields"], ["deadline"])

    def test_regex_miss_leaves_unknown_without_review(self):
        for cue in ["before Christmas"]:
            with self.subTest(cue=cue):
                card, request = self.route(self.memo + " " + cue + ".")
                request.assert_not_called()
                self.assertIsNone(card["deadline"])
                self.assertFalse(card["needs_review"])

    @patch.dict("os.environ", {"OPENAI_API_KEY": "offline"})
    def test_deadline_display_for_agreement_and_review(self):
        for value, expected in [
            ("ASAP", "ASAP (unknown referenced date)"),
            ("asap", "ASAP (unknown referenced date)"),
            ("As soon as possible", "As soon as possible (unknown referenced date)"),
            ("as soon as possible", "As soon as possible (unknown referenced date)"),
            ("within five business days", "Within five business days (unknown referenced date)"),
        ]:
            text = "Tim: I'll send it " + value + ":"
            for missed in (True, False):
                with self.subTest(value=value, missed=missed):
                    action = dict(task="Send it", owner="Tim", recipient=None,
                                  deadline=None if missed else value, evidence=[text])
                    decision = dict(index=0, field="deadline", decision="determined",
                                    value=value, evidence=[text], reason="Explicit timing")
                    def respond(*args, **kwargs):
                        if kwargs["name"] == "meeting_review":
                            return json.dumps(dict(actions=[action], questions=[]))
                        return json.dumps(dict(decisions=[decision]))
                    with patch("app.structured_request", side_effect=respond):
                        response = app.app.test_client().post("/extract", json=dict(
                            transcript=text, model=app.MODELS[0], second_model=app.MODELS[1],
                            review_model=reviewer.SOL, hybrid_model=None))
                    self.assertEqual(response.status_code, 200, response.data)
                    card, = response.get_json()["actions"]
                    self.assertEqual(card["deadline"], value)
                    self.assertEqual(card.get("deadline_display", value), expected)
                    self.assertEqual("deadline" in card["predictions"], missed)
                    self.assertFalse(card["needs_review"])

    def test_explicit_start_and_unrelated_dates(self):
        value = "within 5 business days"
        text = self.memo + " " + value
        anchored = text + " from May 5."
        self.assertEqual(deadline_display(value, anchored, [text]), value)
        self.assertEqual(deadline_display(value, text + ". Ava: Call on May 5.", [text]),
                         "Within 5 business days (unknown referenced date)")

    def test_only_verified_task_context(self):
        self.assertFalse(has_deadline_cue(self.memo, ["Thursday"]))
        for tail in [" and Ava will call on Friday.", "; send the report on Friday.",
                     ". Anna will call at noon.", "\nAva: Tomorrow is fine."]:
            with self.subTest(tail=tail):
                self.assertFalse(has_deadline_cue(self.memo + tail, [self.memo]))
        self.assertFalse(has_deadline_cue(self.memo + " by Friday. " + self.memo, [self.memo]))

    def test_regex_checks_all_quotes(self):
        quotes = [self.memo, "Tim: By Thursday."]
        self.assertEqual(deadline_source("\n".join(quotes), quotes), "regex")
        card, request = self.route(self.memo + " by EOD.")
        request.assert_called_once()
        self.assertEqual(json.loads(request.call_args.args[0])["items"][0]["fields"], ["deadline"])

    @patch("orchestration.has_deadline_cue")
    def test_known_deadlines_skip_screening(self, detector):
        text = self.memo + " by Thursday."
        action = app.Action(task="Send memo", owner="Tim", deadline="Thursday", evidence=[text])
        draft = app.Review(actions=[action], questions=[])
        card, = compare_reviews([draft, draft], text)["actions"]
        self.assertFalse(card["agreement"]["deadline"]["needs_review"])
        detector.assert_not_called()

    def test_common_formats(self):
        for cue in ["tomorrow", "May 5", "2027-01-05", "5 pm", "next week", "within two days"]:
            with self.subTest(cue=cue):
                text = self.memo + " " + cue
                self.assertTrue(has_deadline_cue(text, [text]))
        self.assertFalse(has_deadline_cue("We may send it", ["We may send it"]))
