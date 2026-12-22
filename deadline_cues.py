"""Detect possible missing deadlines in verified evidence using regex."""
import re

from tracker_tracing import stage

DEADLINE_POLICY = """When tied to the commitment, ASAP and 'as soon as possible' are valid deadlines.
A relative window such as 'within five business days' is determined even if the
reference date is unknown. Quote the full timing phrase verbatim, including any
explicit starting point. Never calculate a date or append annotations to the value."""

_WINDOW = (
    r"(?:within|in)\s+(?:\d+|a|an|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve)"
    r"\s+(?:business\s+)?(?:hours?|days?|weeks?)"
)
_CUE = re.compile(
    r"\b(?:mon(?:day)?|tue(?:sday)?|wed(?:nesday)?|thu(?:rsday)?|fri(?:day)?|sat(?:urday)?|sun(?:day)?|"
    r"today|tomorrow|tonight|noon|midnight|eod|cob|asap|as soon as possible|"
    r"(?:next|this|end of (?:the )?)(?:\s*)(?:week|month|quarter|year|day|morning|afternoon|evening)|"
    rf"{_WINDOW}|"
    r"\d{4}-\d{1,2}-\d{1,2}|\d{1,2}/\d{1,2}(?:/\d{2,4})?|"
    r"\d{1,2}(?::\d{2}\s*(?:am|pm)?|\s*(?:am|pm))|"
    r"(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|jul(?:y)?|"
    r"aug(?:ust)?|sep(?:tember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\.?\s+\d{1,2}(?:st|nd|rd|th)?)\b",
    re.IGNORECASE,
)
# Restrict context beyond a truncated quote to an immediate time modifier.
_LINKS = {"by", "on", "before", "at", "within", "in", "after", "until", "no later than"}


def _excerpt(transcript, quote):
    """Include a short suffix only when the evidence has a unique location."""
    if quote.rstrip().endswith((".", "!", "?")) or transcript.count(quote) != 1:
        return quote
    end = transcript.index(quote) + len(quote)
    tail = transcript[end:end + 64]
    for boundary in ("\n", "\r", ";", "!", "?", ". "):
        tail = tail.partition(boundary)[0]
    return quote + tail


def deadline_display(value, transcript, evidence):
    """Clarify urgency and relative windows without changing the source value."""
    if value and " ".join(value.casefold().split()) in ("asap", "as soon as possible"):
        phrase = "ASAP" if value.strip().casefold() == "asap" else "As soon as possible"
        return phrase + " (unknown referenced date)"
    if not value or not re.fullmatch(_WINDOW, value, re.IGNORECASE):
        return value
    for quote in evidence:
        if not quote or quote not in transcript:
            continue
        text = _excerpt(transcript, quote)
        for match in re.finditer(re.escape(value), text):
            tail = text[match.end():]
            link = re.match(r"\s+(?:from|after|of|starting(?: on)?)\s+", tail, re.I)
            if link and _CUE.match(tail, link.end()):
                return value
    return value[0].upper() + value[1:] + " (unknown referenced date)"


def _in_scope(quote, text, start):
    if start < len(quote):
        return True
    link = text[len(quote):start].strip(" \t,").casefold()
    return not link or link in _LINKS


def deadline_source(transcript, evidence):
    """A match requests verification without assigning a deadline."""
    with stage("Deadline cue detection") as stats:
        for quote in dict.fromkeys(evidence):
            if not quote.strip() or quote not in transcript:
                continue
            text = _excerpt(transcript, quote)
            if any(_in_scope(quote, text, m.start()) for m in _CUE.finditer(text)):
                stats.update(source="regex", detected=True)
                return "regex"
        stats.update(source="none", detected=False)
        return None


def has_deadline_cue(transcript, evidence):
    return deadline_source(transcript, evidence) is not None
