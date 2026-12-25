# Checkpoint 02 - Live regression

This local checkpoint records one sequential live pass of the adaptive D3B architecture at `6a6f82d` (Terra, cosine >= 0.35) against the frozen RC1 pass at `a1d5bf5` (Luna, cosine ≥ 0.75). Both used the same 62 synthetic meetings and 1,286 expected commitments. The runner verified the manifest SHA-256 `e6e80486d0580788e2b4e7c0e725f776ca7e3cccaa5c744563ec6e817aadbff4`, each fixture digest and the original order. The scoring code reproduced every recorded score offline. OpenAI accepted trace data for every new attempt. Raw provider output and trace links stay local.

These examples informed threshold and reviewer selection. Treat this as regression evidence. The model, threshold and upstream generations all varied, so the comparison cannot attribute the change to Terra alone. See the subsequent [Checkpoint 03 validation](CHECKPOINT_03.md).

[Performance tables and plots by input length](checkpoint-02-tokens/README.md) document the provisional 10,000-token operating boundary.

## Overall

| Measure | RC1 | Checkpoint 02 |
|---|---:|---:|
| Completed | 57/62 | 60/62 |
| Precision | 77.5% | 87.4% |
| Recall on completed | 93.6% | 95.7% |
| End-to-end recall | 79.1% | 88.3% |
| Human review | 16.1% | 13.8% |
| Repeated matches | 271 | 129 |
| True positives | 1017 | 1135 |
| False positives | 296 | 164 |
| Missed incl. failures | 269 | 151 |
| Extra cards without review | 180 | 81 |
| Recorded debate rounds | 144 | 156 |
| SOL calls | 24 | 21 |
| Duplicate reviewer calls | 24 | 36 |
| Timed-out calls | 8 | 5 |
| Mean seconds per attempt | 55.8 | 55.3 |
| Known cost (USD) | 28.821 | 27.9665 |
| Calls without pricing | 12 | 8 |
| Traces with receipt | 62 | 62 |

Precision and human review use returned cards. Completed recall excludes failed requests. End-to-end recall counts all expected tasks including failures. Duplicate counts reflect repeated lexical reference matches. Task matches do not guarantee owner or deadline correctness. Debate totals count reported rounds only. Mean latency includes failed attempts and excludes pauses. Costs sum known usage estimates only. Calls without usage prevent a definitive billing comparison.

## Paired breakdowns

Only the first two rows restrict the comparison to shared successes. Other groups include all attempts and overlap across dimensions.

| Group | Run | Completed | Precision | Recall | End-to-end | Review | Repeats | Mean s | Known USD | Unpriced |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Both returned cards | RC1 | 56/56 | 78.6% | 93.3% | 93.3% | 17.2% | 239 | 49.7 | 27.1301 | 5 |
| Both returned cards | CP02 | 56/56 | 86.7% | 96.0% | 96.0% | 15.3% | 120 | 52.2 | 25.1369 | 5 |
| extended | RC1 | 34/36 | 75.0% | 90.2% | 78.8% | 23.6% | 189 | 72.6 | 27.1788 | 7 |
| extended | CP02 | 36/36 | 86.4% | 93.8% | 93.8% | 19.4% | 98 | 74.5 | 26.2911 | 5 |
| standard | RC1 | 23/26 | 81.7% | 99.7% | 79.6% | 3.3% | 82 | 32.6 | 1.6422 | 5 |
| standard | CP02 | 24/26 | 89.3% | 99.5% | 79.4% | 2.7% | 31 | 28.9 | 1.6755 | 3 |
| 3 tasks | RC1 | 17/17 | 85.0% | 100.0% | 100.0% | 3.3% | 8 | 13.2 | 4.0474 | 0 |
| 3 tasks | CP02 | 17/17 | 84.7% | 98.0% | 98.0% | 3.4% | 5 | 12.9 | 3.0593 | 0 |
| 10 tasks | RC1 | 16/16 | 79.1% | 99.4% | 99.4% | 15.4% | 34 | 42.4 | 7.754 | 3 |
| 10 tasks | CP02 | 16/16 | 81.5% | 99.4% | 99.4% | 13.8% | 24 | 39.4 | 5.816 | 2 |
| 25 tasks | RC1 | 13/15 | 74.0% | 97.2% | 84.3% | 11.9% | 104 | 71.7 | 8.338 | 3 |
| 25 tasks | CP02 | 15/15 | 88.5% | 98.9% | 98.9% | 5.7% | 39 | 76.6 | 8.4055 | 2 |
| 50 tasks | RC1 | 11/14 | 78.6% | 89.3% | 70.1% | 20.5% | 125 | 106.1 | 8.6815 | 6 |
| 50 tasks | CP02 | 12/14 | 88.7% | 92.5% | 79.3% | 20.1% | 61 | 102.3 | 10.6858 | 4 |
| high | RC1 | 19/20 | 79.4% | 92.4% | 80.7% | 17.0% | 67 | 62.4 | 10.329 | 4 |
| high | CP02 | 20/20 | 84.2% | 93.6% | 93.6% | 14.6% | 45 | 63.6 | 10.9911 | 2 |
| low | RC1 | 20/21 | 83.8% | 94.3% | 88.9% | 12.8% | 75 | 30.0 | 7.2218 | 2 |
| low | CP02 | 21/21 | 98.6% | 98.2% | 98.2% | 2.7% | 6 | 39.9 | 7.2218 | 2 |
| medium | RC1 | 18/21 | 68.9% | 94.2% | 68.0% | 18.9% | 129 | 75.5 | 11.2702 | 6 |
| medium | CP02 | 19/21 | 78.9% | 94.9% | 73.8% | 24.5% | 78 | 62.8 | 9.7537 | 4 |
| U-shaped | RC1 | 11/12 | 67.3% | 99.4% | 77.2% | 3.5% | 78 | 48.5 | 5.0946 | 2 |
| U-shaped | CP02 | 11/12 | 93.4% | 97.1% | 75.4% | 2.2% | 6 | 55.9 | 4.0314 | 2 |
| beginning-heavy | RC1 | 11/12 | 66.7% | 86.9% | 70.5% | 52.7% | 86 | 74.5 | 7.0358 | 3 |
| beginning-heavy | CP02 | 12/12 | 87.2% | 93.2% | 93.2% | 18.1% | 31 | 63.3 | 8.1309 | 1 |
| end-heavy | RC1 | 12/12 | 87.2% | 95.1% | 95.1% | 1.4% | 36 | 47.4 | 5.3548 | 1 |
| end-heavy | CP02 | 12/12 | 84.4% | 94.3% | 94.3% | 12.2% | 33 | 58.9 | 4.9413 | 1 |
| middle-heavy | RC1 | 11/13 | 76.8% | 94.8% | 68.2% | 13.5% | 51 | 62.7 | 5.8983 | 4 |
| middle-heavy | CP02 | 12/13 | 83.1% | 97.2% | 79.0% | 27.2% | 43 | 55.2 | 5.5818 | 3 |
| uniform | RC1 | 12/13 | 89.3% | 93.0% | 84.3% | 7.9% | 20 | 46.3 | 5.4374 | 2 |
| uniform | CP02 | 13/13 | 90.6% | 97.4% | 97.4% | 6.6% | 16 | 44.3 | 5.2811 | 1 |
| 100 tokens | RC1 | 1/1 | 75.0% | 100.0% | 100.0% | 0.0% | 1 | 12.7 | 0.0143 | 0 |
| 100 tokens | CP02 | 1/1 | 100.0% | 100.0% | 100.0% | 0.0% | 0 | 2.3 | 0.0025 | 0 |
| 200 tokens | RC1 | 2/2 | 92.9% | 100.0% | 100.0% | 0.0% | 0 | 10.5 | 0.0432 | 0 |
| 200 tokens | CP02 | 2/2 | 92.9% | 100.0% | 100.0% | 0.0% | 0 | 5.4 | 0.0168 | 0 |
| 500 tokens | RC1 | 3/3 | 59.4% | 100.0% | 100.0% | 3.1% | 26 | 26.6 | 0.1713 | 0 |
| 500 tokens | CP02 | 3/3 | 88.4% | 100.0% | 100.0% | 14.0% | 4 | 33.3 | 0.1779 | 0 |
| 1000 tokens | RC1 | 3/4 | 92.6% | 100.0% | 71.6% | 0.0% | 1 | 30.7 | 0.1922 | 1 |
| 1000 tokens | CP02 | 4/4 | 93.6% | 100.0% | 100.0% | 0.0% | 1 | 38.5 | 0.346 | 0 |
| 1500 tokens | RC1 | 4/4 | 97.8% | 100.0% | 100.0% | 0.0% | 2 | 30.8 | 0.2072 | 1 |
| 1500 tokens | CP02 | 4/4 | 88.9% | 100.0% | 100.0% | 0.0% | 11 | 23.5 | 0.2179 | 0 |
| 2500 tokens | RC1 | 3/4 | 65.6% | 100.0% | 71.6% | 0.0% | 33 | 47.8 | 0.3723 | 1 |
| 2500 tokens | CP02 | 3/4 | 97.4% | 100.0% | 43.2% | 0.0% | 0 | 36.5 | 0.3109 | 1 |
| 3500 tokens | RC1 | 4/4 | 82.2% | 100.0% | 100.0% | 13.1% | 19 | 36.5 | 0.3313 | 0 |
| 3500 tokens | CP02 | 4/4 | 87.9% | 98.9% | 98.9% | 0.0% | 12 | 17.4 | 0.248 | 0 |
| 4500 tokens | RC1 | 3/4 | 97.4% | 97.4% | 42.0% | 0.0% | 0 | 37.5 | 0.3106 | 2 |
| 4500 tokens | CP02 | 3/4 | 77.1% | 97.4% | 42.0% | 12.5% | 3 | 43.4 | 0.3555 | 2 |
| 5000 tokens | RC1 | 3/4 | 94.9% | 97.4% | 42.0% | 0.0% | 2 | 55.2 | 0.4006 | 1 |
| 5000 tokens | CP02 | 4/4 | 89.5% | 96.6% | 96.6% | 2.1% | 9 | 37.5 | 0.484 | 0 |
| 10000 tokens | RC1 | 4/4 | 72.8% | 94.3% | 94.3% | 32.5% | 29 | 92.4 | 0.8915 | 0 |
| 10000 tokens | CP02 | 4/4 | 83.5% | 97.7% | 97.7% | 19.4% | 10 | 50.4 | 0.759 | 0 |
| 20000 tokens | RC1 | 4/4 | 94.0% | 89.8% | 89.8% | 0.0% | 3 | 36.8 | 0.9104 | 0 |
| 20000 tokens | CP02 | 4/4 | 90.2% | 94.3% | 94.3% | 7.6% | 7 | 56.2 | 1.0553 | 0 |
| 30000 tokens | RC1 | 4/4 | 93.3% | 94.3% | 94.3% | 9.0% | 6 | 53.1 | 1.4692 | 0 |
| 30000 tokens | CP02 | 4/4 | 85.7% | 88.6% | 88.6% | 12.1% | 13 | 63.4 | 1.7475 | 0 |
| 40000 tokens | RC1 | 4/4 | 84.8% | 88.6% | 88.6% | 0.0% | 13 | 27.7 | 1.4139 | 0 |
| 40000 tokens | CP02 | 4/4 | 97.7% | 95.5% | 95.5% | 2.3% | 1 | 91.0 | 2.3296 | 0 |
| 50000 tokens | RC1 | 4/4 | 57.5% | 83.0% | 83.0% | 50.4% | 51 | 59.4 | 2.4048 | 0 |
| 50000 tokens | CP02 | 4/4 | 95.4% | 94.3% | 94.3% | 0.0% | 0 | 40.4 | 1.8177 | 0 |
| 100000 tokens | RC1 | 4/4 | 65.5% | 86.4% | 86.4% | 12.1% | 37 | 108.9 | 4.8449 | 0 |
| 100000 tokens | CP02 | 4/4 | 70.7% | 93.2% | 93.2% | 59.5% | 34 | 116.2 | 4.7485 | 1 |
| 200000 tokens | RC1 | 3/4 | 74.0% | 97.4% | 42.0% | 18.0% | 10 | 120.4 | 6.9132 | 3 |
| 200000 tokens | CP02 | 4/4 | 88.9% | 90.9% | 90.9% | 4.4% | 9 | 117.2 | 6.1684 | 1 |
| 350000 tokens | RC1 | 4/4 | 64.5% | 88.6% | 88.6% | 52.9% | 38 | 99.9 | 7.9303 | 3 |
| 350000 tokens | CP02 | 4/4 | 82.0% | 93.2% | 93.2% | 52.0% | 15 | 97.8 | 7.1811 | 3 |

## Operational exceptions

| Case | Status | Call issues | SOL recovery | Batch issues | Unscheduled cards | Flagged cards |
|---|---:|---|---|---|---:|---:|
| 18 / synthetic-2500-50 | 502 | field_review:timeout | False | - | 0 | 0 |
| 26 / synthetic-4500-50 | 502 | targeted_debate:timeout field_review:timeout | False | - | 0 | 0 |
| 52 / synthetic-100000-10 | 200 | meeting_review:timeout | True | - | 0 | 0 |
| 54 / synthetic-100000-50 | 200 | - | False | {'invalid_plan': 1} | 0 | 65 |
| 57 / synthetic-200000-25 | 200 | targeted_debate:timeout | False | - | 0 | 0 |
| 60 / synthetic-350000-10 | 200 | targeted_debate:429 | False | - | 6 | 7 |
| 61 / synthetic-350000-25 | 200 | targeted_debate:429 | False | - | 12 | 12 |
| 62 / synthetic-350000-50 | 200 | targeted_debate:429 | False | - | 32 | 33 |

## Interpretation

On the 56 shared successes, 28 more expected tasks were matched and repeated matches fell from 239 to 120. Mean latency on this matched subset rose from 49.7 to 52.2 seconds. The two failed standard meetings account for 100 of 151 missing tasks across the full suite. The 36 extended meetings all returned results.

Human review covered 179 of 1,299 returned cards. Case 13 produced ten repeated matches without review. Case 54 retained 65 flagged cards after an invalid plan. Three 350,000-token cases hit rate limits during debate and had 50 cards in total that could not be scheduled for duplicate review. The runner paused after rate limits and resumed at the next case without repeating completed attempts. This milestone records known limitations and does not authorize a release.
