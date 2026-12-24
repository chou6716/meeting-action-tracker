# Graph 10K MVP development benchmark

**Scope.** Three live passes over the same 48 synthetic development meetings at local revision `7ba8290b0de8a97055a3d3e2631cd0bb4d514a52`. Each pass had 59 reference commitments. No holdout access. We evaluated the default two extractors, weighted matching, targeted debate up to five rounds, conditional Sol review and Luna duplicate screening with a 10,000-unit graph budget. Latency measures the local Flask extraction request including provider time. It excludes the browser and human approval. Costs are estimates based on returned usage and the project rate table.

## Before human edits

| Pass | Matched / cards | Precision | Recall | Flagged cards | Extra duplicates | Estimated USD | P95 seconds |
|---|---:|---:|---:|---:|---:|---:|---:|
| 1 | 58/61 | 95.08% | 98.31% | 4 | 1 | $0.2218 | 10.341 |
| 2 | 58/60 | 96.67% | 98.31% | 2 | 2 | $0.2406 | 12.809 |
| 3 | 58/61 | 95.08% | 98.31% | 0 | 3 | $0.3375 | 28.001 |
| Combined | 174/182 | 95.61% mean | 174/177 | 6 | 6 | $0.8000 | 16.342 |

**Recommendation.** Proceed to a supervised synthetic pilot with explicit approval of each exported card. The [release policy](RELEASE_POLICY.md) calls for review of duplicates (3.30% versus 3%) and P95 (16.342 seconds versus 15). No other measured performance threshold failed. This comparison is conditional on sample sufficiency. No one has certified the sample for production.

One-to-one task scoring used the intended commitment, allowing paraphrases and scoring owner and deadline separately. A compound task must appear in full on one card. Where a complete card and a subset appeared together, the redundant subset counted as a duplicate. Two distinct fragments of a split compound task counted as two extras and a missed commitment. Field comparisons ignore case and leading date prepositions. The field check does not validate every recipient, evidence quote or wording detail.

## Findings

- Task identity matched 174 times. Of those matches, 170 had the right owner and 174 had the right deadline. In all three passes, the app assigned Omar to an unassigned budget inquiry. In pass 2 it assigned Maya to send the budget to Leo despite the handoff to Leo. These four owner errors were unflagged.
- Of 59 unique reference commitments, 57 were recovered in all three passes. For 56 the normalized owner and deadline were consistent across all three, and for 55 they were consistently correct. The first pass split the two lease delivery methods into two cards. Passes 2 and 3 asked about the recording decision without listing it as a task.
- Duplicate extras were the Denver subset in passes 1 and 2, a purchase order restatement in passes 2 and 3, and a vendor agreement restatement and volunteer notification in pass 3. The two Denver extras were flagged. Four other extras were unflagged. These counts are sensitive to one card. Five instead of six would bring the rate to 2.75%.
- Six of 182 cards were flagged across three meeting executions. Separately, 18 executions produced 25 questions. The two labeled unresolved topics appeared as questions in each pass. The 3.30% flag rate does not measure actual human workload.
- All 144 requests completed. All 556 model and embedding calls returned HTTP 200 and had usage estimates. Mean cost was $0.00556 per meeting execution. Mean response time was 4.36 seconds, median 1.73 seconds and maximum 34.57 seconds. Overall P95 uses rank 137 of 144 sorted durations.
- The system made 288 initial extractor calls and 180 additional debate calls across 42 meeting executions. Sol ran 15 times, Luna 19 times and there were 54 embedding calls. All 19 Luna batches fit a single request. This run does not test multi-batch recovery. Nine meetings exceeded 15 seconds, all after at least three debate rounds. The slowest case used five rounds and an 11.32-second Sol request, with no Luna call.

## Human approval

A separate offline browser replay of the second pass's synthetic budget handoff verified that copying was disabled before approval and after editing. After correcting the task and owner and marking the card Resolved, the exported list showed Leo and excluded Maya. The app lets users copy a subset of resolved cards. It cannot require them to notice an omitted commitment. This test checks the control, without measuring a person's ability to catch errors.

These are development findings. Repeated inputs provide evidence about variation on these cases. The release process still requires independent coverage review and a separate holdout check. No live benchmark results were submitted as a release approval.
