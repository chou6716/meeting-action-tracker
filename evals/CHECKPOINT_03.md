# Checkpoint 03 - Live business meeting validation

**MVP 1.0 decision.** Proceed with private usability testing using the current architecture and prompts. The benchmark assessment remains **review required**. This decision records an accepted limitation for the private MVP and does not approve a production release.

## Known limitation

The tracker can turn suggestions into tasks even when nobody has accepted the work. In meeting 37, a suggestion to include safety training in workshops became a task with no owner or deadline. After one debate round both extractors agreed on the card, and the system left it unflagged. Model agreement alone cannot establish that participants agreed to act.

Across 72 simulated meetings, the tracker matched 235 of 240 scripted commitments and returned 370 cards. Of 135 unmatched or repeated cards, 75 had no review flag. Some discrepancies may reflect gaps in the reference answers or scoring. The 63.5% precision and 97.9% recall describe agreement with the scripted references.

**For meeting organizers.** Check every card against the transcript before sharing the list, including unflagged cards. Verify that someone accepted the task, confirm the owner and deadline where given, and remove unaccepted suggestions.

**Deferred to version 2.0.** Review the 75 unflagged discrepancies against the conversations first. Use the findings to evaluate clearer commitment criteria in the prompts, post-debate validation and review routing. Measure the effect on precision, recall and human review before adopting any changes.

[Aggregate CSV](CHECKPOINT_03.csv) - [Scoring rules](stress_score.py) - [Previous benchmark](CHECKPOINT_02.md)

## What we measured

One live, sequential attempt per new synthetic meeting using revision [5e96777](https://github.com/chou6716/meeting-action-tracker/tree/5e96777), adaptive D3B-3/5 with SOL recovery and Terra duplicate screening at cosine >= 0.35. All 72 attempts returned results and had OpenAI trace ingestion receipts. Offline rescoring of the saved outputs reproduced all task scores.

The 318,000 transcript tokens cover six input lengths. Each length has four meetings apiece with two, three and five commitments. Business categories, complexity and intended placement have balanced marginal counts. The experiment excludes zero-task meetings and does not measure repeatability across model runs.

GPT-4o mini generated background discussions. We inserted scripted commitments and checked reference evidence, task wording, owners, dates and token counts programmatically. The transcripts have not received independent human adjudication. Unscripted dialogue may include legitimate actions. The lexical scorer can also miss paraphrases. Treat unmatched cards as discrepancies pending review.

Fixture manifest SHA-256: `f066270b8e63d93d3327d53c543632e3a6a8667e46ce607234dc19ce392a9e7b`. Transcripts, raw outputs and trace links stay local.

## Performance

Pooled precision was **63.5%**, recall **97.9%**, F1 **77.0%** and review **16.2%** (60 of 370 cards). Giving each meeting equal weight produced 81.8% mean precision. In 47 meetings the scorer found no extra or missing tasks. Of 235 matched tasks, 233 had the correct owner and 235 had the correct deadline. Task matching alone does not check field correctness.

Each section groups the same meetings differently. FP includes repeated matches. Review uses returned cards. Cost covers known evaluation usage for the group.

### Input length

| Group | Done | TP | FP | FN | Precision | Recall | F1 | Review | Mean s | Known USD |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 500 tokens | 12/12 | 38 | 2 | 2 | 95.0% | 95.0% | 95.0% | 0.0% | 10.3 | 0.2433 |
| 1000 tokens | 12/12 | 40 | 0 | 0 | 100.0% | 100.0% | 100.0% | 0.0% | 9.8 | 0.3022 |
| 2500 tokens | 12/12 | 38 | 27 | 2 | 58.5% | 95.0% | 72.4% | 23.1% | 19.8 | 0.5496 |
| 5000 tokens | 12/12 | 39 | 57 | 1 | 40.6% | 97.5% | 57.4% | 27.1% | 43.7 | 1.4718 |
| 7500 tokens | 12/12 | 40 | 28 | 0 | 58.8% | 100.0% | 74.1% | 13.2% | 29.4 | 1.4509 |
| 10000 tokens | 12/12 | 40 | 21 | 0 | 65.6% | 100.0% | 79.2% | 16.4% | 34.2 | 1.8547 |

### Expected commitments

| Group | Done | TP | FP | FN | Precision | Recall | F1 | Review | Mean s | Known USD |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 2 tasks | 24/24 | 47 | 93 | 1 | 33.6% | 97.9% | 50.0% | 33.6% | 32.2 | 2.2228 |
| 3 tasks | 24/24 | 72 | 11 | 0 | 86.7% | 100.0% | 92.9% | 6.0% | 19.5 | 1.7247 |
| 5 tasks | 24/24 | 116 | 31 | 4 | 78.9% | 96.7% | 86.9% | 5.4% | 21.9 | 1.925 |

### Complexity

| Group | Done | TP | FP | FN | Precision | Recall | F1 | Review | Mean s | Known USD |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| high | 24/24 | 76 | 39 | 4 | 66.1% | 95.0% | 77.9% | 22.6% | 30.1 | 2.3437 |
| low | 24/24 | 80 | 43 | 0 | 65.0% | 100.0% | 78.8% | 17.1% | 20.0 | 1.4689 |
| medium | 24/24 | 79 | 53 | 1 | 59.8% | 98.8% | 74.5% | 9.8% | 23.5 | 2.0599 |

### Business category

| Group | Done | TP | FP | FN | Precision | Recall | F1 | Review | Mean s | Known USD |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Client | 12/12 | 39 | 36 | 1 | 52.0% | 97.5% | 67.8% | 14.7% | 26.2 | 1.0844 |
| Finance | 12/12 | 40 | 16 | 0 | 71.4% | 100.0% | 83.3% | 14.3% | 18.5 | 0.8733 |
| Leadership | 12/12 | 40 | 13 | 0 | 75.5% | 100.0% | 86.0% | 7.5% | 17.3 | 0.8556 |
| Operations | 12/12 | 39 | 14 | 1 | 73.6% | 97.5% | 83.9% | 24.5% | 25.1 | 0.9532 |
| Product | 12/12 | 38 | 6 | 2 | 86.4% | 95.0% | 90.5% | 6.8% | 29.9 | 1.0011 |
| Project | 12/12 | 39 | 50 | 1 | 43.8% | 97.5% | 60.5% | 23.6% | 30.2 | 1.1049 |

### Commitment placement

| Group | Done | TP | FP | FN | Precision | Recall | F1 | Review | Mean s | Known USD |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| beginning-heavy | 18/18 | 59 | 46 | 1 | 56.2% | 98.3% | 71.5% | 26.7% | 27.6 | 1.5939 |
| end-heavy | 18/18 | 59 | 37 | 1 | 61.5% | 98.3% | 75.6% | 13.5% | 30.2 | 1.6765 |
| middle-heavy | 18/18 | 59 | 34 | 1 | 63.4% | 98.3% | 77.1% | 14.0% | 22.9 | 1.4634 |
| uniform | 18/18 | 58 | 18 | 2 | 76.3% | 96.7% | 85.3% | 7.9% | 17.4 | 1.1386 |

### Routing tier

| Group | Done | TP | FP | FN | Precision | Recall | F1 | Review | Mean s | Known USD |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| extended | 36/36 | 119 | 106 | 1 | 52.9% | 99.2% | 69.0% | 20.0% | 35.8 | 4.7773 |
| standard | 36/36 | 116 | 29 | 4 | 80.0% | 96.7% | 87.5% | 10.3% | 13.3 | 1.0952 |

## What to investigate

- Two-task meetings contributed 93 of the 135 extra cards. Meeting 37 alone had 21 extras. One suggestion about workshop safety training became a task. Check whether nearby dialogue established a commitment before judging the prediction.
- Among extras, 108 lacked owners, 24 lacked evidence and 75 bypassed human review. These counts overlap. Only two extras repeated a matched reference.
- Three missed commitments involved handoffs and two involved deadline revisions. In meetings 9 and 12, the system changed review to update.
- [Checkpoint 02](CHECKPOINT_02.md) used a different task mix and transcript design. Its 87.4% precision and 95.7% recall are context for this result. The difference cannot establish a model regression. The provisional 10,000-token guidance remains unchanged.

## Operations and cost

The run recorded 191 debate rounds, 54 SOL calls and 9 Terra calls. A debate call timed out in meeting 43. The meeting completed. Mean latency was 24.5 seconds and cumulative processing time was 29.4 minutes.

Known evaluation usage cost $5.87 at project rates, excluding the timeout with no reported usage. Preparing the dataset took 228 calls, 73,946 input tokens and 355,928 output tokens. At assumed rates of $0.15 and $0.60 per million respectively, preparation adds approximately $0.22. The combined estimate of $6.10 uses unrounded values and is not a billing statement.
