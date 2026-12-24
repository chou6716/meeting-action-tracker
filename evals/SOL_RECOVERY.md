# D3B-3 with SOL recovery

Selected for the private MVP. The previous [three-round release candidate](SEQUENTIAL_MVP.md) is available at revision 4769689. See the [system diagram](../PROJECT.md#current-system-design) and [trace guide](../RUN.md#openai-traces).

## Holdout 500 B

Two fresh sequential blocks used the same 500 synthetic meetings in the same order. Each meeting ran once per build, with two concurrent extractors inside each request. Each checkpoint includes the previous meetings. The earlier interrupted benchmark was excluded. All 1,000 traces and their spans were accepted by the tracing endpoint. This report describes the candidate before the subsequent trace summary and interface updates.

| Meetings | Build | Matched / cards / expected | Precision | Recall | Flagged cards | Duplicate extras | Failed meetings | P95 seconds | Estimated USD per meeting |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 30 | 4769689 | 39/39/39 | 100% | 100% | 0 | 0 | 0 | 15.467 | 0.004312 |
| 30 | Recovery | 38/41/39 | 92.68% | 97.44% | 3 | 0 | 0 | 11.265 | 0.004006 |
| 100 | 4769689 | 121/122/122 | 99.18% | 99.18% | 2 | 0 | 1 | 7.012 | 0.003803 |
| 100 | Recovery | 121/126/122 | 96.03% | 99.18% | 8 | 1 | 0 | 9.476 | 0.004051 |
| 200 | 4769689 | 254/257/256 | 98.83% | 99.22% | 3 | 0 | 2 | 8.021 | 0.003876 |
| 200 | Recovery | 255/261/256 | 97.70% | 99.61% | 9 | 1 | 0 | 7.182 | 0.003894 |
| 500 | 4769689 | 603/617/609 | 97.73% | 99.01% | 16 | 1 | 3 | 7.991 | 0.003809 |
| 500 | Recovery | 606/621/609 | 97.58% | 99.51% | 18 | 3 | 0 | 6.420 | 0.003825 |

Each reference earns credit once by task meaning, with non-exact matches adjudicated against the reference. Failed meetings keep their expected actions in the recall denominator. Owner and deadline were both correct on 601 reference hits in the baseline and 606 in the candidate. Review counts cover cards before edits and exclude questions. Unflagged incorrect cards fell from 11 to 10. Estimated totals were USD 1.9045 and USD 1.9127 using the project rates. P95 covers Flask processing and provider calls.

## Interpretation

The baseline rejected three meetings for invalid review questions. The candidate completed those meetings without invoking SOL. Neither extractor timeout recovery nor question repair was triggered naturally in this comparison. Separate simulated timeout tests with live SOL recovered the omitted task and flagged ambiguous ownership and timing. Offline fault injection covers unavailable SOL and unsupported quotes.

The sample contains repeated templates, has been inspected before and does not establish production reliability. Model variability and provider load can affect both accuracy and latency. Sarcasm, unsupported recipients, missed commitments and duplicate questions remain risks. Topic overlap is only a basic check. Review all results before sharing. User acceptance testing and any production release decision remain separate.
