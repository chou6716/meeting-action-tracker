"""Merge safe exact duplicates and screen compatible pairs before semantic review."""
import json
from itertools import combinations

import requests

import dedup
import jaccard
import matching
from reconciliation import combine, identity, sources

COSINE_FLOOR = 0.75
ERRORS = (requests.RequestException, ValueError, TypeError, KeyError, AttributeError)
PROMPT = dedup.PROMPT + """
Only group cards linked by candidate pairs. Every pair within a group must be a candidate.
The first ID in a merge must be the existing card whose description is most faithful to
the source. Do not infer recipients from questions. A draft and its final version, or
review and approval, are different even with the same author and deadline.
A merge quote can span contiguous turns when they explicitly restate one commitment.
It must overlap evidence for every member. Use review if uncertain."""


def compatible(cards):
    keys = [identity(c) for c in cards]
    recipients = {matching.task_key(c.get("recipient") or "").removeprefix("the ") for c in cards}
    return (all(k[0] and k[1] for k in keys) and len({k[1:] for k in keys}) == 1
            and len(recipients - {""}) <= 1)


def supported(group, members, transcript):
    q = group.quote.strip()
    if not group.reason.strip() or len(q.split()) < 3 or q not in transcript or not compatible(members):
        return False
    key = matching.task_key(q)
    return all(any(source in key or key in source for source in sources(c)) for c in members)


def reconcile(result, transcript, key, request, model=dedup.MODEL):
    cards = result["actions"]
    info = result["deduplication"] = dict(method="hybrid", model=model, removed=0, flagged_groups=0,
                                         status="skipped", pairs=[])
    if len(cards) < 2:
        return result
    keys = [identity(c) for c in cards]
    local, pending, candidates = set(), set(), []
    info.update(scores=[], threshold=COSINE_FLOOR)
    for i, j in combinations(range(len(cards)), 2):
        members = [cards[i], cards[j]]
        if keys[i][0] and keys[i][0] == keys[j][0] and not jaccard.blocked(members):
            local.add((i, j))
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

    edges = [set() for _ in cards]
    candidates = local | pending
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
        merged = combine(members)
        if group:
            # Keep the selected description, its votes and predictions together.
            for field in ("task", "owner", "deadline", "predictions", "agreement", "match"):
                if field in members[0]:
                    merged[field] = members[0][field]
            merged["semantic_merge"] = dict(model=model, quote=group.quote, reason=group.reason)
        else:
            merged["merge_score"] = 1.0
        if len({c.get("recipient") for c in members}) > 1:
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
        payload = dict(transcript=transcript, candidate_pairs=pairs,
                       cards=[dict(cards[i], id=i) for i in review_ids])
        try:
            raw = request(json.dumps(payload, ensure_ascii=False), model, key,
                          instructions=PROMPT, schema=dedup.Plan, name="semantic_duplicate_review")
            plan = dedup.Plan.model_validate_json(raw)
            used = plan.distinct_ids + [i for g in plan.groups for i in g.ids]
            if sorted(used) != sorted(review_ids) or any(len(g.ids)<2 for g in plan.groups):
                raise ValueError("Invalid card IDs")
        except ERRORS:
            info["status"] = "unavailable"
            flag(review_ids)
        else:
            info["status"] = "completed"
            for g in plan.groups:
                if (g.decision == "merge" and all(p in candidates for p in combinations(sorted(g.ids), 2))
                        and supported(g, [cards[i] for i in g.ids], transcript)):
                    merge(g.ids, g)
                else:
                    flag(g.ids)
    result["actions"] = [output[i] for i in sorted(output)]
    return result
