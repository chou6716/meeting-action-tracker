# Graph-aware Luna batching experiment

Base commit `22ee362`. The D3B five-round cap, conditional Sol routing and cosine floor of 0.75 are unchanged. Graph 10K is the selected MVP default for Luna. In a test process set `app.app.config["GRAPH_CONTEXT_BUDGET"] = None` to reproduce the prior single-request behavior. This is a server setting, not a browser control.

A budget is a conservative scheduling allowance, not a model context limit. We charge one unit per UTF-8 byte of the serialized input, instructions and schema, 256 for framing, and 96 per card for output. This overestimates typical input tokens. It cannot guarantee output length. The full transcript is repeated in every request. No actual provider context overflow occurred.

## Ordinary development meetings

Offline replay of the same cached provider responses for 48 meetings with 59 reference commitments. Compare final cards and routing after excluding experimental diagnostics. No holdout access.

| Mode | Exact baseline matches | Task precision | Recall | Review cards | Luna calls |
|---|---:|---:|---:|---:|---:|
| Current D3B | 48/48 | 58/60 | 58/59 | 0/60 | 6 |
| Graph 32,000 | 48/48 | 58/60 | 58/59 | 0/60 | 6 |
| Graph 10,000 | 48/48 | 58/60 | 58/59 | 0/60 | 6 |
| Graph 7,000 | 46/48 | 58/62 | 58/59 | 4/62 | 4 |

At 7,000 the two-card draft/final report and Denver/Austin requests required 7,020 and 7,023 units. Neither could be split further. Each retained one complete commitment and an extra partial card. Both pairs were flagged. Fewer calls here reflect skipped reviews.

## Controlled live Luna stress test

Five synthetic ticket meetings, 105 prepared cards, 194 fixed candidate pairs and 60 expected tasks. Frozen candidates isolate duplicate review. Explicit links define each graph and non-linked cards receive orthogonal test vectors. The scorer credits each ticket once and rejects wrong cross-ticket merges. Costs use uncached rates from evals/repeat.py and measured input/output tokens. Latency is elapsed time per meeting with sequential batches and up to three concurrent meetings. These are single exploratory measurements for the duplicate stage only.

| Mode | Precision | Recall | Review cards | Luna calls | Input / output tokens | Median / max seconds | Estimated USD |
|---|---:|---:|---:|---:|---:|---:|---:|
| Current single request | 60/60 | 60/60 | 0/60 | 5 | 13,144 / 2,599 | 3.93 / 6.08 | 0.002614 |
| Graph 10,000 | 60/60 | 60/60 | 0/60 | 11 | 19,401 / 4,167 | 7.38 / 9.69 | 0.004024 |
| Graph 7,000 | 60/68 | 60/60 | 16/68 | 25 | 33,066 / 6,185 | 10.62 / 21.17 | 0.006399 |

No incorrect merges were observed. The smallest budget left eight extra cards in the dense meeting after three invalid plans. Full recall includes flagged tasks. The total estimate across all live trials including earlier attempts and repeats was $0.022115.

| Graph | Candidate pairs | Current calls | Graph 10,000 | Graph 7,000 |
|---|---:|---:|---:|---:|
| Independent pairs | 12 | 1 | 2 | 4 |
| Chain | 23 | 1 | 2 | 4 |
| Star | 16 | 1 | 2 | 4 |
| Mixed tree | 23 | 1 | 2 | 4 |
| Dense | 120 | 1 | 3 | 9 |

The initial breadth-first version needed 19 dense calls at 7,000 but resolved the meeting. It needed four at 10,000 and flagged 16 cards on three attempts. The two repeats each identified an invalid plan. The revised dense partitioner favors uncovered edges among neighboring cards. Only the changed dense case was rerun at both settings. Other shapes use the same code and responses. This experiment used the dense case for development and does not establish generalization.

## Failure behavior and reproduction

Run `python evals/batch_evals.py --limit 10000` for deterministic simulation. The capped single request simulates rejecting any over-budget payload. The graph path uses a perfect synthetic reviewer to isolate batch construction. Run with `--live` and OPENAI_API_KEY for paid Luna requests. Repeat at 7000. Run `python -m unittest -v test_graph_batching` to check pair coverage, overlapping card conflicts, invalid plans, timeouts and limits.

Whole components are packed before splitting. Within a split component each edge appears once. Boundary cards keep their original IDs. A failed batch flags its cards and any intersecting proposed merge groups. Conflicting groups receive targeted review only when their combined subgraph fits. The planner permits 32 normal batches, four conflict requests and one retry per connection failure or timeout. A single edge that cannot fit goes to human review. Duplicate screening spans report counts only.

Keep the current request when it fits. Before rollout, validate budgeting against real model usage, improve recovery for invalid responses and test larger, more varied meetings. The benefit demonstrated here is handling an imposed budget, not reducing cost.

## Follow-up before MVP release — 15K, 20K and 25K

Token estimator changes are deferred until the MVP. The settings below are application allowances using the existing byte-based rule. They are not model token counts. No production settings changed.

The 48-meeting offline response replay matched the current D3B-5 output for every budget (58/60 precision, 58/59 recall, zero flagged cards, six Luna calls). The previous five controlled stress inputs peaked at 13,312 units. Request hashes were identical across all budgets for each case, so their original single-request measurements apply. No additional live calls were needed for those cases.

### Larger controlled live comparison

Five larger synthetic ticket meetings contain 229 draft cards, 1,110 candidate pairs and 135 distinct commitments. The fixed-input duplicate stage used the same labels, links and orthogonal non-candidate vectors as above. D3B-5 and cosine 0.75 remain fixed. Each unique Luna request ran once. The benchmark reused identical requests across arms. An offline replay reproduced all 20 results. The holdout was excluded.

| Arm | Precision | Recall | Flagged cards | Luna calls | Input / output tokens | Median / max seconds | Estimated USD |
|---|---:|---:|---:|---:|---:|---:|---:|
| Current single request | 135/135 | 135/135 | 0 | 5 | 28,889 / 4,604 | 6.15 / 7.81 | 0.005191 |
| Graph 15K | 135/136 | 135/135 | 0 | 15 | 45,474 / 6,661 | 8.08 / 17.55 | 0.007878 |
| Graph 20K | 135/135 | 135/135 | 0 | 10 | 37,444 / 5,662 | 7.80 / 12.05 | 0.006575 |
| Graph 25K | 135/135 | 135/135 | 0 | 7 | 33,718 / 5,449 | 6.15 / 11.28 | 0.006096 |

| Shape and scenario size | Single request allowance | 15K calls | 20K calls | 25K calls |
|---|---:|---:|---:|---:|
| Independent 18 | 17,951 | 2 | 1 | 1 |
| Chain 30 | 27,712 | 3 | 2 | 2 |
| Star 42 | 21,823 | 2 | 2 | 1 |
| Mixed 23 | 22,112 | 2 | 2 | 1 |
| Dense 22 | 29,931 | 6 | 3 | 2 |

Times sum measured provider durations per meeting including reused calls, excluding Python overhead. Up to four scenarios ran concurrently. Costs use the project's uncached token rates. The 33 unique requests cost an estimated $0.02252 combined. These are exploratory duplicate-stage results, not end-to-end latency or evidence of a provider context limit.

All plans passed validation. The dense case at 15K retained ticket 431 twice because Luna placed cards 42 and 43 in distinct_ids. No incorrect merges were observed. Use the single request when it fits. Among these three fallback settings, 25K had the lowest observed cost and fewest requests. Validate on more diverse meetings before changing defaults.
