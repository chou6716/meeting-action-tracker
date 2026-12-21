# Agreement-only review experiment

Six synthetic [development meetings](cases.json) with six reference tasks. Each live run used GPT-4.1-mini and GPT-4.1 with mandatory review disabled. The three held-out meetings were excluded. Scoring used manual task equivalence, with owners and deadlines assessed separately.

## Controlled replay

We reused the first run's votes and pairing scores. Only the field review policy changed. All six draft tasks and their values stayed the same.

| Metric | With evidence checks | Agreement only |
|---|---:|---:|
| Fields flagged | 14/18 | 3/18 |
| Correct fields flagged, including unknowns | 13 | 3 |
| Wrong owners left unflagged | 0 | 1 |
| Correct fields among those passing | 4/4 | 14/15 |

Both extractors assigned Omar to the budget inquiry. The reference leaves the owner unknown because a group proposal does not establish individual responsibility. Removing the check cleared ten flags on correct values and also cleared the warning on this mistake. No human review time was measured.

## Fresh live comparison

| Metric | First run | Fresh run |
|---|---:|---:|
| Successful requests | 6/6 | 6/6 |
| Task precision | 6/6 | 5/6 |
| Task recall | 6/6 | 5/6 |
| Flagged fields | 14/18 | 9/18 |
| Expected unresolved topics found | 2/2 | 2/2 |
| Questions shown | 5 | 6 |
| Median response time | 1.83 s | 1.55 s |

The fresh run proposed completed work and missed the recording decision. Different model predictions confound this comparison. Only the replay isolates the policy change. One observed owner mistake is too little to estimate general error detection.

## Matching benchmark

The separate [seven-pair test](task_pairs.json) at 0.80 produced three true matches, one false merge and zero misses. The draft and final budget tasks scored 0.843. Run `python evals/matching.py` to repeat this component test. Live scores can vary.

## Five repetitions per meeting

The unchanged agreement-only app ran 30 live requests through Flask using GPT-4.1-mini and GPT-4.1. The six synthetic development meetings ran in the same order for five rounds. No retries or holdout cases. Manual scoring accepted equivalent task wording and counted a failed request as delivering zero tasks. Owner and deadline accuracy were outside this task-level score.

| Meeting | Valid drafts | Expected tasks across attempts | Correct returned | Extra returned |
|---|---:|---:|---:|---:|
| Agenda handoff | 2/5 | 15 | 6 | 0 |
| Unresolved proposal | 5/5 | 0 | 0 | 1 |
| Completed work | 5/5 | 0 | 0 | 2 |
| Declined suggestion | 5/5 | 0 | 0 | 0 |
| Accepted reassignment | 5/5 | 5 | 5 | 0 |
| Minutes and recording | 4/5 | 10 | 8 | 0 |

Task precision was 19/22 (86.4%). Recall among valid drafts was 19/19. Across all attempts the user received 19/30 expected tasks (63.3%). Four validation failures accounted for 11 missing tasks. Both provider requests returned HTTP 200 on each failed meeting. Per-model validation diagnostics were added afterward, so the specific failed rules remain unknown.

The app flagged 27/66 fields. All three extra tasks were flagged. A reviewer would need to remove three tasks and recover four failed meetings. Actual edits and time were not measured. Of 22 questions, nine covered expected topics, nine repeated those topics within a draft and four were additional agenda questions.

Median request time was 1.54 seconds. The 60 extraction and nine embedding calls reported 26,195 tokens. Estimated standard usage cost was $0.0492, excluding discounts or fees. Rates in repeat.py come from the model pages for [GPT-4.1](https://developers.openai.com/api/docs/models/gpt-4.1), [GPT-4.1-mini](https://developers.openai.com/api/docs/models/gpt-4.1-mini) and [embeddings](https://developers.openai.com/api/docs/models/text-embedding-3-small). These are repeated observations of six cases, not 30 different meetings.

## Conditional reviewer pilot

One live round of six synthetic meetings with GPT-4.1-mini and GPT-4.1 at both 0.75 thresholds. Before each review, the runner captured the same draft for comparison. All requests succeeded. Each unmatched or invalid card counted as three fields. Mandatory confirmation was off.

| Metric | Result |
|---|---:|
| Meetings invoking GPT-6.2 Sol | 2/6 |
| Fields requiring confirmation before review | 14 |
| Predictions passing checks | 10 |
| Fields still requiring confirmation | 4 |
| Review call times | 13.83 s and 3.91 s |

The budget inquiry and recording decision still needed owner and date checks. The agenda delivery appeared twice in both drafts. All six expected commitments appeared in seven cards. A prediction passing validation measures coverage, not accuracy. Two separate calls and one small sample cannot establish general reliability. User edits and acceptance rates were not measured.

The original pilot log omitted reviewer pricing. Applying [Sol standard rates](https://developers.openai.com/api/docs/models/gpt-6.2-sol) to its recorded usage, including 30-minute cache writes, gives about $0.0188 extra for Sol and $0.0295 overall. The runner now estimates these costs for new runs. Private run files stay local.
