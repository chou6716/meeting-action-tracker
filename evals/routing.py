"""Field agreement policy and offline checks."""
from collections import Counter


def requires_human_review(confidence, *, mandatory=False):
    """Review low agreement or a mandatory user request."""
    return mandatory or not (0.85 < confidence <= 1)


def field_agreement(predictions):
    """Return the most common field value and its share of independent votes."""
    if not 2 <= len(predictions) <= 3:
        raise ValueError("Agreement requires two or three independent predictions")
    counts = Counter(predictions)
    majority = counts.most_common()
    value, votes = majority[0]
    if len(majority) > 1 and majority[1][1] == votes:
        # A tied field requires human review. No candidate is selected.
        return None, votes / len(predictions)
    return value, votes / len(predictions)


if __name__ == "__main__":
    assert field_agreement(["Tim", "Tom"]) == (None, 0.5)
    assert field_agreement([None, None]) == (None, 1.0)
    assert field_agreement(["Tim", "Tim"]) == ("Tim", 1.0)
    for agreement, expected in [(0.5, True), (0.85, True), (0.86, False), (1, False)]:
        assert requires_human_review(agreement) == expected
    assert requires_human_review(1, mandatory=True)
    print("Agreement and mandatory review checks passed.")
