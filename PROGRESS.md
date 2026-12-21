# Development handoff

The local web app and two-extractor workflow are implemented. Start with [setup](RUN.md), [the architecture](PROJECT.md#current-system-design) and [the comparison](evals/RESULTS.md). Earlier lessons in the project plan describe the build sequence. The current app always uses two extractors in live mode.

## Decisions to preserve

- Exact pairs skip embeddings. Remaining pairs need unique matching and cosine similarity of at least 0.80. There is no verb dictionary.
- The app verifies that quoted text exists in the transcript. It no longer checks whether that text supports each field. Agreement above 85% passes unless mandatory review is enabled. Two unknown votes count as agreement. The threshold discussion is deferred.
- A semantic match counts as full task agreement. This assumption and unanimous ownership errors remain open risks. Review flags are advisory. The organizer resolves tasks individually.

## Repeated development evaluation

Five repetitions of six meetings are complete. Read [the repeated evaluation](evals/RESULTS.md#five-repetitions-per-meeting). All four validation failures had successful provider HTTP responses. The runner now records the model and safe validation reason on future runs. Exact causes for the original failures remain unknown.

## Resume in a new Codex chat

> Read AGENTS.md, PROGRESS.md and evals/RESULTS.md. Run the offline tests. Walk me through the validation failures and how to reproduce them with the new diagnostics before changing any rules. Keep the holdout reserved.
