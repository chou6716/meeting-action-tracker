"""Final, deterministic reconciliation of task cards after optional AI review."""
from collections import defaultdict
from copy import deepcopy

from matching import task_key


def identity(card):
    """Remove only metadata repeated verbatim in the task. Keep recipients and qualifiers."""
    text = task_key(card["task"])
    owner = task_key(card["owner"] or "")
    due = task_key(card["deadline"] or "").removeprefix("by ").removeprefix("on ")
    if owner:
        text = text.removeprefix(owner + " to ")
    if due:
        for prefix in (" by ", " on "):
            if text.endswith(prefix + due):
                text = text.removesuffix(prefix + due)
                break
    return text, owner, due


def sources(card):
    quotes = list(card["evidence"])
    for prediction in card.get("predictions", {}).values():
        quotes.extend(prediction["evidence"])
    # A shared short acknowledgement cannot establish identity.
    return {task_key(q) for q in quotes if len(q.split()) >= 3}


def combine(cards):
    """Keep the displayed values and votes together and preserve all original cards."""
    primary = min(cards, key=lambda c: (-len(c.get("predictions", {})), len(c["task"])))
    merged = deepcopy(primary)
    merged["merged_from"] = cards
    merged["evidence"] = list(dict.fromkeys(q for c in cards for q in c["evidence"]))
    merged["mandatory"] = any(c.get("mandatory") for c in cards)
    merged["required_fields"] = list(dict.fromkeys(f for c in cards for f in c.get("required_fields", [])))
    merged["needs_review"] = (merged["mandatory"] or bool(merged["required_fields"])
                              or any(c.get("needs_review") for c in cards))
    return merged


def reconcile(result):
    """Merge only when all cards in a group agree and share a source passage."""
    groups = defaultdict(list)
    for index, card in enumerate(result["actions"]):
        text, _, _ = identity(card)
        # Never group missing descriptions by their empty strings.
        groups[text or index].append(card)

    final = []
    removed = flagged = 0
    for cards in groups.values():
        if len(cards) == 1:
            final.extend(cards)
            continue
        keys = {identity(c) for c in cards}
        text, owner, due = identity(cards[0])
        common = set.intersection(*(sources(c) for c in cards))
        pending = {f for c in cards for f in c.get("required_fields", [])}
        # With no date, require the same explicit first-person statement from the owner.
        direct = {owner + ": i'll " + text, owner + ": i will " + text}
        shared_statement = any(q.replace("\u2019", "'") in direct for q in common)
        dated = bool(due) and not pending
        undated = not due and pending <= {"deadline"} and shared_statement
        if len(keys) == 1 and owner and common and (dated or undated):
            final.append(combine(cards))
            removed += len(cards) - 1
        else:
            flagged += 1
            for card in cards:
                card["possible_duplicate"] = True
                card["needs_review"] = True
                final.append(card)
    result["actions"] = final
    result["deduplication"] = {"removed": removed, "flagged_groups": flagged}
    return result
