"""Standalone, loopback-only Engineering Lab for backend developers."""
from pathlib import Path

from flask import Flask, send_file

from app import app as tracker, review_notes, token_count


def create_lab():
    lab = Flask(__name__, static_folder=None)
    lab.config["TRUSTED_HOSTS"] = ["127.0.0.1", "localhost"]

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
    create_lab().run(host="127.0.0.1", port=56121)
