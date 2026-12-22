"""Local Jaccard deduplication of reviewed task cards."""
from itertools import combinations
import re

from matching import task_key
from reconciliation import combine, identity, sources

THRESHOLD = 0.85


def words(text):
    return set(re.findall(r"\w+(?:'\w+)*", text.casefold().replace("\u2019", "'")))


def jaccard(left, right):
    union = left | right
    return len(left & right) / len(union) if union else 0.0


def blocked(cards):
    keys = [identity(c) for c in cards]
    _, owner, due = keys[0]
    if not owner or any(k[1] != owner for k in keys):
        return "Owners are unknown or different."
    if any(k[2] != due for k in keys):
        return "Deadlines differ."
    qualifiers = [{w for w in words(k[0]) if any(ch.isdigit() for ch in w)
                   or w in {"not", "never", "no"} or w.endswith("n't")} for k in keys]
    if any(q != qualifiers[0] for q in qualifiers):
        return "Numbers or negations differ."
    recipients = {task_key(c.get("recipient") or "").removeprefix("the ") for c in cards}
    if len(recipients - {""}) > 1 or (len(recipients) > 1 and len({k[0] for k in keys}) > 1):
        return "Recipient details differ."
    pending = {f for c in cards for f in c.get("required_fields", [])}
    if pending - {"deadline"} or (due and pending):
        return "Unresolved fields require confirmation."
    common = set.intersection(*(sources(c) for c in cards))
    if not common:
        return "No shared supporting passage."
    return None


def components(edges):
    seen = set()
    for i in range(len(edges)):
        if i in seen:
            continue
        group, stack = {i}, [i]
        while stack:
            new = edges[stack.pop()] - group
            group.update(new)
            stack.extend(new)
        seen.update(group)
        yield sorted(group)


def reconcile(result, *, threshold=None):
    threshold = THRESHOLD if threshold is None else threshold
    cards = result["actions"]
    tokens = [words(identity(c)[0]) for c in cards]
    return reconcile_scored(result, threshold, lambda i, j: jaccard(tokens[i], tokens[j]), method="jaccard")


def reconcile_scored(result, threshold, similarity, *, method):
    """Use the same merge safeguards for local scores and benchmark alternatives."""
    cards = result["actions"]
    pairs = []
    candidates = [set() for _ in cards]
    eligible = [set() for _ in cards]
    warnings = {}
    for i, j in combinations(range(len(cards)), 2):
        score = similarity(i, j)
        if score < threshold:
            continue
        reason = blocked([cards[i], cards[j]])
        pairs.append(dict(left=i, right=j, score=score, reason=reason))
        candidates[i].add(j)
        candidates[j].add(i)
        if reason:
            for k in (i, j):
                warnings[k] = max(warnings.get(k, (0, "")), (score, reason))
        else:
            eligible[i].add(j)
            eligible[j].add(i)

    output = {}
    for indices in components(eligible):
        members = [cards[k] for k in indices]
        if len(indices) > 1:
            # A/B and B/C alone cannot authorize a three-way merge.
            reason = blocked(members)
            if any(len(eligible[k]) != len(indices) - 1 for k in indices):
                reason = "Not every pair in this group qualifies."
            if reason:
                for k in indices:
                    warnings[k] = (max(similarity(k, j) for j in eligible[k]), reason)
            else:
                merged = combine(members)
                if len({c.get("recipient") for c in members}) > 1:
                    merged["recipient"] = None
                merged["merge_score"] = min(similarity(a, b) for a, b in combinations(indices, 2))
                # An eligible merge must not erase a conflict with another card.
                warning = max((warnings[k] for k in indices if k in warnings), default=None)
                if warning:
                    warnings[indices[0]] = warning
                members = [merged]
        for k, card in zip(indices, members):
            if k in warnings:
                score, reason = warnings[k]
                card["possible_duplicate"] = card["needs_review"] = True
                card["duplicate_check"] = dict(score=score, reason=reason)
            output[k] = card

    result["actions"] = [output[k] for k in sorted(output)]
    flagged = sum(any(i in warnings for i in group) for group in components(candidates))
    result["deduplication"] = dict(method=method, threshold=threshold, pairs=pairs,
                                   removed=len(cards)-len(output), flagged_groups=flagged)
    return result
