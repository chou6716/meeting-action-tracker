# Meeting Action Tracker

**Approved project brief.** Build a web app that helps a meeting organizer turn notes into an action list they trust enough to share. Start with one screen and one extractor. Use the same product to learn evaluation, debugging, operation, and eventually multi-agent design.

## The first user journey

Paste notes → extract commitments → inspect the evidence → edit or remove tasks → copy the reviewed list. Each task has a description, owner, due date, and supporting passage. Preserve dates as written and leave unknown fields empty. When the action list is empty, display “No action items found.” For each unresolved proposal, show its source passage and a focused question, even when the meeting also contains confirmed tasks. Keep the notes available if extraction fails.

## Walkthrough

Build on the learner’s data science experience by following one labeled example through the application. At the first model call, step through request construction, model response, validation, and display. Change how the extractor handles a missing owner and verify the result with an eval. Later, implement the reviewer handoff and exercise its retry path.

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

## System design

```mermaid
flowchart LR
    UI["Browser: Meeting Tracker and Engineering Lab"] --> API[Python backend]
    API --> O[Router and orchestrator]
    E[Eval runner] -->|Saved meeting cases| O
    O <-->|Model calls and responses| M[Model provider]
    O --> V[Validate output]
    V -->|Editable action items| UI
    V -->|Predictions| E
    E --> G[GitHub Actions summary]
    O --> T[Trace recorder]
    T -->|Live events| UI
    T --> H[Run history]
```

## Orchestration experiment

The router selects the requested workflow. The orchestrator coordinates its steps and handles failures. Both are application code. The three-agent cap applies to the active model roles.

| Design | Flow | Question |
|---|---|---|
| Single agent | One extractor reads the notes. | What quality and review effort can one call deliver? |
| Sequential | One extractor proposes tasks. A reviewer reads the tasks and original notes. | Does review catch more errors than it introduces? |
| Conditional review | Python checks ownership evidence and organizer requirements. A reviewer reads uncertain assignments in context. | How many unsupported assignments reach review, and how many reviewer calls do we save? |
| Parallel | Two extractors independently read the notes. A reviewer reconciles both lists against the source. | Does independent extraction recover missed commitments at an acceptable cost? |

```mermaid
flowchart LR
    N[Original notes] --> A[Extractor A]
    N --> B[Extractor B]
    N --> R[Reviewer]
    A -->|Candidate tasks| R
    B -->|Candidate tasks| R
    R --> V[Validate result]
    V --> U[Organizer review]
```

The live diagram shows the selected model, status, and elapsed time per role. If the reviewer times out, keep the extracted draft, label it **Review incomplete**, and allow a reviewer-only retry. Verify that the trace records the failure and retry and that the organizer receives one final list.

Compare architectures with the same model and cases. Then hold prompts, cases, and architecture fixed while changing one role’s model. Record configuration, prompt version, elapsed time, token usage, and estimated cost per meeting. Use case-level quality and observed correction effort to interpret the results.

### Routing checkpoint

Calculate confidence independently for each matched task field: task description, owner, and deadline. Use the share of two independent extractor predictions that agree on the field value. Three independent extractors can also be compared within the three-agent limit. Match equivalent tasks before comparing fields, normalize equivalent dates and names, and count an explicit unknown value as a vote. A missing task or failed extraction requires review. An unresolved tie also requires human review.

Prioritize precision when matching task descriptions. Compare normalized exact matching against embedding similarity using labeled pairs in `evals/task_pairs.json`. Check action, deliverable, and recipient before merging semantically similar tasks. Leave uncertain matches separate for human review. Measure precision, recall, false merges and missed matches before selecting a similarity threshold.

The hybrid implementation uses OpenAI `text-embedding-3-small`, cosine similarity at or above 0.80, and a matching action signature (approved verb aliases with identical remaining words). Only unambiguous one-to-one candidates are merged. Semantic similarity is recorded separately from extractor agreement. Run `python evals/matching.py` for the seven labeled development pairs. Live results at both 0.75 and 0.80 were 3/3 true matches and 0/4 false matches, compared with 1/3 true matches and 0/4 false matches for exact matching. This is a small development sample; evaluate on new pairs before generalizing.

Require human review of each field whenever evidence is insufficient or agreement is at or below 85%. Automatic acceptance requires sufficient evidence, agreement above 85%, and no mandatory human check. With two or three votes, 85% requires unanimity. Use agreement as the confidence score and evaluate the resulting decisions against labeled examples. Unanimous predictions can still be wrong. The exercise uses simulated votes.

Run `python evals/routing.py` to compare rules on controlled predictions before connecting a reviewer. The same memo exchange appears with two proposed owners so the router must handle both missing and unsupported assignments. Treat the simple evidence rule as a hypothesis. Check for missed errors and unnecessary reviews.

Later, compare the two independent extractors with an optional third agent for review. Only independent extractor votes count toward agreement. When a field requires human review, a reviewer may explain the disagreement and suggest a correction for organizer confirmation. An organizer requirement for human confirmation applies independently of the model outcome. Record field agreement, evidence and routing reasons in the trace. Compare actual reviewer calls, corrections, latency and cost against always reviewing the same meetings.

## Final deliverables

A working web app, a GitHub repository with setup and coding guidance, system and orchestration diagrams, reproducible tests and evals, and a release decision grounded in pilot observations and measured trade-offs. The optional upgrade check comes after that decision.
