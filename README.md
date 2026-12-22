# Meeting Action Tracker

Turn meeting notes into editable tasks and unresolved questions. Compare two model outputs, inspect the original quotes and copy only the tasks you mark **Resolved**.

[Setup and tests](RUN.md) · [Current architecture](PROJECT.md#current-system-design) · [Evaluation results](evals/LUNA.md) · [Resume development](PROGRESS.md)

## Try it

Open `index.html` for the offline examples. For custom notes, start the [local Flask app](RUN.md), choose both models in Engineering Lab and select **Extract action items**. Live mode sends notes to OpenAI and incurs API charges. Use synthetic notes for experiments.

## How it works

NLTK standardizes spacing and quotation marks once for both extractors. Two parallel requests produce structured drafts. The app restores the original wording of verified passages. Python matches unique normalized task descriptions, then compares the rest using embeddings. A conditional reviewer decides flagged fields and consolidates matching compound decisions. After field review, safe exact duplicates merge locally. Possible parts of one continuous commitment with a common owner and timing go directly to GPT-6 Luna. Both reviewers see the full transcript. Other compatible pairs need at least 0.75 cosine similarity. Python checks each proposed merge against the source. Compatible duplicates are combined with their source cards preserved. Click (predicted) to see the original votes and quoted passages. Unresolved fields require manual confirmation before resolution.

**Known limitation** — Both models can agree on an incorrect owner. In the development replay, removing field evidence checks reduced flags from 14 to 3 out of 18 fields and left one incorrect assignment unflagged. Check the quoted notes before resolving a task. Reviews live in the browser and edits are lost on reload.
