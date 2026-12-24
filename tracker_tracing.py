"""OpenAI custom spans with application-selected, content-free attributes."""
from contextlib import contextmanager, ExitStack, suppress
from contextvars import ContextVar
import logging

_active = ContextVar("tracker_trace", default=False)
log = logging.getLogger(__name__)


def review_metrics(actions, mandatory):
    """Count final cards once. Specific reasons take priority over mandatory."""
    reasons = dict(mandatory_only=0, unresolved_only=0, duplicate_only=0,
                   both=0, unclassified=0)
    human_review = 0
    mismatches = 0
    for card in actions:
        unresolved = bool(card.get("required_fields"))
        duplicate = bool(card.get("possible_duplicate"))
        required = bool(card.get("needs_review"))
        expected = mandatory or unresolved or duplicate
        if required != expected or "needs_review" not in card:
            mismatches += 1
        if not required:
            continue
        human_review += 1
        if unresolved and duplicate:
            reasons["both"] += 1
        elif unresolved:
            reasons["unresolved_only"] += 1
        elif duplicate:
            reasons["duplicate_only"] += 1
        elif mandatory:
            reasons["mandatory_only"] += 1
        else:
            reasons["unclassified"] += 1

    explained = sum(reasons.values()) - reasons["unclassified"]
    passed = human_review == explained and not mismatches
    metrics = dict(cards=len(actions), human_review=human_review,
                   cards_without_review=len(actions) - human_review,
                   mandatory_review=mandatory, review_reasons=reasons,
                   review_mismatches=mismatches, invariant_passed=passed)
    if not passed:
        metrics["diagnostic_warning"] = "review_reason_mismatch"
    return metrics


def record_review_metrics(stats, actions, mandatory):
    try:
        stats.update(review_metrics(actions, mandatory))
    except Exception:
        stats["diagnostic_warning"] = "review_metrics_unavailable"
        stats["invariant_passed"] = False


def record_outcome(stats, output, review):
    """Keep execution state separate from the need for human confirmation."""
    try:
        info = output.get("reviewer", {})
        questions = info.get("question_review", {})
        degraded = bool(output.get("matching_warning")) or any(
            output.get(key, {}).get("status") == "unavailable"
            for key in ("debate", "reviewer", "deduplication")
        )
        recovered = bool(output.get("recovery") or questions.get("repaired"))
        stats.update(
            outcome="degraded" if degraded else "recovered" if recovered else "success",
            manual_questions=len(output.get("manual_questions", [])),
            question_drafts=questions.get("requested", 0),
            question_repairs=questions.get("repaired", 0),
            unresolved_drafts=questions.get("unresolved", 0),
            human_review_cards=review.get("human_review"),
            review_invariant=review.get("invariant_passed"),
            debate_rounds=output.get("debate", {}).get("rounds", 0),
            extractor_recovery=bool(output.get("recovery")),
            sol_field_requests=info.get("requested", 0) if info.get("model") == "gpt-6.2-sol" else 0,
            duplicate_status=output.get("deduplication", {}).get("status", "local"),
        )
    except Exception:
        stats.update(outcome="unknown", diagnostic_warning="summary_unavailable")


@contextmanager
def workflow(key, *, enabled, synthetic=False):
    if not enabled:
        yield None
        return
    stack = ExitStack()
    try:
        from agents.tracing import get_trace_provider, set_tracing_export_api_key, trace

        trace_id = None
        if not get_trace_provider().is_disabled():
            set_tracing_export_api_key(key)
            import shadow
            name = f"Meeting Action Tracker | D3B-{shadow.policy().rounds} + SOL recovery" + (" (synthetic)" if synthetic else "")
            trace_id = stack.enter_context(trace(name)).trace_id
    except Exception:
        log.warning("Trace initialization failed")
        trace_id = None

    token = _active.set(bool(trace_id))
    try:
        yield trace_id
    finally:
        _active.reset(token)
        # Only SDK cleanup is optional. Never swallow errors from the application.
        with suppress(Exception):
            stack.close()


@contextmanager
def stage(name, **attributes):
    """Never pass input text, model output, credentials or exception messages."""
    if not _active.get():
        yield {}
        return

    data = {"status": "completed", **attributes}
    stack = ExitStack()
    try:
        from agents.tracing import custom_span
        span = stack.enter_context(custom_span(name, data=data))
    except Exception:
        log.warning("Trace span initialization failed")
        span = None
    try:
        yield data
    except Exception as error:
        data["status"] = "failed"
        data["error_type"] = type(error).__name__
        if span is not None:
            with suppress(Exception):
                span.set_error({"message": type(error).__name__, "data": {}})
        raise
    finally:
        with suppress(Exception):
            stack.close()
