"""Duplicate review context policy and historical byte budgets for fixed replays."""
from dataclasses import dataclass
from functools import lru_cache
import json
import hashlib
import os
from pathlib import Path
import tempfile

import tiktoken


@dataclass(frozen=True)
class LunaWindow:
    # https://developers.openai.com/api/docs/models/gpt-6.1-terra
    context_tokens: int = 1_050_000
    target_percent: int = 40
    margin_points: int = 5

    @property
    def percent(self):
        return self.target_percent - self.margin_points

    def __post_init__(self):
        if (type(self.context_tokens) is not int or self.context_tokens <= 0
                or type(self.target_percent) is not int or not 1 <= self.target_percent <= 100
                or type(self.margin_points) is not int or not 0 <= self.margin_points < self.target_percent
                or self.limit < 1):
            raise ValueError("Invalid duplicate context policy")

    @property
    def limit(self):
        return self.context_tokens * self.percent // 100


@lru_cache(maxsize=1)
def local_encoding():
    # Check the pinned tiktoken cache before loading. A missing vocabulary
    # must not trigger an HTTP download during an extraction or offline test.
    directory = os.getenv("TIKTOKEN_CACHE_DIR", os.getenv(
        "DATA_GYM_CACHE_DIR", os.path.join(tempfile.gettempdir(), "data-gym-cache")))
    if not directory:
        return None
    url = "https://openaipublic.blob.core.windows.net/encodings/o200k_base.tiktoken"
    path = Path(directory) / hashlib.sha1(url.encode()).hexdigest()
    try:
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if digest == "446a9538cb6c348e3516120d7c08b09f57c36495e2acfffe59a5bf8b0cfb1a2d":
            return tiktoken.get_encoding("o200k_base")
    except (OSError, ValueError):
        pass
    return None


def size(text):
    return len(text.encode("utf-8"))


@dataclass(frozen=True)
class Budget:
    limit: int
    overhead: int
    per_card_output: int = 96
    window: LunaWindow | None = None
    encoding: tiktoken.Encoding | None = None

    @property
    def estimator(self):
        if self.window is None:
            return "legacy_bytes"
        return self.encoding.name if self.encoding else "utf8_upper_bound"

    def count(self, text):
        if self.encoding is None:
            return size(text)
        return len(self.encoding.encode_ordinary(text))

    @classmethod
    def for_request(cls, limit, prompt, schema):
        # Reserve schema, request framing and output envelope in addition to votes.
        if isinstance(limit, LunaWindow):
            encoding = local_encoding()
            base = cls(limit.limit, 0, window=limit, encoding=encoding)
            overhead = base.count(prompt) + base.count(json.dumps(schema.model_json_schema())) + 256
            return cls(limit.limit, overhead, window=limit, encoding=encoding)
        if type(limit) is not int or limit <= 0:
            raise ValueError("Expected a positive context budget")
        return cls(limit, size(prompt) + size(json.dumps(schema.model_json_schema())) + 256)

    def required(self, payload):
        # Serialize exactly as batch_reconciliation sends the model input.
        return self.overhead + self.count(json.dumps(payload, ensure_ascii=False)) + (
            self.per_card_output * len(payload["cards"]))


if __name__ == "__main__":
    tiktoken.get_encoding("o200k_base")
    if local_encoding() is None:
        raise SystemExit("Enable a writable tiktoken cache before setup.")
    print("Duplicate review tokenizer ready")
