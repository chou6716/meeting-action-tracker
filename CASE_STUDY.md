# The seven tasks the review screen couldn't show

**Meeting Action Tracker · Portfolio case study**

In one synthetic meeting, the tracker displayed 43 correct actions. It flagged none for review. The meeting contained 50 commitments. If I had checked only the returned list, I would have missed seven tasks.

[See the stress test](evals/CHECKPOINT_01.md) · [Trace the architecture decisions](CHECKPOINT.md) · [Try the saved examples](START.md)

## The product and my role

I built a private web MVP with AI coding assistance. I defined what counts as a commitment, chose which errors mattered, challenged the architecture and decided what to test next. I used Codex to help implement the Python and browser workflows, create tests and analyze runs. I reviewed examples and used the evidence to decide which changes to keep. An organizer can compare a task with its evidence, correct its owner or deadline, resolve it and copy the reviewed list.

The first design question was deceptively simple. If Nina promises to send an agenda and Omar later takes over, who owns it? If Nina also promises to get the draft to Omar a day earlier, that is a separate commitment. I needed examples that captured both decisions before I could evaluate an extractor.

## A 90-second interview answer

> I built a meeting action tracker because a polished summary can still assign work to the wrong person. I started by defining expected commitments, owners and dates. Then I compared two extraction drafts and routed disputed fields to additional review. The application keeps source passages visible so organizers can verify their assignments.
>
> My first important trade-off was how long to let the extractors debate. On 48 synthetic development meetings repeated three times, both the three- and five-round versions recovered 172 of 177 expected actions. Three rounds were faster and less expensive, although more cards needed review. I chose three for the private MVP and recorded the review exception.
>
> A later build reached 99.51% recall on a 500-meeting synthetic comparison. I wanted to know where that result stopped holding. I varied transcript length and commitment count in a separate 20-meeting stress grid. Four runs failed. Recall was 93.58% on completed meetings and 56.36% across the full grid. Most misses came from those failures.
>
> That changed my priorities. I fixed the way the duplicate reviewer budgets context and tested a workload-aware routing proposal offline. I still need live evidence before claiming that longer timeouts or additional debate improve recall.

## Six-slide presentation outline

| Slide | What to show | What to explain |
|---|---|---|
| 1. Who owns the agenda? | One handoff, two deadlines and two correct cards | An evaluation reference must reflect the final decision and any surviving commitments. |
| 2. How the app works | [System diagram](PROJECT.md#current-system-design) and a saved review screen | Distinguish the two extractors, deterministic matching, targeted debate, SOL recovery, Luna duplicate review and the human decision. |
| 3. Why three rounds? | [Paired development experiment](evals/SEQUENTIAL_MVP.md) | Same 97.18% recall. P95 was 11.07 vs 14.23 seconds. Flagged cards were 7.73% vs 3.89%. Explain the accepted trade-off. |
| 4. What the larger test exposed | [500-meeting comparison](evals/SOL_RECOVERY.md) beside the [density grid](evals/CHECKPOINT_01.md) | Different builds and workloads. A 50,000-token meeting with ten tasks succeeded. A 10,000-token meeting with 50 timed out. One observation per cell cannot establish causality. |
| 5. Where the missing commitments went | 440 expected = 248 found + 17 missed on completed meetings + 175 lost to failed runs | Show why traces identify the failing stage while references reveal missing work. Return to the 43-card example. |
| 6. What changed and what remains open | [Three frozen snapshots](CHECKPOINT.md) | Separate the app, the historical baseline and the offline prototype. Explain the 35% context hypothesis, shadow limits and the next paired live check. |

## Demo and follow-up questions

Use saved sample mode. Show an unresolved question, compare a card with its source, edit the owner, resolve that card and copy only the resolved list. Explain that the sample demonstrates interaction. Use the published tables for quantitative claims. Keep hosted trace IDs and real meeting data off slides.

**Why did precision stay high?** Precision divides 248 correct actions by 252 returned cards. Four failed meetings returned no cards, so they contributed no false positives. They still accounted for 175 missed commitments.

**Why did Luna make zero calls?** Some meetings had nothing to reconcile. In one meeting the full transcript alone exceeded the old allowance. Two related cards went to review. The revised scheduler fit both offline. Whether Luna will merge them correctly remains open.

**What did the five-round prototype prove?** It selected the expected route, stopped early on agreement and escalated controlled failures. It did not measure new model accuracy. Four successful stress cases still had a disagreement after round three. For the largest, projected cost was $0.80 under the recorded caching pattern and $1.11 without cache reuse.

**What evidence is still missing?** Repeated long-meeting trials, independent real-world usage, measured correction time and verified cost enforcement. No claim of production readiness, time saved or return on investment follows from synthetic evaluation.

## LinkedIn draft

My meeting action tracker returned 43 correct tasks and flagged none for review. The problem? The meeting contained 50 commitments.

I built this private MVP with AI coding assistance to explore how to turn meeting notes into assignments people can check. The hardest part was learning how to measure what never appeared on screen.

In a 20-meeting synthetic stress test, the app found 248 correct tasks among 252 cards. That is 98.4% precision. But four meetings timed out. Counting all 440 expected commitments, end-to-end recall was only 56.4%.

Those four failures accounted for 175 of the 192 missed tasks. That finding changed what I worked on next. I investigated timeout recovery, duplicate-review capacity and how much additional debate might cost. The new routing policy has passed offline checks. Live validation is still ahead.

My takeaway for anyone evaluating an AI workflow is to keep failed requests in the denominator and check what never made it onto the screen.

[Project, experiments and limitations](https://github.com/chou6716/meeting-action-tracker/blob/checkpoint-01/CHECKPOINT.md)
