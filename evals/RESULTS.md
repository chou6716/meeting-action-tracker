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
