# Business value of meeting follow-ups

[Human UAT results](README.md) · [Completed timing log](Manual-test-log_complete.csv)

## What the tester discovered

While reviewing synthetic meetings, the tester reported that outstanding questions drew attention to issues they had not consciously identified while reading the transcript. This suggests a second possible benefit beyond preparing a follow-up faster. The tracker may help people decide what to clarify before acting.

The original UAT captured this observation qualitatively. It did not record which questions were new, which changed a decision, or how long they took to assess. A separate automated run generated 233 questions across 40 meetings. That measures volume only. The two groups cannot be combined to calculate a usefulness rate.

## Measures to keep separate

| Business question | Measure | Evidence so far |
|---|---|---|
| Does it save time? | Manual time minus assisted time for a comparable follow-up, including review, export and later corrections | Across U01–U10, AI assistance through review and export took 856 seconds, 90.18% less than the 8,714 seconds spent reading alone. Manual follow-up preparation and later rework were not timed. |
| Can people use the draft? | Cards accepted unchanged divided by cards returned | 33 of 35 (94.29%). Audit the original transcript separately for omissions and wrong assignments. |
| Does it surface overlooked issues? | Meetings with at least one new, useful, grounded question divided by all evaluated meetings, including those with no questions | Qualitative feedback only |
| Does it change the work? | Meetings where a new question actually prompted a clarification, changed a decision or triggered a follow-up divided by all evaluated meetings | Unmeasured. Record the specific change. |
| What is the review burden? | Seconds spent assessing questions per meeting, plus duplicate and unsupported question counts | Included in overall assisted time but not timed separately |
| What is the financial value? | Value of productive time recovered minus API spend, incremental operating costs and additional downstream losses | $10.84–$17.39 per meeting after API spend at $50–$80/hour with full productive reuse, before overhead. At 50% reuse the estimate falls to $5.39–$8.66. |

The tester deliberately used reading alone to favor the manual baseline. The capacity calculation values this difference in recorded time using elapsed time as a proxy for occupied labor. Full manual workflow costs remain unknown. Average API spend was $0.06906. Calculate with unrounded values. Do not subtract question review twice, assign a dollar value to every question or claim payroll savings without evidence. If a question prevents measurable rework, document the basis for that estimate and avoid counting time already included in the comparison.

## External sample 01 — optional worksheet

Keep this exploratory example separate from the synthetic UAT. Record the source, whether the transcript appears edited, and whether speakers are identified. Keep raw text and private notes local. Use only material appropriate for submission to the provider.

1. Before extraction, write down the commitments and open questions you noticed. If you already saw the output, mark novelty unknown for this case.
2. After extraction, inspect each question against the source. Distinguish a question raised by a speaker from a new suggestion based on the discussion. Flag any unsupported premise. Group paraphrases of one issue together.
3. Record how long review took and one concrete change you would make. For an online example, label this as a proposed change. A real decision requires evidence from the people involved.

| Field | Your observation |
|---|---|
| Source and meeting type | |
| Questions noted before extraction | |
| Questions displayed / distinct issues | |
| New, useful issues supported by the discussion | |
| Unsupported or misleading suggestions | |
| Most valuable question and supporting passage | |
| What would you do differently? | |
| Time spent reviewing questions | |
| Worth the review time? Why? | |

**Illustrative example.** A team agrees to send a proposal on Friday. The client requires approval, but nobody names an approver. If the reviewer missed that gap, “Who needs to approve the proposal before Friday?” could be useful. It becomes actionable when the reviewer decides to confirm the approver. The system should not present that suggestion as a task somebody already accepted.

## Next business pilot

Use fresh, comparable meetings. Randomly show tasks alone for some meetings and tasks plus questions for others. Keep the task output and review instructions consistent. Record the questions people raise independently in both groups. Compare useful changes per meeting, review time and verified errors. Include meetings without useful changes and failed runs. Audit a sample against the transcript independently. With one tester, treat the comparison as exploratory.

Recommend keeping questions prominent if they lead to more useful changes at an acceptable review cost without increasing unsupported decisions. If a few valuable questions are buried in repeats, test showing the most relevant ones first. Decide what counts as acceptable with the people doing the work before running that comparison.
