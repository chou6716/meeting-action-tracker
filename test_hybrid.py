"""Provider-free checks for the duplicate screening."""
import json
import unittest
from unittest.mock import Mock, patch
import requests

import app
import dedup
import hybrid
import reviewer
from test_reconciliation import card


class HybridTests(unittest.TestCase):
    note = "Ash: I will archive the signed agreement."

    def setUp(self):
        embed = patch("matching.embed_tasks", side_effect=lambda texts, key: {t: [1, 0] for t in texts})
        self.embed = embed.start()
        self.addCleanup(embed.stop)

    def cards(self):
        return [card(t, owner="Ash", deadline=None, evidence=[self.note])
                for t in ("File contract", "Archive signed agreement")]

    def answer(self, **changes):
        group = dict(ids=[1, 0], quote=self.note, reason="One obligation.", decision="merge")
        return json.dumps(dict(distinct_ids=[],groups=[group | changes]))

    @patch("matching.cosine_similarity")
    def test_screening_does_not_force_a_merge(self, similarity):
        # Controlled scores test the routing boundary. Reviewer decisions are scripted.
        for left, right, score, duplicate in (
            ("Check slides for Bo", "Check slides", 0.64, True),
            ("Review the deck", "Check slides", 0.35, True),
            ("Check slides", "Check policies", 0.377, False),
            ("Check proposals", "Check manuals", 0.396, False),
        ):
            with self.subTest(left=left, right=right):
                lines = [f"Bo: I'll {task.lower()} Friday." for task in (left, right)]
                if duplicate:
                    lines = ["Bo: I'll check slides Friday."] * 2
                cards = [card(task, owner="Bo", deadline="Friday", evidence=[line])
                         for task, line in zip((left, right), lines)]
                similarity.return_value = score
                reply = (self.answer(quote=lines[0]) if duplicate else
                         json.dumps(dict(distinct_ids=[0, 1], groups=[])))
                request = Mock(return_value=reply)
                result = hybrid.reconcile(dict(actions=cards), "\n".join(lines), "dummy", request)
                request.assert_called_once()
                self.assertEqual(result["deduplication"]["threshold"], 0.35)
                self.assertEqual(len(result["actions"]), 1 if duplicate else 2)

    def test_local_duplicate_skips_provider(self):
        a = self.cards()[0]
        request = Mock()
        result = hybrid.reconcile(dict(actions=[a, a.copy()]), self.note, "dummy", request)
        self.assertEqual(result["deduplication"]["removed"], 1)
        request.assert_not_called()

    def test_restatement_keeps_confirmation_and_canonical_card(self):
        cards = self.cards()
        cards[0].update(required_fields=["task"], needs_review=True, mandatory=True)
        request = Mock(return_value=self.answer())
        item, = hybrid.reconcile(dict(actions=cards), self.note, "dummy", request)["actions"]
        self.assertEqual(item["task"], cards[1]["task"])
        self.assertEqual(item["required_fields"], ["task"])
        self.assertEqual(len(item["merged_from"]), 2)
        self.assertTrue(item["mandatory"] and item["needs_review"])

    def test_duplicate_choice_preserves_reviewed_fields(self):
        cards = self.cards()
        for i, field in enumerate(("task", "owner")):
            cards[i]["predictions"][field] = dict(value=cards[i][field], evidence=[self.note])
            cards[i]["agreement"][field] = dict(votes=[None, cards[i][field]])
        request = Mock(return_value=self.answer())
        item, = hybrid.reconcile(dict(actions=cards), self.note, "dummy", request)["actions"]
        self.assertEqual(item["task"], cards[0]["task"])
        self.assertEqual(set(item["predictions"]), {"task", "owner"})
        self.assertEqual(item["agreement"]["task"], cards[0]["agreement"]["task"])
        self.assertEqual(item["agreement"]["owner"], cards[1]["agreement"]["owner"])

    def test_bad_plan_and_outage_never_drop_cards(self):
        for answer in [self.answer(ids=[0,0]), self.answer(quote="Made up passage"),
                       self.answer(decision="review"), "{}", requests.Timeout()]:
            request = Mock(side_effect=[answer])
            result = hybrid.reconcile(dict(actions=self.cards()), self.note, "dummy", request)
            self.assertEqual(len(result["actions"]), 2)
            self.assertTrue(all(c["needs_review"] for c in result["actions"]))

    def test_conflicting_deadlines_veto_a_model_merge(self):
        cards = self.cards()
        cards[0].update(task=cards[1]["task"],deadline="Monday")
        cards[1]["deadline"]="Friday"
        request=Mock(return_value=self.answer())
        result=hybrid.reconcile(dict(actions=cards),self.note,"dummy",request)
        self.assertEqual(len(result["actions"]),2)
        self.embed.assert_not_called()
        request.assert_not_called()

    def test_embedding_failure_keeps_cards_for_review(self):
        self.embed.side_effect = requests.Timeout()
        request = Mock()
        out = hybrid.reconcile(dict(actions=self.cards()), self.note, "dummy", request)
        request.assert_not_called()
        self.assertEqual(len(out["actions"]), 2)
        self.assertTrue(all(c["needs_review"] for c in out["actions"]))

    def test_shared_evidence_and_date_do_not_bypass_screening(self):
        cards = self.cards()
        for item in cards:
            item["deadline"] = "Friday"
        request = Mock()
        with patch("matching.cosine_similarity", return_value=0.34):
            hybrid.reconcile(dict(actions=cards), self.note, "dummy", request)
        self.embed.assert_called_once()
        request.assert_not_called()

    @patch.dict(app.app.config, LUNA_CONTEXT_TOKENS=100_000)
    def test_terra_default(self):
        with patch.dict("os.environ", {"OPENAI_API_KEY": "dummy"}), patch(
            "app.extract_pair", return_value=dict(actions=self.cards())
        ), patch("app.structured_request", return_value=self.answer()) as call:
            response = app.app.test_client().post("/extract", json=dict(
                transcript=self.note, model=app.MODELS[0], second_model=app.MODELS[1]))
            self.assertEqual(response.status_code, 200)
            self.assertEqual(call.call_args.args[1], "gpt-6.1-terra")
            self.assertEqual(response.json["deduplication"]["model"], "gpt-6.1-terra")
            self.assertEqual(response.json["deduplication"]["threshold"], 0.35)
            batch = response.json["deduplication"]["batching"]
            self.assertEqual((batch["budget"], batch["calls"]), (35_000, 1))
            self.assertEqual(batch["budget_percent"], 35)
            self.assertEqual(batch["context_window_tokens"], 100_000)

    @patch("matching.embed_tasks")
    @patch("matching.cosine_similarity")
    def test_inclusive_cosine_cutoff(self, similarity, embed):
        for score, expected in [(0.3499, False), (0.35, True), (0.40, True), (0.51, True), (0.64, True), (0.75, True)]:
            with self.subTest(score=score):
                cards = self.cards()
                cards[0]["evidence"] = ["Ash: I will file the contract."]
                embed.return_value = {c["task"]: [1, 0] for c in cards}
                similarity.return_value = score
                request = Mock(return_value='{"distinct_ids":[0,1],"groups":[]}')
                hybrid.reconcile(dict(actions=cards), self.note, "dummy", request, dedup.MODEL)
                self.assertEqual(request.call_count, int(expected))

    @patch("matching.embed_tasks")
    def test_low_overlap_embeddings(self, embed):
        for vector,called in [([0,1],False),([1,0],True)]:
            cards=self.cards()
            cards[0]["evidence"]=["Ash: I will file the contract."]
            embed.return_value={cards[0]["task"]:[1,0],cards[1]["task"]:vector}
            request=Mock(return_value='{"distinct_ids":[0,1],"groups":[]}')
            hybrid.reconcile(dict(actions=cards), self.note, "dummy",request)
            self.assertEqual(request.called,called)

    @patch.dict("os.environ", {"OPENAI_API_KEY":"dummy"})
    def test_route_explicit_modes(self):
        for model in [None,dedup.MODEL,reviewer.SOL,"bad-model"]:
            with patch("app.extract_pair",return_value=dict(actions=self.cards())), patch(
                    "app.structured_request",return_value=self.answer()) as call:
                response=app.app.test_client().post("/extract",json=dict(
                    transcript=self.note,model=app.MODELS[0],second_model=app.MODELS[1],
                    hybrid_model=model))
                self.assertEqual(response.status_code,400 if model=="bad-model" else 200)
                if model in (dedup.MODEL, reviewer.SOL):
                    self.assertEqual(call.call_args.args[1],model)
                    self.assertEqual(len(response.json["actions"]),1)
                else:
                    call.assert_not_called()
