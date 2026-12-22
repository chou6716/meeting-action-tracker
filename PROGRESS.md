# Development handoff

The local web app and two-extractor workflow are implemented. Start with [setup](RUN.md), [the architecture](PROJECT.md#current-system-design) and [the comparison](evals/RESULTS.md). Earlier lessons in the project plan describe the build sequence. The current app always uses two extractors in live mode.

## Decisions to preserve

- Exact pairs skip embeddings. Remaining pairs need unique matching and cosine similarity of at least 0.85. There is no verb dictionary.
- The app verifies that quoted text exists in the transcript. It no longer checks whether that text supports each field. Agreement at or above 75% passes unless mandatory review is enabled. Two unknown votes count as agreement.
- A semantic match counts as full task agreement. This assumption and unanimous ownership errors remain open risks. Reviewer predictions are advisory. Unresolved fields require human confirmation. The organizer resolves tasks individually.

## Repeated development evaluation

Five repetitions of six meetings are complete. Read [the repeated evaluation](evals/RESULTS.md#five-repetitions-per-meeting). All four validation failures had successful provider HTTP responses. The runner now records the model and safe validation reason on future runs. Exact causes for the original failures remain unknown.

## Partial recovery

The app keeps valid tasks when another action fails validation. Check the pending card for separate task, evidence and deadline errors. Flagged actions participate in voting and retain their validation errors. Offline regression coverage includes nine valid tasks and one invalid deadline. The live evaluation above predates these changes.

## Conditional reviewer

The reviewer is implemented in reviewer.py. Start with the illustrative Reviewer demo, then inspect the paired live comparison in evals/RESULTS.md. The app defaults to Sol and permits disabling it. The offline tests include mandatory review, invalid corrections, missing fields and timeout fallback.

## Threshold comparison

The earlier configuration used 0.80 with final deduplication enabled. Field agreement remains at 75%. The development replay improved duplicate counts, but 0.75 with reconciliation matched task quality with less review effort on these examples. Keep the holdout reserved.

## Weighted matching trial

Option B was tested in the local Engineering Lab with the 0.80 embedding floor, 75% field agreement, conditional reviewer and final deduplication intact. See evals/WEIGHTED.md. The separate task-pair test improved precision, but the full paired trial tied on task quality.

## Normalization trial

The working app uses NLTK before both extractors and a cosine floor of 0.85. Weighting stays at 0.80 and field agreement at 75%. See [the comparison](evals/NORMALIZATION.md). The stricter threshold did not improve task precision. Investigate duplicate wording and rejected evidence. The [default routing](PROJECT.md#action-routing) sends every extracted action into matching and carries validation issues forward for later review. The [paired trial](evals/ROUTING_TRIAL.md) reduced requested reviewer fields from 74 to 68 with no improvement in final task quality or human review counts.

## Duplicate screening

The live UI defaults to mandatory cosine screening at 0.75 before conditional Luna review of compatible non-exact pairs. Local Jaccard 0.85 remains available. The [42-meeting comparison](evals/LUNA.md) used fixed upstream predictions and fresh duplicate-stage requests. The holdout remains reserved.

## Next lesson

Trace one meeting through matching, field review and duplicate screening. Show which checks passed, which calls were skipped and what needs human confirmation. Keep transcripts and credentials out of diagnostic logs.
