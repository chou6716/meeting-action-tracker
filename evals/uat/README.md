# Human review of ten synthetic meetings

[Completed tester log](Manual-test-log_complete.csv)

One tester timed both workflows for the same ten synthetic meetings, ranging from 2,056 to 7,181 input tokens. The assisted timer includes review and export. All ten meetings were faster with assistance. Across the ten, the tester finished **2 hours, 10 minutes and 58 seconds sooner**. This is a 90.2% reduction in total elapsed time.

## Time and API spending

| Input tokens | Meetings | Manual | Assisted | Time saved | Reduction | API cost |
|---|---:|---:|---:|---:|---:|---:|
| Below 5,000 | 5 | 57m 06s | 6m 15s | 50m 51s | 89.1% | $0.2239 |
| 5,000 and above | 5 | 1h 28m 08s | 8m 01s | 1h 20m 07s | 90.9% | $0.4667 |
| All | 10 | 2h 25m 14s | 14m 16s | 2h 10m 58s | 90.2% | $0.6906 |

The average meeting took 14m 31s manually and 1m 26s with assistance. The average time recovered was 13m 06s. Durations are rounded independently. The reduction uses 7,858 seconds saved divided by 8,714 manual seconds. All ten logged costs were within their recorded ranges.

## What the time is worth

Treat each timed second as occupied staff time. Multiply the difference in hours by the assumed hourly labor cost, then subtract reported API spending. The assisted column includes the full 856 seconds plus $0.6906. Review alone was not timed separately and must not be charged twice.

| Assumed hourly cost | Manual labor | Assisted labor and API | Net capacity value | Per meeting |
|---|---:|---:|---:|---:|
| $50 | $121.03 | $12.58 | $108.45 | $10.84 |
| $80 | $193.64 | $19.71 | $173.93 | $17.39 |

These estimates value staff capacity. To estimate realized benefit, measure how much recovered time goes toward productive work or avoided overtime. Subtract operating expenses and additional downstream rework or losses relative to the manual workflow. For example, at 50% productive reuse the estimated value after API spend falls to $5.39–$8.66 per meeting before overhead. The test does not establish payroll savings or a return on investment.

## Quality and open questions

- The tester accepted 33 of 35 returned cards unchanged (94.3%), edited one, removed one and added none. Eight of ten meetings required no reported card changes. Each row reconciles returned cards to accepted, edited and removed cards.
- **U01 reconciled by human review.** The tester accepted all five cards unchanged. One explicit commitment to post the updated berth map matched the original reference. The tester judged the other four to be implied commitments. This explains why the ten meetings yielded 34 retained cards against 30 explicit reference commitments.
- The original reference remains frozen. The four implied commitments are a post-test human judgment. The log does not include their individual wording or supporting passages. Acceptance alone cannot establish precision, recall or whether other commitments were missed.
- U06 returned two cards against one reference and the tester removed one. U09 had one edit. Matching counts alone do not verify the retained tasks.
- The tester confirmed the U03 lower estimate of $0.0022. Its actual cost of $0.0244 falls within the $0.0022 to $0.178 range.

## How far the results generalize

This is a single-tester simulation using largely explicit commitments. The tester found the longer dialogue repetitive and tiring, particularly above 4,000 tokens. That could increase manual reading time. Familiarity with the same transcript could also favor the second workflow. The trial did not isolate these effects. The separate 40-meeting automated evaluation is excluded from these human outcomes.

For a business pilot, track **net minutes saved per verified follow-up**. Include later corrections and unsuccessful attempts. Alternate which workflow runs first, independently audit a sample of both workflows against the source, and track missed commitments, incorrect owners and deadlines, and time spent on outstanding questions. Record actual reuse of saved time before scaling the estimate across a team.
