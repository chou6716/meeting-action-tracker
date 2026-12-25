# Checkpoint 02 by input length / 10 tasks

[All task counts](README.md) | [3 tasks](3-tasks.md) | **10 tasks** | [25 tasks](25-tasks.md) | [50 tasks](50-tasks.md)

**Provisional operating boundary: up to and including 10,000 input tokens.** Longer transcripts remain available for exploration. The processing policy still switches to extended mode at 5,000 tokens. This guidance does not enforce a cutoff or guarantee accuracy.

16 synthetic meetings from the [live regression](../CHECKPOINT_02.md). One live attempt per combination. Only feasible task counts were tested below 1,000 tokens. Two 50-task meetings failed during field review at 2,500 and 4,500 tokens. The 100,000-token group includes an invalid duplicate plan. Three 350,000-token meetings encountered rate limits and unscheduled cards. These events affect the trends.

![Precision, end-to-end recall, review, repeated matches, latency and cost by input length](10-tasks.svg)

Precision and review use returned cards. End-to-end recall counts missing tasks from failures. A dash marks an undefined rate. Latency and cost use all attempts. An asterisk marks incomplete cost data. Latency targets are 15 seconds below 5,000 tokens and 300 seconds otherwise. Counts are totals, including recorded debate rounds.

## Quality and workload

| Tokens | Done | Precision | End-to-end recall | Review | Repeats | Mean s | Mean USD |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 200 | 1/1 | 100.0% | 100.0% | 0.0% | 0 | 3.0 | $0.0046 |
| 500 | 1/1 | 83.3% | 100.0% | 33.3% | 2 | 52.1 | $0.0831 |
| 1,000 | 1/1 | 71.4% | 100.0% | 0.0% | 0 | 15.5 | $0.0365 |
| 1,500 | 1/1 | 100.0% | 100.0% | 0.0% | 0 | 28.6 | $0.0598 |
| 2,500 | 1/1 | 100.0% | 100.0% | 0.0% | 0 | 25.0 | $0.0754 |
| 3,500 | 1/1 | 76.9% | 100.0% | 0.0% | 3 | 17.6 | $0.0628 |
| 4,500 | 1/1 | 76.9% | 100.0% | 46.2% | 3 | 36.1 | $0.1265 |
| 5,000 | 1/1 | 100.0% | 100.0% | 0.0% | 0 | 18.6 | $0.0788 |
| 10,000 | 1/1 | 50.0% | 100.0% | 40.0% | 7 | 60.3 | $0.2481 |
| 20,000 | 1/1 | 66.7% | 100.0% | 13.3% | 4 | 28.0 | $0.1989 |
| 30,000 | 1/1 | 100.0% | 90.0% | 0.0% | 0 | 25.6 | $0.3103 |
| 40,000 | 1/1 | 100.0% | 100.0% | 0.0% | 0 | 33.3 | $0.5095 |
| 50,000 | 1/1 | 71.4% | 100.0% | 0.0% | 0 | 25.2 | $0.3885 |
| 100,000 | 1/1 | 100.0% | 100.0% | 0.0% | 0 | 97.9 | $0.4817\* |
| 200,000 | 1/1 | 100.0% | 100.0% | 0.0% | 0 | 74.0 | $1.1633 |
| 350,000 | 1/1 | 66.7% | 100.0% | 46.7% | 5 | 89.1 | $1.9881\* |

## Latency and cost

| Tokens | Mean s | Max s | Over target | Mean USD | Total USD | Unpriced calls |
|---:|---:|---:|---:|---:|---:|---:|
| 200 | 3.0 | 3.0 | 0 | $0.0046 | $0.0046 | 0 |
| 500 | 52.1 | 52.1 | 1 | $0.0831 | $0.0831 | 0 |
| 1,000 | 15.5 | 15.5 | 1 | $0.0365 | $0.0365 | 0 |
| 1,500 | 28.6 | 28.6 | 1 | $0.0598 | $0.0598 | 0 |
| 2,500 | 25.0 | 25.0 | 1 | $0.0754 | $0.0754 | 0 |
| 3,500 | 17.6 | 17.6 | 1 | $0.0628 | $0.0628 | 0 |
| 4,500 | 36.1 | 36.1 | 1 | $0.1265 | $0.1265 | 0 |
| 5,000 | 18.6 | 18.6 | 0 | $0.0788 | $0.0788 | 0 |
| 10,000 | 60.3 | 60.3 | 0 | $0.2481 | $0.2481 | 0 |
| 20,000 | 28.0 | 28.0 | 0 | $0.1989 | $0.1989 | 0 |
| 30,000 | 25.6 | 25.6 | 0 | $0.3103 | $0.3103 | 0 |
| 40,000 | 33.3 | 33.3 | 0 | $0.5095 | $0.5095 | 0 |
| 50,000 | 25.2 | 25.2 | 0 | $0.3885 | $0.3885 | 0 |
| 100,000 | 97.9 | 97.9 | 0 | $0.4817\* | $0.4817\* | 1 |
| 200,000 | 74.0 | 74.0 | 0 | $1.1633 | $1.1633 | 0 |
| 350,000 | 89.1 | 89.1 | 0 | $1.9881\* | $1.9881\* | 1 |

## Duplicate screening and model activity

| Tokens | Repeats | Extra cards | Flagged cards | Unscheduled | Debate rounds | SOL calls | Terra calls |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 200 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 500 | 2 | 2 | 4 | 0 | 3 | 1 | 1 |
| 1,000 | 0 | 4 | 0 | 0 | 3 | 0 | 0 |
| 1,500 | 0 | 0 | 0 | 0 | 3 | 1 | 0 |
| 2,500 | 0 | 0 | 0 | 0 | 3 | 0 | 1 |
| 3,500 | 3 | 3 | 0 | 0 | 3 | 0 | 0 |
| 4,500 | 3 | 3 | 6 | 0 | 3 | 1 | 1 |
| 5,000 | 0 | 0 | 0 | 0 | 2 | 0 | 1 |
| 10,000 | 7 | 10 | 8 | 0 | 5 | 1 | 1 |
| 20,000 | 4 | 5 | 2 | 0 | 2 | 0 | 1 |
| 30,000 | 0 | 0 | 0 | 0 | 3 | 0 | 1 |
| 40,000 | 0 | 0 | 0 | 0 | 4 | 0 | 1 |
| 50,000 | 0 | 4 | 0 | 0 | 2 | 0 | 0 |
| 100,000 | 0 | 0 | 0 | 0 | 0 | 1 | 0 |
| 200,000 | 0 | 0 | 0 | 0 | 2 | 0 | 0 |
| 350,000 | 5 | 5 | 7 | 6 | 1 | 1 | 0 |
