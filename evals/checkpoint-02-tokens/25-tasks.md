# Checkpoint 02 by input length / 25 tasks

[All task counts](README.md) | [3 tasks](3-tasks.md) | [10 tasks](10-tasks.md) | **25 tasks** | [50 tasks](50-tasks.md)

**Provisional operating boundary: up to and including 10,000 input tokens.** Longer transcripts remain available for exploration. The processing policy still switches to extended mode at 5,000 tokens. This guidance does not enforce a cutoff or guarantee accuracy.

15 synthetic meetings from the [live regression](../CHECKPOINT_02.md). One live attempt per combination. Only feasible task counts were tested below 1,000 tokens. Two 50-task meetings failed during field review at 2,500 and 4,500 tokens. The 100,000-token group includes an invalid duplicate plan. Three 350,000-token meetings encountered rate limits and unscheduled cards. These events affect the trends.

![Precision, end-to-end recall, review, repeated matches, latency and cost by input length](25-tasks.svg)

Precision and review use returned cards. End-to-end recall counts missing tasks from failures. A dash marks an undefined rate. Latency and cost use all attempts. An asterisk marks incomplete cost data. Latency targets are 15 seconds below 5,000 tokens and 300 seconds otherwise. Counts are totals, including recorded debate rounds.

## Quality and workload

| Tokens | Done | Precision | End-to-end recall | Review | Repeats | Mean s | Mean USD |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 500 | 1/1 | 100.0% | 100.0% | 0.0% | 0 | 21.9 | $0.0508 |
| 1,000 | 1/1 | 96.2% | 100.0% | 0.0% | 0 | 47.8 | $0.1045 |
| 1,500 | 1/1 | 71.4% | 100.0% | 0.0% | 10 | 45.2 | $0.1036 |
| 2,500 | 1/1 | 100.0% | 100.0% | 0.0% | 0 | 32.3 | $0.0894 |
| 3,500 | 1/1 | 73.5% | 100.0% | 0.0% | 9 | 28.7 | $0.0994 |
| 4,500 | 1/1 | 75.0% | 96.0% | 0.0% | 0 | 49.9 | $0.1166 |
| 5,000 | 1/1 | 75.8% | 100.0% | 6.1% | 8 | 43.0 | $0.1147 |
| 10,000 | 1/1 | 92.6% | 100.0% | 14.8% | 2 | 72.0 | $0.2210 |
| 20,000 | 1/1 | 100.0% | 100.0% | 0.0% | 0 | 54.3 | $0.2749 |
| 30,000 | 1/1 | 100.0% | 100.0% | 0.0% | 0 | 67.4 | $0.5625 |
| 40,000 | 1/1 | 96.0% | 96.0% | 8.0% | 1 | 191.9 | $0.8635 |
| 50,000 | 1/1 | 100.0% | 100.0% | 0.0% | 0 | 55.9 | $0.5864 |
| 100,000 | 1/1 | 88.9% | 96.0% | 14.8% | 3 | 147.8 | $1.6485 |
| 200,000 | 1/1 | 100.0% | 96.0% | 0.0% | 0 | 156.0 | $1.7638\* |
| 350,000 | 1/1 | 80.6% | 100.0% | 38.7% | 6 | 134.7 | $1.8058\* |

## Latency and cost

| Tokens | Mean s | Max s | Over target | Mean USD | Total USD | Unpriced calls |
|---:|---:|---:|---:|---:|---:|---:|
| 500 | 21.9 | 21.9 | 1 | $0.0508 | $0.0508 | 0 |
| 1,000 | 47.8 | 47.8 | 1 | $0.1045 | $0.1045 | 0 |
| 1,500 | 45.2 | 45.2 | 1 | $0.1036 | $0.1036 | 0 |
| 2,500 | 32.3 | 32.3 | 1 | $0.0894 | $0.0894 | 0 |
| 3,500 | 28.7 | 28.7 | 1 | $0.0994 | $0.0994 | 0 |
| 4,500 | 49.9 | 49.9 | 1 | $0.1166 | $0.1166 | 0 |
| 5,000 | 43.0 | 43.0 | 0 | $0.1147 | $0.1147 | 0 |
| 10,000 | 72.0 | 72.0 | 0 | $0.2210 | $0.2210 | 0 |
| 20,000 | 54.3 | 54.3 | 0 | $0.2749 | $0.2749 | 0 |
| 30,000 | 67.4 | 67.4 | 0 | $0.5625 | $0.5625 | 0 |
| 40,000 | 191.9 | 191.9 | 0 | $0.8635 | $0.8635 | 0 |
| 50,000 | 55.9 | 55.9 | 0 | $0.5864 | $0.5864 | 0 |
| 100,000 | 147.8 | 147.8 | 0 | $1.6485 | $1.6485 | 0 |
| 200,000 | 156.0 | 156.0 | 0 | $1.7638\* | $1.7638\* | 1 |
| 350,000 | 134.7 | 134.7 | 0 | $1.8058\* | $1.8058\* | 1 |

## Duplicate screening and model activity

| Tokens | Repeats | Extra cards | Flagged cards | Unscheduled | Debate rounds | SOL calls | Terra calls |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 500 | 0 | 0 | 0 | 0 | 1 | 0 | 1 |
| 1,000 | 0 | 1 | 0 | 0 | 3 | 0 | 0 |
| 1,500 | 10 | 10 | 0 | 0 | 2 | 0 | 1 |
| 2,500 | 0 | 0 | 0 | 0 | 3 | 0 | 1 |
| 3,500 | 9 | 9 | 0 | 0 | 3 | 0 | 1 |
| 4,500 | 0 | 8 | 0 | 0 | 3 | 0 | 1 |
| 5,000 | 8 | 8 | 2 | 0 | 3 | 0 | 1 |
| 10,000 | 2 | 2 | 4 | 0 | 5 | 0 | 1 |
| 20,000 | 0 | 0 | 0 | 0 | 3 | 0 | 1 |
| 30,000 | 0 | 0 | 0 | 0 | 5 | 1 | 1 |
| 40,000 | 1 | 1 | 2 | 0 | 5 | 1 | 1 |
| 50,000 | 0 | 0 | 0 | 0 | 4 | 0 | 1 |
| 100,000 | 3 | 3 | 4 | 0 | 5 | 1 | 1 |
| 200,000 | 0 | 0 | 0 | 0 | 1 | 1 | 1 |
| 350,000 | 6 | 6 | 12 | 12 | 1 | 1 | 0 |
