# Deadline verification after two blank extractor votes

> Historical development experiment. The settings and recommendations below refer to the trial. See the [current MVP architecture](../PROJECT.md#current-system-design).

## Full development run

One live pass through Flask on 42 synthetic meetings, with weighted matching, Sol and Luna. Comparisons without the extra check and with regex alone reused identical provider requests. All three policies produced identical results. Sol remained available for other fields in this full run. No holdout or trace export.

Manual task matching credited each reference once. All 56 commitments appeared among 61 cards (91.80% task precision, 100% recall). All 46 dated references had matching deadlines after normalizing leading by/on. All ten undated references stayed blank, with four still pending deadline confirmation. Five extra cards are excluded from reference-level deadline accuracy.

Only six matched tasks reached the double-blank check. None triggered verification. All policies required 24 Sol calls and nine cards needing confirmation. The live cascade averaged 5.63 seconds per meeting (median 5.34 seconds, four workers, model preloaded). The six local checks totaled 230 ms. Transformer startup took 3.48 seconds. Estimated cost was $0.23092. Replayed wall times cannot establish live latency differences.

## Controlled omissions

Two fixed blank deadline votes per example isolated routing and recovery. Sol verification ran live once per unique request. The 18 positives include ASAP and two event-relative phrases. Six controls have no deadline. Blank controls count as correct even when pending human review. Missing dates on positives count as misses.

| Policy | Correct dates / 18 | Correct controls / 6 | Review cards | Sol calls | Estimated Sol USD |
|---|---:|---:|---:|---:|---:|
| Accept blank | 0 | 6 | 0 | 0 | 0 |
| Regex only | 0 | 6 | 15 | 0 | 0 |
| Regex then en_core_web_trf only | 0 | 6 | 19 | 0 | 0 |
| Regex + Sol | 13 | 6 | 2 | 15 | 0.03203 |
| Regex then en_core_web_trf + Sol | 15 | 6 | 4 | 19 | 0.04019 |

The detector-only runs used the same 24 fixed omissions with the field reviewer disabled and HTTP requests blocked. Regex flagged 14 positives and one control. The cascade flagged 16 positives and three controls (84.21% flag precision, 88.89% recall). Each flag required confirmation. Neither detector assigns a deadline. Warm Flask requests averaged 1.83 ms for regex and 9.30 ms for the cascade with simulated extractors. These figures exclude model startup.

Sol recovered "within five business days" and "before Christmas" via spaCy. It left yesterday's report and the March report blank for review. Both policies flagged ASAP and a past Tuesday, leaving both unresolved. Neither detected "before our next board meeting" or "after the acquisition closes". No false deadline was populated. Sol averaged 2.00 seconds across 19 controlled calls. The project rate table and reported usage give an estimated $0.27111 across both sets, counting shared calls once.

## Current regex-only evaluation

The comparison above is historical. The current app uses regex with conditional Sol review.

Run `python evals/deadline_trial.py --detector-only` for the offline regex check. With OPENAI_API_KEY in the environment, run `python evals/deadline_trial.py --live --output trial_002` for a paid run. Use a new name for each run. Manually match the cards to reference actions and inspect predicted dates for meaning. Raw responses remain under ignored runs.
