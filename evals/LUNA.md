# Mandatory cosine screening before Luna

The live app uses a 0.75 inclusive duplicate cosine threshold. Cross-extractor matching still uses 0.85 cosine and 0.80 weighted similarity. Sol reviews flagged fields at the 0.75 agreement cutoff.

## Development comparison

The same saved predictions from 42 synthetic meetings with 56 expected commitments were used for every row. The local policies were replayed offline. Only duplicate embeddings and Luna were called live for the final row. The 24 additional meetings contributed 32 expected commitments. No holdout was used.

| Duplicate policy | Correct / cards | Precision | Confirmation cards | Recall | False merges |
|---|---:|---:|---:|---:|---:|
| Original rules | 56/64 | 87.50% | 12 | 100% | 0 |
| Jaccard 0.70 | 55/62 | 88.71% | 25 | 98.21% | 1 |
| Jaccard 0.80 | 55/62 | 88.71% | 19 | 98.21% | 1 |
| Jaccard 0.85 | 56/63 | 88.89% | 15 | 100% | 0 |
| Cosine 0.75 with Luna | 56/62 | 90.32% | 10 | 100% | 0 |

On the 24 additional meetings, Luna recovered 32 commitments in 37 cards with seven confirmations. Nine embedding requests and seven Luna requests were made across the full run. The estimated extra cost was $0.000827 using the project rate table.

Credit each reference commitment once at most and count every final card in the precision denominator. Review counts exclude separate questions. Only 55 of 56 references had a matching task with both expected owner and deadline. The accepted-reassignment case still attributed the budget to Maya instead of Leo.

The improvement over Jaccard 0.85 amounts to one fewer extra card and five fewer confirmations. A replay at 0.70 recovered one more duplicate at the cost of one more Luna call. These development observations cannot establish an optimal production threshold. Repeat on fresh synthetic inputs before release.
