# Meeting Action Tracker - Local MVP

Extract the ZIP and start the app using the instructions below.

For best results, keep transcripts to 5,000 input tokens or fewer. Above 5,000, the app shows a warning and still lets you extract tasks.

Open [User Mode](http://127.0.0.1:56118/) after starting the server. Select **Extract action items** on the saved sample to try the workflow without credentials or API charges. For a new meeting, enter the details and paste a transcript. Speaker labels suggest participants. Edit them as needed. Live extraction requires confirmation and a server-side key.

Review every task. Select a task or question to locate its evidence. Check for missing commitments, unsupported suggestions and incorrect assignments. Editing a task makes it pending again. Mark confirmed tasks resolved, then choose **Preview export**. Copy the follow-up or download Word, Excel or PDF. Outstanding questions appear separately. Removed tasks and questions remain visible under Removed items. Pending tasks appear under Unresolved items at the bottom. Check all sections before sharing. Private comments and transcripts stay out of the follow-up.

**Meeting history** lets you connect a private local folder in supported browsers. Reconnect on each visit. The tracker saves reviews as plain JSON, including transcripts, evidence and comments. Check the saved status before leaving. Manage deletion and backups in the folder. Without folder access, use **Save meeting file** and **Open meeting file**. A manually opened file is a copy. Unsaved work disappears when the tab closes. On Review or Follow-up, choose **Reset session** to start a blank meeting and clear duplicate warnings for this tab. Confirming discards unsaved work and keeps the connected folder and saved files.

Live progress uses stage events in a single local server process. The percentage is an estimate. Short stages may pass between updates.

## Setup

Use Python 3.12 and a virtual environment. Open a terminal in the extracted folder.

```sh
python -m venv .venv
```

Activate with `.\.venv\Scripts\Activate.ps1` on Windows or `source .venv/bin/activate` on Linux or macOS. For live use only, set OPENAI_API_KEY locally in the server environment or an unshared .env file alongside app.py. Never distribute a configured folder.

```sh
python -m pip install -r requirements.txt
python token_budget.py
python app.py
```

Open [the local tracker](http://127.0.0.1:56118/). Use synthetic notes. Live mode sends the transcript to OpenAI and incurs charges. Two extractors may debate up to three rounds below 5,000 input tokens or five on extended runs. SOL reviews unresolved fields and Terra reviews duplicate candidates. The setup command caches the tokenizer vocabulary. Live extraction requires the cached vocabulary. Check results for omissions, incorrect assignments and duplicates before copying.

Standard model requests use a 5-second connection timeout and a 30-second read timeout. Extended runs allow longer read timeouts. These apply per request. SOL handles extractor timeouts and unverified questions even when optional field review is off. Check predicted values and manual questions against the original notes. If SOL fails, the app stops the current extraction and keeps the notes available for retry.

Running app.py enables OpenAI tracing for live runs. Set OPENAI_AGENTS_DISABLE_TRACING=1 before launch to disable export. Stop with Ctrl+C. This local development server has no user authentication and is intended for use on this computer only.

[Project and evaluation reports](https://github.com/chou6716/meeting-action-tracker)
