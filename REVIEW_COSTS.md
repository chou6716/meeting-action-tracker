# Meeting Action Tracker

## Human review costs and accuracy limits

### Preliminary observation

For meetings around 2,000–2,500 input tokens, one tester reported about 11 minutes of transcript reading alone and 1 minute with AI assistance, with no errors noticed. The number of timed observations and the time spent on review alone were not recorded in this report. The 90.9% reduction is an illustrative comparison, not a measured average across all meetings or users.

### What a minute of review costs

At the assumed $50–$80 hourly labor rate, each minute of attention costs $0.83–$1.33. The table treats the full minute of assisted work as occupied time, including review. If verification or corrections happen later, include that additional time once.

| Per meeting | $50/hour | $80/hour |
|---|---:|---:|
| Reading only, 11 minutes | $9.17 | $14.67 |
| Assisted labor, 1 minute | $0.83 | $1.33 |
| Example extraction cost | $0.02 | $0.02 |
| Assisted labor plus extraction | $0.85 | $1.35 |
| Estimated value of time recovered after extraction cost | $8.31 | $13.31 |

Calculations use unrounded values. Four separate live automated tests in this size range (T01–T04, 2,000–2,444 tokens) averaged $0.0210 per extraction at project rates. This is a proxy for the timed example. Use the actual cost of each manual test when available. Keep missing costs unknown.

For example, an extra two minutes spent checking questions costs $1.67–$2.67 and reduces the estimated benefit to $6.65–$10.65 per meeting. Time recovered represents capacity. Cash savings depend on how the organization uses that time.

### How to evaluate the workflow

- Compare the same deliverable in both workflows. Time each from opening the transcript through a shareable follow-up. Include reading, review questions, edits, export and any later corrections. Track active review separately when practical, without adding it again to the total. Report elapsed time separately if the user could do other work while waiting.
- Calculate the value per meeting as (manual minutes − assisted minutes) × hourly rate ÷ 60 − API spend. For a fuller comparison, subtract any additional downstream loss from assisted errors relative to manual errors. Exclude rework already in the timer. Keep unknown losses explicit.
- The 40 automated meetings produced 233 review questions. The count alone does not show how many required attention or how long they took. The automated grader accepted 113 of 122 cards unchanged. This is separate from human acceptance.
- Human reviewers, the model and the reference author can all miss the same commitment. Card approval cannot detect a task that was never displayed. Record “no errors noticed” when the result has no independent check.
- For a practical audit, write down commitments from the transcript before viewing the AI output. Compare the manual list, raw AI cards and final reviewed list with the reserved key after timing. Verify discrepancies against the original words. Track missed tasks, extra tasks, incorrect owners and deadlines, plus errors introduced or corrected during review. Flag ambiguous cases separately.
- With one tester, rereading a meeting can make the second workflow faster. Record which workflow ran first and keep the timing comparison preliminary. If available, ask a second reviewer to independently assess a sample, including apparently successful meetings. Report audited counts and disagreements alongside accuracy.

The existing synthetic tests use explicit commitments and named speakers. Performance on real meetings, unlabeled conversations and errors that survive review remains uncertain.
