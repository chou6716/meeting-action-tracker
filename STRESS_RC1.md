# Workload benchmark release candidate

The pre-live tag is checkpoint-02-rc1. Reserve checkpoint-02 for the reviewed live
results and operating limits. This branch does not deploy the app or replace main.

## Reproduction

Use the repository environment and initialize the local tokenizer as described in RUN.md.
From the repository root, use a fresh output directory for each offline check.

    python -m unittest discover -q
    python -m unittest -v test_extraction
    python evals/routing.py
    python tracecheck.py
    python -c "import probe; probe.tests()"
    python stress_offline.py rc1

The last command imports the socket-denying probe before loading the benchmark,
sets a dummy key and installs a private SDK collector. runs/rc1 contains 62 synthetic
fixtures, a manifest of their hashes, offline diagnostics and a preflight CSV.
Recreate these locally. Never commit raw traces, fixture files or responses.

The balanced design in evals/task_density.py fixes 26 Standard and 36 Extended meetings.
It has 1,286 commitments at 17 transcript lengths, with 4 or 5 observations per
complexity and placement combination. Unit tests check the margins. Task counts
vary by design. Assign a commitment to the quintile of its first supporting
turn, with integer allocation for sparse cases. The final transfer in long
high-complexity cases is separated from its original assignment. Historical
background uses randomized templates. The repeated-line metric measures literal
duplicates and understates template similarity. Short dense meetings use shorthand.
The benchmark measures synthetic coverage, not real traffic frequencies.

## Interpretation

Offline model responses replay the references with orthogonal mock embeddings.
Successful recovery of the injected labels is a wiring test only. Separate
failure-injection checks exercise debate, SOL, Luna and timeout handling.
The all-card chain in the budget estimate is a hypothetical duplicate graph.
When the empty envelope alone exceeds the budget all candidate cards are blocked.
The normal extractor may generate no candidates and never need this graph.

Only the transcript enters the app. A synthetic outer trace contains the original
workflow and a post-inference evaluation span. The harness compares normalized
verb and object words one-to-one, treating mismatched owners and deadlines
separately. Manually audit borderline paraphrases and false positives before
interpreting results. Multiple matches, negation and missing compound verbs
do not earn automatic credit. Segment recall has no value for empty segments.
The middle gap in percentage points requires Q1, Q3 and Q5. Macro means skip
undefined values and report sample sizes. End-to-end recall counts failures as
misses, while completed-only summaries exclude errors. Local trace IDs do not
prove hosted trace ingestion.

## Cost model

All numbers use frozen evals/repeat.py assumptions, not a current provider quote.
No caching credit. Optimistic estimates include two extraction requests with
mock response lengths and measured embedding inputs. The historical mix adds
31/20 debate rounds and 10/20 SOL calls per meeting using the earlier density grid.
The earlier grid had zero Luna calls, timeouts and unscheduled review. This is a
sensitivity scenario rather than a forecast. The stress scenario adds the larger
of maximum debate plus field review or a separate recovery request, then scheduled
Luna batches. Debate, review and recovery use their serialized transcript,
prompt, schema, 256 tokens of framing, plus 350/400/100 input and 100/180/120
output tokens per card respectively. These are allowances, not guaranteed maxima.
Pricing changes, retries, unreported usage and generated output may alter cost.

The 35% Luna scheduler uses the configured context size. Other provider windows,
current model access and actual response sizes remain unverified offline. The
HTTP read timeouts are active. Cost bands and elapsed deadlines are diagnostics,
not enforced caps. No silent truncation or substitution of models.

## Live boundary

The separate evals.stress entry point requires explicit live mode, a local
fixture directory, a fresh destination under runs and the approved SHA-256
of manifest.json. Only invoke after live authorization. It validates every
fixture before any request. Meetings run sequentially. The two extractors still
run concurrently. Authorization and rate-limit responses interrupt the run.
Check the number of completed rows, missing usage and remote trace delivery
before publishing a summary. Do not use the holdout to tune these fixtures.
