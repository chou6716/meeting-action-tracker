# Checkpoint 01 | Meeting Action Tracker

**Private MVP, architecture freeze before further live testing.** The source is public. The running app stays local. There has been no public deployment, production approval or measured human productivity gain.

[Portfolio story](CASE_STUDY.md) · [Full architecture](PROJECT.md#current-system-design) · [Benchmark tables](evals/CHECKPOINT_01.md) · [Setup](RUN.md)

## Three snapshots to reproduce the discussion

| Git reference | What is preserved | Evidence |
|---|---|---|
| [checkpoint-01-graph10k](https://github.com/chou6716/meeting-action-tracker/tree/checkpoint-01-graph10k) | Reconstructed ff91b8b with the Flask size cap removed and a regression test. Three rounds, SOL recovery, fixed Graph 10K. | Live density grid. The sparse sweep also used the capped original and an isolated override. |
| [checkpoint-01](https://github.com/chou6716/meeting-action-tracker/tree/checkpoint-01) | Current private app. D3B-3, 30-second model read timeout and a Luna scheduling allowance calculated as 35% of configured context. | Offline suite, packaged browser check and scheduling replay. A new live benchmark is pending. |
| [checkpoint-01-shadow](https://github.com/chou6716/meeting-action-tracker/tree/checkpoint-01-shadow) | Separate Flask prototype. Routes by input length, changes agent timeouts, debate cap and trace labels. Includes offline probes. | Controlled responses and policy simulations only. No extended live scores. |

The earlier [SOL recovery build](https://github.com/chou6716/meeting-action-tracker/tree/ff91b8b) documents the [500-meeting paired result](evals/SOL_RECOVERY.md). That result belongs to the earlier experiment.

To inspect an exact snapshot without switching the active checkout, run this from a tracker clone. Use a new directory for each snapshot.

~~~sh
git fetch origin --tags
git worktree add --detach ../tracker-review checkpoint-01
git worktree add --detach ../tracker-prototype checkpoint-01-shadow
~~~

Keep these annotated tags unchanged. New work belongs on a branch off the appropriate snapshot. This is a versioned checkpoint and does not lock the main branch.

## Operating policies under study

| Setting | Standard | Extended |
|---|---:|---:|
| Transcript tokens before normalization | 1–4,999 | 5,000 and up |
| Debate cap | 3 | 5 |
| Extractor / debate read timeout | 30 / 30 s | 90 / 60 s |
| SOL field review / extraction recovery | 30 / 30 s | 90 / 120 s |
| Luna read timeout | 30 s | 90 s |
| Latency target / shadow deadline | 15 / 90 s | 300 / 420 s |
| Target / elevated warning / ceiling per meeting | $0.02 / $0.05 / $0.10 | $0.50 / $0.75 / $1.00 |

Only the prototype routes at 5,000 tokens. The deadline and cost bands classify observations in shadow mode. They do not guarantee cancellation, reserve funds or stop provider billing. A simulated extended path with 90 seconds of extraction, five 60-second debates, 90 seconds of review and 90 seconds of Luna work totals 570 seconds. That exceeds the 420-second deadline. Read timeouts are per call. A user budget, individual authentication, hard limits and the proposed long-meeting confirmation experience are still design work.

## Engineering timeline and evidence index

| Decision | Question we tested | Records |
|---|---|---|
| Start with six cases and a review screen | What counts as a commitment, and how can a person correct it before sharing? | [First cases](https://github.com/chou6716/meeting-action-tracker/commit/00457bc), [screen](https://github.com/chou6716/meeting-action-tracker/commit/62ce446), [initial results](evals/RESULTS.md) |
| Compare two independent drafts | Can we separate uncertain fields from unsupported actions? | [Routing](evals/ROUTING_TRIAL.md), [reviewer](evals/REVIEWER_TRIAL.md), [field weights](evals/WEIGHTED.md) |
| Normalize notes and match meaning | Can we recognize paraphrases while preserving exact evidence? | [NLTK and spaCy](evals/NORMALIZATION.md), [matching implementation](matching.py) |
| Preserve commitments as decisions change | When should combined tasks, reassignment, relative deadlines and ASAP trigger review? | [Deadline trials](evals/DEADLINE_TRIAL.md), [stress cases](evals/DEADLINE_POLICY_STRESS.md), [compound policy](commitments.py) |
| Reduce duplicate cards | What happens to recall when we merge similar descriptions? | [Early tests](evals/DEDUPLICATION.md), [agent](evals/DEDUP_AGENT.md), [Jaccard](evals/JACCARD.md), [retest](evals/JACCARD_RETEST.md), [spaCy](evals/SPACY_CONTEXT.md), [MiniLM](evals/MINILM.md) |
| Route ambiguous pairs to Luna | Can a targeted reviewer preserve distinct actions and recognize replacements? | [Hybrid](evals/HYBRID.md), [Luna](evals/LUNA.md), [cross-card comparison](evals/CROSS_CARD_STRESS.md) |
| Cap debate and batch related cards | Do more rounds pay for themselves? What fits in a review request? | [Debate](evals/D3B.md), [graph experiments](evals/GRAPH_BATCHING.md), [sequential comparison](evals/SEQUENTIAL_MVP.md) |
| Establish a private MVP | How do we measure missing outputs, failures, review flags and release risks? | [Development benchmark](evals/MVP_BENCHMARK.md), [release gates](evals/RELEASE_POLICY.md), [tracing](RUN.md#openai-traces), [SOL recovery](evals/SOL_RECOVERY.md) |
| Stress length and task count independently | Which workloads expose omissions, slow debates and timeouts? | [Live and offline results](evals/CHECKPOINT_01.md), [current Luna allowance](RUN.md#luna-context-allowance) |

## Next decision

Before changing the default, compare the two snapshots on fresh paired synthetic meetings around 5,000 tokens and the previous failure patterns. Preserve failed cases in recall. Measure the value of extra debate rounds, actual Luna decisions, unpriced calls and user corrections. Test cancellation and cost reservations separately. Do not infer new accuracy from offline responses.

After the engineering decision, run a supervised private pilot and evaluate [product usability](PROJECT.md#product-usability-after-the-engineering-mvp). Record time to a shareable action list, missed commitments, corrections and user feedback. Keep real meeting notes private.
