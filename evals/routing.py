"""Field agreement policy and offline checks."""
from collections import Counter

AGREEMENT_THRESHOLD = 0.75


def requires_human_review(confidence, *, mandatory=False, deadline_cue=False):
    """Review low agreement or a mandatory user request."""
    if confidence is None:
        return mandatory or deadline_cue
    return mandatory or not (AGREEMENT_THRESHOLD <= confidence <= 1)


def field_agreement(predictions):
    """Return the most common field value and its share of independent votes."""
    if not 2 <= len(predictions) <= 3:
        raise ValueError("Agreement requires two or three independent predictions")
    if all(value is None for value in predictions):
        return None, None
    counts = Counter(predictions)
    majority = counts.most_common()
    value, votes = majority[0]
    if len(majority) > 1 and majority[1][1] == votes:
        # A tied field requires human review. No candidate is selected.
        return None, votes / len(predictions)
    return value, votes / len(predictions)


if __name__ == "__main__":
    assert field_agreement(["Tim", "Tom"]) == (None, 0.5)
    assert field_agreement([None, None]) == (None, None)
    assert not requires_human_review(None)
    assert requires_human_review(None, deadline_cue=True)
    assert requires_human_review(None, mandatory=True)
    assert field_agreement(["Tim", "Tim"]) == ("Tim", 1.0)
    for agreement, expected in [(0.5, True), (0.7499, True), (0.75, False), (1, False)]:
        assert requires_human_review(agreement) == expected
    assert requires_human_review(0.75, mandatory=True)
    assert requires_human_review(1, mandatory=True)
    print("Agreement and mandatory review checks passed.")
