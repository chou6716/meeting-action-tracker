"""Task density uses original transcript tokens, never billed API usage."""
from contextlib import contextmanager
from contextvars import ContextVar
from threading import Lock


def measure(tokens, tasks):
    return {
        "tasks": tasks,
        "tokens_per_task": round(tokens / tasks, 6) if tasks else None,
        "tasks_per_1k_tokens": round(tasks * 1000 / tokens, 6)
        if tokens and tasks is not None else None,
    }


_current = ContextVar("task_density", default=None)


@contextmanager
def tracking(outcome, tokens, segment):
    # Extractor threads share only this request's accumulator via copy_context.
    data = {"input_tokens": tokens, "segment": segment, "stages": {
        name: dict(status="skipped", **measure(tokens, None))
        for name in ("extractor_a", "extractor_b", "matched", "debated",
                     "field_review", "sol_recovery", "final")
    }}
    token = _current.set((data, Lock()))
    try:
        yield data
    except Exception:
        record("final", status="failed")
        raise
    finally:
        _current.reset(token)
        outcome["density"] = data


def record(name, tasks=None, *, status="completed", span=None):
    current = _current.get()
    if current is None:
        return
    data, lock = current
    sample = dict(status=status, **measure(data["input_tokens"], tasks))
    with lock:
        data["stages"][name] = sample
    if span is not None:
        span["density"] = sample
