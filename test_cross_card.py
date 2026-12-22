"""Exercise the conditional Sol/Luna workflow without any provider requests."""
import json
import unittest
from unittest.mock import Mock, patch

import app
import hybrid
import reviewer
from test_reconciliation import card


class CrossCardTests(unittest.TestCase):
    def setUp(self):
        no_embedding = patch("matching.embed_tasks", side_effect=AssertionError("unexpected embedding"))
        no_embedding.start()
        self.addCleanup(no_embedding.stop)

    def run_pair(self, a, b, kind, decision, order=(1, 0), quote=None):
        # Only the unrelated third card needs field review.
        extra = "Ali: I'll file the notes."
        other = card("File the notes", owner=None, deadline=None, evidence=[extra],
                     agreement={"owner": dict(confidence=0.5, votes=["Ali", None])})
        passage = "\n".join(dict.fromkeys(a["evidence"] + b["evidence"]))
        text = "Meeting opening.\n" + passage + "\n" + extra
        link = dict(keep=1, other=0, kind=kind, quote=passage, reason="Related commitments.")
        field = dict(index=2, field="owner", decision="determined", value="Ali",
                     evidence=[extra], reason="Ali accepts.")
        sol = Mock(return_value=json.dumps(dict(decisions=[field], links=[link])))
        result = reviewer.review_flags(dict(actions=[a,b,other]), text, reviewer.SOL,
            "offline", False, sol, app.source_quote, text)
        sol.assert_called_once()
        payload = json.loads(sol.call_args.args[0])
        self.assertEqual(payload["transcript"], text)
        self.assertEqual([x["fields"] for x in payload["items"]], [[],[],["owner"]])
        self.assertNotIn("votes", sol.call_args.args[0])
        self.assertEqual(result["actions"][2]["owner"], "Ali")
        group = dict(ids=list(order), decision=decision, quote=quote or passage, reason="Verified.")
        luna = Mock(return_value=json.dumps(dict(distinct_ids=[], groups=[group])))
        result = hybrid.reconcile(result, text, "offline", luna)
        luna.assert_called_once()
        sent = json.loads(luna.call_args.args[0])
        self.assertEqual(sent["transcript"], text)
        self.assertEqual(sent["candidate_pairs"], [[0, 1]])
        self.assertEqual(len(sent["cards"]), 2)
        self.assertNotIn("keep", sent)
        return result["actions"]

    def test_bea_duplicate_bypasses_cosine(self):
        q = "Bea: I'll check the figures by Tuesday."
        cards = [card(t, owner="Bea", deadline="Tuesday", evidence=[q])
                 for t in ("Check the figures", "Check the figures in the price sheet")]
        merged, other = self.run_pair(*cards, "duplicate", "merge")
        self.assertEqual(merged["task"], cards[1]["task"])
        self.assertEqual(len(merged["merged_from"]), 2)

    def handoff(self):
        return [card("Send the agenda", owner="Nina",
                     evidence=["Nina: I'll send the agenda Thursday."]),
                card("Send the agenda", owner="Omar",
                     evidence=["Omar: I'll take over sending it."])]

    def test_confirmed_handoff_preserves_history(self):
        active, other = self.run_pair(*self.handoff(), "reassigned", "replace")
        self.assertEqual(active["owner"], "Omar")
        self.assertEqual(active["merged_from"][1]["owner"], "Nina")
        self.assertFalse(active["needs_review"])

    def test_corrected_deadline(self):
        old = card("File the report", deadline="Monday", evidence=["Omar: I'll file the report Monday."])
        new = card("File the report", deadline="Friday", evidence=["Omar: Correction, Friday instead."])
        active, other = self.run_pair(old, new, "superseded", "replace")
        self.assertEqual(active["deadline"], "Friday")

    def test_disagreement_or_bad_quote_keeps_cards(self):
        for options in [dict(order=(0,1)), dict(quote="Invented replacement.")]:
            cards = self.run_pair(*self.handoff(), "reassigned", "replace", **options)
            self.assertEqual(len(cards), 3)
            self.assertTrue(all(c["needs_review"] for c in cards[:2]))

    def test_no_flag_no_sol_call(self):
        request = Mock()
        reviewer.review_flags(dict(actions=self.handoff()), "", reviewer.SOL, "offline",
                              False, request, app.source_quote, "")
        request.assert_not_called()

    def test_bad_links_are_ignored(self):
        cards = self.handoff()
        text = "\n".join(c["evidence"][0] for c in cards)
        link = dict(keep=1, other=0, kind="reassigned", quote=text, reason="Handoff.")
        for rows in [[link,link], [dict(link, other=-1)], [dict(link, quote="Invented.")],
                     [dict(link, keep=5)], [dict(link, quote=cards[0]["evidence"][0])]]:
            self.assertEqual(reviewer.validated_links(rows, cards, cards, text), [])
