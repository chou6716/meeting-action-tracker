"""Standalone, loopback-only Engineering Lab for backend developers."""
from pathlib import Path
import secrets

from flask import Flask, Response, request, send_file

from app import app as tracker, review_notes, token_count


def create_lab(password):
    if not password:
        raise ValueError("A lab password is required.")
    lab = Flask(__name__, static_folder=None)
    lab.config["TRUSTED_HOSTS"] = ["127.0.0.1", "localhost"]

    @lab.before_request
    def authenticate():
        auth = request.authorization
        if (auth is None or auth.type != "basic" or auth.username != "engineer"
                or not secrets.compare_digest((auth.password or "").encode(), password.encode())):
            return Response(status=401, headers={"WWW-Authenticate": 'Basic realm="Engineering Lab"'})

    @lab.after_request
    def prevent_caching(response):
        response.headers["Cache-Control"] = "no-store"
        return response

    @lab.get("/")
    def home():
        return send_file(Path(__file__).with_name("index.html"))

    lab.post("/token-count")(token_count)
    lab.post("/extract")(review_notes)
    return lab


if __name__ == "__main__":
    tracker.config["TRACKER_TRACING"] = True
    password = secrets.token_urlsafe(24)
    print("Local Engineering Lab login for this session only")
    print("Username: engineer")
    print("Password:", password)
    create_lab(password).run(host="127.0.0.1", port=56121)
