"""Merge safe exact duplicates and screen compatible pairs before semantic review."""
import json
from itertools import combinations
from typing import Literal

import requests

from commitments import POLICY, shared_sentence, joined_tasks
import dedup
from batch_reconciliation import review_batches
from token_budget import Budget
import jaccard
import matching
from reconciliation import combine, identity, covers_cards

COSINE_FLOOR = 0.35
ERRORS = (requests.RequestException, ValueError, TypeError, KeyError, AttributeError)
PROMPT = dedup.PROMPT + "\n" + POLICY + """
Read the entire original transcript independently, including later corrections.
Only group cards linked by candidate pairs. Every pair within a group must be a candidate.
For complementary parts of a continuous commitment use combine with IDs in source
order, citing the full sentence. This requires a compound_pairs link for every pair.
For duplicate descriptions use merge with the most complete card first. Never merge
away a complementary action. Do not infer recipients from questions.
A merge quote can span contiguous turns when they explicitly restate one commitment.
It must overlap evidence for every member. For an explicit reassignment or
superseding correction of the same obligation use replace, exactly two IDs,
active card FIRST. Quote the original and the acceptance or correction together.
Do not replace a handoff with its subsequent delivery or merge recurring work.
Only use replace for pairs in replacement_pairs. Use review if uncertain."""


class Group(dedup.Group):
    decision: Literal["merge", "combine", "replace", "review"]


class Plan(dedup.Plan):
    groups: list[Group]


def compatible(cards):
    keys = [identity(c) for c in cards]
    recipients = {matching.task_key(c.get("recipient") or "").removeprefix("the ") for c in cards}
    return (all(k[0] and k[1] for k in keys) and len({k[1:] for k in keys}) == 1
            and len(recipients - {""}) <= 1)


def supported(group, members, transcript):
    return bool(group.reason.strip() and compatible(members)
                and covers_cards(group.quote, members, transcript))


def confirmed_replacement(group, members, transcript, recommendations):
    if len(members) != 2 or not group.reason.strip():
        return False
    active, old = members
    kind = recommendations.get(tuple(group.ids))
    if not kind or not covers_cards(group.quote, members, transcript):
        return False
    _, owner, due = identity(active)
    _, old_owner, old_due = identity(old)
    quote = matching.task_key(group.quote)
    if not owner or owner not in quote or not active["task"].strip():
        return False
    if old_due and not due:
        return False
    if kind == "reassigned":
        return bool(old_owner and old_owner != owner and old_owner in quote)
    return kind == "superseded" and owner == old_owner


def reviewer_card(card):
    """Keep UI-only debate provenance out of the duplicate review input."""
    payload = card.copy()
    payload.pop("source_extractor", None)
    if "agreement" in payload:
        payload["agreement"] = {
            field: {k: v for k, v in vote.items() if k not in ("original", "debate_round")}
            for field, vote in card["agreement"].items()
        }
    return payload


def reconcile(result, transcript, key, request, model=dedup.MODEL, *, graph_budget=None):
    cards = result["actions"]
    info = result["deduplication"] = dict(method="hybrid", model=model, removed=0, flagged_groups=0,
                                         status="skipped", pairs=[])
    if len(cards) < 2:
        return result
    keys = [identity(c) for c in cards]
    local, pending, candidates = set(), set(), []
    compounds = set()
    links = result.get("reviewer", {}).get("links", [])
    suggested = {tuple(sorted((link["keep"], link["other"]))) for link in links}
    replacements = {(link["keep"], link["other"]): link["kind"] for link in links
                    if link["kind"] in ("reassigned", "superseded")}
    info["reviewer_pairs"] = sorted(suggested)
    info.update(scores=[], threshold=COSINE_FLOOR)
    for i, j in combinations(range(len(cards)), 2):
        members = [cards[i], cards[j]]
        if keys[i][0] and keys[i][0] == keys[j][0] and not jaccard.blocked(members):
            local.add((i, j))
        elif shared_sentence(members, transcript):
            compounds.add((i, j))
        elif (i, j) in suggested:
            pending.add((i, j))
        elif compatible(members):
            candidates.append((i, j))
    if candidates:
        texts = list(dict.fromkeys(cards[i]["task"] for pair in candidates for i in pair))
        try:
            vectors = matching.embed_tasks(texts, key)
            for i, j in candidates:
                score = matching.cosine_similarity(vectors[cards[i]["task"]], vectors[cards[j]["task"]])
                info["scores"].append([i, j, score])
                if score >= COSINE_FLOOR:
                    pending.add((i, j))
        except ERRORS:
            # An outage cannot qualify a pair for model review.
            info["status"] = "unavailable"
            info["embedding_fallback"] = True
            for i, j in candidates:
                for k in (i, j):
                    cards[k]["possible_duplicate"] = cards[k]["needs_review"] = True
            return result

    info["compound_pairs"] = sorted(compounds)
    edges = [set() for _ in cards]
    candidates = local | pending | compounds
    for i, j in candidates:
        edges[i].add(j)
        edges[j].add(i)
    output = dict(enumerate(cards))

    def flag(ids):
        info["flagged_groups"] += 1
        for i in ids:
            cards[i]["possible_duplicate"] = cards[i]["needs_review"] = True

    def merge(ids, group=None):
        members = [cards[i] for i in ids]
        replacing = bool(group and group.decision == "replace")
        merged = combine(members, preferred=members[0] if group else None, replacement=replacing)
        if group and group.decision == "combine":
            merged["task"] = joined_tasks(members)
            merged["compound"] = dict(model=model, quote=group.quote, reason=group.reason)
        elif group:
            merged["semantic_merge"] = dict(model=model, quote=group.quote, reason=group.reason,
                                            decision=group.decision)
        else:
            merged["merge_score"] = 1.0
        if not replacing and len({c.get("recipient") for c in members}) > 1:
            merged["recipient"] = None
        for i in ids:
            del output[i]
        output[min(ids)] = merged
        info["removed"] += len(ids)-1

    review_ids = []
    for ids in jaccard.components(edges):
        if len(ids) < 2:
            continue
        if all(pair in local for pair in combinations(ids, 2)) and not jaccard.blocked([cards[i] for i in ids]):
            merge(ids)
        else:
            review_ids.extend(ids)
    if review_ids:
        pairs = sorted((i,j) for i,j in candidates if i in review_ids and j in review_ids)
        info["pairs"] = pairs
        payload = dict(transcript=transcript, candidate_pairs=pairs, compound_pairs=sorted(compounds),
                       replacement_pairs=sorted(tuple(sorted(ids)) for ids in replacements
                                                if tuple(sorted(ids)) in pairs),
                       cards=[dict(reviewer_card(cards[i]), id=i) for i in review_ids])
        def send(body):
            return request(body, model, key, instructions=PROMPT, schema=Plan,
                           name="semantic_duplicate_review")

        if graph_budget is not None:
            budget = Budget.for_request(graph_budget, PROMPT, Plan)
            groups, blocked = review_batches(payload, budget, send, Plan, info)
            info["status"] = "unavailable" if blocked else "completed"
            if blocked:
                flag(sorted(blocked))
        else:
            try:
                plan = Plan.model_validate_json(send(json.dumps(payload, ensure_ascii=False)))
                used = plan.distinct_ids + [i for g in plan.groups for i in g.ids]
                if sorted(used) != sorted(review_ids) or any(len(g.ids)<2 for g in plan.groups):
                    raise ValueError("Invalid card IDs")
            except ERRORS:
                info["status"] = "unavailable"
                flag(review_ids)
                groups = []
            else:
                info["status"] = "completed"
                groups = plan.groups
        for g in groups:
            members = [cards[i] for i in g.ids]
            if g.decision == "replace" and confirmed_replacement(g, members, transcript, replacements):
                merge(g.ids, g)
            elif (g.decision == "combine" and g.reason.strip()
                    and all(p in compounds for p in combinations(sorted(g.ids), 2))
                    and g.quote.strip() == shared_sentence(members, transcript)):
                merge(g.ids, g)
            elif (g.decision == "merge" and all(p in candidates for p in combinations(sorted(g.ids), 2))
                    and supported(g, [cards[i] for i in g.ids], transcript)):
                merge(g.ids, g)
            else:
                flag(g.ids)
    result["actions"] = [output[i] for i in sorted(output)]
    return result
