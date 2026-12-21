"""Offline tokenizer comparison. No provider or pretrained language model."""
import json
from pathlib import Path
from statistics import median
import sys
from timeit import repeat

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import spacy
import nltk
from normalization import from_spans, prepare
from evals.paired import noisy


def main():
    tokenizer = spacy.blank("en").tokenizer

    def prepare_spacy(text):
        spans = ((t.idx, t.idx + len(t)) for t in tokenizer(text) if not t.is_space)
        return from_spans(text, spans)

    samples = []
    for suite in ("cases", "expanded"):
        cases = json.loads((ROOT / "evals" / (suite + ".json")).read_text(encoding="utf8"))
        for case in cases:
            for text in (case["transcript"], noisy(case["transcript"])):
                baseline = prepare(text)
                candidate = prepare_spacy(text)
                if baseline != candidate or baseline.restore(baseline.text) != text.strip():
                    raise AssertionError((suite, case["id"]))
                samples.append(text)
    print(len(samples), "identical normalized texts and source maps")
    for label, fn in (("NLTK " + nltk.__version__, prepare), ("spaCy " + spacy.__version__, prepare_spacy)):
        times = repeat(lambda: [fn(t) for t in samples], number=100, repeat=7)
        print(label, round(median(times) * 1e6 / (100 * len(samples)), 2), "us per transcript")


if __name__ == "__main__":
    main()
