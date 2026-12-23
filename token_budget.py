"""Conservative byte-level token allowance. No tokenizer downloads at runtime."""
from dataclasses import dataclass
import json


def size(text):
    return len(text.encode("utf-8"))


@dataclass(frozen=True)
class Budget:
    limit: int
    overhead: int
    per_card_output: int = 96

    @classmethod
    def for_request(cls, limit, prompt, schema):
        # Reserve schema, request framing and output envelope in addition to votes.
        if type(limit) is not int or limit <= 0:
            raise ValueError("Expected a positive context budget")
        return cls(limit, size(prompt) + size(json.dumps(schema.model_json_schema())) + 256)

    def required(self, payload):
        # One token per UTF-8 byte deliberately overestimates typical BPE inputs.
        return self.overhead + size(json.dumps(payload, ensure_ascii=False)) + (
            self.per_card_output * len(payload["cards"]))
