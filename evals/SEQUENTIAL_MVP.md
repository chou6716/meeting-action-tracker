# Three versus five debate rounds in the private MVP

**Decision.** D3B-3 with Graph 10K is the accepted private MVP. The pilot accepts 14 flagged cards out of 181 (7.73%) as a one-time exception. The [MVP policy](RELEASE_POLICY.md) still targets at most 5% and returns review required. Check every card against the transcript and look for missed commitments before copying. Reassess review time during user acceptance testing. This decision does not authorize production deployment.

## Sequential live comparison

All 144 D3B-3 evaluations completed before D3B-5 began. Each block ran the same 48 synthetic development meetings in the same order three times, one meeting at a time. No shared response replay, no holdout access and no architecture overlap. Within each meeting the normal parallel extractors remained enabled. The local working tree was based on 7ba8290 with the three-round setting and reporting changes. The benchmark overrode only the debate cap in its own process. Graph 10K, weighted matching, Sol and Luna were common to both configurations.

| Metric | Three rounds | Five rounds |
|---|---:|---:|
| Successful meeting executions | 144/144 | 144/144 |
| Mean of pass precisions | 95.03% | 95.57% |
| Lowest pass precision | 95.00% | 93.33% |
| Recall | 172/177 (97.18%) | 172/177 (97.18%) |
| Matched with correct owner and deadline | 168/177 | 167/177 |
| Flagged cards | 14/181 (7.73%) | 7/180 (3.89%) |
| Confirmed duplicate extras | 3/181 (1.66%) | 6/180 (3.33%) |
| Executions with flagged cards | 8 | 4 |
| Executions with a question or flagged card | 23 | 20 |
| Mean / median seconds | 3.51 / 1.58 | 3.83 / 1.57 |
| P95 / maximum seconds | 11.074 / 21.001 | 14.232 / 31.116 |
| Executions over 15 seconds | 5 | 7 |
| Debate / Sol / Luna calls | 114 / 19 / 23 | 146 / 20 / 23 |
| Total provider calls including embeddings | 493 | 528 |
| Estimated USD per execution | 0.004533 | 0.005125 |
| Estimated USD total | 0.65270 | 0.73805 |
| Performance warnings | Flag rate | Individual precision and duplicates |

## Pass detail

| Cap | Pass | Matched / predicted | Precision | Flags | Duplicate extras | P95 seconds |
|---|---:|---:|---:|---:|---:|---:|
| 3 | 1 | 58/61 | 95.08% | 5 | 1 | 11.074 |
| 3 | 2 | 57/60 | 95.00% | 5 | 1 | 16.844 |
| 3 | 3 | 57/60 | 95.00% | 4 | 1 | 10.140 |
| 5 | 1 | 58/61 | 95.08% | 2 | 3 | 18.700 |
| 5 | 2 | 58/59 | 98.31% | 1 | 1 | 10.700 |
| 5 | 3 | 56/60 | 93.33% | 4 | 2 | 11.912 |

## Interpreting the results

- The three-round cap had 22.2% lower pooled P95 and 11.6% lower estimated cost in this run. Both pooled P95s passed the 15-second target, although one pass per architecture exceeded it. Sequential order means changes in provider load can influence the comparison. This small repeated set cannot establish a causal improvement.
- Twelve of the 14 three-round flags came from two scenarios repeated three times. The Denver and Austin meeting kept an extra Denver card. The lease meeting split two delivery methods into two cards. Both cards in each pair were flagged. Additional review flags may help users catch mistakes. The flag rate does not measure user effort.
- Each architecture incorrectly assigned Maya instead of Leo once without flagging that card. A shared error can bypass Sol. Check owners against the transcript before resolving. Missing commitments need a separate transcript check.
- As in the [earlier benchmark](MVP_BENCHMARK.md), each reference receives one match at most by task meaning. Owner and date are checked separately. Dates ignore leading prepositions, case and terminal periods. A full compound commitment must appear on one card. A redundant subset counts as a duplicate. Two separate fragments count as two unmatched cards and one missed commitment. Repetition within one card is not an extra card.
- P95 uses rank 137 of 144 sorted Flask request durations per block. Costs use recorded usage at project rates. All 1,021 provider responses returned HTTP 200 with price estimates. The performance thresholds were checked locally assuming sample sufficiency for comparison only. No GitHub approval, release, or deployment was performed.
