# Running the tracker

Use Python 3.10+ and Git. From a new machine, clone the project directly.

```sh
git clone https://github.com/chou6716/meeting-action-tracker.git
cd meeting-action-tracker
python -m venv .venv
```

On Windows PowerShell, activate with ` .\.venv\Scripts\Activate.ps1`. On macOS or Linux use `source .venv/bin/activate` and use `python3` to create the environment if needed.

```sh
python -m pip install -r requirements.txt
python -m unittest -v test_extraction
python evals/routing.py
python app.py
```

Open [the local app](http://127.0.0.1:56118/). Stop the server with Ctrl+C. The tests and saved samples work without credentials. If using the portfolio instead, clone `https://github.com/chou6716/AI_Projects.git` with `--recurse-submodules` and enter its `meeting-action-tracker` directory before creating the environment.

## Live extraction

Set `OPENAI_API_KEY` in the environment or create a local `.env` beside `app.py` with one line, `OPENAI_API_KEY=<your own key>`. Never commit credentials. Use a key with access to the selected models and embeddings. Choose both models and extract synthetic notes. A 503 indicates missing credentials. If validation fails, the request returns an error and the notes remain editable.

Run `python evals/matching.py` to evaluate seven synthetic task pairs with a paid embedding request. It measures task matching only. See [the evaluation report](evals/RESULTS.md) for the separate meeting experiments.
