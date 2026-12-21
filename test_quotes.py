"""Exercise action evidence validation without contacting a provider."""
import json
import unittest

from app import source_quote, validate_review


class QuoteTests(unittest.TestCase):
    def validate(self, transcript, *quotes):
        action = dict(task="Send the memo", owner=None, deadline=None, evidence=quotes)
        text = json.dumps(dict(actions=[action], questions=[]))
        return validate_review(text, transcript).actions[0].evidence

    def test_returns_original_spacing_and_typography(self):
        source = "I\u2019ll  send\tthe \u201cmemo\u201d."
        self.assertEqual(self.validate("Ava: " + source, '  I\'ll send the "memo".  '), [source])

    def test_existing_partial_quote_without_period(self):
        self.assertEqual(self.validate("Ava: I'll send the memo.", "I'll send the memo"),
                         ["I'll send the memo"])

    def test_invalid_quotes(self):
        for quote in ("", "  ", "...", "I can", "I can't send the report.",
                      "I can send the memo.", "I can't send the mem", ".*"):
            with self.subTest(quote=quote), self.assertRaisesRegex(ValueError, "Unsupported evidence"):
                source_quote(quote, "Ava: I can\u2019t send the memo.", "Ava: I can't send the memo.")

    def test_one_invented_quote_invalidates_the_action(self):
        raw = dict(task="Send memo", owner=None, deadline=None, evidence=["Send the memo.", "By Friday."])
        review = validate_review(json.dumps(dict(actions=[raw], questions=[])), "Ava: Send the memo.")
        self.assertEqual(review.actions[0].evidence, ["Send the memo."])
        self.assertEqual(review.actions[0]._issues, ["Unsupported evidence"])

    def test_literal_regex_characters(self):
        quote = "Send memo (v2) + notes."
        self.assertEqual(self.validate("Ava: " + quote, quote), [quote])
