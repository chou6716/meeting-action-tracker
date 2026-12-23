# MVP release decision policy

We adopted these gates for the Meeting Action Tracker MVP. The policy defines how to evaluate a candidate. Release approval still requires benchmark evidence for that specific revision.

## Decision table

Use unrounded measurements. A block takes priority over a review request. If no gate blocks but one or more require review, pause for a human decision. Approve only when all gates pass.

| Measure | Pass | Review required | Block |
|---|---|---|---|
| Average task precision | ≥95% | 90% to below 95% | <90% |
| Task precision in each run | ≥95% | 90% to below 95% | <90% |
| Task recall | ≥95% | 90% to below 95% | <90% |
| Cards requiring human review | ≤5% | Above 5% through 10% | >10% |
| Duplicate cards | ≤3% | Above 3% through 5% | >5% |
| Failed meeting evaluations | 0 | — | Any |
| Mean model API cost per meeting | ≤$0.02 | >$0.02 | Missing, incomplete or invalid data |
| End-to-end P95 latency | ≤15 seconds | >15 seconds | Missing or invalid data |

A run at exactly 90% precision requires review. For example, runs at 98%, 97% and 92% average 95.67%. The 92% run still requires review because an average can hide inconsistent results.

## Why these operating limits

- **Cost.** The [five-round D3B trial](D3B.md) estimated $0.246 for 48 synthetic meetings, or $0.005125 per meeting. We chose $0.02 to allow for longer transcripts and additional reviewer calls. This is a review trigger. We have set no separate dollar cap.
- **Latency.** Across 242 successful historical meeting evaluations with recorded timings, mean latency was 4.11 seconds and the 95th percentile was 13.45 seconds. We chose 15 seconds to track the experience of slower requests. These measurements span several architectures and exclude failures, which have their own gate.
- **Evidence limits.** The integrated [Graph 10K comparison](GRAPH_BATCHING.md) replayed saved responses on 48 meetings. Its live stress tests isolated Luna. A fresh end-to-end benchmark of the candidate is still needed to measure its cost and latency together.

## How to apply the policy

1. Record the evaluated Git revision, configuration, dataset and planned repetitions. Verify sufficient distinct meetings, commitments, scenario coverage and repeated runs. Numeric sample minimums remain provisional. Reserve the holdout for release checks.
2. Block incomplete or invalid evidence. Require exactly one successful result for each planned meeting and repetition pair. Check that every provider call is priced and every meeting has a valid duration.
3. Match predicted cards to expected commitments by meaning, with at most one credit per reference. Average run precisions equally and check each run separately. Pool matched commitments over expected commitments for recall. Divide flagged cards and confirmed extra duplicate cards by total predicted cards separately. Count a flagged card once regardless of how many fields need review. Exclude separate review questions.
4. Divide total estimated API cost by meeting executions. Sort end-to-end meeting durations and take the value at one-based rank `ceil(0.95 × N)`. Check all performance gates and record every reason for a block or review.
5. Keep raw runs and transcripts private. Publish only reviewed summaries. A passing offline build verifies the software checks and cannot establish live model quality.
