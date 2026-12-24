"""Use a local span collector. No network or real credentials in these tests."""
import json
import os
import unittest
from unittest.mock import MagicMock, Mock, patch

import tracker_tracing

import app
from test_extraction import provider

SAMPLE = dict(model=app.MODELS[0], second_model=app.MODELS[1], weighted_matching=True, targeted_debate=False,
              transcript="Tim: I'll send the memo to the client.")


def example():
    with patch("requests.post", side_effect=provider), patch.dict(
            app.app.config, TRACKER_TRACING=True, SYNTHETIC_TRACE=True):
        return app.app.test_client().post("/extract", json=SAMPLE)


def five_card_example():
    """Use simulated model responses and real routing. No provider calls."""
    lines = ["Kim: Pat or I will prepare the slides.",
             "Bea: I'll check the price sheet.",
             "Bea: I'll check the figures. Tuesday or Friday?",
             "Ali: I'll file the notes.",
             "Jo: I'll book the room."]
    tasks = ["Prepare slides", "Check the price sheet", "Check the figures",
             "File notes", "Book the room"]

    def simulated(url, **kwargs):
        body = kwargs["json"]
        if url.endswith("/embeddings"):
            return provider(url, **kwargs)
        name = body["text"]["format"]["name"]
        if name == "meeting_review":
            first = body["model"] == app.MODELS[0]
            owners = ["Kim" if first else "Pat", "Bea", "Bea", "Ali", "Jo"]
            actions = [dict(task=t, owner=o, evidence=[q], deadline=None, recipient=None)
                       for t, o, q in zip(tasks, owners, lines)]
            actions[2]["deadline"] = "Tuesday" if first else "Friday"
            result = dict(actions=actions, questions=[])
        elif name == "field_review":
            result = dict(decisions=[dict(index=i, field=f, decision="undetermined",
                          value=None, evidence=[], reason="Unclear.")
                          for i, f in [(0, "owner"), (2, "deadline")]], links=[])
        else:
            assert name == "semantic_duplicate_review"
            result = dict(distinct_ids=[], groups=[dict(ids=[1, 2], decision="review",
                          quote=lines[1], reason="Possible overlap.")])
        part = dict(type="output_text", text=json.dumps(result))
        return Mock(json=lambda: dict(status="completed", output=[dict(type="message", content=[part])]))

    payload = SAMPLE | dict(transcript="\n".join(lines), mandatory_review=True,
                            review_model=app.reviewer.SOL)
    with patch("requests.post", side_effect=simulated), patch.dict(
            app.app.config, TRACKER_TRACING=True, SYNTHETIC_TRACE=True):
        return app.app.test_client().post("/extract", json=payload)


class ReviewMetricTests(unittest.TestCase):
    def test_mixed_reasons_and_multiple_fields(self):
        actions = [dict(needs_review=True, required_fields=["owner", "deadline"]),
                   dict(needs_review=True, possible_duplicate=True),
                   dict(needs_review=True, required_fields=["task"], possible_duplicate=True),
                   dict(needs_review=False), dict(needs_review=False)]
        metrics = tracker_tracing.review_metrics(actions, False)
        self.assertEqual(metrics["human_review"], 3)
        self.assertEqual(metrics["cards_without_review"], 2)
        self.assertEqual(metrics["review_reasons"], dict(mandatory_only=0,
            unresolved_only=1, duplicate_only=1, both=1, unclassified=0))
        self.assertTrue(metrics["invariant_passed"])

    def test_empty_and_mandatory_only(self):
        for count in (0, 5):
            metrics = tracker_tracing.review_metrics([dict(needs_review=True)] * count, True)
            self.assertEqual(metrics["review_reasons"]["mandatory_only"], count)
            self.assertEqual(metrics["human_review"], count)
            self.assertTrue(metrics["invariant_passed"])

    def test_opposite_errors_cannot_cancel(self):
        metrics = tracker_tracing.review_metrics([
            dict(needs_review=True), dict(needs_review=False, possible_duplicate=True)], False)
        self.assertEqual(metrics["review_reasons"]["unclassified"], 1)
        self.assertEqual(metrics["review_mismatches"], 2)
        self.assertFalse(metrics["invariant_passed"])
        self.assertEqual(metrics["diagnostic_warning"], "review_reason_mismatch")

    def test_metric_error_is_content_free(self):
        stats = {}
        with patch("tracker_tracing.review_metrics", side_effect=RuntimeError("private")):
            tracker_tracing.record_review_metrics(stats, [], False)
        self.assertEqual(stats, dict(diagnostic_warning="review_metrics_unavailable",
                                     invariant_passed=False))

    @patch.dict(os.environ, {"OPENAI_API_KEY": "offline-dummy"})
    def test_trace_failure_does_not_break_result(self):
        with patch("agents.tracing.get_trace_provider", side_effect=RuntimeError("private")), \
                self.assertLogs("tracker_tracing", level="WARNING") as messages:
            result = example()
        self.assertNotIn("private", str(messages.output))
        self.assertEqual(result.status_code, 200)
        self.assertNotIn("trace_id", result.json)

    def test_broken_span_does_not_swallow_app_error(self):
        token = tracker_tracing._active.set(True)
        try:
            broken = MagicMock()
            broken.__exit__.side_effect = RuntimeError("cleanup")
            with patch("agents.tracing.custom_span", return_value=broken):
                with tracker_tracing.stage("test"):
                    pass
                with self.assertRaisesRegex(ValueError, "validation"):
                    with tracker_tracing.stage("test"):
                        raise ValueError("validation")
        finally:
            tracker_tracing._active.reset(token)


class TracingTests(unittest.TestCase):
    def test_repair_and_manual_drafts_are_separate_from_card_flags(self):
        output = dict(reviewer=dict(question_review=dict(requested=3, repaired=1, unresolved=2)),
                      manual_questions=["sensitive draft"])
        stats = {}
        tracker_tracing.record_outcome(stats, output, dict(human_review=0))
        self.assertEqual(stats["outcome"], "recovered")
        self.assertEqual(stats["manual_questions"], 1)
        self.assertEqual(stats["unresolved_drafts"], 2)
        self.assertEqual(stats["human_review_cards"], 0)
        self.assertNotIn("sensitive", json.dumps(stats))
        output["deduplication"] = dict(status="unavailable")
        tracker_tracing.record_outcome(stats, output, dict(human_review=0))
        self.assertEqual(stats["outcome"], "degraded")

    @patch.dict(os.environ, {"OPENAI_API_KEY": "offline-dummy"})
    def test_parallel_spans_without_content(self):
        from agents import tracing
        records = []

        class Collector:
            def on_trace_start(self, trace):
                pass

            def on_trace_end(self, trace):
                pass

            def on_span_start(self, span):
                pass

            def on_span_end(self, span):
                records.append(span.export())

            def shutdown(self):
                pass

            def force_flush(self):
                pass

        # Run with a private provider to avoid changing other tests or exporting data.
        from agents.tracing.provider import DefaultTraceProvider
        private = DefaultTraceProvider()
        private.set_processors([Collector()])
        private.set_disabled(False)
        with patch("agents.tracing.create.get_trace_provider", return_value=private), patch.object(
                tracing, "get_trace_provider", return_value=private), patch.object(
                tracing, "set_tracing_export_api_key"):
            response = example()
            split = len(records)
            five = five_card_example()
            end = len(records)
            import requests
            with patch.dict(app.app.config, TRACKER_TRACING=True, SYNTHETIC_TRACE=True), \
                    patch("app.extract", side_effect=requests.ReadTimeout("private notes")), \
                    patch("app.structured_request") as sol:
                sol.return_value = json.dumps(dict(actions=[], questions=[], repairs=[]))
                recovered = app.app.test_client().post("/extract", json=SAMPLE)
                sol.side_effect = requests.Timeout("private key")
                failed = app.app.test_client().post("/extract", json=SAMPLE)
        self.assertEqual(recovered.status_code, 200)
        self.assertEqual(failed.status_code, 502)
        self.assertEqual(failed.json["code"], "SOL_FAILED")
        outcomes = {s["trace_id"]: s["span_data"]["data"] for s in records
                    if s["span_data"]["name"] == "Meeting outcome"}
        self.assertEqual(outcomes[response.json["trace_id"]]["outcome"], "success")
        success = outcomes[recovered.json["trace_id"]]
        self.assertEqual(success["stalled"], ["A", "B"])
        self.assertEqual(success["outcome"], "recovered")
        self.assertTrue(success["extractor_recovery"])
        failure = outcomes[failed.json["trace_id"]]
        self.assertEqual(failure["outcome"], "failed")
        self.assertEqual(failure["error_type"], "SolFailure")
        self.assertNotIn("private", json.dumps(records[end:]))
        self.assertEqual(five.status_code, 200)
        extra = records[split:end]
        records = records[:split]
        final, = [r["span_data"]["data"] for r in extra if r["span_data"]["name"] == "Prepare results"]
        self.assertEqual(final["cards"], 5)
        self.assertEqual(final["human_review"], 5)
        self.assertEqual(final["cards_without_review"], 0)
        self.assertTrue(final["mandatory_review"])
        self.assertTrue(final["invariant_passed"])
        self.assertEqual(final["review_reasons"], dict(mandatory_only=2, unresolved_only=1,
            duplicate_only=1, both=1, unclassified=0))
        self.assertEqual(sum(final["review_reasons"].values()), final["human_review"])
        for secret in ["offline-dummy", "Bea", "price sheet", "Tuesday", "Unclear."]:
            self.assertNotIn(secret, json.dumps(extra))
        self.assertEqual(response.status_code, 200)
        self.assertEqual({r["trace_id"] for r in records}, {response.json["trace_id"]})
        spans = {r["span_data"]["name"]: r for r in records}
        for name in ("Extractor A", "Extractor B"):
            self.assertEqual(spans[name]["parent_id"], spans["Parallel extraction"]["id"])
        for name in ("Field review", "Duplicate screening", "Prepare results"):
            self.assertIn(name, spans)
        data = spans["Match tasks and compare fields"]["span_data"]["data"]
        card, = data["cards"]
        self.assertAlmostEqual(card["weighted_score"], (50 * .85 + 20) / 70)
        self.assertEqual(card["fields"]["deadline"], {"agreement": None, "completeness": 0})
        self.assertFalse(card["deadline_cue"])
        for secret in ["offline-dummy", "Tim", "memo", "client", app.INSTRUCTIONS]:
            self.assertNotIn(secret, json.dumps(records))
