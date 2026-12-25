# Checkpoint 02 by input length / 50 tasks

[All task counts](README.md) | [3 tasks](3-tasks.md) | [10 tasks](10-tasks.md) | [25 tasks](25-tasks.md) | **50 tasks**

**Provisional operating boundary: up to and including 10,000 input tokens.** Longer transcripts remain available for exploration. The processing policy still switches to extended mode at 5,000 tokens. This guidance does not enforce a cutoff or guarantee accuracy.

14 synthetic meetings from the [live regression](../CHECKPOINT_02.md). One live attempt per combination. Only feasible task counts were tested below 1,000 tokens. Two 50-task meetings failed during field review at 2,500 and 4,500 tokens. The 100,000-token group includes an invalid duplicate plan. Three 350,000-token meetings encountered rate limits and unscheduled cards. These events affect the trends.

![Precision, end-to-end recall, review, repeated matches, latency and cost by input length](50-tasks.svg)

Precision and review use returned cards. End-to-end recall counts missing tasks from failures. A dash marks an undefined rate. Latency and cost use all attempts. An asterisk marks incomplete cost data. Latency targets are 15 seconds below 5,000 tokens and 300 seconds otherwise. Counts are totals, including recorded debate rounds.

## Quality and workload

| Tokens | Done | Precision | End-to-end recall | Review | Repeats | Mean s | Mean USD |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 1,000 | 1/1 | 100.0% | 100.0% | 0.0% | 0 | 61.5 | $0.1484 |
| 1,500 | 1/1 | 100.0% | 100.0% | 0.0% | 0 | 12.7 | $0.0275 |
| 2,500 | 0/1 | - | 0.0% | - | 0 | 84.2 | $0.1261\* |
| 3,500 | 1/1 | 100.0% | 98.0% | 0.0% | 0 | 17.6 | $0.0578 |
| 4,500 | 0/1 | - | 0.0% | - | 0 | 83.4 | $0.0819\* |
| 5,000 | 1/1 | 97.9% | 94.0% | 0.0% | 0 | 63.5 | $0.1870 |
| 10,000 | 1/1 | 90.6% | 96.0% | 15.1% | 1 | 65.1 | $0.2350 |
| 20,000 | 1/1 | 91.8% | 90.0% | 10.2% | 3 | 140.5 | $0.5312 |
| 30,000 | 1/1 | 75.9% | 82.0% | 20.4% | 13 | 151.4 | $0.6486 |
| 40,000 | 1/1 | 100.0% | 94.0% | 0.0% | 0 | 130.6 | $0.7480 |
| 50,000 | 1/1 | 100.0% | 92.0% | 0.0% | 0 | 66.3 | $0.5390 |
| 100,000 | 1/1 | 59.2% | 90.0% | 85.5% | 31 | 197.3 | $2.0446 |
| 200,000 | 1/1 | 81.1% | 86.0% | 7.5% | 9 | 197.4 | $2.2407 |
| 350,000 | 1/1 | 86.3% | 88.0% | 64.7% | 4 | 161.3 | $3.0699\* |

## Latency and cost

| Tokens | Mean s | Max s | Over target | Mean USD | Total USD | Unpriced calls |
|---:|---:|---:|---:|---:|---:|---:|
| 1,000 | 61.5 | 61.5 | 1 | $0.1484 | $0.1484 | 0 |
| 1,500 | 12.7 | 12.7 | 0 | $0.0275 | $0.0275 | 0 |
| 2,500 | 84.2 | 84.2 | 1 | $0.1261\* | $0.1261\* | 1 |
| 3,500 | 17.6 | 17.6 | 1 | $0.0578 | $0.0578 | 0 |
| 4,500 | 83.4 | 83.4 | 1 | $0.0819\* | $0.0819\* | 2 |
| 5,000 | 63.5 | 63.5 | 0 | $0.1870 | $0.1870 | 0 |
| 10,000 | 65.1 | 65.1 | 0 | $0.2350 | $0.2350 | 0 |
| 20,000 | 140.5 | 140.5 | 0 | $0.5312 | $0.5312 | 0 |
| 30,000 | 151.4 | 151.4 | 0 | $0.6486 | $0.6486 | 0 |
| 40,000 | 130.6 | 130.6 | 0 | $0.7480 | $0.7480 | 0 |
| 50,000 | 66.3 | 66.3 | 0 | $0.5390 | $0.5390 | 0 |
| 100,000 | 197.3 | 197.3 | 0 | $2.0446 | $2.0446 | 0 |
| 200,000 | 197.4 | 197.4 | 0 | $2.2407 | $2.2407 | 0 |
| 350,000 | 161.3 | 161.3 | 0 | $3.0699\* | $3.0699\* | 1 |

## Duplicate screening and model activity

| Tokens | Repeats | Extra cards | Flagged cards | Unscheduled | Debate rounds | SOL calls | Terra calls |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 1,000 | 0 | 0 | 0 | 0 | 2 | 0 | 1 |
| 1,500 | 0 | 0 | 0 | 0 | 0 | 0 | 1 |
| 2,500 | 0 | 0 | 0 | 0 | 0 | 1 | 0 |
| 3,500 | 0 | 0 | 0 | 0 | 1 | 0 | 1 |
| 4,500 | 0 | 0 | 0 | 0 | 0 | 1 | 0 |
| 5,000 | 0 | 1 | 0 | 0 | 4 | 0 | 1 |
| 10,000 | 1 | 5 | 8 | 0 | 5 | 0 | 1 |
| 20,000 | 3 | 4 | 5 | 0 | 5 | 1 | 1 |
| 30,000 | 13 | 13 | 11 | 0 | 5 | 1 | 1 |
| 40,000 | 0 | 0 | 0 | 0 | 5 | 1 | 1 |
| 50,000 | 0 | 0 | 0 | 0 | 2 | 0 | 1 |
| 100,000 | 31 | 31 | 65 | 0 | 5 | 1 | 1 |
| 200,000 | 9 | 10 | 4 | 0 | 5 | 0 | 1 |
| 350,000 | 4 | 7 | 33 | 32 | 3 | 1 | 0 |
