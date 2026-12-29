# Meeting Action Tracker

**[Portfolio freeze 01](PORTFOLIO_FREEZE.md)** covers the private local MVP, the 5,000-token warning, evaluation evidence, financial model and [both presentations](presentations/). Hosted deployment is deferred.

**[Checkpoint 03 - Known limitation](evals/CHECKPOINT_03.md#known-limitation)** - The tracker can present suggestions as unflagged tasks. Check every card before sharing. Private MVP usability testing proceeds with the current prompts and architecture. Further investigation is deferred to version 2.0.

**Checkpoint 02** - [Performance by input length](evals/checkpoint-02-tokens/README.md). The app now recommends **5,000 input tokens or fewer**. Longer transcripts trigger a warning and can still be submitted. The historical 10,000-token benchmark remains unchanged.

**Private MVP - User Mode.** Follow [setup](RUN.md) and [the review walkthrough](START.md). The local app opens with a saved example. The [developer lab](RUN.md#developer-lab) runs separately and is excluded from the user package. The historical probes below are separate offline experiments.

After installing requirements and running the vocabulary setup in [RUN.md](RUN.md), use the following local probes. They block outbound requests, substitute scripted provider responses and use a private trace collector. The grid CSV goes under the ignored runs directory.

~~~sh
python probe.py
python tracecheck.py
~~~

[Shadow settings](shadow.py) classify cost and deadline observations only. No real-time budget enforcement, end-to-end cancellation or live validation of extended routing is included. The existing packaged app manifest targets the main checkout. Do not distribute this prototype as a packaged build.

**[Checkpoint 01](CHECKPOINT.md)** · [Portfolio story and presentation outline](CASE_STUDY.md) · [Live stress tests and offline projections](evals/CHECKPOINT_01.md)

The private app uses D3B-3 and dynamic Terra batching. The workload-aware D3B-3/D3B-5 prototype is frozen separately for offline review. In the earlier density stress test, four of 20 synthetic meetings failed. Including those failures reduced recall from 93.58% on completed meetings to 56.36% overall.

Turn meeting notes into editable tasks and unresolved questions. Compare two model outputs, inspect the original quotes and copy only the tasks you mark **Resolved**.

[Setup and tests](RUN.md) · [Current architecture](PROJECT.md#current-system-design) · [Evaluation results](evals/SOL_RECOVERY.md) · [MVP release policy](evals/RELEASE_POLICY.md) · [Resume development](PROGRESS.md)

## Private MVP

**D3B-3 with SOL recovery** uses the original transcript and any surviving draft when one or both extractors time out. SOL also checks unsupported questions. The app marks recovered values as predicted, sends uncertain items to the organizer and stops the affected request if SOL cannot complete recovery. [Inspect the traces](RUN.md#openai-traces) or [compare the two builds](evals/SOL_RECOVERY.md).

## Architecture checkpoints

**D3B with up to three debate rounds and [dynamic Terra batching](RUN.md#terra-context-allowance)** is the live browser default. Terra reviews small requests together. For larger requests the app packs related cards into batches and checks for conflicting decisions before merging. The extractors exchange disputed predictions before conditional Sol and Terra review. The earlier Luna [sequential live benchmark](evals/SEQUENTIAL_MVP.md) informed the private MVP decision. Three rounds matched five-round recall at 97.18% and reduced pooled P95 latency from 14.23 to 11.07 seconds. The pilot accepts a 7.73% review rate against a 5% target.

**Extended Sol + Luna** was the previous default. Sol compares all draft cards when a field needs review. Luna checks supported relationships, including accepted reassignments and deadline corrections. If no field triggers Sol, a low-similarity duplicate can still escape both reviewers.

The [previous hybrid with compound policy v2](https://github.com/chou6716/meeting-action-tracker/tree/85857ee5d592f7e5da968f4dce3e68c6ed7acea8) limits Sol to flagged cards. Both versions keep coordinated work by one owner with shared timing on one card. Separate owners or deadlines produce separate cards.

Across 48 synthetic meetings both achieved 98.3% task precision and 100% recall with six cards requiring confirmation. On 12 controlled cases, the extended version passed 11 and the previous hybrid passed six. See the [evaluation report](evals/CROSS_CARD_STRESS.md) for costs, failure cases and limitations.

## Try it

[Local MVP instructions](START.md) · [Automated builds](https://github.com/chou6716/meeting-action-tracker/actions/workflows/mvp.yml)

Run `python tools/build_mvp.py` to create `runs/build/meeting-action-tracker.zip`. The ZIP includes the application, saved examples and setup instructions. It excludes API credentials, experiment outputs and development datasets.

Start the [local Flask app](RUN.md) to try saved examples or extract action items from custom notes. Live mode sends notes to OpenAI and incurs API charges. Use synthetic notes for experiments.

## How it works

NLTK standardizes spacing and quotation marks once for both extractors. Two parallel requests produce structured drafts. The app restores the original wording of verified passages. Python matches unique normalized task descriptions, then compares the rest using embeddings. In weighted mode, the extractors debate disputed fields and one-sided tasks. A conditional reviewer decides remaining flagged fields and consolidates matching compound decisions. After field review, safe exact duplicates merge locally. Possible parts of one continuous commitment with a common owner and timing go directly to GPT-6.1 Terra. Sol compares all cards on each conditional field review. Supported duplicates, corrections and reassignments can reach Terra directly. Both reviewers see the full transcript. Other compatible pairs need at least 0.35 cosine similarity. Python checks each proposed merge against the source. Compatible duplicates are combined with their source cards preserved. Click (predicted) to see the original votes and quoted passages. Unresolved fields require manual confirmation before resolution.

**Known limitation** — Both models can agree on an incorrect owner. In the development replay, removing field evidence checks reduced flags from 14 to 3 out of 18 fields and left one incorrect assignment unflagged. Check the quoted notes before resolving a task. Reviews live in the browser and edits are lost on reload.
