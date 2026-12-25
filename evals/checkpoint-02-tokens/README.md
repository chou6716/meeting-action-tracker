# Checkpoint 02 by input length / All task counts

**All task counts** | [3 tasks](3-tasks.md) | [10 tasks](10-tasks.md) | [25 tasks](25-tasks.md) | [50 tasks](50-tasks.md)

**Provisional operating boundary: up to and including 10,000 input tokens.** Longer transcripts remain available for exploration. The processing policy still switches to extended mode at 5,000 tokens. This guidance does not enforce a cutoff or guarantee accuracy.

62 synthetic meetings from the [live regression](../CHECKPOINT_02.md). One live attempt per combination. Only feasible task counts were tested below 1,000 tokens. Two 50-task meetings failed during field review at 2,500 and 4,500 tokens. The 100,000-token group includes an invalid duplicate plan. Three 350,000-token meetings encountered rate limits and unscheduled cards. These events affect the trends.

![Precision, end-to-end recall, review, repeated matches, latency and cost by input length](README.svg)

Precision and review use returned cards. End-to-end recall counts missing tasks from failures. A dash marks an undefined rate. Latency and cost use all attempts. An asterisk marks incomplete cost data. Latency targets are 15 seconds below 5,000 tokens and 300 seconds otherwise. Counts are totals, including recorded debate rounds.

[Offline interactive report](explore.html) - open the downloaded file in a browser to switch task counts.

## Quality and workload

| Tokens | Done | Precision | End-to-end recall | Review | Repeats | Mean s | Mean USD |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 100 | 1/1 | 100.0% | 100.0% | 0.0% | 0 | 2.3 | $0.0025 |
| 200 | 2/2 | 92.9% | 100.0% | 0.0% | 0 | 5.4 | $0.0084 |
| 500 | 3/3 | 88.4% | 100.0% | 14.0% | 4 | 33.3 | $0.0593 |
| 1,000 | 4/4 | 93.6% | 100.0% | 0.0% | 1 | 38.5 | $0.0865 |
| 1,500 | 4/4 | 88.9% | 100.0% | 0.0% | 11 | 23.5 | $0.0545 |
| 2,500 | 3/4 | 97.4% | 43.2% | 0.0% | 0 | 36.5 | $0.0777\* |
| 3,500 | 4/4 | 87.9% | 98.9% | 0.0% | 12 | 17.4 | $0.0620 |
| 4,500 | 3/4 | 77.1% | 42.0% | 12.5% | 3 | 43.4 | $0.0889\* |
| 5,000 | 4/4 | 89.5% | 96.6% | 2.1% | 9 | 37.5 | $0.1210 |
| 10,000 | 4/4 | 83.5% | 97.7% | 19.4% | 10 | 50.4 | $0.1898 |
| 20,000 | 4/4 | 90.2% | 94.3% | 7.6% | 7 | 56.2 | $0.2638 |
| 30,000 | 4/4 | 85.7% | 88.6% | 12.1% | 13 | 63.4 | $0.4369 |
| 40,000 | 4/4 | 97.7% | 95.5% | 2.3% | 1 | 91.0 | $0.5824 |
| 50,000 | 4/4 | 95.4% | 94.3% | 0.0% | 0 | 40.4 | $0.4544 |
| 100,000 | 4/4 | 70.7% | 93.2% | 59.5% | 34 | 116.2 | $1.1871\* |
| 200,000 | 4/4 | 88.9% | 90.9% | 4.4% | 9 | 117.2 | $1.5421\* |
| 350,000 | 4/4 | 82.0% | 93.2% | 52.0% | 15 | 97.8 | $1.7953\* |

## Latency and cost

| Tokens | Mean s | Max s | Over target | Mean USD | Total USD | Unpriced calls |
|---:|---:|---:|---:|---:|---:|---:|
| 100 | 2.3 | 2.3 | 0 | $0.0025 | $0.0025 | 0 |
| 200 | 5.4 | 7.7 | 0 | $0.0084 | $0.0168 | 0 |
| 500 | 33.3 | 52.1 | 3 | $0.0593 | $0.1779 | 0 |
| 1,000 | 38.5 | 61.5 | 4 | $0.0865 | $0.3460 | 0 |
| 1,500 | 23.5 | 45.2 | 2 | $0.0545 | $0.2179 | 0 |
| 2,500 | 36.5 | 84.2 | 3 | $0.0777\* | $0.3109\* | 1 |
| 3,500 | 17.4 | 28.7 | 3 | $0.0620 | $0.2480 | 0 |
| 4,500 | 43.4 | 83.4 | 3 | $0.0889\* | $0.3555\* | 2 |
| 5,000 | 37.5 | 63.5 | 0 | $0.1210 | $0.4840 | 0 |
| 10,000 | 50.4 | 72.0 | 0 | $0.1898 | $0.7590 | 0 |
| 20,000 | 56.2 | 140.5 | 0 | $0.2638 | $1.0553 | 0 |
| 30,000 | 63.4 | 151.4 | 0 | $0.4369 | $1.7475 | 0 |
| 40,000 | 91.0 | 191.9 | 0 | $0.5824 | $2.3296 | 0 |
| 50,000 | 40.4 | 66.3 | 0 | $0.4544 | $1.8177 | 0 |
| 100,000 | 116.2 | 197.3 | 0 | $1.1871\* | $4.7485\* | 1 |
| 200,000 | 117.2 | 197.4 | 0 | $1.5421\* | $6.1684\* | 1 |
| 350,000 | 97.8 | 161.3 | 0 | $1.7953\* | $7.1811\* | 3 |

## Duplicate screening and model activity

| Tokens | Repeats | Extra cards | Flagged cards | Unscheduled | Debate rounds | SOL calls | Terra calls |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 100 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 200 | 0 | 1 | 0 | 0 | 2 | 0 | 0 |
| 500 | 4 | 5 | 6 | 0 | 7 | 2 | 3 |
| 1,000 | 1 | 6 | 0 | 0 | 11 | 1 | 2 |
| 1,500 | 11 | 11 | 0 | 0 | 7 | 1 | 2 |
| 2,500 | 0 | 1 | 0 | 0 | 7 | 1 | 2 |
| 3,500 | 12 | 12 | 0 | 0 | 8 | 0 | 2 |
| 4,500 | 3 | 11 | 6 | 0 | 7 | 2 | 2 |
| 5,000 | 9 | 10 | 2 | 0 | 14 | 1 | 4 |
| 10,000 | 10 | 17 | 20 | 0 | 16 | 1 | 3 |
| 20,000 | 7 | 9 | 7 | 0 | 10 | 1 | 3 |
| 30,000 | 13 | 13 | 11 | 0 | 15 | 2 | 3 |
| 40,000 | 1 | 2 | 2 | 0 | 15 | 2 | 3 |
| 50,000 | 0 | 4 | 0 | 0 | 11 | 0 | 3 |
| 100,000 | 34 | 34 | 69 | 0 | 12 | 3 | 2 |
| 200,000 | 9 | 10 | 4 | 0 | 9 | 1 | 2 |
| 350,000 | 15 | 18 | 52 | 50 | 5 | 3 | 0 |
