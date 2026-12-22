"""Shared action granularity policy and checks for a continuous commitment."""
import re

from matching import task_key
from reconciliation import combine, identity

POLICY = """Treat one continuous commitment by one owner in one sentence as one task.
Keep every verb, object, identifier, stage, channel and recipient, even for unrelated
activities. A shared trailing date applies to the whole list. Repeating the same
deadline or omitting all deadlines does not split the list. Separate different
owners, different deadlines and independently stated commitments. A restatement
of the same action is a duplicate, not an additional action.
Example: Bea says "I'll review the financial report and book the conference room
by Tuesday." Return one task "Review the financial report and book the conference
room" for Bea due Tuesday. If review is due Tuesday and booking Friday, return two.
Quote the complete sentence supporting a compound commitment."""


def shared_sentence(cards, transcript):
    """A candidate needs verified evidence in the same coordinated sentence."""
    keys = [identity(c) for c in cards]
    if not all(k[0] and k[1] for k in keys) or len({k[1:] for k in keys}) != 1:
        return None
    for sentence in re.split(r"(?<=[.!?])\s+|[\r\n]+", transcript):
        sentence = sentence.strip()
        if not re.search(r"\b(?:and|then|also|plus)\b", sentence, re.I):
            continue
        def overlaps(card):
            quotes = list(card["evidence"])
            quotes.extend(card.get("predictions", {}).get("task", {}).get("evidence", []))
            return any(q and q in transcript and (q in sentence or sentence in q)
                       for q in quotes)
        if all(overlaps(c) for c in cards):
            return sentence
    return None


def consolidate_reviewed(cards, transcript):
    """Coalesce only when the reviewer returned the same full task for each part."""
    groups = {}
    for i, card in enumerate(cards):
        if "task" in card["predictions"]:
            groups.setdefault(identity(card), []).append(i)
    output = dict(enumerate(cards))
    for ids in groups.values():
        members = [cards[i] for i in ids]
        if len(ids) < 2 or not shared_sentence(members, transcript):
            continue
        merged = combine(members)
        if len({c.get("recipient") for c in members}) > 1:
            merged["recipient"] = None
        output[ids[0]] = merged
        for i in ids[1:]:
            del output[i]
    return list(output.values())


def joined_tasks(cards):
    """Use source-order descriptions so joining cannot drop a separate action."""
    parts = {}
    for card in cards:
        parts.setdefault(task_key(card["task"]), card["task"].strip().rstrip("."))
    tasks = list(parts.values())
    for i, task in enumerate(tasks[1:], 1):
        if task[:1].isupper() and task[1:2].islower():
            tasks[i] = task[:1].lower() + task[1:]
    return " and ".join(tasks)
