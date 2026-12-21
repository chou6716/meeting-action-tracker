import unittest

from jaccard import jaccard, words, reconcile
from test_reconciliation import card


def run(*cards):
    return reconcile({"actions": list(cards)})


class JaccardTests(unittest.TestCase):
    def test_word_sets(self):
        self.assertEqual(jaccard(words("Send, SEND the report!"), words("the Report send")), 1)
        self.assertEqual(jaccard(set(), set()), 0)

    def test_inclusive_threshold(self):
        a = card("Send the updated monthly client report and all supporting expense records to Finance before the audit committee meeting")
        b = card(a["task"] + " for internal review", mandatory=True, needs_review=True)
        merged, = run(a, b)["actions"]
        self.assertEqual(merged["merge_score"], 0.85)
        self.assertEqual(merged["merged_from"], [a, b])
        self.assertTrue(merged["mandatory"] and merged["needs_review"])
        c = card(b["task"] + " only")
        self.assertFalse(run(a, c)["deduplication"]["pairs"])

    def test_conflicts_are_flagged(self):
        for update in [dict(owner="Lee"), dict(deadline="Friday"), dict(recipient="Sales"),
                       dict(evidence=[]), dict(required_fields=["task"])]:
            a = card(recipient="Finance")
            result = run(a, a | update)
            self.assertEqual(len(result["actions"]), 2)
            self.assertEqual(result["deduplication"]["flagged_groups"], 1)
            self.assertTrue(all(c["possible_duplicate"] for c in result["actions"]))

    def test_negation_and_numbers(self):
        task = "Send the updated monthly client report to Finance"
        for other in ["Do not " + task, task + " 2026"]:
            self.assertEqual(len(run(card(task), card(other))["actions"]), 2)

    def test_no_transitive_merging(self):
        a = card("Send the monthly report to Finance")
        b = card("Send the updated monthly report to Finance")
        c = card("Send the updated monthly budget report to Finance")
        result = run(a, b, c)
        self.assertEqual(len(result["deduplication"]["pairs"]), 2)
        self.assertEqual(len(result["actions"]), 3)
        self.assertTrue(all(c["needs_review"] for c in result["actions"]))

    def test_multiple_cards_need_common_source(self):
        x,y,z = "One quote for testing", "Second quote for testing", "Third quote for testing"
        result = run(card(evidence=[x,y]), card(evidence=[y,z]), card(evidence=[z,x]))
        self.assertEqual(len(result["actions"]), 3)
        self.assertTrue(all(c["possible_duplicate"] for c in result["actions"]))

    def test_acknowledgment_and_pending_deadline(self):
        a = card("Archive the training notes", owner="Ash", deadline=None,
                 evidence=["Ash: Thanks, Dee. I'll archive the training notes."],
                 required_fields=["deadline"], needs_review=True)
        merged, = run(a, a.copy())["actions"]
        self.assertEqual(merged["required_fields"], ["deadline"])
        self.assertTrue(merged["needs_review"])
