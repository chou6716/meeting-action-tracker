# Contextual duplicate detection at 0.70

> Historical development experiment. The settings and recommendations below refer to the trial. See the [current MVP architecture](../PROJECT.md#current-system-design).

Keep Jaccard as the default. In the original 28 runs both scorers returned 37 correct commitments among 39 cards for 38 expected tasks. The spaCy score increased the number of cards requiring human confirmation from 17 to 36. In the newer 32 runs both scorers returned 43 correct commitments among 48 cards for 43 expected tasks. Human confirmation increased from 19 to 44. All of the two-card reduction in repeated commitments came from the nine additional controlled cases.

## Matched benchmark

Fixed predictions across 60 synthetic development runs and nine targeted cases. There were 114 input cards and 94 expected commitments. Both local scorers ran on the same source cards with identical metadata, source and group checks. Model-based comparisons reuse the saved initial decisions. The conditional Luna result varied on later trials. No new provider calls or release holdout examples were used. Scores count task identity and give no extra credit for repeats. They do not measure owner correctness.

| Duplicate method | Correct / returned | Recall | Repeats left | False merges | Cards needing confirmation |
|---|---:|---:|---:|---:|---:|
| Original rules | 93/106 | 93/94 | 9 | 0 | 20 |
| Jaccard 0.70 | 89/99 | 89/94 | 6 | 4 | 36 |
| Jaccard 0.80 | 89/100 | 89/94 | 7 | 4 | 18 |
| spaCy 0.70 | 89/97 | 89/94 | 4 | 4 | 82 |
| Universal Luna | 93/101 | 93/94 | 4 | 0 | 22 |
| Conditional Sol | 93/101 | 93/94 | 4 | 0 | 20 |
| Conditional Luna | 93/97 | 93/94 | 0 | 0 | 15 |

## Candidate quality before merge checks

Across 77 within-meeting pairs, spaCy flagged 19 of 20 true repeats and 54 of 57 distinct pairs. Jaccard 0.70 flagged 12 true repeats and 15 distinct pairs. The median cosine among distinct pairs was 0.891. The four false merges were draft/final, review/approve, internal/external, and first/second. The first/second score of 0.998 exceeded the purchase order/PO score of 0.806. A single higher threshold cannot separate those two examples correctly.

## Reproduction

Use Python 3.12, spaCy 3.8.21, spacy-curated-transformers 0.3.1, CPU PyTorch 2.9.1, NumPy, requests, psutil and the official en_core_web_trf 3.8.0 pipeline. Only the transformer runs. Average last-layer subword vectors within each token, then equally average non-space, non-punctuation tokens of the reviewed task description and L2-normalize the 768-dimensional result. Compare by cosine before rounding. Zero- and one-card inputs skip inference.

From the local tracker clone run `runs/spacyenv/Scripts/python.exe evals/spacy_context.py runs/hybrid-20261221T193619Z --conditional runs/hybrid-20261221T193737Z`. The environment and original snapshots are local and ignored by Git. Two CPU runs produced the same counts. With four threads, warm duplicate checking averaged 15.5 to 15.7 ms per input including skips. Loading and first inference took about 1.3 seconds in the Python process after imports. The final process resident memory was about 1.1 GiB including libraries and runtime.
