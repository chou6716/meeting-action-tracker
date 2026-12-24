# Targeted debate with a three-round limit (D3B)

The private MVP now caps debate at three rounds to bound time spent on persistent disagreements. Earlier escalation can increase Sol calls. Both extractors can still agree on a wrong owner or omit a task. Keep human approval before export. The paired trial below predates Graph 10K and does not establish the new P95. The previous [Extended Sol + Luna checkpoint](https://github.com/chou6716/meeting-action-tracker/tree/48a907a47c1f91ec8284dea15403603886529e53) remains available.

## Paired development experiment

One live pass over 48 synthetic meetings with 59 reference commitments. All arms used the same GPT-4.1 mini and GPT-4.1 drafts. Changed requests ran live. Identical requests shared responses, including the first three debate rounds. The holdout was excluded. This design does not measure production latency. Costs use project token rates for each arm separately.

| Arm | Matched / cards | Precision | Flagged cards | Recall | Correct task, owner and deadline | Debate calls | Sol / Luna calls | Estimated USD |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Extended Sol + Luna | 58/58 | 100% | 1/58 | 58/59 | 58/59 | 0 | 16 / 3 | 0.2560 |
| D3B up to 3 | 58/59 | 98.31% | 0/59 | 58/59 | 57/59 | 44 | 7 / 6 | 0.2446 |
| D3B up to 5 | 58/60 | 96.67% | 0/60 | 58/59 | 57/59 | 56 | 4 / 6 | 0.2460 |

Each commitment receives at most one match by meaning. Owner and deadline accuracy is reported separately. Review counts final flagged cards before edits. Each arm also produced seven review questions. Four meetings per arm had a question or a flagged card. The sample cannot establish a reduction in total human workload.

## Where debate helped and failed

35 meetings skipped debate. Eight finished in one round, one in two, two in four and one in five. One reached the limit with a remaining dispute. The five-round arm used 162 model calls overall versus 115 for the previous default, excluding embeddings.

- Both caps assigned Omar to a budget question with no confirmed owner and retained two versions of Zoe's filing task. Only the five-round cap duplicated Ivy's volunteer notification.
- Both extractors missed the recording decision. Debate cannot discover work absent from both drafts.
- In a separate controlled test, 12 prepared owner or deadline conflicts received live review. All arms resolved 12/12. Sol alone cost an estimated $0.03698 and either debate cap cost $0.04219.

The integrated five-round route was checked offline against saved responses for the 48 meetings. Raw requests, outputs and credentials stay local. Run `python -m unittest -v test_debate` for provider-independent regression checks.
