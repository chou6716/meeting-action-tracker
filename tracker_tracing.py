"""OpenAI custom spans with application-selected, content-free attributes."""
from contextlib import contextmanager
from contextvars import ContextVar

_active = ContextVar("tracker_trace", default=False)


@contextmanager
def workflow(key, *, enabled, synthetic=False):
    if not enabled:
        yield None
        return
    from agents.tracing import get_trace_provider, set_tracing_export_api_key, trace

    if get_trace_provider().is_disabled():
        yield None
        return
    set_tracing_export_api_key(key)
    name = "Meeting Action Tracker" + (" (synthetic)" if synthetic else "")
    with trace(name) as run:
        token = _active.set(True)
        try:
            yield run.trace_id
        finally:
            _active.reset(token)


@contextmanager
def stage(name, **attributes):
    """Never pass input text, model output, credentials or exception messages."""
    if not _active.get():
        yield {}
        return
    from agents.tracing import custom_span

    data = {"status": "completed", **attributes}
    with custom_span(name, data=data) as span:
        try:
            yield data
        except Exception as error:
            data["status"] = "failed"
            span.set_error({"message": type(error).__name__, "data": {}})
            raise
