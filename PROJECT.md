# Meeting Action Tracker

**Approved project brief.** Build a web app that helps a meeting organizer turn notes into an action list they trust enough to share. Use one screen and two parallel extractors for every live request. Use the same product to learn evaluation, debugging, operation, and eventually multi-agent design.

## The first user journey

Paste notes → extract commitments → inspect the evidence → edit or remove tasks → copy the reviewed list. Each task has a description, owner, due date, and supporting passage. Preserve dates as written and leave unknown fields empty. When the action list is empty, display “No action items found.” For each unresolved proposal, show its source passage and a focused question, even when the meeting also contains confirmed tasks. Keep the notes available if extraction fails.

## Walkthrough

Follow one labeled example through the application. At the first model call, step through request construction, model response, validation, and display. Change how the extractor handles a missing owner and verify the result with an eval. Later, implement the reviewer handoff and exercise its retry path.

Each lesson starts with a short example we work through together. You then complete a related task independently and explain how you checked it. Use a GitHub issue, branch, and pull request for each increment. The first local release is complete after lesson 4.

| Lesson | What we build together | Your independent checkpoint |
|---|---|---|
| 1. Specify the behavior | Open the first GitHub issue. Agree on what counts as a commitment and record the expected output for a short meeting. Build up to six synthetic development cases and set aside a few separate cases before prompt tuning. | Write one case and explain which words justify each expected field. |
| 2. Build the screen | Create a browser interface with sample results. Include review, edit, remove, copy, and an empty state. | Correct an assignment and verify that the copied list reflects your edit. |
| 3. Connect one model | Add a Python backend, one provider, structured extraction, and validation. Keep the API key on the server. Start the Engineering Lab with a model selector for the extractor. | Run unfamiliar notes through the app and check the result against the source. |
| 4. Observe, evaluate, and release locally | Stream events to the Lab and save traces. Run evals through the app’s extraction code. Run deterministic checks and a browser workflow test on pull requests. Add a manually triggered model eval with a GitHub Actions summary. Write AGENTS.md for coding-assistant guidance and RUN.md for setup and operation. | Start the app from a fresh clone, diagnose one incorrect result from its trace, and verify the fix. |
| 5. Pilot privately | Deploy for one or two testers. Agree on approved or synthetic notes, trace retention, and a spend limit. Observe a comparable manual and app-assisted review. | Record review time, corrections, and errors left in the copied list. Take one observed issue through reproduction, a regression case, a fix, and verification. |
| 6. Compare architectures | Introduce the two-agent workflow and then parallel extraction. Select a model for each active role. Simulate a reviewer timeout and implement partial recovery. | Compare the workflows and write a short decision record explaining which version you would ship. |
| Stretch. Check an upgrade | Add a GitHub Actions comparison between the chosen release and a candidate model or prompt. Agree on blocking regressions before running the comparison. | Read the case-level improvements and regressions, inspect the relevant traces, and defend a release decision even if the aggregate pass count is unchanged. |

## Evaluation and evidence

Score confirmed tasks against `expected_actions` and unresolved passages against `expected_review_items` independently. Each review item pairs a verbatim passage with a question for the organizer. Either list can be empty.

The six development cases cover a clear commitment, a suggestion-only meeting, a missing owner, a missing date, multiple tasks including an ambiguous follow-up, and a reassignment. Decide how to handle the ambiguous follow-up in lesson 1.

> Maya: I’ll send the budget Friday.  
> Leo: I’ll take that one.  
> Maya: Thanks, Leo.

For the reassignment case, expect exactly one task to send the budget, owned by Leo and due Friday. Show the exchange so the organizer can verify both the deadline and the handoff.

Score the agent output before human edits. Check for missed or invented tasks, incorrect owners and dates, and unsupported evidence. Allow equivalent task wording. Keep expected results in `evals/cases.json`. Use the held-out examples for a separate release check and report the limits of a small sample.

In **Engineering Lab**, watch each node start, complete, or fail in real time. Select a completed node to inspect its output. Save events under `runs/<run-id>/trace.jsonl`. Each eval result identifies the case and run so you can move from a failed check to the step that introduced it. Use synthetic examples for shared GitHub reports.

## Current system design

The browser defaults to GPT-6.2 Sol for conditional review. Choose Off to run only the two extractors. API callers opt in through `review_model`. An extractor failure or invalid review question can still fail the meeting. Individual task errors are recoverable. In the current implementation, validation errors flag all fields on the affected card for Agent 3 when enabled.

### Action routing

Every extracted action enters task matching. Validation records issues and restores original wording without routing any action directly to human review or Agent 3. Unresolved issues travel with the action and prevent automatic acceptance even when both extractors agree. A missing task description counts as unmatched if it cannot be compared. The [paired evaluation](evals/ROUTING_TRIAL.md) compares this default with the previous implementation.

```mermaid
flowchart TD
    T[Original transcript] --> N[NLTK whitespace and quote normalization]
    N --> A[Extractor A]
    N --> B[Extractor B]
    A --> R[Validate and restore original evidence]
    B --> R
    T -. Original wording .-> R
    R --> Y{Unique exact match?}
    Y -->|Yes| F[Field agreement]
    Y -->|No| E[Embedding similarity]
    E -->|At least 0.85| W[Weighted check at least 0.80]
    W -->|Unique eligible pair| F
    W -->|Rejected or ambiguous| Q
    E -->|Unmatched| Q[Collect flagged fields]
    F -->|Below 75% or unresolved issue| Q
    F -->|At least 75% and no issues| D[Draft]
    Q -->|Enabled| S[Agent 3 reviews flagged fields]
    S --> V{Validated determination?}
    V -->|Yes| P[Mark field predicted]
    P --> D
    Q -->|Disabled| H[Require human confirmation]
    V -->|No or unavailable| H
    H --> D
    D --> C{At least two cards?}
    C -->|No| O[Organizer reviews and resolves tasks]
    C -->|Yes| L{Safe exact duplicate?}
    L -->|Yes| K[Combine cards and preserve sources]
    L -->|No| M{Compatible metadata?}
    M -->|No| O
    M -->|Yes| N2{Duplicate cosine at least 0.75?}
    N2 -->|No| O
    N2 -->|Yes| U[Luna reviews candidates]
    U -->|Distinct| O
    U -->|Validated merge| K
    U -->|Uncertain or unavailable| B2[Keep cards and require review]
    N2 -->|Embedding failure| B2
    K --> O
    B2 --> O
```

NLTK prepares one shared input for both extractors. It standardizes typographic quotes and spacing while preserving speaker turns, case, dates and negation. Each verified quote, deadline and review passage maps back to its original wording. spaCy is an offline comparison only. See [normalization results](evals/NORMALIZATION.md).

The reviewer gets the original transcript and flagged items. It can change only requested fields. The app verifies quotes and checks owner and deadline values against those quotes. A quote alone cannot prove a commitment. Reviewer judgments never count as independent votes. The organizer can expand a prediction, edit it, or remove the task. Unresolved fields require confirmation. The mandatory override requires confirmation on every card, even after successful predictions.

### Option B experiment

The app defaults to weighted matching alongside the embedding-only baseline. Both modes use the 0.85 cosine floor and final duplicate check. Exact pairs still bypass embeddings. The weighted mode additionally requires a score of at least 0.80 before checking uniqueness. Task similarity has weight 50, owner 20, deadline 15 and recipient 15. Known metadata contributes one for agreement or zero for disagreement. Omit a field if either prediction is unknown and divide by the sum of available weights. Recipient is matching metadata only. All unmatched records still reach the existing reviewer or manual fallback. See [paired results](evals/WEIGHTED.md).

### Local Jaccard alternative

After field review, compare each pair of normalized task descriptions. Remove matching owner prefixes and date suffixes, case-fold and tokenize into sets of unique words. Jaccard similarity is the intersection size divided by the union size. Empty sets score zero. Flag pairs scoring at least 0.85 before rounding. The earlier embedding and weighted matching thresholds remain unchanged.

Merge groups only if every pair qualifies, all share a verified source, owners are known and equal, deadlines agree and recipient metadata is compatible. Different numbers or common negations and unresolved task or owner checks block automatic merging. Preserve both original cards, mandatory confirmation and pending deadline checks. Conflicting candidates stay visible for human review. See [offline comparison](evals/JACCARD.md).

### Default duplicate screening

After field review, safe exact duplicates can merge locally. Other candidates need a known matching owner, equal deadlines (including two unknowns) and no conflicting known recipients. Embed these pairs in one batch. A score of at least 0.75 qualifies a pair for conditional Luna review. Shared evidence or dates alone cannot trigger it. Python validates group membership, metadata and verbatim supporting quotes. Preserve pending fields and mandatory confirmation. See [the paired comparison](evals/LUNA.md).

### Routing checkpoint

Calculate confidence independently for each matched task field: task description, owner, and deadline. Use the share of two independent extractor predictions that agree on the field value. Three independent extractors can also be compared within the three-agent limit. Match equivalent tasks before comparing fields, normalize equivalent dates and names, and count an explicit unknown value as a vote. A missing task or failed extraction requires review. An unresolved tie also requires human review.

Prioritize precision when matching task descriptions. Compare normalized exact matching against embedding similarity using labeled pairs in `evals/task_pairs.json`. Inspect false merges for differences in action, deliverable, or recipient during evaluation. Leave uncertain matches separate for human review. Measure precision, recall, false merges and missed matches before selecting a similarity threshold.

Reserve unique normalized exact pairs first. Send those pairs directly to field agreement. Embed and compare the remaining tasks using OpenAI `text-embedding-3-small`. Among these remaining tasks, only unique one-to-one candidates with cosine similarity >= 0.85 merge. The task field receives 100% agreement for a semantic match, regardless of its similarity score. Owner and deadline votes are compared separately. Run `python evals/matching.py` for the seven development pairs. The earlier 0.80 run found 3 true matches and 1 false match (final versus draft budget), giving 75% precision and 100% recall on this small sample.

Flag a field when agreement is below 75% or mandatory review is enabled. Two unknown votes count as agreement and leave the field blank. Unanimous errors can pass. Unmatched tasks are flagged.

Run `python evals/routing.py` to check agreement and mandatory review.

## Final deliverables

A working web app, a GitHub repository with setup and coding guidance, system and orchestration diagrams, reproducible tests and evals, and a release decision grounded in pilot observations and measured trade-offs. The optional upgrade check comes after that decision.
