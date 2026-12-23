# Deadline policy stress test

> Historical development experiment. The settings and recommendations below refer to the trial. See the [current MVP architecture](../PROJECT.md#current-system-design).

One live pass over 42 synthetic development meetings and 12 additional timing cases, with 68 reference commitments. No holdout, production meetings or trace export. This tests extraction quality and routing under difficult inputs. It does not measure service capacity. Five workers ran meetings concurrently. Identical API payloads shared one response across arms. Replaying those responses offline through the current Flask endpoint reproduced all 54 hybrid outputs exactly.

## Results

| Architecture | Revision | Matched / cards | Task precision | Review cards | Task recall | Deadlines / 68 | Owner and deadline / 68 | USD estimate |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Single GPT-4.1 mini | 2b8a969 | 64/69 | 92.8% | n/a | 94.1% | 63 | 63 | 0.01528 |
| Single GPT-4.1 | 2b8a969 | 66/67 | 98.5% | n/a | 97.1% | 66 | 65 | 0.08295 |
| Exact with evidence | 5f8a60f | 68/108 | 63.0% | 108 | 100% | 36 | 28 | 0.09823 |
| Guarded cosine 0.75 | a5900dd | 68/108 | 63.0% | 108 | 100% | 36 | 28 | 0.09823 |
| Guarded cosine 0.80 | 57f47fe | 68/108 | 63.0% | 108 | 100% | 36 | 28 | 0.09823 |
| Agreement only | 537b885 | 68/88 | 77.3% | 43 | 100% | 50 | 47 | 0.09825 |
| Weighted, earlier validation routing | b1a7e60 | 68/82 | 82.9% | 22 | 100% | 66 | 65 | 0.29206 |
| Weighted, match all, original rules | bb73f6d | 68/81 | 84.0% | 22 | 100% | 66 | 65 | 0.28751 |
| Jaccard 0.70 | 21a7d3f | 68/74 | 91.9% | 29 | 100% | 66 | 65 | 0.28751 |
| Jaccard 0.80 | a64de07 | 68/75 | 90.7% | 23 | 100% | 66 | 65 | 0.28751 |
| Jaccard 0.85 | 5379edd | 68/76 | 89.5% | 19 | 100% | 66 | 65 | 0.28751 |
| Conditional Luna cosine 0.75 | 53bd0fe | 68/73 | 93.2% | 11 | 100% | 66 | 65 | 0.28939 |

The historical variants are component reconstructions with the current extractor prompt, schema, validation and deadline display. Single rows use each model's raw validated output. Both produced five validation flags each and lack comparable review routing. Early dual variants use archived matchers, agreement and evidence rules, with a manual flag for timing cues on double blanks. The old signature guards admitted zero semantic candidates. Later variants use NLTK, weighted matching, conditional Sol and the selected routing and duplicate logic. The new reviewer prompt only applies where a reviewer exists. The dataset expansion at 759378c retained 0.85. No exact historical binary comparison or paired old-prompt control was performed.

Task identity was manually mapped to references. An extra duplicate, invented destination (send to Leo or Cal), canceled task or combined card spanning two independently required actions gets no credit. Repeated commitments are distinguished using the original day or speaker votes. Each reference earns at most one match. Field counts credit any matched card with correct fields together, including correct blanks. Case, leading by/on and terminal periods were normalized. The four unanchored urgency and duration probes also required the display clarification. Human review counts flagged cards, excluding open questions. A matched task can have wrong fields or require review.

## Current hybrid

The hybrid used 26 Sol calls and nine Luna calls. The five extra cards came from portals, verbs, return-owner, relay and backtrack. One was a repeated check of the figures. Deadline misses were the internal portal posting and the acquisition-dependent memo. Both required review. The budget-summary question acquired Omar as owner without a review flag despite the reference leaving ownership open.

The hybrid produced one card per added timing case. Eight of nine positive phrases and all three blank controls matched. Four cards required review, including all three blank controls. The display correctly annotated ASAP, as soon as possible, within five business days and within 5 business days. The explicit window from May 5 remained unannotated. Before Christmas and before our next board meeting survived extraction. After the acquisition closes produced conflicting votes and went to review.

## Forced omissions

Separate live reviewer diagnostic with fixed blank extractor votes, 19 timing phrases and six controls. Regex forwarded 16 positives and one historical control per reviewer. All four restored 16/19, left all six controls blank and requested one human review. The three phrases skipped before reviewer invocation were before Christmas, before our next board meeting and after the acquisition closes. The full workflow can recover phrases directly even when the regex misses them.

| Reviewer | Calls | Estimated USD |
|---|---:|---:|
| GPT-6 Luna | 17 | 0.0018894 |
| GPT-5.6 Luna | 17 | 0.0043036 |
| GPT-6.2 Sol | 17 | 0.037776 |
| GPT-6.2 Astra | 17 | 0.149424 |

Using the project rate tables in evals/repeat.py and evals/REVIEWER_TRIAL.md, 191 shared architecture requests cost an estimated $0.33921 and 68 reviewer requests $0.19339. Total approximately $0.53260. Per-arm estimates assume independent use and should not be summed. This is a small single pass. Repeated trials on new development cases would be needed to establish a stable ranking or a gain attributable to the prompt.
