# Luna hybrid and extended Sol stress test

One live pass over 48 synthetic development meetings with 59 reference commitments under task granularity policy v2. Holdout excluded. The web app used weighted matching, GPT-4.1 mini and GPT-4.1, conditional GPT-6.2 Sol and GPT-6 Luna. The committed baseline ran code from 53bd0fe. The [previous hybrid](https://github.com/chou6716/meeting-action-tracker/tree/85857ee5d592f7e5da968f4dce3e68c6ed7acea8) was reconstructed by restoring the earlier Sol and Luna prompts, input and response contracts and disabling cross-card links. Both recent versions used identical extractor responses on all 48 inputs. Changed requests ran live. Identical provider requests shared responses. This design does not measure production latency.

## Decision and verification

Extended Sol + Luna is the current architecture. Its advantage appeared on targeted duplicate and reassignment cases, with a higher estimated cost. Before publishing, both v2 checkpoints reproduced all 48 meeting outputs and 12 controlled outputs from saved provider responses offline. This verification used no additional live calls. The previous hybrid passed 98 offline tests and the extended version passed 104.

## End to end

| Version | Completed | Correct tasks / cards | Precision | Review cards | Recall | Tasks with both fields right / 59 | Sol / Luna calls | Estimated USD |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Committed Luna | 47/48 | 46/66 | 69.7% | 4/66 | 78.0% | 46 | 24 / 11 | 0.24236 |
| Prior hybrid with v2 | 48/48 | 59/60 | 98.3% | 6/60 | 100% | 58 | 21 / 2 | 0.25589 |
| Extended Sol with Luna | 48/48 | 59/60 | 98.3% | 6/60 | 100% | 58 | 21 / 3 | 0.29098 |

Manual one-to-one task scoring requires each compound reference to appear complete on one card. Credit each commitment once. Owner and deadline are scored together on matched tasks, ignoring case and leading by/on/at. A flagged card can still contain a correct task. Human review counts flagged action cards before user edits, excluding questions and requests that produced no cards. Per-arm costs use project rate estimates, including the failed baseline request.

The committed version split nine compound references into separate pieces, missed the recording decision and failed the three-task agenda meeting on review question validation. The strict current policy explains much of its gap. This comparison cannot attribute that gap to extended Sol. The two v2 variants both left an extra Denver-only card alongside the complete Denver and Austin task, with both flagged. They both returned "before we draft one" on the budget-summary question where the reference has no deadline. The extended version cost 13.7% more on this suite without improving precision, recall or human review.

## Controlled reviewer test

Fixed draft cards with live Sol, embedding and Luna requests when triggered. The first 11 cases include a separate flagged owner field for a receipts task. The last case repeats the Bea pair with no trigger. Each case requires the intended final grouping and correct successor when applicable. All five distinct-action controls stayed separate in all three versions. No incorrect merges were observed in those controls.

| Scenario | Committed | Prior v2 | Extended |
|---|---:|---:|---:|
| Bea figures, PO alias and minutes restatement | 0/3 | 0/3 | 3/3 |
| Reassigned agenda and corrected photo deadline | 0/2 | 0/2 | 2/2 |
| Independent tasks, repeated dates, different owners, handoff and different recipients | 5/5 | 5/5 | 5/5 |
| Review and book in one sentence | 0/1 | 1/1 | 1/1 |
| Bea figures without field review | 0/1 | 0/1 | 0/1 |
| Total | 5/12 | 6/12 | 11/12 |
| Sol / Luna calls | 11 / 1 | 11 / 2 | 11 / 7 |
| Estimated USD | 0.02052 | 0.02596 | 0.03977 |

The untriggered Bea pair scored 0.7322, below 0.75. Neither reviewer ran and neither duplicate was flagged. In the triggered compound case Sol identified the parts as duplicates, but Luna combined them and preserved both actions. Treat this as a test of the review path under deliberately difficult inputs. Do not pool it with the meeting metrics.

Estimated shared spend across both suites was $0.77025 for 374 distinct provider requests using evals/repeat.py rates. These are estimates from usage records. No independent estimate of generalization or causal prompt effect is available from this single run. Keep the holdout reserved. Repeat with new meetings containing natural omissions and no-trigger duplicates before drawing broader conclusions.
