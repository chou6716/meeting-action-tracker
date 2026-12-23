# Conditional semantic duplicate review

> Historical development experiment. The settings and recommendations below refer to the trial. See the [current MVP architecture](../PROJECT.md#current-system-design).

## Decision

The app default was local Jaccard at 0.80 during this experiment. The current local default is 0.70. Conditional Luna is the strongest candidate for a larger test. A single successful consolidation of the vendor agreement did not repeat consistently. Both hybrid variants are selectable in Engineering Lab.

## Design

The experiment changes only duplicate handling after field review. Sol remains independently selectable as the field reviewer. Exact normalized descriptions with compatible metadata and a common source merge locally. Other pairs scoring at least 0.80 go to semantic review. Below that cutoff, pairs with compatible known owners, dates and recipients qualify if they share evidence or a known deadline. Remaining compatible pairs use a 0.70 cosine floor. Embedding failure sends eligible pairs to review. The 0.70 value is an experimental choice separate from the extractor matching floor of 0.85.

At most one extra reviewer request per meeting receives the transcript and candidate cards. A merge needs complete, disjoint ID coverage, all pairwise links, matching owners and dates, compatible recipients and a source passage overlapping evidence for each card. A model can select an existing description. Source cards, pending checks and mandatory confirmation survive consolidation. Unknown IDs or unavailable review retain the affected records for human confirmation. The local Jaccard baseline and hybrid use different merge policies. The comparison to universal Luna also includes differences in the prompt and evidence checks.

## Matched experiment

Fixed upstream predictions from 28 earlier and 32 recent synthetic development runs plus nine controlled two-card cases. These are 69 inputs, including repeats, with 114 incoming cards and 94 expected commitments. The later snapshot reconstructs cards from stored source lists and clears duplicate-only flags. Original extraction order may differ. Only duplicate-stage model and embedding calls were live. No holdout data. Cost estimates use the project's recorded rate table. Timings average the duplicate stage across all 69 inputs including skips. The 0.70 arm was an additional offline replay.

| Method | Correct / cards | Recall | Repeats left | False merges | Cards needing confirmation | Requests | Est. USD | Mean seconds |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| None | 93/114 | 93/94 | 17 | 0 | 20 | 0 | 0 | <0.001 |
| Original rules | 93/106 | 93/94 | 9 | 0 | 20 | 0 | 0 | <0.001 |
| Jaccard 0.70 | 89/99 | 89/94 | 6 | 4 | 36 | 0 | 0 | unmeasured |
| Jaccard 0.80 | 89/100 | 89/94 | 7 | 4 | 18 | 0 | 0 | <0.001 |
| Universal Luna on multi-card inputs | 93/101 | 93/94 | 4 | 0 | 22 | 46 | 0.007855 | 1.080 |
| Hybrid Sol | 93/101 | 93/94 | 4 | 0 | 20 | 11 | 0.027136 | 0.314 |
| Hybrid Luna | 93/97 | 93/94 | 0 | 0 | 15 | 11 | 0.001423 | 0.178 |

Each hybrid made ten model requests and one embedding request. Scores count one credit per reference commitment. Wrong recipients or owners are outside this identity metric. Extra unrequested tasks are false positives. Both hybrids preserved the four changed distinctions (draft/final, review/approve, internal/external and first/second). Both Jaccard thresholds incorrectly collapsed all four. On the 60 saved inputs alone Jaccard 0.80 and both hybrids had zero false merges. The 0.80 baseline and hybrid Sol each retained three repeats on those inputs. Conditional Luna retained zero on its initial run.

## Repeatability

Two extra repetitions on the ten routed cases per hybrid. No false merges across three rounds for either model. Conditional Luna left 0, 1, 1 extra copies across these rounds. Sol left 4, 4, 4. Luna returned one, two and two cards for Zoe's single commitment, with confirmation still required. Sol retained four for manual comparison. This is a small targeted stress test, not an estimate of production error rates. Additional calls for repeatability are excluded from the initial comparison.

The initial and repeated cases use the same upstream cards. Do not extrapolate the observed zero false merges. Test fresh recurring tasks with identical descriptions and dates, weak source overlaps and conflicting qualifiers before promotion.
