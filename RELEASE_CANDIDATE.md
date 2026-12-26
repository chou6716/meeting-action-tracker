# Private MVP release candidate v1.0.0-rc.2

This snapshot freezes the local application, evaluation evidence and business model for release review. It does not authorize a hosted deployment. Use synthetic or approved notes on a trusted computer. Live extraction sends transcripts to OpenAI and incurs charges.

## What to try

1. Follow [setup](RUN.md) and [User Mode](START.md). Try the saved meeting without credentials.
2. Check each commitment against the transcript, including tasks the tracker may have missed. Confirm the owner and deadline before resolving each task.
3. Inspect the preview before sharing. Resolved actions, questions, removed items and unresolved items have separate sections. Removed content is still visible to recipients. Private comments and the transcript stay out of the follow-up.
4. Open the [offline dashboard](evals/uat/Meeting-value.html) in a browser after downloading it, or use the [Excel model](evals/uat/Meeting-value.xlsx). The [weekly formula](evals/uat/FINANCIAL_BASELINE.md) and [human trial](evals/uat/README.md) explain the assumptions.

## Scope and evidence

The intended use is routine, structured meetings with named speakers and explicit commitments. This candidate lowers the recommended maximum from 10,000 to 7,000 input tokens as a precaution. A warning appears above 7,000 and extraction remains available. The 5,000-token routing threshold, model settings and [historical benchmark results](evals/checkpoint-02-tokens/README.md) are unchanged. [Checkpoint 03](evals/CHECKPOINT_03.md) documents the risk of treating suggestions as commitments.

- Earlier live synthetic testing completed 40 meetings. The tracker returned 122 cards and matched 120 of 120 reference tasks. The 233 questions were ungraded. Two meetings lacked complete cost data.
- One tester reviewed ten separate synthetic meetings. Reading alone averaged 871.4 seconds. Assisted review through export averaged 85.6 seconds. The difference was 0.218278 hours per meeting, rounded. Mean API cost was $0.06906 per meeting. Repetition, prior exposure and the different timing endpoints limit generalization. Projected capacity value depends on actual adoption and time reuse.
- Local offline checks passed 186 tests, routing checks, five fixed graph simulations and a packaged browser walkthrough with simulated provider responses. These checks test application behavior. No new paid model evaluation was run for this freeze.

## Reproduce the snapshot

From a clean tracker clone, run `git switch --detach v1.0.0-rc.2` and follow [RUN.md](RUN.md) for dependencies. Run `python -m unittest discover -q`, `python evals/routing.py`, `python tools/build_mvp.py` and `python tools/check_mvp.py` with Playwright Chromium installed. The last command also accepts `--channel msedge` on Windows. The source ZIP excludes the developer interface, credentials, transcripts and raw runs.

Keep this tag fixed. Use a new branch for fixes and a new candidate tag for any revised release.
