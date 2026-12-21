"""Independent extraction and conservative field-level comparison."""

from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import re

from evals.routing import field_agreement, requires_human_review


def normalize(value, field):
    if value is None:
        return None
    normalized = " ".join(value.casefold().split()).rstrip(".")
    if field == "deadline":
        normalized = normalized.removeprefix("by ").removeprefix("on ")
    return normalized


def evidence_supports(action, field, transcript):
    value = getattr(action, field)
    if value is None:
        return False
    if field == "task":
        return any(normalize(value, field) in normalize(quote, field)
                   for quote in action.evidence)
    if field == "deadline":
        return any(re.search(r"(?<!\w)" + re.escape(normalize(value, field)) + r"(?!\w)",
                             quote.casefold()) for quote in action.evidence)
    # A speaker's name alone is insufficient. Recognize a narrow explicit
    # first-person commitment to the same task, and defer other phrasing.
    task = normalize(action.task, "task")
    for line in transcript.splitlines():
        speaker, separator, speech = line.partition(":")
        if not separator or normalize(speaker, "owner") != normalize(value, "owner"):
            continue
        statement = normalize(speech.replace("’", "'"), "task")
        if statement in ("i'll " + task, "i will " + task):
            if any(normalize(quote.replace("’", "'"), "task") in statement
                   for quote in action.evidence):
                return True
    return False


def compare_reviews(reviews, transcript, mandatory=False):
    first, second = (review.actions for review in reviews)
    counts = [Counter(normalize(action.task, "task") for action in actions)
              for actions in (first, second)]
    remaining = list(second)
    groups = []
    for action in first:
        key = normalize(action.task, "task")
        match = next((item for item in remaining
                      if normalize(item.task, "task") == key), None)
        if counts[0][key] == counts[1][key] == 1 and match is not None:
            remaining.remove(match)
            groups.append((action, match))
        else:
            groups.append((action,))
    groups.extend((action,) for action in remaining)

    actions = []
    for group in groups:
        draft = group[0].model_dump()
        draft["agreement"] = {}
        for field in ("task", "owner", "deadline"):
            values = [getattr(item, field) for item in group]
            if len(group) == 2:
                _, confidence = field_agreement([normalize(value, field) for value in values])
            else:
                confidence = 0.5
            enough = len(group) == 2 and all(evidence_supports(item, field, transcript)
                                             for item in group)
            review = requires_human_review(enough, confidence, mandatory=mandatory)
            draft["agreement"][field] = {
                "confidence": confidence,
                "sufficient_evidence": enough,
                "needs_review": review,
                "votes": values,
                "reason": "Unmatched task" if len(group) == 1 else
                          "Mandatory human confirmation" if mandatory else
                          "Extractors disagree" if confidence < 1 else
                          "Evidence requires confirmation" if not enough else "Agreed with evidence",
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
    return {"actions": actions, "questions": questions}


def extract_pair(extract, transcript, models, key, mandatory=False):
    with ThreadPoolExecutor(max_workers=2) as executor:
        futures = [executor.submit(extract, transcript, model, key) for model in models]
        reviews = [future.result() for future in futures]
    return compare_reviews(reviews, transcript, mandatory)
