# Matching before routing validation errors

## Live paired development trial

Run `python evals/paired.py --live --routing --suite development --repeats 2` with API access. This is a paid experiment. Each of 14 synthetic development cases ran twice. Identical provider requests shared responses within each pair. Changed embedding and reviewer requests ran separately. Both paths used NLTK, cosine at 0.85, weighting at 0.80, agreement at 0.75, conditional Sol review and duplicate reconciliation. The baseline used the routing in b1a7e60. The proposed path in this report is now the app default. The former baseline remains available for this comparison. The holdout was excluded.

| Metric | Baseline | Proposed |
|---|---:|---:|
| Completed drafts | 28/28 | 28/28 |
| Extractor actions | 73 | 73 |
| Cards before reconciliation | 47 | 45 |
| Fields requested from Agent 3 | 74 | 68 |
| Agent 3 calls | 14 | 14 |
| Estimated standalone cost in USD | 0.1338 | 0.1293 |
| Final cards | 40 | 40 |
| Cards requiring confirmation | 10 | 10 |
| Unresolved fields | 17 | 17 |
| Task identity precision | 37/40 | 37/40 |
| Task identity recall | 37/38 | 37/38 |

Cost estimates include shared requests in both columns. They measure hypothetical separate runs. Only five paired meetings contained validation errors. This sample provides limited evidence about cost savings.

All 73 proposed input actions appeared in task votes before reconciliation. Six inputs with unsupported evidence formed five flagged cards, three exact matches and two semantic matches. All five went to Agent 3. Four got predictions for all three fields. One still required a deadline check. Neither route automatically cleared the flagged cards without review.

In the first forecast trial and second attendance trial, the proposed route paired paraphrases earlier. Each saved three reviewer fields. The baseline combined the same cards at reconciliation. Both agenda trials kept the handoff and delivery separate and showed no extra agenda delivery.

## Manual scoring

Count at most one card per reference commitment. Both paths missed the recording decision as a task in round one, though it appeared in questions. Extras were a duplicate archive card, a spurious budget delivery to Leo and an unresolved meeting-length proposal. In round two the only budget card correctly assigned Leo and Friday but invented Leo as recipient. The identity metric credits the underlying budget action. Rejecting that card as well gives 36/40 precision and 36/38 recall for both. Other wording added unspecified recipients, so identity precision does not measure all detail accuracy.

## Offline checks

Run `python -m unittest -v test_routing_trial`. Fixed predictions cover missing task text, unsupported evidence, invalid deadlines, reviewer fallback, ambiguous candidates, both matching thresholds and reuse of identical requests. Missing task text stays unmatched and cannot be embedded. Unresolved validation issues block automatic acceptance even on unanimous votes.
