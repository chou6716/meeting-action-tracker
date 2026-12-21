# Meeting Action Tracker

Turn meeting notes into editable tasks and unresolved questions. Compare two model outputs, inspect the original quotes and copy only the tasks you mark **Resolved**.

[Setup and tests](RUN.md) · [Current architecture](PROJECT.md#current-system-design) · [Evaluation results](evals/RESULTS.md) · [Resume development](PROGRESS.md)

## Try it

Open `index.html` for the offline examples. For custom notes, start the [local Flask app](RUN.md), choose both models in Engineering Lab and select **Extract action items**. Live mode sends notes to OpenAI and incurs API charges. Use synthetic notes for experiments.

## How it works

Two parallel requests produce structured drafts. Python matches unique normalized task descriptions, then compares the rest using embeddings. The screen shows field votes and questions before the organizer decides what to share.

**Known limitation** — Both models can agree on an incorrect owner. In the development replay, removing field evidence checks reduced flags from 14 to 3 out of 18 fields and left one incorrect assignment unflagged. Check the quoted notes before resolving a task. Reviews live in the browser and edits are lost on reload.
