from copy import deepcopy
import unittest

from reconciliation import reconcile
from matching import can_match
from evals.routing import requires_human_review


def card(task="Send the revised agenda to the client.", **updates):
    return dict(task=task, owner="Omar", deadline="Thursday", mandatory=False,
                evidence=["Omar: I'll take over sending it."], required_fields=[],
                predictions={}, agreement={}, needs_review=False) | updates


def run(*cards):
    return reconcile({"actions": list(cards)})["actions"]


class ReconciliationTests(unittest.TestCase):
    def test_separate_thresholds(self):
        self.assertFalse(can_match(0.79404))
        self.assertFalse(can_match(0.84999))
        self.assertTrue(can_match(0.85))
        self.assertFalse(requires_human_review(0.75))

    def test_agenda_case_after_sol(self):
        handoff = card("Provide the revised agenda to Omar for review.", owner="Nina",
                       deadline="Wednesday afternoon")
        delivery = card("Omar to send the revised agenda to the client by Thursday.",
                        mandatory=True, needs_review=True)
        other = card(predictions={"owner": dict(value="Omar", evidence=delivery["evidence"])})
        results = run(handoff, delivery, other)
        self.assertEqual(len(results), 2)
        self.assertEqual(results[0], handoff)
        self.assertEqual(results[1]["merged_from"], [delivery, other])
        self.assertEqual(results[1]["predictions"], other["predictions"])
        self.assertTrue(results[1]["needs_review"])
        self.assertTrue(results[1]["mandatory"])

    def test_keep_distinct_commitments(self):
        for a, b in [("Submit draft budget", "Submit final budget"),
                     ("Send memo to Ava", "Send memo to Ben"),
                     ("Prepare report", "Distribute report"),
                     ("Send memo", "Do not send memo"),
                     ("Send memo on Friday", "Send memo")]:
            with self.subTest(a=a, b=b):
                result = run(card(a), card(b))
                self.assertEqual(len(result), 2)
                self.assertFalse(any(c["needs_review"] for c in result))

    def test_flag_uncertainty_without_silently_dropping_cards(self):
        for b in [card(deadline="Friday"), card(owner="Nina"), card(owner=None),
                  card(required_fields=["deadline"]), card(evidence=["Yes."])]:
            with self.subTest(b=b):
                pair = run(card(), b)
                self.assertEqual(len(pair), 2)
                self.assertTrue(all(c["possible_duplicate"] and c["needs_review"] for c in pair))

    def test_blank_descriptions_never_merged(self):
        self.assertEqual(len(run(card(""), card(""))), 2)

    def test_group_requires_a_common_quote(self):
        a, b = "I agreed to send it.", "Omar will send it."
        result = run(card(evidence=[a]), card(evidence=[a,b]), card(evidence=[b]))
        self.assertEqual(len(result), 3)

    def test_keep_all_quotes_and_source_cards(self):
        a = card()
        b = deepcopy(a)
        b["evidence"].append("Nina: Yes, please send it.")
        combined, = run(a, b, card())
        self.assertEqual(combined["evidence"], b["evidence"])
        self.assertEqual(len(combined["merged_from"]), 3)

    def test_identical_undated_commitment_keeps_date_review(self):
        a = card("Circulate the minutes", owner="Ava", deadline=None,
                 evidence=["Ava: I'll circulate the minutes."])
        b = dict(a, required_fields=["deadline"], needs_review=True)
        merged, = run(a, b)
        self.assertEqual(merged["required_fields"], ["deadline"])
        self.assertTrue(merged["needs_review"])

    def test_shared_but_unspecific_quote_does_not_resolve_missing_date(self):
        pair = run(card(deadline=None), card(deadline=None))
        self.assertTrue(all(c["possible_duplicate"] for c in pair))
