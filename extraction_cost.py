"""USD estimates and per-request cost from reported usage at project rates."""
from contextvars import ContextVar
from functools import wraps
from math import ceil, floor, fsum
from threading import Lock
import shadow

# Standard USD per million input, cached input and output tokens.
# https://developers.openai.com/api/docs/models/{model}
RATES = {"gpt-6.1-terra": (1, 0.05, 5),
         "gpt-6-luna": (0.10, 0.01, 0.50), "gpt-4.1-mini": (0.40, 0.10, 1.60), "gpt-4.1": (2, 0.50, 8),
         "gpt-6.2-sol": (2, 0.10, 10), "text-embedding-3-small": (0.02, 0, 0)}


def measure(model, usage):
    if not usage or model not in RATES:
        return None
    inp = usage.get("input_tokens", usage.get("prompt_tokens"))
    if inp is None:
        return None
    cached = (usage.get("input_tokens_details") or {}).get("cached_tokens", 0)
    output = usage.get("output_tokens", 0)
    a, b, c = RATES[model]
    total = (inp - cached) * a + cached * b + output * c
    if model == "gpt-6.2-sol":
        details = usage.get("input_tokens_details") or {}
        writes = details.get("cache_write_tokens_details") or {}
        total += 0.50 * writes.get("ttl_30m_tokens", 0) + 3 * writes.get("ttl_12h_tokens", 0)
    if model == "gpt-6-luna":
        if inp > 272_000:
            total = (2 * ((inp - cached) * a + cached * b) + 1.5 * output * c)
        writes = (usage.get("input_tokens_details") or {}).get("cache_write_tokens_details") or {}
        total += 0.025 * sum(writes.values())
    return total / 1_000_000



def estimate(tokens):
    """Broad planning range. No provider calls or assumptions about actual output."""
    if not tokens:
        return None
    rounds = (shadow.large if tokens >= 5000 else shadow.small).rounds
    models = ("gpt-4.1-mini", "gpt-4.1")

    def price(model, inputs, outputs=0):
        return measure(model, dict(input_tokens=inputs, output_tokens=outputs))

    def pair(inputs, outputs):
        return sum(price(model, inputs, outputs) for model in models)

    # Low scenario: cached input at both extractors, no optional stages.
    low = sum(RATES[m][1] for m in models) * (tokens + 500) / 1_000_000
    # Reserve room for extra candidate cards beyond five expected commitments.
    # Rounded prompt/schema allowances include framing. No automatic retry loop.
    cards = 12
    base = pair(tokens + 950, 150 * cards)
    exchange = pair(tokens + 900 + 350 * cards, 100 * cards)
    field = price("gpt-6.2-sol", tokens + 1700 + 400 * cards, 180 * cards)
    recovery = price("gpt-6.2-sol", tokens + 1450 + 100 * cards, 120 * cards)
    embeddings = price("text-embedding-3-small", 200 * cards)
    terra = price("gpt-6.1-terra", tokens + 1000 + 350 * cards, 96 * cards)
    high = base + max(rounds * exchange + field, recovery) + embeddings + terra
    return {"low": floor(low * 10000) / 10000, "high": ceil(high * 1000) / 1000}


def priced_usage(model, usage):
    """Treat missing, malformed or incomplete usage as unknown."""
    if not isinstance(usage, dict) or model not in RATES:
        return None
    embed = model == "text-embedding-3-small"
    inp = usage.get("prompt_tokens") if embed else usage.get("input_tokens")
    out = 0 if embed else usage.get("output_tokens")
    details = usage.get("input_tokens_details", {})
    if not isinstance(details, dict):
        return None
    cached = details.get("cached_tokens", 0)
    writes = details.get("cache_write_tokens_details", {})
    if not isinstance(writes, dict):
        return None
    counts = [inp, out, cached, *writes.values()]
    if any(type(x) is not int or x < 0 for x in counts) or inp == 0 or cached > inp:
        return None
    if "total_tokens" in usage and usage["total_tokens"] != inp + out:
        return None
    if model == "gpt-6.2-sol" and details.get("cache_write_tokens", 0) != sum(writes.values()):
        return None
    return measure(model, usage)


class Ledger:
    def __init__(self):
        self.lock = Lock()
        self.entries = []

    def begin(self, model):
        with self.lock:
            index = len(self.entries)
            self.entries.append(None)

        def complete(usage):
            with self.lock:
                self.entries[index] = priced_usage(model, usage)
        return complete

    def total(self):
        with self.lock:
            if len(self.entries) < 2 or None in self.entries:
                return None
            return round(fsum(self.entries), 9)


# The extractor and debate pools propagate context via copy_context().
_current = ContextVar("meeting_cost", default=None)


def track(fn):
    @wraps(fn)
    def wrapped(*args, **kwargs):
        token = _current.set(Ledger())
        try:
            return fn(*args, **kwargs)
        finally:
            _current.reset(token)
    return wrapped


def begin(model):
    ledger = _current.get()
    return ledger.begin(model) if ledger else lambda usage: None


def total():
    ledger = _current.get()
    return ledger.total() if ledger else None
