# Checkpoint 02 by input length / 3 tasks

[All task counts](README.md) | **3 tasks** | [10 tasks](10-tasks.md) | [25 tasks](25-tasks.md) | [50 tasks](50-tasks.md)

**Provisional operating boundary: up to and including 10,000 input tokens.** Longer transcripts remain available for exploration. The processing policy still switches to extended mode at 5,000 tokens. This guidance does not enforce a cutoff or guarantee accuracy.

17 synthetic meetings from the [live regression](../CHECKPOINT_02.md). One live attempt per combination. Only feasible task counts were tested below 1,000 tokens. Two 50-task meetings failed during field review at 2,500 and 4,500 tokens. The 100,000-token group includes an invalid duplicate plan. Three 350,000-token meetings encountered rate limits and unscheduled cards. These events affect the trends.

![Precision, end-to-end recall, review, repeated matches, latency and cost by input length](3-tasks.svg)

Precision and review use returned cards. End-to-end recall counts missing tasks from failures. A dash marks an undefined rate. Latency and cost use all attempts. An asterisk marks incomplete cost data. Latency targets are 15 seconds below 5,000 tokens and 300 seconds otherwise. Counts are totals, including recorded debate rounds.

## Quality and workload

| Tokens | Done | Precision | End-to-end recall | Review | Repeats | Mean s | Mean USD |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 100 | 1/1 | 100.0% | 100.0% | 0.0% | 0 | 2.3 | $0.0025 |
| 200 | 1/1 | 75.0% | 100.0% | 0.0% | 0 | 7.7 | $0.0121 |
| 500 | 1/1 | 50.0% | 100.0% | 33.3% | 2 | 26.0 | $0.0439 |
| 1,000 | 1/1 | 75.0% | 100.0% | 0.0% | 1 | 29.0 | $0.0566 |
| 1,500 | 1/1 | 75.0% | 100.0% | 0.0% | 1 | 7.5 | $0.0270 |
| 2,500 | 1/1 | 75.0% | 100.0% | 0.0% | 0 | 4.3 | $0.0200 |
| 3,500 | 1/1 | 100.0% | 100.0% | 0.0% | 0 | 5.8 | $0.0279 |
| 4,500 | 1/1 | 100.0% | 100.0% | 0.0% | 0 | 4.3 | $0.0304 |
| 5,000 | 1/1 | 75.0% | 100.0% | 0.0% | 1 | 24.9 | $0.1035 |
| 10,000 | 1/1 | 100.0% | 100.0% | 0.0% | 0 | 4.1 | $0.0549 |
| 20,000 | 1/1 | 100.0% | 100.0% | 0.0% | 0 | 2.0 | $0.0503 |
| 30,000 | 1/1 | 100.0% | 100.0% | 0.0% | 0 | 9.3 | $0.2261 |
| 40,000 | 1/1 | 75.0% | 100.0% | 0.0% | 0 | 8.3 | $0.2086 |
| 50,000 | 1/1 | 100.0% | 66.7% | 0.0% | 0 | 14.2 | $0.3038 |
| 100,000 | 1/1 | 100.0% | 100.0% | 0.0% | 0 | 21.7 | $0.5737 |
| 200,000 | 1/1 | 100.0% | 100.0% | 0.0% | 0 | 41.3 | $1.0006 |
| 350,000 | 1/1 | 100.0% | 100.0% | 0.0% | 0 | 6.1 | $0.3173 |

## Latency and cost

| Tokens | Mean s | Max s | Over target | Mean USD | Total USD | Unpriced calls |
|---:|---:|---:|---:|---:|---:|---:|
| 100 | 2.3 | 2.3 | 0 | $0.0025 | $0.0025 | 0 |
| 200 | 7.7 | 7.7 | 0 | $0.0121 | $0.0121 | 0 |
| 500 | 26.0 | 26.0 | 1 | $0.0439 | $0.0439 | 0 |
| 1,000 | 29.0 | 29.0 | 1 | $0.0566 | $0.0566 | 0 |
| 1,500 | 7.5 | 7.5 | 0 | $0.0270 | $0.0270 | 0 |
| 2,500 | 4.3 | 4.3 | 0 | $0.0200 | $0.0200 | 0 |
| 3,500 | 5.8 | 5.8 | 0 | $0.0279 | $0.0279 | 0 |
| 4,500 | 4.3 | 4.3 | 0 | $0.0304 | $0.0304 | 0 |
| 5,000 | 24.9 | 24.9 | 0 | $0.1035 | $0.1035 | 0 |
| 10,000 | 4.1 | 4.1 | 0 | $0.0549 | $0.0549 | 0 |
| 20,000 | 2.0 | 2.0 | 0 | $0.0503 | $0.0503 | 0 |
| 30,000 | 9.3 | 9.3 | 0 | $0.2261 | $0.2261 | 0 |
| 40,000 | 8.3 | 8.3 | 0 | $0.2086 | $0.2086 | 0 |
| 50,000 | 14.2 | 14.2 | 0 | $0.3038 | $0.3038 | 0 |
| 100,000 | 21.7 | 21.7 | 0 | $0.5737 | $0.5737 | 0 |
| 200,000 | 41.3 | 41.3 | 0 | $1.0006 | $1.0006 | 0 |
| 350,000 | 6.1 | 6.1 | 0 | $0.3173 | $0.3173 | 0 |

## Duplicate screening and model activity

| Tokens | Repeats | Extra cards | Flagged cards | Unscheduled | Debate rounds | SOL calls | Terra calls |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 100 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 200 | 0 | 1 | 0 | 0 | 2 | 0 | 0 |
| 500 | 2 | 3 | 2 | 0 | 3 | 1 | 1 |
| 1,000 | 1 | 1 | 0 | 0 | 3 | 1 | 1 |
| 1,500 | 1 | 1 | 0 | 0 | 2 | 0 | 0 |
| 2,500 | 0 | 1 | 0 | 0 | 1 | 0 | 0 |
| 3,500 | 0 | 0 | 0 | 0 | 1 | 0 | 0 |
| 4,500 | 0 | 0 | 0 | 0 | 1 | 0 | 0 |
| 5,000 | 1 | 1 | 0 | 0 | 5 | 1 | 1 |
| 10,000 | 0 | 0 | 0 | 0 | 1 | 0 | 0 |
| 20,000 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 30,000 | 0 | 0 | 0 | 0 | 2 | 0 | 0 |
| 40,000 | 0 | 1 | 0 | 0 | 1 | 0 | 0 |
| 50,000 | 0 | 0 | 0 | 0 | 3 | 0 | 1 |
| 100,000 | 0 | 0 | 0 | 0 | 2 | 0 | 0 |
| 200,000 | 0 | 0 | 0 | 0 | 1 | 0 | 0 |
| 350,000 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
