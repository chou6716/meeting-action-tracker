# Duplicate task experiment

Local comparison only. No release decision. Six synthetic development meetings, five repetitions per meeting. Both thresholds used the same extractor results, embedding vectors and reviewer responses for identical requests within each trial. Changed requests went to Sol separately. The agreement threshold stayed at 0.75. All 30 trials returned drafts on both paths. The three holdout cases were excluded.

## Task-level scoring

Manual matching by underlying commitment, allowing paraphrases. Count only one true positive per reference action. Extras include duplicates. Review counts are cards requiring confirmation, not measured human time. Costs estimate separate executions from token usage. Shared calls were reused in the experiment.

| Embedding cutoff | Final check | Cards | Correct | Duplicates | Other extras | Precision | Recall | Cards requiring review | Sol calls | Est. USD |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0.75 | Off | 33 | 29 | 1 | 3 | 87.9% | 96.7% | 11 | 12 | 0.105 |
| 0.75 | On | 32 | 29 | 0 | 3 | 90.6% | 96.7% | 11 | 12 | 0.105 |
| 0.85 | Off | 35 | 29 | 3 | 3 | 82.9% | 96.7% | 15 | 13 | 0.114 |
| 0.85 | On | 32 | 29 | 0 | 3 | 90.6% | 96.7% | 13 | 13 | 0.114 |

The higher cutoff split two true pairs near 0.819. The first reconciliation implementation retained both pairs because the deadlines were unknown. We then required an identical explicit first-person statement to combine undated cards and retained any pending deadline check. The table uses an offline replay of this revised logic on the same data. It needs validation on fresh cases.

The 0.85 replay removed one repeated internal handoff in round two and duplicate minutes tasks in rounds two and three. Manual inspection found no incorrect merges. Both approaches still proposed shortening the meeting twice and sending an already signed agreement once. The recording decision was missed in round three. One draft incorrectly assigned the budget inquiry to Omar. The task score does not measure field accuracy.

## Original incident and component check

On the saved incident the 0.794 similarity no longer qualifies. Separately, replaying the old final cards through reconciliation removed the repeated client delivery while keeping the internal handoff. This is a fixed-output replay, not a reconstruction of every upstream call.

On seven previously saved pair scores, 0.85 rejected the incorrect final/draft budget merge at 0.843 but lost the correct update/revise pair at 0.802. Precision rose from 3/4 to 2/2 while recall fell from 3/3 to 2/3. Evaluate additional handoffs, changed recipients and paraphrases before selecting a cutoff.

## Reproduction

Run `python evals/paired.py --replay runs/paired-20261221T153610Z` on the machine with the saved results. This summarizes quantities and costs without API requests. Check task identities against evals/cases.json manually. Use `python evals/paired.py --live` for a new paid experiment. Raw outputs remain local.
