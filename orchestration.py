"""Independent extraction and conservative field-level comparison."""

from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import requests

from evals.routing import field_agreement, requires_human_review
from matching import semantic_candidates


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
        if counts[0][task_key] == counts[1][task_key] == 1 and match is not None:
            remaining.remove(match)
            exact_pairs.append((action, match))
        else:
            unmatched.append(action)
    return exact_pairs, unmatched, remaining


def compare_reviews(reviews, transcript, mandatory=False, key=None):
    first, second = (review.actions for review in reviews)
    exact_pairs, unmatched, remaining = match_exact(first, second)

    fields = ("task", "owner", "deadline")
    groups = [(pair, {"method": "exact", "similarity": None}) for pair in exact_pairs]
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
    for action in unmatched:
        matches = [item for item in remaining if (action.task, item.task) in candidates]
        if len(matches) == 1:
            match = matches[0]
            rivals = [item for item in unmatched if (item.task, match.task) in candidates]
            if len(rivals) == 1:
                remaining.remove(match)
                groups.append(((action, match), {
                    "method": "semantic", "similarity": candidates[action.task, match.task],
                }))
                continue
        groups.append(((action,), {"method": "unmatched", "similarity": None}))
    groups.extend(((action,), {"method": "unmatched", "similarity": None}) for action in remaining)

    actions = []
    for group, match_info in groups:
        draft = group[0].model_dump()
        draft["match"] = match_info
        draft["agreement"] = {}
        for field in fields:
            values = [getattr(item, field) for item in group]
            if len(group) == 2:
                _, confidence = field_agreement([normalize(value, field) for value in values])
                if field == "task" and match_info["method"] == "semantic":
                    confidence = 1.0
            else:
                confidence = 0.5
            review = requires_human_review(confidence, mandatory=mandatory)
            draft["agreement"][field] = {
                "confidence": confidence,
                "needs_review": review,
                "votes": values,
                "reason": "Unmatched task" if len(group) == 1 else
                          "Mandatory human confirmation" if mandatory else
                          "Extractors disagree" if confidence < 1 else
                          "Both extractors returned unknown" if values[0] is None else "Extractors agree",
            }
            if field != "task" and confidence < 1:
                draft[field] = None
        draft["evidence"] = list(dict.fromkeys(quote for item in group for quote in item.evidence))
        actions.append(draft)
    questions = []
    for review in reviews:
        for question in review.questions:
            if question.model_dump() not in questions:
                questions.append(question.model_dump())
    return {"actions": actions, "questions": questions, "matching_warning": warning}


def extract_pair(extract, transcript, models, key, mandatory=False):
    with ThreadPoolExecutor(max_workers=2) as executor:
        futures = [executor.submit(extract, transcript, model, key) for model in models]
        reviews = [future.result() for future in futures]
    return compare_reviews(reviews, transcript, mandatory, key=key)
