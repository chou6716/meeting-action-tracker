"""Collect every vote before mutating cards. Never infer transitive duplicates."""
from collections import Counter
from itertools import combinations
import json

import requests

from graph_batching import clusters, partition, subset
from tracker_tracing import stage


def validate(raw, batch, schema):
    plan = schema.model_validate_json(raw)
    used = plan.distinct_ids + [i for group in plan.groups for i in group.ids]
    if sorted(used) != sorted(c["id"] for c in batch["cards"]):
        raise ValueError("Missing or repeated IDs")
    edges = set(batch["candidate_pairs"])
    for group in plan.groups:
        if len(group.ids) < 2 or not set(combinations(sorted(group.ids), 2)) <= edges:
            raise ValueError("Unsupported group")
    return plan.groups


def review_batches(payload, budget, send, schema, info):
    batches, blocked, count = partition(payload, budget)
    occurrences = Counter(c["id"] for b in batches for c in b["cards"])
    total = sum(occurrences.values())
    stats = info["batching"] = dict(
        connected_components=count, batch_count=len(batches),
        overlapping_cards=sum(n > 1 for n in occurrences.values()),
        repeated_card_ratio=round((total - len(occurrences)) / total, 4) if total else 0,
        budget=budget.limit, unscheduled_cards=len(blocked), retry_count=0,
        conflicting_decisions=0, conflict_calls=0, failed_batches=0, calls=0, failure_counts={},
        peak_token_allowance=0)
    if budget.window:
        stats.update(context_window_tokens=budget.window.context_tokens,
                     budget_percent=budget.window.percent, estimator=budget.estimator,
                     target_percent=budget.window.target_percent, margin_points=budget.window.margin_points,
                     reserved_output_per_card=budget.per_card_output)
    all_edges = set(payload["candidate_pairs"])

    def ask(batch, conflict=False):
        allowance = budget.required(batch)
        stats["peak_token_allowance"] = max(stats["peak_token_allowance"], allowance)
        with stage("Duplicate batch", cards=len(batch["cards"]), pairs=len(batch["candidate_pairs"]),
                   token_allowance=allowance, budget=budget.limit, estimator=budget.estimator,
                   remaining_allowance=budget.limit - allowance,
                   reserved_output_tokens=budget.per_card_output * len(batch["cards"]),
                   conflict=conflict) as span:
            for attempt in range(2):
                stats["calls"] += 1
                try:
                    raw = send(json.dumps(batch, ensure_ascii=False))
                    try:
                        return validate(raw, batch, schema)
                    except ValueError:
                        reason = "invalid_plan"
                        break
                except (requests.Timeout, requests.ConnectionError):
                    reason = "connection_or_timeout"
                    if attempt == 0:
                        stats["retry_count"] += 1
                        continue
                except (requests.RequestException, ValueError, TypeError, KeyError, AttributeError):
                    reason = "request_failed"
                break
            span.update(status="unavailable", failure=reason)
            counts = stats["failure_counts"]
            counts[reason] = counts.get(reason, 0) + 1
            stats["failed_batches"] += 1
            blocked.update(c["id"] for c in batch["cards"])
            return []

    groups = [g for batch in batches for g in ask(batch)]
    # A card distinct from a neighbor can still match a different neighbor.
    # Two proposed groups claiming the same card must never be applied in sequence.
    accepted = []
    claims = Counter(i for g in groups for i in g.ids)
    stats["conflicting_decisions"] = sum(n > 1 for n in claims.values())
    proposed = [edge for g in groups for edge in combinations(sorted(g.ids), 2)]
    for edges in clusters(proposed):
        ids = {i for edge in edges for i in edge}
        if ids & blocked:
            blocked.update(ids)
        elif all(claims[i] == 1 for i in ids):
            accepted.extend(g for g in groups if g.ids[0] in ids)
        else:
            focus = subset(payload, {e for e in all_edges if set(e) <= ids})
            if budget.required(focus) > budget.limit or stats["conflict_calls"] >= 4:
                blocked.update(ids)
                continue
            stats["conflict_calls"] += 1
            accepted.extend(ask(focus, conflict=True))
    stats["batch_reconciliation_status"] = "partial" if blocked else "completed"
    return accepted, blocked
