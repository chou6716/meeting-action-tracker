# Live deadline reviewer comparison

> Historical development experiment. The settings and recommendations below refer to the trial. See the [current MVP architecture](../PROJECT.md#current-system-design).

The 24 synthetic probes in evals/deadlines.py supplied fixed blank deadline votes. Only the reviewer was live. The same regex, prompt, structured schema and validation ran for every model. All 60 paid requests succeeded. No holdout or trace export. No model default was changed.

Regex forwarded 14 of 18 positives plus one of six controls. A recovered phrase must retain the intended timing. Leading by/on variations were accepted and ASAP counted as a valid timing instruction. Every model left the past Tuesday blank for manual review. Sol and GPT-6 Luna also left ASAP unresolved. No model assigned a false deadline. Results are one pass on a small diagnostic.

| Model | Correct / 18 | Reviews | Mean seconds per call | Input tokens | Output tokens | Estimated USD for 15 calls |
|---|---:|---:|---:|---:|---:|---:|
| GPT-6.2 Astra | 14 | 1 | 2.39 | 8952 | 1304 | 0.123776 |
| GPT-6 Luna | 13 | 2 | 1.19 | 8472 | 1636 | 0.0016652 |
| GPT-5.6 Luna | 14 | 1 | 1.84 | 8472 | 1879 | 0.0039492 |
| GPT-6.2 Sol | 13 | 2 | 2.02 | 8952 | 1432 | 0.032224 |

Estimated total $0.1616144. No cache reads or writes were reported. Multiply observed input and output tokens by the respective standard USD rates per million and divide by one million. Rates used were [Astra](https://developers.openai.com/api/docs/models/gpt-6.2-astra) 8/40, [GPT-6 Luna](https://developers.openai.com/api/docs/models/gpt-6-luna) 0.10/0.50, [GPT-5.6 Luna](https://developers.openai.com/api/docs/models/gpt-5.6-luna) 0.20/1.20 and [Sol](https://developers.openai.com/api/docs/models/gpt-6.2-sol) 2/10.

Use OPENAI_API_KEY in the environment and run `python evals/reviewer_trial.py --live --output new_trial_name` for another paid comparison. Use a fresh name since existing results are reused. Inspect deadline values and review flags under ignored runs. This comparison does not establish reviewer quality for owners, tasks or multi-action meetings.
