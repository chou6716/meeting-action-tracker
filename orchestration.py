"""Independent extraction and conservative field-level comparison."""

from collections import Counter
from contextvars import copy_context

import matching
from deadline_cues import has_deadline_cue
import density
from tracker_tracing import stage
from concurrent.futures import ThreadPoolExecutor
import requests
from urllib3.exceptions import ReadTimeoutError
from evals.routing import field_agreement, requires_human_review
from matching import semantic_candidates, weighted_score, WEIGHTED_THRESHOLD


class ExtractorStall(Exception):
    """The completed extractor draft, if any, is context for SOL only."""

    def __init__(self, stalled, survivor):
        super().__init__("Extractor timeout")
        self.stalled = stalled
        self.survivor = survivor



def normalize(value, field):
    if value is None:
        return None
    normalized = " ".join(value.casefold().split()).rstrip(".")
    if field == "deadline":
        normalized = normalized.removeprefix("by ").removeprefix("on ")
    return normalized


def match_exact(first, second):
    counts = [Counter(normalize(action.task, "task") for action in actions)
              for actions in (first, second)]
    remaining = list(second)
    exact_pairs = []
    unmatched = []
    for action in first:
        task_key = normalize(action.task, "task")
        match = next((item for item in remaining
                      if normalize(item.task, "task") == task_key), None)
        if task_key and counts[0][task_key] == counts[1][task_key] == 1 and match is not None:
            remaining.remove(match)
            exact_pairs.append((action, match))
        else:
            unmatched.append(action)
    return exact_pairs, unmatched, remaining


def compare_reviews(reviews, transcript, mandatory=False, key=None, weighted=False, *, match_all=True):
    first, second = (review.actions for review in reviews)
    exact_pairs, unmatched, remaining = match_exact(first, second)

    fields = ("task", "owner", "deadline")
    groups = [(pair, {"method": "exact", "similarity": None}) for pair in exact_pairs]
    # Only the historical evaluation baseline excludes all flagged predictions.
    def excluded(item):
        return not item.task.strip() if match_all else bool(item._issues)

    for items in (unmatched, remaining):
        groups.extend(((item,), {"method": "unmatched", "similarity": None})
                      for item in items if excluded(item))
        items[:] = [item for item in items if not excluded(item)]
    warning = None
    candidates = {}
    if unmatched or remaining:
        try:
            if not key:
                raise ValueError("Embedding credential unavailable")
            candidates = semantic_candidates(
                [action.task for action in unmatched], [action.task for action in remaining], key
            )
        except (requests.RequestException, ValueError, KeyError, TypeError):
            warning = "Semantic matching unavailable. Unmatched tasks require human review."
    # A text can occur on multiple cards. Score and count edges by card index.
    edges = {}
    rivals = Counter()
    checks = []
    for i, left in enumerate(unmatched):
        edges[i] = []
        for j, right in enumerate(remaining):
            similarity = candidates.get((left.task, right.task))
            if similarity is None:
                continue
            info = {"method": "semantic", "similarity": similarity}
            if weighted:
                score, signals = weighted_score(left, right, similarity)
                checks.append(dict(left=i, right=j, score=score, signals=signals))
                if score < WEIGHTED_THRESHOLD:
                    continue
                info.update(weighted_score=score, signals=signals)
            edges[i].append((j, info))
            rivals[j] += 1

    used = set()
    for i, action in enumerate(unmatched):
        if len(edges[i]) == 1:
            j, info = edges[i][0]
            if rivals[j] == 1:
                used.add(j)
                groups.append(((action, remaining[j]), info))
                continue
        groups.append(((action,), {"method": "unmatched", "similarity": None}))
    groups.extend(((action,), {"method": "unmatched", "similarity": None}) for j, action in enumerate(remaining) if j not in used)

    first_ids = {id(item) for item in first}
    actions = []
    for group, match_info in groups:
        issues = list(dict.fromkeys(reason for item in group for reason in item._issues))
        if issues and not match_all:
            draft = next((a for a in group if not a._issues), group[0]).model_dump()
            draft["validation_errors"] = issues
            draft["needs_review"] = True
            draft["match"] = {"method": "manual", "similarity": None}
            draft["agreement"] = {}
            draft["evidence"] = list(dict.fromkeys(q for a in group for q in a.evidence))
            actions.append(draft)
            continue
        draft = next((a for a in group if not a._issues), group[0]).model_dump()
        if issues:
            draft["validation_errors"] = issues
            draft["needs_review"] = True
        if len(group) == 1:
            draft["source_extractor"] = 0 if id(group[0]) in first_ids else 1
        draft["match"] = match_info
        draft["agreement"] = {}
        draft["evidence"] = list(dict.fromkeys(quote for item in group for quote in item.evidence))
        for field in fields:
            values = [getattr(item, field) for item in group]
            if len(group) == 2:
                _, confidence = field_agreement([normalize(value, field) for value in values])
                if field == "task" and match_info["method"] == "semantic":
                    confidence = 1.0
            else:
                confidence = 0.5
            cue = (field == "deadline" and confidence is None
                   and has_deadline_cue(transcript, draft["evidence"]))
            review = bool(issues) or requires_human_review(
                confidence, mandatory=mandatory, deadline_cue=cue)
            draft["agreement"][field] = {
                "confidence": confidence,
                "completeness": sum(v is not None for v in values) / 2,
                **({"deadline_cue": cue} if field == "deadline" else {}),
                "needs_review": review,
                "votes": values,
                "reason": "Unresolved validation issue" if issues else
                          "Unmatched task" if len(group) == 1 else
                          "Mandatory human confirmation" if mandatory else
                          "Possible missed deadline" if cue else
                          "Both extractors returned unknown" if confidence is None else
                          "Extractors disagree" if confidence < 1 else "Extractors agree",
            }
            if field != "task" and confidence != 1:
                draft[field] = None
        actions.append(draft)
    questions = []
    for review in reviews:
        for question in review.questions:
            if question.model_dump() not in questions:
                questions.append(question.model_dump())
    issues = Counter(q["reason"] for review in reviews for q in review._question_issues)
    return {"actions": actions, "questions": questions, "matching_warning": warning,
            "question_warnings": dict(issues),
            "weighted_matching": weighted, "candidate_checks": checks}


def extract_pair(extract, transcript, models, key, mandatory=False, weighted=False):
    def worker(label, model):
        with stage(label, model=model) as stats:
            name = "extractor_" + label[-1].lower()
            density.record(name, status="failed")
            review = extract(transcript, model, key)
            density.record(name, len(review.actions), span=stats)
            stats.update(actions=len(review.actions), invalid=sum(bool(a._issues) for a in review.actions),
                         invalid_questions=len(review._question_issues),
                         question_issues=dict(Counter(q["reason"] for q in review._question_issues)))
            return review

    with stage("Parallel extraction"), ThreadPoolExecutor(max_workers=2) as executor:
        futures = [executor.submit(copy_context().run, worker, label, model)
                   for label, model in zip(("Extractor A", "Extractor B"), models)]
        reviews, stalled = [], []
        for label, future in zip(("A", "B"), futures):
            try:
                reviews.append(future.result())
            except requests.Timeout:
                stalled.append(label)
            except requests.ConnectionError as exc:
                # requests wraps a timeout while streaming the response body.
                if not exc.args or not isinstance(exc.args[0], ReadTimeoutError):
                    raise
                stalled.append(label)
        if stalled:
            raise ExtractorStall(stalled, reviews[0] if reviews else None)
    with stage("Match tasks and compare fields", cosine_floor=matching.SIMILARITY_THRESHOLD,
               weighted_floor=WEIGHTED_THRESHOLD if weighted else None) as stats:
        density.record("matched", status="failed")
        result = compare_reviews(reviews, transcript, mandatory, key=key, weighted=weighted)
        density.record("matched", len(result["actions"]), span=stats)
        if result["question_warnings"]:
            result["_question_jobs"] = [q for review in reviews for q in review._question_issues]
        matches = [a["match"] for a in result["actions"]]
        # Numeric diagnostics only. Never export votes, evidence or task text.
        stats["cards"] = [
            {"weighted_score": a["match"].get("weighted_score"),
             "fields": {name: {"agreement": vote["confidence"], "completeness": vote["completeness"]}
                        for name, vote in a["agreement"].items()},
             "deadline_cue": a["agreement"].get("deadline", {}).get("deadline_cue", False)}
            for a in result["actions"][:50]
        ]
        stats.update(methods=dict(Counter(m["method"] for m in matches)),
                     matched_cosines=[m["similarity"] for m in matches if m["similarity"] is not None][:50],
                     embedding_fallback=bool(result["matching_warning"]))
        return result
