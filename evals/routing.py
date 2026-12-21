"""Offline routing exercise. Each case is one simulated extraction run."""

from dataclasses import dataclass
from collections import Counter


@dataclass(frozen=True)
class Case:
    name: str
    transcript: str
    proposed_owner: str | None
    expected_owner: str | None
    human_required: bool = False


MEMO = "Tom: What do we need to send?\nTim: The memo by Thursday."
CASES = [
    Case("Missing owner", MEMO, None, None),
    Case("Unsupported owner", MEMO, "Tim", None),
    Case("Clear commitment", "Tim: I'll send the memo by Thursday.", "Tim", "Tim"),
    Case("Wrong speaker", "Tom: I'll send the memo by Thursday.", "Tim", "Tom"),
    Case("Indirect commitment", "Tim: Leave the memo with me.", "Tim", "Tim"),
    Case("Critical delivery", "Tim: I will send the memo.", "Tim", "Tim", True),
]


def needs_context(transcript, owner):
    """Only bypass model review for a narrow, direct commitment."""
    if not owner:
        return True
    line = transcript.strip().replace("’", "'")
    return "\n" in line or not line.startswith((f"{owner}: I'll ", f"{owner}: I will "))


def requires_human_review(sufficient_evidence, confidence, *, mandatory=False):
    """Apply the human-review policy to one field."""
    return mandatory or not sufficient_evidence or not (0.85 < confidence <= 1)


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


def check_field_agreement():
    fields = [
        ("Task", ["Send the memo"] * 3, True),
        ("Owner", ["Tim", None, None], False),
        ("Deadline", ["Thursday"] * 3, True),
    ]
    for field, predictions, sufficient_evidence in fields:
        value, agreement = field_agreement(predictions)
        review = requires_human_review(sufficient_evidence, agreement)
        assert review == (field == "Owner")
        print(f"{field}: {value!r}, agreement={agreement:.1%}, human review={review}")
    assert field_agreement(["Tim", "Tom"]) == (None, 0.5)
    assert field_agreement([None, None]) == (None, 1.0)
    assert requires_human_review(False, field_agreement(["Tim", "Tim"])[1])
    print("Field agreement checks passed, including ties and unsupported unanimity.")


def check_human_policy():
    # Evidence sufficient, simulated confidence, expected human review
    cases = [
        (True, 0.95, False),
        (True, 0.86, False),
        (True, 0.85, True),
        (True, 0.75, True),
        (False, 0.95, True),
        (False, 0.80, True),
    ]
    for evidence, confidence, expected in cases:
        actual = requires_human_review(evidence, confidence)
        assert actual == expected, (evidence, confidence, actual)
    assert requires_human_review(True, 0.95, mandatory=True)
    print("Human review policy passed six scenarios and the mandatory override.")


def compare(name, route):
    errors = calls = flagged_errors = 0
    for case in CASES:
        review = route(case.transcript, case.proposed_owner)
        unsupported = case.proposed_owner is not None and case.proposed_owner != case.expected_owner
        errors += unsupported
        flagged_errors += review and unsupported
        calls += review
        print(f"{case.name}: reviewer={review}, required human check={case.human_required}")
    print(f"{name}: {flagged_errors}/{errors} unsupported assignments flagged, {calls} calls")
    print(f"Calls avoided versus always reviewing: {len(CASES) - calls}/{len(CASES)}")


if __name__ == "__main__":
    check_human_policy()
    check_field_agreement()
    compare("Missing-owner rule", lambda transcript, owner: not owner)
    compare("Evidence rule", needs_context)
