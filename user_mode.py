"""User-mode HTTP helpers. Progress contains only transient stage numbers."""
import re
from functools import wraps
from threading import Lock
from flask import Blueprint, jsonify, request, send_file
from pydantic import ValidationError
from followup import Meeting, render_file

ui = Blueprint("user", __name__, static_folder="ui", static_url_path="/ui")
_active = {}
_lock = Lock()


def participants(text):
    people = {}
    prefix = re.compile(
        r"^\s*(?:\[?\d{1,2}:\d{2}(?::\d{2})?\]?\s*)?"
        r"\**([^\W\d_][\w .'\-’]{0,60}?)\**:\**\s+\S")
    for line in text.splitlines():
        match = prefix.match(line)
        if match:
            name = match[1].strip()
            if name.lower() not in {"agenda", "notes", "meeting", "date", "topic", "summary", "action items"}:
                people.setdefault(name.casefold(), name)
    return list(people.values())


def track_progress(fn):
    @wraps(fn)
    def wrapped():
        token = request.headers.get("X-Meeting-Progress", "")
        if not re.fullmatch("[a-f0-9]{32}", token):
            return fn()
        with _lock:
            if token in _active:
                return jsonify(error="Duplicate extraction request."), 409
            _active[token] = 0
        try:
            return fn()
        finally:
            with _lock:
                _active.pop(token, None)
    return wrapped


def progress(step):
    token = request.headers.get("X-Meeting-Progress")
    with _lock:
        if token in _active:
            _active[token] = step


@ui.get("/progress")
def current_stage():
    with _lock:
        step = _active.get(request.headers.get("X-Meeting-Progress"))
    return jsonify(step=step), 200, {"Cache-Control": "no-store"}


@ui.post("/follow-up/<kind>")
def follow_up(kind):
    if kind not in {"docx", "xlsx", "pdf"}:
        return jsonify(error="Unknown format."), 404
    try:
        meeting = Meeting.model_validate(request.get_json(silent=True))
        data = render_file(meeting, kind)
    except (ValidationError, ValueError):
        return jsonify(error="Check the meeting fields and include at least one task or question."), 400
    response = send_file(data, download_name="Meeting follow-up." + kind, as_attachment=True)
    response.headers["Cache-Control"] = "no-store"
    return response
