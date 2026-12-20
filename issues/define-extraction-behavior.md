# Extract meeting commitments and surface unresolved decisions

As a meeting organizer, I want a list of agreed follow-ups and the passages that still need a decision, so I can verify both before sharing the list.

## Acceptance criteria

- Return each distinct follow-up with its task, owner, deadline, and supporting words from the notes. Leave unknown owners and deadlines empty. Preserve relative deadlines as spoken.
- Apply handoffs to the correct deliverable. In the agenda example, Nina gets the agenda to Omar by Wednesday afternoon and Omar sends it to the client by Thursday.
- Include agreed collective follow-ups even when no individual owns them. Omit completed work and declined suggestions.
- For each unresolved proposal, provide its exact passage and a focused question. Confirmed tasks and review items are evaluated independently.
- When the group explicitly calls for a decision, capture making that decision as a task. In the recording example, capture both circulating the minutes and deciding whether to publish. Keep the publication question open.

## How to verify

Run the extractor on the transcript alone for each example in `evals/cases.json`. Compare the meaning, ownership, deadline, and evidence of each action with the reference. Check review passages and questions separately. Report missing or extra items even when the counts match.
