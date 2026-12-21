"""Fixtures isolate field weighting from raw similarity and downstream review."""
import unittest
from unittest.mock import patch
import app
import orchestration
from matching import weighted_score
from reconciliation import reconcile


def make(task="Send report to Legal", **updates):
    return app.Action(**(dict(task=task, owner="Ana", recipient="Legal", deadline="by Friday",
                              evidence=["Ana: I'll send the report to Legal by Friday."]) | updates))


def compare(first, second, score=0.90, weighted=True):
    reviews = [app.Review(actions=items, questions=[]) for items in (first, second)]
    with patch("matching.embed_tasks", side_effect=lambda texts, key: {t:[1] for t in texts}), \
         patch("matching.cosine_similarity", return_value=score):
        return orchestration.compare_reviews(reviews, "", key="offline", weighted=weighted)


class WeightedTests(unittest.TestCase):
    def test_weighted_formula_and_boundaries(self):
        one = make()
        two = make("Email report to Finance", recipient="Finance", deadline="Friday")
        value, signals = weighted_score(one, two, 0.90)
        self.assertEqual(value, 0.80)
        self.assertEqual(signals, dict(task=0.90, owner=1, deadline=1, recipient=0))
        self.assertEqual(len(compare([one], [two])["actions"]), 1)
        self.assertEqual(len(compare([one], [two], 0.899)["actions"]), 2)

    def test_missing_attributes_do_not_add_credit(self):
        other = make("Email report", owner=None, deadline=None, recipient=None)
        self.assertEqual(weighted_score(make(), other, 0.82), (0.82, {"task": 0.82}))

    def test_raw_floor_still_blocks(self):
        self.assertEqual(len(compare([make()], [make("Email report")], 0.8499)["actions"]), 2)

    def test_disambiguates_two_recipients(self):
        left = [make(), make("Send report to Sales", recipient="Sales", owner="Joe")]
        right = [make("Email report to Legal"), make("Email report to Sales", recipient="Sales", owner="Joe")]
        self.assertEqual(len(compare(left, right, weighted=False)["actions"]), 4)
        result = compare(left, right)
        self.assertEqual(len(result["actions"]), 2)
        self.assertEqual(len(result["candidate_checks"]), 4)
        self.assertEqual(len(reconcile(result)["actions"]), 2)

    def test_exact_keeps_independent_field_disagreements(self):
        result = compare([make()], [make(owner="Tim")])
        action, = result["actions"]
        self.assertEqual(action["match"]["method"], "exact")
        self.assertTrue(action["agreement"]["owner"]["needs_review"])

    def test_recipient_article_variation(self):
        a = make(recipient="vendor")
        b = make("Email report to the vendor", recipient="The vendor")
        score, signals = weighted_score(a, b, 0.868666435336274)
        self.assertEqual(signals["recipient"], 1)
        self.assertGreater(score, 0.8)
        self.assertEqual(len(compare([a], [b], 0.868666435336274)["actions"]), 1)
