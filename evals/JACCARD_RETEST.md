# Paired development retest of Jaccard 0.85

Architecture commit `5379edd`. The development suite now combines six cases in cases.json with 36 in expanded.json. Four previously local examples complete the earlier 18. The other 24 were labeled before inference and cover near-identical deliverables, channels, recipients, handoffs, date changes, paraphrases, cancellations and completed work. The holdout was excluded.

## Method

One fresh live pass per meeting used NLTK, GPT-4.1 mini and GPT-4.1, text-embedding-3-small, cosine 0.85, weighted matching 0.80, agreement 0.75 and conditional GPT-6.2 Sol. Both local cutoffs replayed the identical pre-deduplication cards. There were 23 Sol requests across the 42 meetings. No extra agent was used.

A manual comparison credited each reference commitment at most once per meeting. A combined card received at most one credit. Precision divides distinct recovered commitments by all cards, including pending ones. Recall divides by expected commitments. Review counts are final cards requiring confirmation. Six separate question prompts were excluded in both arms.

| Meetings | Jaccard | Correct / cards | Precision | Recall | Review cards | False merges |
|---|---:|---:|---:|---:|---:|---:|
| Earlier 18 | 0.80 | 24/25 | 96.00% | 24/24 | 5 | 0 |
| Earlier 18 | 0.85 | 24/25 | 96.00% | 24/24 | 5 | 0 |
| New 24 | 0.80 | 31/37 | 83.78% | 31/32 | 14 | 1 |
| New 24 | 0.85 | 32/38 | 84.21% | 32/32 | 10 | 0 |
| All 42 | 0.80 | 55/62 | 88.71% | 55/56 | 19 | 1 |
| All 42 | 0.85 | 56/63 | 88.89% | 56/56 | 15 | 0 |

## Interpretation

The portals pair scored 0.818. The higher cutoff preserved the internal and external postings. The editions and audiences meetings each needed two fewer confirmations. The precision difference rests on one commitment. Repeated live runs may vary.

Task identity alone misses field errors. In accepted-reassignment, both extractors chose Maya and treated Leo as recipient. Leo took over the task. Neither cutoff requested confirmation. At 0.85, 55 of 56 references had a matching task with the expected owner and deadline after normalizing date prefixes. This check does not establish that every recipient or supporting quote is correct.

## Repeat the comparison

Run `python evals/paired.py --live --routing --suite development --repeats 1` for paid fresh predictions. Use the proposed arm's before output, replay independent copies with `jaccard.reconcile` at 0.80 and 0.85, and manually match the new cards to the reference actions. The historical routing arm is unnecessary for scoring and can incur extra requests. Keep raw outputs local.
