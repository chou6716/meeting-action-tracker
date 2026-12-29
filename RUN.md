# Running the tracker

The tracker sends edited notes to the local Flask server for counting after a short pause. The count uses the same cached tokenizer and trimmed transcript as extraction. It excludes prompts and model output. Above 5,000 input tokens a warning appears and extraction remains available. Counting makes no provider calls. Run python token_budget.py during setup to prepare the tokenizer.

Use Python 3.10+ and Git. From a new machine, clone the project directly.

```sh
git clone https://github.com/chou6716/meeting-action-tracker.git
cd meeting-action-tracker
git switch --detach portfolio-freeze-01
python -m venv .venv
```

On Windows PowerShell, activate with ` .\.venv\Scripts\Activate.ps1`. On macOS or Linux use `source .venv/bin/activate` and use `python3` to create the environment if needed.

```sh
python -m pip install -r requirements.txt
python token_budget.py
python -m unittest -v test_extraction
python evals/routing.py
python app.py
```

Open [the local app](http://127.0.0.1:56118/). See [the User Mode walkthrough](START.md) for review, storage and exports. Stop the server with Ctrl+C. The tests and saved samples work without credentials. If using the portfolio instead, clone `https://github.com/chou6716/AI_Projects.git` with `--recurse-submodules` and enter its `meeting-action-tracker` directory before creating the environment.

## Extraction costs

User Mode shows a planning range on the Meeting screen. The low scenario uses the two cached extractor input rates, 500 tokens of prompt overhead and no additional stages. The high scenario allows for 12 candidate cards, full debate, SOL, embeddings and one Terra batch. Recovery takes the place of debate and field review on the timeout path. These scenarios are estimates, not spending limits. Model outputs, batching, retries initiated by a user and changes in prices can move costs outside the range.

Review and Follow-up show the current extraction's token cost in USD using recorded usage and the rate table in extraction_cost.py. This is a calculation at project rates, not a reconciled invoice. Missing usage or an unpriced call makes the amount unavailable. Saved samples are free. There is no export fee.

## Developer lab

Run **python engineering.py** and open http://127.0.0.1:56121/ directly. The lab listens only on loopback. Anyone using this computer can access it while it runs, including features that use API credits. Use a trusted workstation and stop the process when finished.

The consumer server and ZIP exclude the lab page from their routes. The consumer API still serves extraction and counting. Keep the consumer server local as well.

## Build the local MVP

Run the following from the repository root in the activated environment.

```sh
python -m pip install playwright==1.66.1
python -m playwright install chromium
python tools/build_mvp.py
python tools/check_mvp.py
```

Windows users with Edge can skip the Chromium download and use `python tools/check_mvp.py --channel msedge`. The check extracts the ZIP into a temporary directory, runs its Flask app on loopback and exercises editing, recording a reason, resolving, copying and resetting a sample. It blocks provider requests. Distribute only the ZIP created under runs/build. See [the local guide](START.md).

Pull requests, pushes to main and manual runs of MVP build execute offline tests and a simulated Graph 10K comparison. Successful main and manual runs retain the ZIP for seven days. The workflow has no provider credentials. Live model quality is evaluated separately.

## Verify either architecture

After activating the virtual environment, run the following offline checks.

```sh
python -m unittest discover -q
python evals/routing.py
```

For the previous compound-policy hybrid, run `git worktree add --detach ../tracker-compound 85857ee` from the tracker repository. Run the same checks inside that directory using the activated environment. The current app uses D3B with percentage-based Luna batches. See the [comparison](evals/CROSS_CARD_STRESS.md). The tests use simulated provider responses. The original live runs and private credentials are excluded from Git.

## Terra context allowance

Set TERRA_CONTEXT_TOKENS (legacy fallback LUNA_CONTEXT_TOKENS) in the server environment before launch when the deployment window changes. The default comes from the [Terra model specification](https://developers.openai.com/api/docs/models/gpt-6.1-terra). There is no automatic provider discovery. Each request subtracts a five percentage point margin from the 40% target and rounds down. A 1,050,000-token window gives 367,500 tokens. This is an experimental scheduling policy.

Run python token_budget.py during setup to warm the local o200k_base vocabulary. The estimate includes the prompt, schema, 256 framing tokens, serialized batch with the entire transcript, and 96 reserved output tokens per card. Actual usage can differ. Missing vocabulary selects a conservative UTF-8 byte estimate without downloading anything during extraction. Restart after vocabulary setup. Check estimator, context_window_tokens, budget_percent, budget and unscheduled_cards in Duplicate screening. Duplicate batch shows the estimated remaining allowance. Unfit pairs still go to human review. Cost estimates use the configured benchmark rates.

## Live extraction

Set `OPENAI_API_KEY` in the environment or create a local `.env` beside `app.py` with one line, `OPENAI_API_KEY=<your own key>`. Never commit credentials. Use a key with access to the selected models and embeddings. Choose both models and extract synthetic notes. A 503 indicates missing credentials. If validation fails, the request returns an error and the notes remain editable.

Run `python evals/matching.py` to evaluate seven synthetic task pairs with a paid embedding request. It measures task matching only. See [the evaluation report](evals/RESULTS.md) for the separate meeting experiments.

## Switch between Linux and Windows

Keep a separate direct clone on each computer. The portfolio submodule pins a specific revision and is best for browsing a snapshot. Use the standalone tracker clone for day-to-day work.

On Linux, install Git, Python 3 and Python venv support. For Ubuntu or Debian use `sudo apt install git python3 python3-venv`. Install the [Codex CLI](https://developers.openai.com/codex/cli/) and sign in when prompted. From a terminal in your development directory, run these commands once.

```bash
git clone https://github.com/chou6716/meeting-action-tracker.git
cd meeting-action-tracker
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python token_budget.py
python -m unittest -v test_extraction
codex
```

On Windows, use a fresh clone in a new folder if your existing copy has no Git metadata. Keep your previous files until you have verified the new clone.

### End a session

Update PROGRESS.md with the last tested change and next step. Review `git status` and `git diff`, stage only intended files, check `git diff --cached`, commit and run `git push -u origin HEAD`. Authenticate to GitHub separately for pushes. Record the branch name with `git branch --show-current`.

### Resume on the other computer

Run `git status`. If the working tree is clean, run `git fetch origin`, switch to the same branch with `git switch BRANCH_NAME`, then run `git pull --ff-only`. Activate the virtual environment, refresh dependencies if needed and launch Codex inside the repository. Ask it to read PROGRESS.md and run the offline tests. Git transfers committed files. Chat history, browser edits, .env, virtual environments and raw runs stay local.

## Repeated development evaluation

Run `python -m unittest -v test_extraction test_repeat` and `python evals/routing.py` offline. With a local API key configured, `python evals/repeat.py --live` makes 60 paid extraction calls plus embeddings. Use `--repeats 1` for a single round. The runner writes a configuration snapshot and one JSON line per meeting under the printed runs folder.

Run `python evals/summarize.py runs/repeat-EXAMPLE` with the actual folder name to create summary.json without API calls. Check completed against planned requests and unpriced calls. Compare each output with the saved reference actions and questions manually for precision, recall and duplicate topics. Keep raw logs local.

## Conditional review

Choose Reviewer demo (illustrative) in sample mode and click Extract action items. Click (predicted) to inspect a single field. In live mode, select a reviewer or choose Off. GPT-6.2 Sol requires account access. A reviewer error leaves flagged fields with the organizer.

Run `python -m unittest discover -v` and `python evals/routing.py` offline. For a paid comparison, use `python evals/repeat.py --live --repeats 1 --reviewer gpt-6.2-sol`. Each JSON line includes the pre-review baseline and final output from the same extractor requests. Count required fields separately from optional predictions. The baseline is a snapshot and does not incur a second round of calls.

## Normalization experiment

Install the updated requirements. NLTK needs no corpus downloads. Deadline detection uses Python regex. The Deadline cue detection span reports regex or none. Run `python evals/deadlines.py` to check the timing cues.

The paid command `python evals/paired.py --live --normalization --suite expanded --repeats 3` compares original noisy inputs and NLTK at both thresholds. Run `python evals/paired.py --replay runs/paired-EXAMPLE` with the saved folder for offline counts. Review task identity manually against the reference actions. The possible-duplicate flag alone does not measure duplicate rate.

## Duplicate checking

Engineering Lab defaults to weighted matching with D3B, conditional Sol field review and Terra duplicate review. Weighted matching enables targeted debate unless the API caller sends `targeted_debate: false`. Embedding-only mode defaults to no debate. Debate uses the selected extractor models for up to three rounds of two requests each. Disabling Sol alone leaves debate enabled. Inspect Targeted debate spans for round number, disputed cards, remaining disputes and cumulative drops. See [benchmark and limitations](evals/D3B.md). Select the local Jaccard 0.85 option to avoid duplicate-stage API calls. Live Terra mode uses a 35% scheduling allowance. Each review includes the transcript. Oversized requests can incur several model calls. Inspect batch_count, calls, overlapping_cards and failed_batches in Duplicate screening. Run `python evals/batch_evals.py --limit 10000` for a free replay of the previous byte budget. The [experiment report](evals/GRAPH_BATCHING.md) explains the allowance and fallback behavior. Set the API key only on the server.

For the same configuration on POST `/extract`, set `weighted_matching` to true, `review_model` to `gpt-6.2-sol` and `hybrid_model` to `gpt-6.1-terra` (default when omitted). A null `hybrid_model` selects Jaccard. The older paired and repeat scripts explicitly select local mode for historical comparisons.

Run `python -m unittest discover -v` and `python evals/routing.py` offline. The [development comparison](evals/LUNA.md) explains the evaluation protocol.

## OpenAI Traces

The workflow is named **Meeting Action Tracker | D3B-3 + SOL recovery**. The app links directly to the new trace on success and on handled failures inside a traced request. A validation rejection before extraction has no trace. Saved sample interactions do not invoke providers.

Open **Meeting outcome** first. Its path is dual or sol_recovery. The outcome is success, recovered, degraded or failed. Degraded takes priority over recovery if another component became unavailable. The separate extractor_recovery flag preserves that information. Manual review is independent of execution success. Compare human_review_cards with manual_questions. The latter counts distinct unresolved question messages. question_drafts, question_repairs and unresolved_drafts count extractor drafts before deduplication. Inspect error_type on failed spans and stalled on the recovery path. No raw error messages are exported.

On a timeout, expand **SOL extraction recovery** and skip the ordinary debate and matching spans. In ordinary extraction, invalid_questions and question_issues on each extractor explain why drafts needed attention. Question repair shares the field call when SOL has both jobs. Otherwise look for question_review. Model requests use 5 seconds to connect and 30 seconds of read inactivity. There is no overall workflow deadline.


Start the app with `python app.py` in the project virtual environment. Set `OPENAI_API_KEY` in the server environment or in an ignored .env beside app.py. Each live extraction creates a Meeting Action Tracker trace in the key's project. Select the dashboard link under the result and look for the displayed trace ID in [OpenAI Traces](https://platform.openai.com/traces). The SDK exports completed spans in batches. A trace ID indicates local creation and does not guarantee delivery.

Expand Parallel extraction to compare Extractor A and Extractor B. Inspect Match tasks and compare fields for the 0.85 matching threshold. The matching span also records numeric field agreement, completeness, the weighted score when available and a deadline cue flag for up to 50 cards. In Field review, cross_card_links counts supported links identified across all draft cards. In hybrid mode, those links can reach Terra without an embedding score. Duplicate screening reports up to 50 scored pairs as zero-based card indices and cosine scores. Its 0.35 threshold applies only to the hybrid duplicate check. The compound_candidates count shows pairs sent directly for continuous-commitment review without cosine scoring. Prepare results shows how many cards still need confirmation. Compare human_review with the sum of mandatory_only, unresolved_only, duplicate_only and both under review_reasons. These categories count final cards, not fields or questions. With mandatory review on, a card with an unresolved field but no duplicate is still unresolved_only. Only cards without either specific reason count as mandatory_only.

An unexplained review increments unclassified. A mismatch between the final review flag and its expected value increments review_mismatches, including cards that should have been flagged. Either condition fails invariant_passed and sets diagnostic_warning. If metrics cannot be computed, the warning is review_metrics_unavailable. Diagnostics never change the review decision. Run python -m unittest -v test_tracing for the simulated five-card exercise using a private collector.

Only selected metadata is recorded in these custom spans. Keep transcript text, quotes, prompts, response content, exceptions and keys out of trace attributes. Live extraction still sends input to the configured models and incurs normal model costs. Set the environment variable `OPENAI_AGENTS_DISABLE_TRACING=1` before launching to disable export.

Sample mode uses no server. Imported Flask instances, including offline tests and evaluation scripts, have tracing off unless configured with `TRACKER_TRACING=True`. Run `python -m unittest -v test_tracing` for an offline check of span nesting and content exclusion.

## Benchmark the MVP configuration

From a clean Git checkout, use `python evals/repeat.py --live --mvp --repeats 3` for a **paid** development benchmark. This requests 144 meeting evaluations across 48 synthetic meetings. Each can make multiple provider calls. The runner selects weighted matching, targeted debate, conditional Sol and Terra with the app graph budget. Check the recorded revision and settings before scoring. Without `--mvp` the older six-case experiment keeps Terra disabled. Neither mode accesses the holdout.

## Review a release candidate

Keep raw runs local. The manual **Review release metrics** workflow reads only a reviewed aggregate JSON object and checks the selected commit SHA. It does not run models, deploy the app, or replace the MVP build. The script trusts the supplied evidence. Never send API keys, raw logs or meeting content as workflow inputs.

1. Run `python evals/summarize.py runs/<folder>` on an existing repeated evaluation. Check total.evaluation_integrity and total.cost_coverage. A missing price or an incomplete plan blocks release. Check the recorded calls against the intended live configuration. Never use offline simulations as live scores.
2. From config.json record unique meeting count, expected commitments per complete pass and repeats. Verify scenario coverage, sufficient unique examples and repeats independently before setting sample_and_coverage_verified. This is a manual attestation. Numeric dataset minimums are still provisional.
3. Supply total requests, success, estimated_usd (total across all attempts), unpriced_calls and latency_p95_s. P95 uses nearest rank across recorded end-to-end meeting times. Missing or invalid timings produce null and block approval.
4. Manually score each pass against the references. Count each reference at most once. For each round provide predicted final cards, matched commitments, flagged cards requiring review and confirmed extra duplicate cards. A suspected duplicate alone does not count. Exclude review questions from card counts. Supply one row per pass. The evaluator averages run precisions equally, checks every individual precision, and pools recall, flagged cards and duplicates.
5. Use the exact 40-character Git SHA of the evaluated version. Save the reviewed JSON under runs/ and run `python -m evals.release_policy --report runs/reviewed.json --revision <sha>`. Once the workflow is on the default branch, dispatch it with the same reviewed aggregate JSON on the matching ref. Check the job summary. Only APPROVED exits zero. REVIEW_REQUIRED exits 2 and BLOCKED exits 1. Both prevent an automatic pass.

Illustrative schema with invented values for offline testing only.

```json
{
  "revision": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
  "meetings": 100, "expected_per_round": 200, "repeats": 3,
  "requests": 300, "success": 300, "evaluation_integrity": "CONTINUE",
  "sample_and_coverage_verified": true,
  "estimated_usd": 6, "unpriced_calls": 0, "latency_p95_s": 15,
  "rounds": [
    {"predicted": 200, "matched": 190, "flagged": 10, "duplicates": 6},
    {"predicted": 200, "matched": 190, "flagged": 10, "duplicates": 6},
    {"predicted": 200, "matched": 190, "flagged": 10, "duplicates": 6}
  ]
}
```

Precision and recall below 90% block, and 90% to below 95% require review. Human review above 5% and duplicates above 3% require review. Above 10% and 5% respectively they block. Any execution failure blocks. Mean API cost above $0.02 per meeting or P95 above 15 seconds requires review. Blocking takes precedence over warnings.

## Task density on the workload prototype

See [the pre-live candidate](STRESS_RC1.md) for the frozen workload and offline checks.

Run `python tracecheck.py` to inspect synthetic SDK spans locally with network access blocked.
Run `python evals/task_density.py plan.csv` for the 62 planned cases. The 20-token
minimum per expected task is a planning assumption. It does not validate generated text.
Use the optional --historical flag with a source CSV containing tokens, expected,
status and cards. Choose a new output filename. Keep generated reports under runs/.

Meeting outcome → density → stages contains counts for each extractor, matching,
debate, field review or SOL recovery, and final cards after duplicate screening.
A stage count records available cards, independent of whether a model was called.
Check the call spans for actual invocations. Only counts and status are recorded here.

Use original transcript tokens divided by tasks, or 1,000 times tasks divided
by original tokens. These describe task density, not cost or correctness.
A successful empty result has zero tasks per 1,000 tokens and undefined tokens
per task. Failed and skipped stages have null measurements. Only the evaluator
adds expected counts after inference. Repeat summaries pool tokens and task
counts over the same successful labeled runs within each tier. Inspect failures
and missing telemetry separately. Historical traces cannot recover missing stages.

The 62-case plan balances meeting counts across complexity and commitment
placement within each tier, transcript length and task volume separately.
Every complexity and placement combination occurs four or five times.
These are design targets. Validate generated text and actual task positions
before inference, especially for short inputs and three-task cases.
The planned mix does not estimate user traffic.
