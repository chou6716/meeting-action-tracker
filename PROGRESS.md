# Development handoff

**[Portfolio freeze 01](PORTFOLIO_FREEZE.md)** covers the private local MVP, the 5,000-token warning, evaluation evidence, financial model and [both presentations](presentations/). Hosted deployment is deferred.

The local web app and two-extractor workflow are implemented. Start with [setup](RUN.md), [the architecture](PROJECT.md#current-system-design) and [the recovery comparison](evals/SOL_RECOVERY.md). Earlier lessons in the project plan describe the build sequence. The current app always uses two extractors in live mode.

## User Mode

The local app now opens in User Mode. Review starts with all cards pending. People can check evidence, edit, remove and resolve tasks, review questions and export a follow-up. Folder access is opt-in. See [the local workflow](START.md). The consumer server has no lab route. The separate developer process opens directly on loopback without credentials and is excluded from the user ZIP. Prompts, model routing and evaluation thresholds are unchanged.

Offline coverage includes packaged browser checks for the saved sample, simulated provider success and failure, simulated folder storage, meeting file round trips and all three document downloads. These checks measure product behavior only. Checkpoint 03 limitations still apply.

## Independent synthetic UAT

The original local pilot and UAT datasets were retired. The replacement has 50 new routine meetings, with one to five explicit commitments per meeting. Each count has eight automated cases and two human cases. Each 550-token band from 2,000 through 7,500 contains four automated cases and one human case. The dataset and app files were hashed before execution. Keep the ten manual cases out of automated extraction. The two longest manual transcripts use simulated timestamps. Keep all transcripts, answer keys and raw results local.

Live sequential User Mode backend run, 40/40 completed with trace IDs. One-to-one matching by commitment meaning, owner and deadline found 120 of 120 reference tasks on 122 returned cards. T07 had a reported plan outside the reference and T37 had a duplicate. AI review accepted 113 of 122 cards unchanged. Seven matched cards needed edits to remove inferred instructions. Thirty-four meetings needed no card changes. The 233 additional review questions were counted but not graded. Average processing time was 16.74 seconds and median was 11.97 seconds. All 38 complete usage totals fell within their estimates, totaling $2.3533 at project rates. T05 and T34 had incomplete usage. Generation was separate at approximately $0.46.

Synthetic dialogue used authored commitment turns. This measures performance on explicit commitments. [Human review costs and accuracy limits](REVIEW_COSTS.md) documents the first tester observation, hourly cost assumptions and audit method. The [ten manual tests](evals/uat/README.md) are complete. The tester timed reading alone to give the manual approach a favorable baseline. Assisted time included review and export. Apply this distinction to the separate U11 log entry as well. The tester reported new questions worth considering. See the [business value proposal](evals/uat/BUSINESS_VALUE.md) for a separate external sample worksheet. No release decision or model changes were made.

## Current checkpoint

**[Checkpoint 03 - Known limitation](evals/CHECKPOINT_03.md#known-limitation)** - The tracker can present suggestions as unflagged tasks. Check every card before sharing. Private MVP usability testing proceeds with the current prompts and architecture. Further investigation is deferred to version 2.0.

[Token-length regression](evals/checkpoint-02-tokens/README.md) - the current recommendation is 5,000 input tokens. Above that, the app warns and still allows extraction. The previous 10,000-token recommendation remains in historical reports. The 5,000-token routing switch and runtime limits are unchanged.

The selected architecture uses GPT-6.1 Terra for duplicate review at cosine >= 0.35. We chose 0.35 over 0.40 to give Terra a chance to catch borderline duplicates in new meetings. The extra 23 pairs in the replay cost additional review work with no observed gain in duplicate coverage. Passing the threshold sends a compatible pair for review and never authorizes a merge by itself. SOL field review and recovery are unchanged. The frozen RC1 results still describe Luna at 0.75.

On six selected meetings with fixed upstream predictions and fresh duplicate review calls at 0.35, Terra returned six valid plans and left six scored duplicates. Luna returned four valid plans and left 37. Estimated review costs totaled $0.211 and $0.030 respectively. This comparison isolates the duplicate stage. A separate offline replay of 356 scored pairs found 46 reference-matched duplicate pairs at both 0.40 and 0.35, with 184 and 207 candidates respectively. The effect of 0.40 on live Terra decisions remains unmeasured.

[Pre-live benchmark candidate](STRESS_RC1.md) documents the balanced 62-case suite, offline diagnostics and live boundary. [Checkpoint 02](evals/CHECKPOINT_02.md) records the completed Terra regression.

[Checkpoint 01](CHECKPOINT.md) freezes the historical stress baseline, private app and offline workload prototype separately. Resume from the tagged version appropriate to the question. [Interview evidence and LinkedIn draft](CASE_STUDY.md) · [Reviewed results](evals/CHECKPOINT_01.md). No new live validation or public deployment is implied.

After the engineering MVP release decision, begin [product usability](PROJECT.md#product-usability-after-the-engineering-mvp) with a portable summary of reviewed actions and outstanding decisions.

[D3B with a three-round cap](evals/D3B.md) now uses [dynamic Terra batching](RUN.md#terra-context-allowance). Each request targets 35% of the configured window after subtracting a five percentage point margin. Verify cost and quality in a paired experiment before treating this as a validated boundary. [Graph 10K](evals/GRAPH_BATCHING.md) remains the historical byte-based baseline. Review the budget owner and duplicate regressions before further tuning. The previous five-round route reproduced all 48 development results offline. The current cap limits repeated disagreement to six additional model calls. Shared errors can still bypass Sol.

Extended Sol + Luna was the previous architecture. The earlier [compound-policy hybrid](https://github.com/chou6716/meeting-action-tracker/tree/85857ee5d592f7e5da968f4dce3e68c6ed7acea8) remains available for comparison. Read the [paired stress test](evals/CROSS_CARD_STRESS.md) before comparing results. Both versions reproduced their 48 meeting outputs and 12 controlled reviewer outputs during offline verification with saved responses. Raw responses stay local.

In one unresolved case, Bea's two descriptions of checking the figures scored 0.7322. Without a flag elsewhere, neither reviewer ran. The proposed shortcut for identical owner, deadline and evidence has not been implemented. RC1 used 0.75. This experiment lowers the inclusive duplicate-screening threshold to 0.35.

## Decisions to preserve

- Task granularity policy v2 keeps coordinated actions with the same owner and shared or absent deadline together. See PROJECT.md for the six revised and six new development examples. Preserve independent commitments and separate dates.

- Exact pairs skip embeddings. Remaining pairs need unique matching and cosine similarity of at least 0.85. There is no verb dictionary.
- The app verifies that quoted text exists in the transcript. It no longer checks whether that text supports each field. Agreement at or above 75% passes unless mandatory review is enabled. Two unknown votes give N/A agreement. A regex hit in task evidence triggers conditional deadline verification. A miss leaves the deadline blank. Historical references may still trigger unnecessary review. Existing validation and mandatory checks still apply.
- A semantic match counts as full task agreement. This assumption and unanimous ownership errors remain open risks. Validated reviewer decisions override both extractors on requested fields and survive duplicate selection. The organizer can inspect the original votes and edit a predicted value. Unresolved fields require human confirmation. The organizer resolves tasks individually.

## Repeated development evaluation

Five repetitions of six meetings are complete. Read [the repeated evaluation](evals/RESULTS.md#five-repetitions-per-meeting). All four validation failures had successful provider HTTP responses. The runner now records the model and safe validation reason on future runs. Exact causes for the original failures remain unknown.

## Partial recovery

The app keeps valid tasks when another action fails validation. Check the pending card for separate task, evidence and deadline errors. Flagged actions participate in voting and retain their validation errors. Offline regression coverage includes nine valid tasks and one invalid deadline. The live evaluation above predates these changes.

## Conditional reviewer

The reviewer is implemented in reviewer.py. Start with the illustrative Reviewer demo, then inspect the paired live comparison in evals/RESULTS.md. The app defaults to Sol and permits disabling it. The offline tests include mandatory review, invalid corrections, missing fields and timeout fallback.

## Threshold comparison

The earlier configuration used 0.80 with final deduplication enabled. Field agreement remains at 75%. The development replay improved duplicate counts, but 0.75 with reconciliation matched task quality with less review effort on these examples. Keep the holdout reserved.

## Weighted matching trial

Option B was tested in the local Engineering Lab with the 0.80 embedding floor, 75% field agreement, conditional reviewer and final deduplication intact. See evals/WEIGHTED.md. The separate task-pair test improved precision, but the full paired trial tied on task quality.

## Normalization trial

The working app uses NLTK before both extractors and a cosine floor of 0.85. Weighting stays at 0.80 and field agreement at 75%. See [the comparison](evals/NORMALIZATION.md). The stricter threshold did not improve task precision. Investigate duplicate wording and rejected evidence. The [default routing](PROJECT.md#action-routing) sends every extracted action into matching and carries validation issues forward for later review. The [paired trial](evals/ROUTING_TRIAL.md) reduced requested reviewer fields from 74 to 68 with no improvement in final task quality or human review counts.

## Duplicate screening

The live UI sends possible compound actions directly to Terra. When field review runs, Sol compares all cards. Supported links can also reach Terra directly. Both reviewers receive the full transcript. Other compatible non-exact pairs require cosine similarity of at least 0.35. Local Jaccard 0.85 remains available. The [42-meeting comparison](evals/LUNA.md) used fixed upstream predictions and fresh duplicate-stage requests. The holdout remains reserved.

## Review observability

The Prepare results span counts final cards after consolidation. A card with multiple unresolved fields counts once. The four expected categories are mandatory_only, unresolved_only, duplicate_only and both. Specific reasons take precedence over mandatory review. In the five-card exercise the counts are 2, 1, 1 and 1. A separate unclassified count exposes unexplained reviews. Inspect invariant_passed and review_mismatches before relying on the totals. No routing policy changed.

## Next lesson

The private MVP now includes SOL recovery. The [500-meeting comparison](evals/SOL_RECOVERY.md) met the measured aggregate gates for the candidate. The [release policy](evals/RELEASE_POLICY.md) is unchanged. Inspect [recovery traces](RUN.md#openai-traces) and review the local UX before supervised user acceptance testing. Assess time saved, incorrect approvals, overlooked questions and missing commitments. Confirm participants, trace retention and spending limits before deployment.
