# MiniLM duplicate threshold experiment

> Historical development experiment. The settings and recommendations below refer to the trial. See the [current MVP architecture](../PROJECT.md#current-system-design).

Local replay of the same 60 synthetic meeting outputs and nine controlled inputs used for the [spaCy comparison](SPACY_CONTEXT.md). These include repeated meetings. The holdout was excluded. No model API calls were made. All 69 inputs kept identical card groupings to Jaccard 0.70 at every cutoff. Warnings and human confirmation counts changed.

## Results

Each cutoff produced 89 correct task identities among 99 cards, with 94 expected commitments. Precision was 89.9%, recall 94.7%, F1 92.2%. Six redundant cards remained and four pairs of distinct commitments were incorrectly merged. This is task identity scoring only.

| Inclusive cutoff | Duplicate pairs flagged out of 20 | Distinct pairs flagged out of 57 | Cards requiring confirmation |
|---|---:|---:|---:|
| 0.70 | 14 | 26 | 49 |
| 0.75 | 13 | 23 | 45 |
| 0.80 | 13 | 13 | 35 |
| 0.85 | 13 | 10 | 29 |
| 0.90 | 11 | 5 | 18 |

On the original 28 meetings alone all five configurations had 94.9% task precision and 97.4% recall. The nine deliberately difficult two-card inputs contributed all four incorrect merges. At 0.90 the model still scored draft/final at 0.949, review/approve at 0.946, internal/external at 0.952 and first/second at 0.954. Purchase order/PO scored only 0.654.

For comparison, local Jaccard at 0.70 required 36 confirmations and at 0.80 required 18, leaving six and seven repeats respectively. The spaCy transformer at 0.70 left four repeats but required 82 confirmations. All three made four incorrect merges. Fewer warnings can reduce workload but also hide true duplicates. Human review time was not measured.

## Method

Use Python 3.12, sentence-transformers 5.7.0, transformers 4.57.6, torch 2.9.1 CPU, NumPy, psutil and requests. Run `runs/minienv/Scripts/python.exe -m evals.minilm_sweep runs/hybrid-20261221T193619Z runs/minilm-model` from the local repository. The snapshot and model directory are ignored local assets. Use the official sentence-transformers/all-MiniLM-L6-v2 weights. Encode the full reviewed task descriptions in each meeting as normalized 384-dimensional vectors. Compute cosine by dot product and compare before rounding. Apply the same metadata, evidence and group checks as Jaccard. Skip inference for meetings with fewer than two cards.

The script computes embeddings once per meeting per pass and reuses the scores at every cutoff. It checks repeatability and compares all source-card groupings to Jaccard. Two launches with four CPU threads averaged 3.5 to 6.7 ms per input per warm pass, including skips. Resident process memory at the end was about 447 MiB. No deployment change was made.
