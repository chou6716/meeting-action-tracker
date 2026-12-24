# Checkpoint 01 | Transcript length and workload

**Evidence cutoff before the next live experiment.** The [checkpoint guide](../CHECKPOINT.md) separates the code versions. Costs are estimated USD at project rates. No transcripts, account identifiers, raw responses or trace links are included.

## Where the data came from

All meetings are synthetic. Each expected task can earn credit once. Extra cards count as false positives. Missed commitments count as false negatives, including all expected commitments when execution fails. An owner or date error is tracked separately. Precision is undefined when there are no cards. A flagged card and a review question are different outcomes. Timing includes Flask and provider calls. Reported results reflect individual runs and cannot establish a safe production limit.

## Earlier live validation

These results predate the final [paired 500 B comparison](SOL_RECOVERY.md). Keep the runs separate. Some meetings recur across runs. The initial D3B-3 500-case validation had two failures and 12 unflagged incorrect cards. Three matches assigned a group where no owner was specified. Five of ten sarcastic withdrawals produced a spurious commitment. Four escaped review. Applying a stricter recipient rule after the fact reduced matches from 606 to 583, illustrating how the rubric affects the result.

| Cohort | Meetings | Matches / cards / expected | Precision | Recall | Complete / expected | Flagged | Duplicates | Failed | P95 s | Estimated USD/meeting |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Holdout | 30 | 39/41/39 | 95.12% | 100.00% | 100.00% | 0.00% | 2.44% | 0 | 9.747 | $0.00347 |
| Holdout | 100 | 121/126/122 | 96.03% | 99.18% | 98.36% | 4.76% | 1.59% | 0 | 6.163 | $0.00376 |
| Holdout | 500 | 606/623/609 | 97.27% | 99.51% | 99.01% | 3.37% | 0.64% | 2 | 7.764 | $0.00381 |
| routine | 200 | 229/231/229 | 99.13% | 100.00% | 100.00% | 5.63% | 0.00% | 1 | 6.163 | $0.00314 |
| difficult | 200 | 277/284/280 | 97.54% | 98.93% | 97.86% | 1.41% | 1.06% | 1 | 7.936 | $0.00418 |
| adversarial | 100 | 100/108/100 | 92.59% | 100.00% | 100.00% | 3.70% | 0.93% | 0 | 8.596 | $0.00441 |

The final three rows partition the 500-case set. The separate [development comparison](SEQUENTIAL_MVP.md) used 48 meetings three times per configuration.

### Failure investigation

Before SOL recovery, six live rechecks of two problematic examples returned HTTP 200 over 18 provider calls (estimated $0.02038). All three expected task instances were found. One owner was incorrect and questions could be redundant or unrelated. SOL was never invoked. The original malformed responses could not be replicated. Controlled failures demonstrated that a stalled extractor could discard a valid peer result. A local server stalled mid-response and returned a 502 after 30.027 seconds. This measured an idle read timeout. It motivated explicit recovery and validation of individual items.

### Separate paired 100-meeting comparison

| Build | Matches / cards / expected | Precision | Recall | Flagged | Unflagged errors | Failed | Mean s | Total USD |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Earlier MVP | 121/125/122 | 96.80% | 99.18% | 3 | 2 | 0 | 2.655 | 0.360640 |
| Recovery candidate | 122/126/122 | 96.83% | 100.00% | 2 | 4 | 0 | 2.588 | 0.396911 |

## Live length sweep

Three explicit commitments appeared among repeated historical discussions. The original 100,000-byte HTTP limit rejected 10 of 15 payloads, including 102,996 bytes at 20,000 tokens. The first five requests went through the original app. The next ten ran once with the cap lifted in isolation, then again on the uncapped app. The table below shows the 15 app results. The second table contains the ten isolated probes. All 25 executions returned the three correct actions, owners and dates with no flagged cards, debate, SOL or Luna calls. These trials measured sparse task retrieval.

The ten isolated probes averaged 3.34 s and cost $0.7762. Their repeats averaged 2.76 s and cost $0.5052. The share of cached input rose from 14.84% to 73.91%. Output and embedding usage also varied. Total recorded expenditure was $1.39835. The 25 traces and spans were accepted. Token counts used o200k_base.

### Application

| Tokens | JSON bytes | Seconds | Tasks correct | Extra questions | Input across calls | Cached | Output | Est. USD |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1,000 | 5,251 | 3.123 | 3/3 | 0 | 3,152 | 0 | 248 | 0.004979 |
| 5,000 | 25,882 | 2.414 | 3/3 | 0 | 11,152 | 0 | 322 | 0.015146 |
| 9,000 | 46,432 | 1.981 | 3/3 | 0 | 19,152 | 0 | 249 | 0.024181 |
| 13,000 | 66,975 | 2.328 | 3/3 | 2 | 27,152 | 1,920 | 420 | 0.034586 |
| 17,000 | 87,511 | 2.244 | 3/3 | 0 | 35,152 | 5,888 | 249 | 0.038082 |
| 20,000 | 102,996 | 3.009 | 3/3 | 0 | 41,166 | 40,704 | 254 | 0.013968 |
| 21,000 | 108,139 | 2.397 | 3/3 | 0 | 43,152 | 42,752 | 319 | 0.015064 |
| 25,000 | 128,665 | 2.438 | 3/3 | 0 | 51,166 | 50,688 | 252 | 0.016979 |
| 29,000 | 149,205 | 2.372 | 3/3 | 0 | 59,166 | 36,480 | 320 | 0.053363 |
| 33,000 | 169,772 | 2.305 | 3/3 | 0 | 67,152 | 66,816 | 320 | 0.022208 |
| 37,000 | 190,333 | 4.043 | 3/3 | 4 | 75,166 | 44,416 | 371 | 0.069816 |
| 41,000 | 210,850 | 2.519 | 3/3 | 0 | 83,152 | 43,264 | 321 | 0.086261 |
| 45,000 | 231,347 | 2.382 | 3/3 | 0 | 91,152 | 90,880 | 317 | 0.029346 |
| 49,000 | 251,994 | 2.921 | 3/3 | 0 | 99,152 | 49,408 | 319 | 0.105918 |
| 50,000 | 257,155 | 3.175 | 3/3 | 0 | 101,166 | 60,544 | 249 | 0.092296 |

### First isolated pass

| Tokens | JSON bytes | Seconds | Tasks correct | Extra questions | Input across calls | Cached | Output | Est. USD |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 20,000 | 102,996 | 2.667 | 3/3 | 0 | 41,152 | 3,968 | 252 | 0.044634 |
| 21,000 | 108,139 | 2.362 | 3/3 | 0 | 43,152 | 9,984 | 249 | 0.043995 |
| 25,000 | 128,665 | 3.130 | 3/3 | 0 | 51,152 | 9,984 | 255 | 0.053605 |
| 29,000 | 149,205 | 3.767 | 3/3 | 0 | 59,166 | 6,016 | 252 | 0.070394 |
| 33,000 | 169,772 | 3.519 | 3/3 | 0 | 67,152 | 3,968 | 249 | 0.080590 |
| 37,000 | 190,333 | 3.071 | 3/3 | 0 | 75,152 | 8,064 | 246 | 0.088957 |
| 41,000 | 210,850 | 3.589 | 3/3 | 0 | 83,152 | 13,056 | 319 | 0.090405 |
| 45,000 | 231,347 | 3.610 | 3/3 | 0 | 91,152 | 20,224 | 252 | 0.092384 |
| 49,000 | 251,994 | 3.708 | 3/3 | 0 | 99,152 | 19,200 | 326 | 0.105315 |
| 50,000 | 257,155 | 3.932 | 3/3 | 0 | 101,152 | 11,136 | 249 | 0.105877 |


## Live density grid

The [uncapped Graph 10K baseline](https://github.com/chou6716/meeting-action-tracker/tree/checkpoint-01-graph10k) ran one meeting per cell. We held commitments consistent across lengths, varied background dialogue and included ownership transfers, date changes, accepted requests, repeats and cancellations. Length order varied within groups of increasing task count. Cards were compared by action, with clear paraphrases accepted and leading “by” normalized for dates.

| Tokens | Tasks | HTTP | TP / FP / FN | Precision | Recall | Rounds | SOL calls | Flagged | Questions | Seconds | Known USD |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 10000 | 3 | 200 | 3 / 0 / 0 | 100.0% | 100.0% | 1 | 0 | 0 | 0 | 6.506 | 0.05748 |
| 10000 | 10 | 200 | 10 / 0 / 0 | 100.0% | 100.0% | 1 | 0 | 0 | 0 | 21.03 | 0.07558 |
| 10000 | 25 | 200 | 25 / 1 / 0 | 96.2% | 100.0% | 3 | 1 | 1 | 3 | 53.627 | 0.14829 |
| 10000 | 50 | 502 | 0 / 0 / 50 | — | 0.0% | 0 | 1 | 0 | 0 | 60.209 | 0.04377† |
| 20000 | 3 | 200 | 3 / 0 / 0 | 100.0% | 100.0% | 2 | 0 | 0 | 0 | 12.62 | 0.15445 |
| 20000 | 10 | 200 | 10 / 0 / 0 | 100.0% | 100.0% | 1 | 1 | 0 | 0 | 14.013 | 0.16776 |
| 20000 | 25 | 200 | 25 / 1 / 0 | 96.2% | 100.0% | 3 | 1 | 2 | 0 | 53.048 | 0.25212 |
| 20000 | 50 | 200 | 43 / 0 / 7 | 100.0% | 86.0% | 3 | 0 | 0 | 4 | 107.731 | 0.27079 |
| 30000 | 3 | 200 | 3 / 0 / 0 | 100.0% | 100.0% | 2 | 0 | 0 | 0 | 14.936 | 0.18101 |
| 30000 | 10 | 200 | 10 / 0 / 0 | 100.0% | 100.0% | 2 | 0 | 0 | 0 | 16.583 | 0.18486 |
| 30000 | 25 | 200 | 23 / 1 / 2 | 95.8% | 92.0% | 3 | 1 | 0 | 0 | 67.629 | 0.33162 |
| 30000 | 50 | 502 | 0 / 0 / 50 | — | 0.0% | 0 | 1 | 0 | 0 | 60.303 | 0.02879† |
| 40000 | 3 | 200 | 3 / 0 / 0 | 100.0% | 100.0% | 1 | 0 | 0 | 0 | 10.232 | 0.20585 |
| 40000 | 10 | 200 | 10 / 0 / 0 | 100.0% | 100.0% | 1 | 0 | 0 | 0 | 11.424 | 0.20609 |
| 40000 | 25 | 502 | 0 / 0 / 25 | — | 0.0% | 1 | 1 | 0 | 0 | 90.521 | 0.24458† |
| 40000 | 50 | 502 | 0 / 0 / 50 | — | 0.0% | 0 | 1 | 0 | 0 | 60.359 | 0.10318† |
| 50000 | 3 | 200 | 3 / 0 / 0 | 100.0% | 100.0% | 0 | 0 | 0 | 1 | 6.376 | 0.12293 |
| 50000 | 10 | 200 | 10 / 0 / 0 | 100.0% | 100.0% | 1 | 1 | 0 | 2 | 26.177 | 0.39371 |
| 50000 | 25 | 200 | 22 / 1 / 3 | 95.7% | 88.0% | 3 | 0 | 0 | 0 | 68.419 | 0.40142 |
| 50000 | 50 | 200 | 45 / 0 / 5 | 100.0% | 90.0% | 3 | 1 | 0 | 0 | 113.058 | 0.69424 |

† Timed-out calls returned no usage. The 20 scored executions used 129 calls with $4.2685 of known usage and eight unpriced calls. Five attempts interrupted by an experimental spending guard were excluded and replaced. Including those attempts, 151 calls recorded $5.0725 with 12 unpriced calls. No exact final bill is available. All 25 trace submissions were accepted.

| Tasks per meeting | Returned results | Precision | End-to-end recall | Completed-only recall | Mean time including failures | Debate rounds | SOL calls |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 3 | 5/5 | 100% | 100% | 100% | 10.13 s | 6 | 0 |
| 10 | 5/5 | 100% | 100% | 100% | 17.85 s | 6 | 2 |
| 25 | 4/5 | 95.96% | 76% | 95% | 66.65 s | 13 | 4 |
| 50 | 2/5 | 100% | 35.20% | 88% | 80.33 s | 6 | 4 |

**End-to-end accounting.** The system returned 252 cards for 440 commitments. 248 matched, 4 were extra and 192 were missing. Precision was 98.41%. Recall was 56.36% across all 20 meetings and 93.58% across the 16 that returned results (248/265). All 248 matches had the correct owner and date. Three cards were flagged and ten questions surfaced. Thirteen meetings exceeded 15 seconds. Mean elapsed time was 43.74 seconds. The 31 debate rounds made 62 requests. Only four of six meetings reaching the cap still had disputes after round three.

**Failure modes.** Three 50-task meetings hit extractor and SOL recovery timeouts. One 25-task meeting hit debate and SOL review timeouts. The four failures accounted for 175 of 192 misses. Two more misses came from “approve” replacing “confirm” for a reservation. A cancelled invitation, one duplicate and the two changed actions explain all four extra cards. The completed 20,000-token, 50-task meeting returned 43 correct cards without flagging any. A human checking only flagged cards would miss the seven omissions.

**Luna.** Zero Luna calls included one scheduling failure. At 20,000 tokens and 25 tasks the two conference-room candidates were flagged because Graph 10K counted the full transcript against the allowance. An offline reconstruction estimated 107,072 legacy units versus 22,704 tokens with the new tokenizer. The 35% scheduler fit both in one batch with zero unscheduled cards. No live Luna decision was made in this check.

## Offline policy evidence

A retrospective check used 144 archived three-round development executions (48 distinct meetings of 14–93 tokens), two sparse examples at 1,000 and 5,000 tokens and the 20 density cases above. The 144 had five latency warnings and four cost warnings, no elevated warnings and no deadline or spending-ceiling violations. Mean, P95 and maximum cost were $0.00453, $0.01156 and $0.02881. The sparse examples cost $0.00498 and $0.01515. For the 20 density cases, 15 had complete costs within $0.50, one exceeded it and four had incomplete costs. None exceeded 300 seconds, but four failed early. Routing checks passed at 4,999, 5,000 and 5,001 tokens.

The updated local default passed 162 offline tests and the packaged browser check. The [separate offline prototype](https://github.com/chou6716/meeting-action-tracker/tree/checkpoint-01-shadow) passed the regression suite, 38 controlled route scenarios and 26 resource boundary assertions. Four local traces with 74 spans verified standard, extended, recovered and failed outcomes. The following grid forces one owner dispute through every round and SOL, using scripted outputs. Values are estimated uncached USD. They omit embedding calls, provider framing, hidden reasoning and unplanned retries. They do not measure model quality.

| Tokens | Segment | 3 tasks | 10 tasks | 25 tasks | 50 tasks |
|---:|---|---:|---:|---:|---:|
| 500 | standard | 0.01929 | 0.02311 | 0.0313 | — |
| 1000 | standard | 0.02509 | 0.02891 | 0.0371 | 0.05075 |
| 2000 | standard | 0.03669 | 0.04051 | 0.0487 | 0.06235 |
| 3000 | standard | 0.04829 | 0.05211 | 0.0603 | 0.07395 |
| 4000 | standard | 0.05989 | 0.06371 | 0.0719 | 0.08555 |
| 4999 | standard | 0.07148 | 0.0753 | 0.08349 | 0.09714 |
| 5000 | extended | 0.10089 | 0.10495 | 0.11364 | 0.12813 |
| 5001 | extended | 0.10091 | 0.10497 | 0.11366 | 0.12815 |
| 10000 | extended | 0.18289 | 0.18695 | 0.19564 | 0.21013 |
| 20000 | extended | 0.34689 | 0.35095 | 0.35964 | 0.37413 |
| 30000 | extended | 0.51089 | 0.51495 | 0.52364 | 0.53813 |
| 40000 | extended | 0.67489 | 0.67895 | 0.68764 | 0.70213 |
| 50000 | extended | 0.83889 | 0.84295 | 0.85164 | 0.86613 |

All 51 routing scenarios passed. The shortest 50-task combination was omitted. Of 23 standard cases, one met its cost target, nine were above target and 13 reached elevated warning. Of 28 extended cases, 16 met target, eight were above target and four reached elevated warning. No simulated case crossed its proposed ceiling. Shadow checks neither reserve spending nor cancel work.

### What two additional rounds could cost

The 16 completed density runs supply the historical inputs. Only the four rows below still had disputes. Repeat their final two-agent round twice, use the longer duration in each parallel pair and retain subsequent work. The other 12 are unchanged. Reprice all reported cached inputs at standard rates for the cold scenario. The four original failures cannot be projected. These estimates do not predict new SOL decisions or Luna scheduling.

| Tokens | Tasks | Original seconds | Projected seconds | Original USD | Projected USD | No-cache USD |
|---:|---:|---:|---:|---:|---:|---:|
| 10000 | 25 | 53.627 | 57.467 | 0.1483 | 0.1672 | 0.2429 |
| 20000 | 25 | 53.048 | 57.354 | 0.2521 | 0.2870 | 0.4335 |
| 30000 | 25 | 67.629 | 70.687 | 0.3316 | 0.3737 | 0.6200 |
| 50000 | 50 | 113.058 | 144.702 | 0.6942 | 0.8009 | 1.1130 |

Mean elapsed time would move from 37.71 to 40.39 seconds. Estimated mean cost would move from $0.2405 to $0.2532, or $0.3258 without cache reuse. The largest case would exceed $1 without cache reuse. A fully recovered 175 additional commitments with the original completed outcomes unchanged would imply 423/440 recall (96.14%). This is arithmetic sensitivity only. The extended architecture has no live accuracy estimate.
