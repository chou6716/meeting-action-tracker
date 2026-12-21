# Weighted matching experiment

Both arms used the same recipient-aware extraction schema, 0.80 cosine floor, 75% field agreement, conditional Sol reviewer and final Python reconciliation. The experimental arm additionally required a weighted score of at least 0.80. Exact matches bypass both scores. No holdout data was used.

## Live paired trial

Eight new synthetic development meetings repeated three times each, with identical provider requests shared within each trial. Of 39 expected tasks, both arms returned all 39 and one duplicate archive task. Manual scoring compared commitment identity independently from individual field correctness. Both produced 40 final cards, 97.5% task precision, 100% recall and three cards needing confirmation. The reference and weighted arms respectively invoked Sol eight and ten times. Estimated standalone costs were $0.0882 and $0.1009. Actual shared experiment charges differ.

The first weighted run rejected two of 22 eligible pairs because one recipient was "vendor" and the other "the vendor". Sol and reconciliation recovered both. Recipient normalization subsequently moved those scores from 0.784 to 0.934 in a fixed-score replay. That replay does not establish new live costs or accuracy.

## Controlled component test

Twelve synthetic pairs used real embeddings and deliberately specified metadata, including incorrect field predictions. All pairs cleared the cosine floor. No reviewer or final deduplication was applied in this diagnostic.

| Matcher | True positives | False merges | Misses | Precision | Recall |
|---|---:|---:|---:|---:|---:|
| Cosine only | 6 | 6 | 0 | 50% | 100% |
| Cosine plus weights | 5 | 1 | 1 | 83.3% | 83.3% |

A differing owner split a genuine onboarding guide task. Same-owner draft and final budget submissions still merged. The stress test targets similar descriptions and cannot estimate production performance. The paired trial showed no improvement in final task quality.

## Earlier threshold comparison

Before adding recipient extraction, 23 complete paired trials gave identical outputs at 0.75, 0.80 and 0.85. A network failure affected only the 0.75 arm of the remaining trial. Exclude it from the matched comparison. The 0.80 arm alone produced 39 correct tasks and two duplicate approvals across 24 attempts. Changes between this run and the recipient-aware study cannot be attributed to weighting.

## Reproduction

Use `python evals/paired.py --live --suite expanded --repeats 3 --weighted` for a paid comparison with the current normalization. Omit `--weighted` for the three-cutoff comparison. Use `python evals/paired.py --replay runs/paired-20261221T154443Z` to summarize the original saved drafts locally. Run `python evals/weighted_pairs.py` for a paid embedding batch on the targeted pairs. The API defaults to the baseline unless weighted_matching is true. The UI preselects the experiment for testing.
