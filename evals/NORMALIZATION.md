# Normalization and semantic matching

## Live development comparison

Eight synthetic meetings repeated three times gave 39 expected commitments per configuration. All 96 drafts completed. Each input had curly apostrophes, doubled spaces, tabs after speaker names and CRLF between turns. GPT-4.1 mini and GPT-4.1 extracted actions. Every arm used weighted matching at 0.80, field agreement at 75%, conditional Sol review and final reconciliation. Identical requests within a trial shared the same response. No holdout examples were used.

| Input | Cosine floor | Cards | Duplicates | Precision | Recall | Cards requiring review | Sol calls | Estimated standalone USD |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Original noisy | 0.80 | 41 | 2 | 95.1% | 100% | 2 | 12 | 0.1424 |
| Original noisy | 0.85 | 41 | 2 | 95.1% | 100% | 2 | 12 | 0.1486 |
| NLTK | 0.80 | 42 | 3 | 92.9% | 100% | 5 | 10 | 0.1120 |
| NLTK | 0.85 | 42 | 3 | 92.9% | 100% | 5 | 11 | 0.1242 |

Manual scoring credited each expected commitment once per trial. Precision measures task identity only. Some descriptions added unspecified recipients. Estimated costs include shared calls in each arm and should not be summed as a bill.

In both raw arms, 14 cards recorded unsupported deadlines and two recorded unsupported evidence. Each normalized arm had zero unsupported deadlines and seven cards with unsupported evidence. Four normalized cards had empty evidence lists. Every retained extractor quote was found in its source. The final raw duplicates were Wednesday attendance updates in rounds two and three. Normalized runs repeated the Wednesday update and archiving in round two, then the Sales slides in round three.

Changing the cosine cutoff alone did not improve final task quality. The formatting intervention changed the model inputs, so sampling variation can affect the differences. Three rounds of eight meetings cannot establish general superiority.

## Offline tokenizer comparison

NLTK 3.10.0 WhitespaceTokenizer and the spaCy 3.8.21 blank English tokenizer used the same quote and whitespace rules. Both produced identical input text and source offsets on all 14 development meetings in original and stressed formatting (28 inputs). The downstream requests would therefore be identical. There was no separate spaCy live run or trained linguistic pipeline.

Warm median time per transcript across seven batches of 100 passes was 28.05 microseconds with NLTK and 131.49 microseconds with spaCy on this machine. The absolute difference is small compared with provider latency. The benchmark excludes imports and initialization.

## Separate live agenda check

Three paired repetitions used the original agenda-handoff transcript, without injected noise. Both thresholds produced the same task counts. Each raw arm returned nine cards for nine commitments. Each normalized arm returned ten. The agenda delivery itself appeared once in every draft. In normalized round three the budget inquiry appeared twice, both marked possible duplicates requiring confirmation. In normalized round two both extractors assigned Omar to that inquiry even though the reference owner is unknown. Agreement allowed this error through without review. These observations are separate from the table above.
