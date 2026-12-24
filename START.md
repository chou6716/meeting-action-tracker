# Meeting Action Tracker · Local MVP

Extract the ZIP first. Open index.html in a browser, select **Minutes and recording**, then choose **Extract action items**. These are saved examples and require no account. Edit an owner, enter a reason and resolve a card. **Copy resolved list** includes only resolved tasks. Save that text before closing the page. Edits are held in browser memory.

## Optional live mode

Use Python 3.12 and a virtual environment. Open a terminal in the extracted folder.

```sh
python -m venv .venv
```

Activate with `.\.venv\Scripts\Activate.ps1` on Windows or `source .venv/bin/activate` on Linux or macOS. Set OPENAI_API_KEY locally in the server environment or an unshared .env file alongside app.py. Never distribute a configured folder.

```sh
python -m pip install -r requirements.txt
python token_budget.py
python app.py
```

Open [the local tracker](http://127.0.0.1:56118/). Choose a live extractor in Engineering Lab. Use synthetic notes. Live mode sends the transcript to OpenAI and incurs charges. Two extractors may debate up to three rounds. Sol reviews unresolved fields and Luna reviews duplicate candidates in batches sized to 35% of the configured Luna context window. The setup command caches the tokenizer vocabulary. Missing vocabulary triggers conservative UTF-8 byte counting. Check results for omissions, incorrect assignments and duplicates before copying.

A model request uses a 5-second connection timeout and a 30-second read timeout. These apply per request. SOL handles extractor timeouts and unverified questions even when optional field review is off. Check predicted values and manual questions against the original notes. If SOL fails, the app stops the current extraction and keeps the notes available for retry. The trace link opens the latest live request.

Running app.py enables OpenAI tracing for live runs. Set OPENAI_AGENTS_DISABLE_TRACING=1 before launch to disable export. Stop with Ctrl+C. This local development server has no user authentication and is intended for use on this computer only.

[Project and evaluation reports](https://github.com/chou6716/meeting-action-tracker)
