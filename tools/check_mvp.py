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


def user_review(page, url):
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("dialog", lambda d: d.accept())
    page.goto(url)
    expect(page.locator('a[href*="engineering"]')).to_have_count(0)
    expect(page.get_by_text("Engineering Lab")).to_have_count(0)
    # Emulate the directory picker without touching the tester's real files.
    page.evaluate("""() => {
        const files = new Map()
        window.showDirectoryPicker = async () => ({
            name: "Test folder",
            values: () => files.values(),
            getFileHandle: async name => {
                if (!files.has(name)) {
                    let text = ""
                    files.set(name, {kind:"file", name,
                        getFile:async()=>new File([text],name),
                        createWritable:async()=>({write:async value=>text=value,close:async()=>{}})
                    })
                }
                return files.get(name)
            }
        })
    }""")
    page.locator("#history").click()
    page.locator("#connect").click()
    page.locator("#run").click()
    expect(page.locator(".cost")).to_contain_text("Actual extraction cost")
    expect(page.locator(".cost b")).to_have_text("$0.00")
    expect(page.locator("#summary")).to_be_enabled()
    expect(page.locator("#talk .lit")).to_contain_text("floor plan")
    expect(page.locator("#items")).to_contain_text("contractor")
    source = page.locator("#talk .speech").element_handle()
    page.locator("#items .notice button.task").first.click()
    expect(page.locator("#talk .lit")).to_contain_text("contractor")
    assert source.evaluate("node => node.isConnected")
    first = page.locator("article:not(.notice)").first
    first.locator("button.task").click()
    expect(page.locator("#talk .lit")).to_contain_text("floor plan")
    first.get_by_text("Edit", exact=True).click()
    first.locator("input").nth(1).fill("Ravi")
    first.get_by_text("Save", exact=True).click()
    first.get_by_text("Resolve", exact=True).click()
    first.locator("input").fill("Private note")
    first.get_by_text("Enter").click()
    first.get_by_text("Remove").click()
    expect(page.locator("#summary")).to_be_enabled()
    page.locator("#summary").click()
    expect(page.locator("#output .removed")).to_contain_text("Ravi")
    expect(page.locator("#output")).not_to_contain_text("Private note")
    page.locator("#summary").click()
    with page.expect_download() as removed_file:
        page.locator("#download").click()
    page.locator("#back").click()
    page.locator("#new").click()
    page.locator("#file").set_input_files(removed_file.value.path())
    page.locator("#summary").click()
    expect(page.locator("#output .removed")).to_contain_text("Ravi")
    expect(page.locator(".time b")).to_have_text("0.0 s")
    page.locator("#summary").click()
    page.locator("#undo").click()
    page.locator("#summary").click()
    expect(page.locator("#output .removed")).to_have_count(0)
    sheet = page.locator("#output")
    expect(sheet).to_contain_text("Ravi")
    expect(sheet).not_to_contain_text("Private note")
    expect(sheet.locator(".confirmed")).not_to_contain_text("access list")
    expect(sheet.locator(".unresolved")).to_contain_text("access list")
    expect(sheet.locator(".unresolved")).to_contain_text("Unresolved items")
    assert "Unresolved items" in sheet.locator("textarea").input_value()
    for name in ("Word", "Excel", "PDF"):
        with page.expect_download() as event:
            sheet.get_by_text("Download " + name).click()
        assert event.value.path().stat().st_size > 500
    with page.expect_download() as event:
        page.locator("#download").click()
    page.locator("#back").click()
    page.locator("#new").click()
    page.locator("#history").click()
    page.locator("#archive button").first.click()
    expect(page.locator("#items")).to_contain_text("Private note")
    page.locator("#back").click()
    page.locator("#new").click()
    page.locator("#file").set_input_files(event.value.path())
    expect(page.locator("#items")).to_contain_text("Private note")
    page.locator("#back").click()
    page.locator("#new").click()
    # The offline browser fixture counts one character per simulated token.
    expect(page.get_by_text("Recommended maximum 7,000", exact=True)).to_be_visible()
    for count in (6999, 7000, 7001, 7000):
        page.locator("#notes").fill("x" * count)
        expect(page.locator("#tokens")).to_have_text(f"{count:,} input tokens")
        warning = page.locator("#warning")
        if count > 7000:
            expect(warning).to_be_visible()
            expect(warning).to_contain_text("Above 7,000 tokens")
        else:
            expect(warning).to_be_hidden()
        expect(page.locator("#run")).to_be_enabled()
    page.locator("#notes").fill("Tim: I will send notes.")
    expect(page.locator("#mpeople")).to_have_value("Tim")
    expect(page.locator(".cost")).to_contain_text("Estimated extraction cost")
    expect(page.locator(".cost b")).to_contain_text("$")
    attempts = []
    def failed_extraction(route):
        attempts.append(route.request.url)
        route.fulfill(status=502, json={"error":"Retry later"})
    page.route("**/extract", failed_extraction)
    run = page.locator("#run")
    expect(run).to_have_text("Extract")
    run.click()
    expect(page.locator("#repeatTitle")).to_have_text("OpenAI API charges apply")
    expect(page.locator("#chargeRange")).to_have_text(page.locator(".cost b").inner_text())
    expect(page.locator("#repeat button[value=cancel]")).to_be_focused()
    page.locator("#repeat button[value=cancel]").click()
    expect(page.locator("#notes")).to_have_value("Tim: I will send notes.")
    run.click()
    expect(page.locator("#repeat")).to_be_visible()
    page.keyboard.press("Escape")
    expect(page.locator("#repeat")).to_be_hidden()
    assert not attempts
    run.click()
    page.locator("#approveExtraction").click()
    expect(page.locator("#error")).to_have_text("Retry later")
    assert len(attempts) == 1
    expect(page.locator("#notes")).to_have_value("Tim: I will send notes.")
    page.unroute("**/extract")
    page.route("**/extract", lambda r: r.fulfill(json={"actions":[
        {"task":"Send notes", "owner":"Tim", "evidence":["Tim: I will send notes."]}],
        "extraction_usd":0.0084, "manual_questions":["When?"]}))
    page.locator("#run").click()
    page.locator("#approveExtraction").click()
    expect(page.locator(".cost b")).to_have_text("$0.0084")
    expect(page.locator(".time + .cost")).to_have_count(1)
    expect(page.locator(".time b")).to_contain_text(" s")
    expect(page.locator("#items")).to_contain_text("When?")
    expect(page.locator("#talk .lit")).to_have_text("Tim: I will send notes.")
    page.locator("#items article:not(.notice)").first.get_by_text("Resolve", exact=True).click()
    page.locator("#summary").click()
    expect(page.locator(".cost b")).to_have_text("$0.0084")
    page.locator("#back").click()
    expect(page.locator(".cost")).to_contain_text("Estimated extraction cost")
    page.unroute("**/extract")
    page.route("**/extract", lambda r: r.fulfill(json={"actions":[], "extraction_usd":None}))
    page.locator("#run").click()
    expect(page.locator("#repeat")).to_be_visible()
    page.locator("#repeat button[value=cancel]").click()
    expect(page.locator("#resume")).to_be_visible()
    page.locator("#resume").click()
    expect(page.locator(".cost b")).to_have_text("$0.0084")
    page.locator("#back").click()
    page.locator("#run").click()
    expect(page.locator("#repeatMessage")).to_contain_text("additional API charges")
    page.locator("#approveExtraction").click()
    expect(page.locator(".cost b")).to_have_text("Unavailable")
    reset = page.locator("#resetSession")
    expect(page.locator("#resetSession + #summary")).to_contain_text("Preview export")
    reset.click()
    page.locator("#resetDialog button[value=cancel]").click()
    expect(page.locator("#workspace")).to_be_visible()
    reset.click()
    page.locator("#resetDialog button[value=reset]").click()
    expect(page.locator("#entry")).to_be_visible()
    expect(page.locator("#notes")).to_have_value("")
    expect(page.locator("#resume")).to_be_hidden()
    expect(page.locator("#download")).to_be_disabled()
    page.locator("#sample").click()
    page.locator("#run").click()
    page.locator("#summary").click()
    expect(page.locator("#resetSession + #summary")).to_contain_text("Back to review")
    reset.click()
    page.keyboard.press("Escape")
    expect(page.locator("#output")).to_be_visible()
    reset.click()
    page.locator("#resetDialog button[value=reset]").click()
    expect(page.locator("#mtitle")).to_be_focused()
    expect(page.locator("#talk")).to_be_empty()
    expect(page.locator("#output")).to_be_empty()
    expect(page.locator("#items")).to_be_empty()
    expect(page.locator(".metrics")).to_have_count(0)
    page.locator("#history").click()
    expect(page.locator("#archive button").first).to_be_visible()
    assert not errors, errors


def review(page, url):
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("dialog", lambda dialog: dialog.accept())
    page.goto(url)
    expect(page.locator("#duplicate-mode option:checked")).to_contain_text("35% context")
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
    # Exercise both trace links with local responses and preserve previous results.
    page.locator("#model").select_option("gpt-4.1-mini")
    trace_ids = ["trace_" + "1" * 32, "trace_" + "2" * 32]

    def answer(route):
        if len(trace_ids) == 2:
            route.fulfill(json=dict(actions=[], questions=[], trace_id=trace_ids.pop(0),
                                    manual_questions=["Verify the date?"],
                                    question_warnings={"unsupported_passage": 1}))
        else:
            route.fulfill(status=502, json=dict(error="System error", trace_id=trace_ids.pop(0)))

    page.route("**/extract", answer)
    for number in ("1", "2"):
        page.locator("#extract").click()
        link = page.locator("#trace-link")
        expect(link).to_be_visible()
        expect(link).to_have_attribute("href", "https://platform.openai.com/traces/trace?trace_id=trace_" + number * 32)
        expect(page.locator("#questions")).to_contain_text("Verify the date?")
    expect(page.locator("#feedback")).to_have_text("System error")
    assert not errors, errors


def main(channel):
    with TemporaryDirectory() as folder, ZipFile(ARCHIVE) as package:
        assert sorted(package.namelist()) == sorted("meeting-action-tracker/" + f for f in FILES)
        assert "index.html" not in FILES and "engineering.py" not in FILES
        package.extractall(folder)
        root = Path(folder) / "meeting-action-tracker"
        sys.path.insert(0, str(root))
        from app import app, luna_window
        assert Path(app.root_path).resolve() == root.resolve()
        for path in ("/engineering", "/index.html", "/ui/../index.html"):
            assert app.test_client().get(path).status_code == 404
        sys.path.append(str(Path(__file__).resolve().parents[1]))
        from engineering import create_lab
        lab = create_lab()
        client = lab.test_client()
        with client.get("/") as response:
            assert response.status_code == 200
            assert "WWW-Authenticate" not in response.headers
        assert client.get("/", headers={"Host": "untrusted.invalid"}).status_code == 400
        for path in ("/extract", "/token-count"):
            assert client.post(path, json={}).status_code == 400
        assert luna_window().limit == app.config["LUNA_CONTEXT_TOKENS"] * 35 // 100
        with patch("shadow.count_tokens", side_effect=len), patch.dict(os.environ, OPENAI_API_KEY=""), patch(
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
                        with make_server("127.0.0.1", 0, lab) as private:
                            worker = Thread(target=private.serve_forever, daemon=True)
                            worker.start()
                            try:
                                page = browser.new_page()
                                review(page, f"http://127.0.0.1:{private.server_port}/")
                            finally:
                                private.shutdown()
                                worker.join()
                        user_review(browser.new_page(), f"http://127.0.0.1:{server.server_port}/")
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
