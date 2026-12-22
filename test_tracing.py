"""Use a local span collector. No network or real credentials in these tests."""
import json
import os
import unittest
from unittest.mock import patch

import app
from test_extraction import provider

SAMPLE = dict(model=app.MODELS[0], second_model=app.MODELS[1], weighted_matching=True, targeted_debate=False,
              transcript="Tim: I'll send the memo to the client.")


def example():
    with patch("requests.post", side_effect=provider), patch.dict(
            app.app.config, TRACKER_TRACING=True, SYNTHETIC_TRACE=True):
        return app.app.test_client().post("/extract", json=SAMPLE)


class TracingTests(unittest.TestCase):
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
