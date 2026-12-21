# Development handoff

The local web app and two-extractor workflow are implemented. Start with [setup](RUN.md), [the architecture](PROJECT.md#current-system-design) and [the comparison](evals/RESULTS.md). Earlier lessons in the project plan describe the build sequence. The current app always uses two extractors in live mode.

## Decisions to preserve

- Exact pairs skip embeddings. Remaining pairs need unique matching and cosine similarity of at least 0.80. There is no verb dictionary.
- The app verifies that quoted text exists in the transcript. It no longer checks whether that text supports each field. Agreement above 85% passes unless mandatory review is enabled. Two unknown votes count as agreement. The threshold discussion is deferred.
- A semantic match counts as full task agreement. This assumption and unanimous ownership errors remain open risks. Review flags are advisory. The organizer resolves tasks individually.

## Proposed next experiment

Build a repeatable runner for the six development meetings. Compare five repetitions per case, recording model choices, prompt version, errors, latency, tokens, cost and corrections. Report variation and duplicate questions. Keep the three holdout cases for release evaluation. Live traces, persistent run history, a third reviewer and deployment remain planned.

## Resume in a new Codex chat

> Read AGENTS.md, PROGRESS.md and evals/RESULTS.md. Run the offline tests and walk me through the next evaluation experiment step by step. Keep the current routing policy fixed.
