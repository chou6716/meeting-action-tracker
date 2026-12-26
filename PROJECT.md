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

## Task granularity policy v2

Keep a single continuous commitment from one owner on one card, including unrelated actions, audiences and objects. Preserve every action. Split different deadlines, different owners and independently expressed commitments. Deduplicate repeated wording separately.

Both extractors and the reviewers share the policy in commitments.py. Sol can give split tasks the same complete description in one batch. Terra can join complementary cards supported by one coordinated sentence even below the duplicate similarity cutoff. This can increase reviewer calls. The ordinary duplicate cutoff remains 0.35. The organizer can inspect the source cards.

The development suite now has 48 meetings and 59 expected commitments. Six references changed and six contrast cases were added. Score a compound task only when every required action is preserved. Earlier reports used the old references. Rescore before comparing across reference versions.

## Current system design

See [Checkpoint 01](CHECKPOINT.md) for the separate workload-routing proposal, trace experiments, benchmark versions and constraints.

The private MVP uses [D3B-3 with SOL recovery](evals/SOL_RECOVERY.md) and [dynamic Terra batching](RUN.md#terra-context-allowance). The optional field reviewer and duplicate reviewer can be selected independently. Timeout recovery and unsupported question repair always use GPT-6.2 SOL. When both jobs involve SOL, ordinary field review and question repair share one request.

If either extractor times out, SOL rereads the original transcript with any surviving draft, checks omissions and returns a corrected list. This path skips pair matching and debate. The app verifies source passages, marks predictions and routes uncertain fields to human confirmation. If SOL cannot determine a question, the unverified draft appears separately for manual inspection. A technical failure of SOL recovery or adjudication stops the current request with a system error. Other extractor failures such as authentication errors still stop extraction.

### Targeted debate

Each round uses two parallel calls to the selected extractors. Only tied fields and unmatched tasks enter debate. Each model sees both initial proposals, the original transcript, locked task names and the prior round of votes for remaining disputes. The app verifies source quotes and field presence. Two valid keep votes must agree on disputed fields. Two drop votes can remove only a one-sided task. Original votes remain available in review details.

Stop on consensus, an unavailable debate call or the three-round cap. Unresolved flags continue to Sol when enabled. Mandatory confirmation still applies to retained cards. A shared omission cannot trigger debate.

### Action routing

Every extracted action enters task matching. Validation records issues and restores original wording without routing any action directly to human review or Agent 3. Unresolved issues travel with the action and prevent automatic acceptance even when both extractors agree. A missing task description counts as unmatched if it cannot be compared. The [paired evaluation](evals/ROUTING_TRIAL.md) compares this default with the previous implementation.

```mermaid
flowchart TD
    T[Original meeting transcript] --> N[NLTK normalization]
    N --> A[Extractor A · GPT-4.1 mini]
    N --> B[Extractor B · GPT-4.1]
    A --> ST{Extractor outcome}
    B --> ST
    ST -->|Both returned| V[Validate fields and restore original quotes]
    ST -->|Timeout| SR[SOL reads original notes and any surviving draft]
    ST -->|Other failure| ERR[Stop request and keep notes for retry]
    SR --> SV[Validate recovered predictions and flag uncertain fields]
    SV --> D
    SR -->|Technical failure| ERR
    V -->|Valid questions| O
    V -->|Unsupported questions| QR[SOL verifies questions against the transcript]
    SR -->|Question jobs in recovery| QC{Repair supported?}
    QR --> QC
    QC -->|Yes| PQ[Label predicted question]
    QC -->|No| HQ[Show unverified draft for human review]
    HQ --> O
    PQ --> O
    QR -->|Technical failure| ERR
    S -->|SOL technical failure| ERR
    V --> E{Unique exact task match?}
    E -->|Yes| F[Compare task, owner and deadline votes]
    E -->|No| W{Unique pair with cosine ≥ 0.85 and weighted score ≥ 0.80?}
    W -->|Yes| F
    W -->|No| Q[Flag unmatched fields]
    F --> G[Flag agreement below 75% and validation issues]
    G --> R[For two missing deadlines, flag only on a regex hit or another issue]
    R --> J[Collect all draft cards and flags]
    Q --> J
    J --> B1{Weighted mode and disputed cards?}
    B1 -->|Yes| B2[Both extractors exchange votes with the full transcript]
    B2 --> B3[Lock validated consensus and remove agreed one-sided drops]
    B3 --> B4{Still disputed and under three rounds?}
    B4 -->|Yes| B2
    B4 -->|No| Y
    B2 -->|Provider failure| Y
    B1 -->|No| Y{Any flagged fields and reviewer enabled?}
    Y -->|Yes| S[Sol decides flagged fields and compares all cards]
    T -. Full transcript .-> S
    S --> P[Validate predictions and links, consolidate shared compound decisions]
    P --> D[Carry forward unresolved fields for human confirmation]
    Y -->|No| D
    D --> C{Multiple cards?}
    C -->|No| O[Organizer inspects, edits and resolves cards]
    C -->|Yes| L{Safe exact duplicate?}
    L -->|Yes| K[Merge locally and retain source cards]
    K --> O
    L -->|No| X{Compound candidate or supported Sol link?}
    X -->|Yes| GB{Fits 35% of Terra context including output reserve?}
    X -->|No| M{Compatible owner, deadline and recipient?}
    M -->|No| O
    M -->|Yes| Z{Cosine ≥ 0.35?}
    Z -->|Yes| GB
    GB -->|Yes| U[One Terra request]
    GB -->|No| GP[Pack components and split oversized graphs with shared card IDs]
    GP --> GL[Terra reviews each batch with the full transcript]
    GP -->|Pair cannot fit| H
    GL --> GR[Reconcile overlaps and recheck conflicts that fit]
    GR -->|Unresolved or failed| H
    GR -->|Validated groups| I
    T -. Full transcript .-> GL
    Z -->|No| O
    Z -->|Embedding failure| H[Keep cards for human confirmation]
    T -. Full transcript .-> U
    U --> I{Validate decision against source}
    I -->|Distinct| O
    I -->|Duplicate or compound| M2[Merge or join actions and preserve sources]
    I -->|Same successor confirmed by both reviewers| M3[Keep active card and prior history]
    I -->|Uncertain or invalid| H
    U -->|Unavailable| H
    M2 --> O
    M3 --> O
    H --> O
```

NLTK prepares one shared input for both extractors. It standardizes typographic quotes and spacing while preserving speaker turns, case, dates and negation. Each verified quote, deadline and review passage maps back to its original wording. When both deadlines are missing, scan verified task evidence with regex. A hit goes directly to the conditional field reviewer. On a miss, leave the deadline blank unless another review rule applies. NLTK still handles transcript normalization. See [normalization results](evals/NORMALIZATION.md).

ASAP and "as soon as possible" count as deadlines when they apply to a commitment. Show them as "ASAP (unknown referenced date)" and "As soon as possible (unknown referenced date)" on the card and in the copied list. Preserve relative windows verbatim. For a standalone window such as "within five business days", show "Within five business days (unknown referenced date)" on the card and in the copied list. Keep that clarification out of the evidence, model votes and stored deadline.

The reviewer makes the final automated decision for each requested field. Whenever a field triggers the reviewer, it sees the full original transcript and every draft card. Cards without requested fields are context for comparing commitments. The reviewer can identify duplicates, accepted reassignments and explicit corrections anywhere in the meeting. Extractor votes and scores stay in the audit details. A validated decision can override both extractors and survives duplicate selection. Explicit event-relative timing can be determined without a calendar date. The app verifies quotes and checks owner and deadline values against those quotes. A quote alone cannot prove a commitment. Reviewer judgments never count as independent votes. The organizer can expand a prediction, edit it, or remove the task. Unresolved fields require confirmation. The mandatory override requires confirmation on every card, even after successful predictions.

### Option B experiment

The app defaults to weighted matching alongside the embedding-only baseline. Both modes use the 0.85 cosine floor and final duplicate check. Exact pairs still bypass embeddings. The weighted mode additionally requires a score of at least 0.80 before checking uniqueness. Task similarity has weight 50, owner 20, deadline 15 and recipient 15. Known metadata contributes one for agreement or zero for disagreement. Omit a field if either prediction is unknown and divide by the sum of available weights. Recipient is matching metadata only. Unresolved cards continue to conditional field review or manual confirmation. See [paired results](evals/WEIGHTED.md).

### Local Jaccard alternative

After field review, compare each pair of normalized task descriptions. Remove matching owner prefixes and date suffixes, case-fold and tokenize into sets of unique words. Jaccard similarity is the intersection size divided by the union size. Empty sets score zero. Flag pairs scoring at least 0.85 before rounding. The earlier embedding and weighted matching thresholds remain unchanged.

Merge groups only if every pair qualifies, all share a verified source, owners are known and equal, deadlines agree and recipient metadata is compatible. Different numbers or common negations and unresolved task or owner checks block automatic merging. Preserve both original cards, mandatory confirmation and pending deadline checks. Conflicting candidates stay visible for human review. See [offline comparison](evals/JACCARD.md).

### Default duplicate screening

After field review, safe exact duplicates can merge locally. Source-backed reviewer links and compound candidates go directly to the hybrid reviewer. Terra receives the full original transcript and candidate cards. A replacement requires both reviewers to select the same active card and evidence covering both. The previous card remains in the history. Failed validation retains both cards for confirmation. Remaining candidates need a known matching owner, equal deadlines (including two unknowns) and no conflicting known recipients. Embed these pairs in one batch. A score of at least 0.35 qualifies a pair for conditional Terra review. Shared evidence or dates alone cannot trigger it. Python validates group membership, metadata and verbatim supporting quotes. Preserve pending fields and mandatory confirmation. See [the paired comparison](evals/LUNA.md).

### Routing checkpoint

Calculate confidence independently for each matched task field: task description, owner, and deadline. Use the share of two independent extractor predictions that agree on the field value. Three independent extractors can also be compared within the three-agent limit. Match equivalent tasks before comparing fields, normalize equivalent dates and names, and report completeness separately from agreement. A missing task or failed extraction requires review. An unresolved tie also requires human review.

Prioritize precision when matching task descriptions. Compare normalized exact matching against embedding similarity using labeled pairs in `evals/task_pairs.json`. Inspect false merges for differences in action, deliverable, or recipient during evaluation. Leave uncertain matches separate for human review. Measure precision, recall, false merges and missed matches before selecting a similarity threshold.

Reserve unique normalized exact pairs first. Send those pairs directly to field agreement. Embed and compare the remaining tasks using OpenAI `text-embedding-3-small`. Among these remaining tasks, only unique one-to-one candidates with cosine similarity >= 0.85 merge. The task field receives 100% agreement for a semantic match, regardless of its similarity score. Owner and deadline votes are compared separately. Run `python evals/matching.py` for the seven development pairs. The earlier 0.80 run found 3 true matches and 1 false match (final versus draft budget), giving 75% precision and 100% recall on this small sample.

Flag a field when agreement is below 75% or mandatory review is enabled. Two unknown votes produce N/A agreement and zero completeness. For a matched task with two missing deadlines, verify a possible omission only when a timing cue appears in the verified evidence or immediately after a unique excerpt. A cue never populates a deadline. Unresolved flagged dates need confirmation. Unanimous errors can pass. Unmatched tasks are flagged.

Run `python evals/routing.py` to check agreement and mandatory review.

## Final deliverables

A working web app, a GitHub repository with setup and coding guidance, system and orchestration diagrams, reproducible tests and evals, and a release decision grounded in pilot observations and measured trade-offs. The optional upgrade check comes after that decision.

## Product usability after the engineering MVP

Start this phase after the private MVP release decision. The MVP retains its existing Copy resolved list feature.

1. Build a portable meeting summary from the reviewed cards. Show resolved actions with owners and deadlines. Keep pending items and open questions separate so readers can see what still needs a decision.
2. Start with formatted copy. Use pilot feedback to prioritize PDF, Excel and a copyable email draft. Generate each format from the same reviewed data without additional model calls or changes to extraction, recovery or review routing.
3. Test with a meeting organizer. Have them correct an owner, remove a task and leave a question open. Check that the take-away summary preserves the correction, lists the removed task separately under Removed items and keeps the question open. Measure time to prepare a shareable list and any edits needed after export separately from model precision and recall.

## Advanced learning track

### Sharing transcript context across agents

Optional design exercise for the advanced track. Keep it separate from MVP release requirements and the product usability phase.

**Design question** — When four model roles read the same 20,000-token meeting, which work can they share?

1. Trace a transcript through both extractors, debate, SOL and Terra. Distinguish shared source text from model-specific key and value (KV) states. Explain why a transcript ID alone cannot give different models a shared prompt cache.
2. Inspect the prompt order in `debate.py` and cached-token accounting in `evals/repeat.py`. Predict which prefixes can match between rounds. Compare predictions with reported cached tokens, cost and latency on synthetic development meetings.
3. Compare the current multi-model design with agents using one model and a stable prefix. Check for shared mistakes, including commitments both extractors miss. Explore shared retrieval for SOL and Terra using a late ownership transfer as a test of missing context.
4. Sketch how the Batch API could group independent offline requests. Match outputs by request ID before starting dependent rounds. Measure interactive latency separately.

**Checkpoint** — Draw both designs and recommend which work to reuse. Support the decision with cost per meeting, latency, precision, recall and human review rate. Distinguish observed savings from theoretical estimates.
