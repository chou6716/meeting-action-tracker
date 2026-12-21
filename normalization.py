"""Prepare one shared input while retaining literal source spans."""
from dataclasses import dataclass

from nltk.tokenize import WhitespaceTokenizer

QUOTE_MARKS = str.maketrans({"\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"'})


@dataclass(frozen=True)
class PreparedTranscript:
    original: str
    text: str
    offsets: tuple[int, ...]

    def restore(self, passage):
        """Map a validated substring to its first occurrence in the source."""
        start = self.text.index(passage)
        return self.original[self.offsets[start]:self.offsets[start + len(passage) - 1] + 1]


def prepare(transcript):
    return from_spans(transcript, WhitespaceTokenizer().span_tokenize(transcript))


def from_spans(transcript, spans):
    parts, offsets = [], []
    end = 0
    for start, stop in spans:
        if parts and start > end:
            gap = transcript[end:start]
            parts.append("\n" if any(c in "\r\n\v\f\x1c\x1d\x1e\x85\u2028\u2029" for c in gap) else " ")
            offsets.append(end)
        parts.append(transcript[start:stop].translate(QUOTE_MARKS))
        offsets.extend(range(start, stop))
        end = stop
    return PreparedTranscript(transcript, "".join(parts), tuple(offsets))
