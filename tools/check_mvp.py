"""Test the unpacked application with a local server and no provider access."""
import argparse
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from threading import Thread
from unittest.mock import patch
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright
from werkzeug.serving import make_server

from build_mvp import ARCHIVE, FILES


def review(page, url):
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("dialog", lambda dialog: dialog.accept())
    page.goto(url)
    expect(page.locator("#duplicate-mode option:checked")).to_contain_text("Graph 10K")
    page.locator("#sample").select_option("confirmed-and-unresolved")
    page.locator("#extract").click()
    expect(page.locator("#questions")).to_contain_text("Was publishing the recording approved?")
    rows = page.locator("#tasks article")
    expect(rows).to_have_count(2)
    expect(page.locator("#copy")).to_be_disabled()
    first = rows.first
    first.locator(".edit").click()
    first.locator(".fields input").nth(1).fill("Sam")
    first.locator(".edit").click()
    first.locator("textarea").fill("Confirmed with Sam")
    first.locator(".enter").click()
    expect(first.locator(".comments")).to_have_text("Confirmed with Sam")
    first.locator(".resolved").click()
    expect(page.locator("#count")).to_have_text("1 of 2 tasks resolved")
    page.locator("#copy").click()
    export = page.locator("#manual").input_value()
    assert "Sam" in export and "Circulate the minutes" in export and "recording" not in export
    first.locator(".pending").click()
    expect(page.locator("#copy")).to_be_disabled()
    page.locator("#sample").select_option("completed-work")
    page.locator("#extract").click()
    expect(rows).to_have_count(0)
    expect(page.locator("#count")).to_have_text("No action items found.")
    assert not errors, errors


def main(channel):
    with TemporaryDirectory() as folder, ZipFile(ARCHIVE) as package:
        assert sorted(package.namelist()) == sorted("meeting-action-tracker/" + f for f in FILES)
        package.extractall(folder)
        root = Path(folder) / "meeting-action-tracker"
        sys.path.insert(0, str(root))
        from app import app
        assert Path(app.root_path).resolve() == root.resolve()
        assert app.config["GRAPH_CONTEXT_BUDGET"] == 10_000
        with patch.dict(os.environ, OPENAI_API_KEY=""), patch(
                "requests.post", side_effect=AssertionError("Provider calls forbidden")) as post:
            result = app.test_client().post("/extract", json={
                "model": "gpt-4.1-mini", "second_model": "gpt-4.1", "transcript": "A sample"})
            assert result.status_code == 503
            with make_server("127.0.0.1", 0, app) as server:
                thread = Thread(target=server.serve_forever, daemon=True)
                thread.start()
                try:
                    with sync_playwright() as playwright:
                        browser = playwright.chromium.launch(channel=channel, headless=True)
                        review(browser.new_page(), f"http://127.0.0.1:{server.server_port}/")
                        browser.close()
                finally:
                    server.shutdown()
                    thread.join()
            post.assert_not_called()
    print("Packaged browser review passed without provider access.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--channel", help="Use an installed Chromium channel such as msedge")
    main(parser.parse_args().channel)
