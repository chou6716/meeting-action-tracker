# Jaccard duplicate check

## Selected baseline of 0.85

Use the inclusive 0.85 cutoff. On the same 69 inputs, this recovered four distinct commitments and kept human confirmations at 18. Precision rose from 89/100 to 93/104 and recall from 89/94 to 93/94. The sample contains repeated synthetic meetings and targeted edge cases. It cannot establish a generally optimal threshold. Avoid retuning on these cases. Evaluate fresh, independently labeled meetings and report incorrect merges separately from missed duplicates and manual review counts.

On 60 saved meeting outputs plus nine controlled inputs, 0.70 left six repeated cards and required 36 confirmations. At 0.80 there were seven repeats and 18 confirmations. Both merged four distinct pairs incorrectly, including draft and final deliverables with the same owner and date. These are offline replays on the same predictions.

## Original 0.80 experiment

The 28-run offline replay retained six merges and 39 cards. Nine cards required human confirmation. The 24-run noisy-input replay retained seven merges and 42 cards. Five cards required confirmation. Cutoffs from 0.75 to 0.95 in steps of 0.05 tied on these inputs.

## Original 0.70 experiment

Offline replay of the proposed routing arm, 14 synthetic development cases repeated twice. The same 45 reviewed cards went into the earlier Luna comparison. No new model calls were made. The holdout remained untouched.

| Measure | Luna with revised guard | Jaccard at 0.70 |
|---|---:|---:|
| Final cards | 39 | 39 |
| Correct task identities | 37 | 37 |
| Task precision | 94.9% | 94.9% |
| Task recall | 97.4% | 97.4% |
| Human confirmation cards | 10 | 17 |
| Duplicate model requests in deployment on this sample | 16 | 0 |

Eleven pairs qualified. The six merged pairs all scored 1.00 after review. The other five scored 5/7 and involved different recipients or draft versus final deadlines. They remained separate. The repeated archive commitment merged even with an acknowledgment in the quote. This result does not show an advantage for 0.70 over a higher cutoff. The extra flags increased human review.

On 24 earlier noisy-input development runs (NLTK at 0.85), 16 pairs qualified, seven merged and 42 cards remained for 39 expected tasks. The remaining repeats involved attendance, archiving and slides. Seventeen cards required confirmation. Word overlap misses paraphrases and can confuse different tasks with common vocabulary. The two samples overlap and are not independent release checks.
