"""Optional end-to-end smoke test. Run directly with Playwright and Chromium."""

import json
import shutil
from pathlib import Path
from subprocess import PIPE, Popen
from sys import executable

from playwright.sync_api import sync_playwright


def exercise(page):
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("dialog", lambda dialog: dialog.accept())
    page.set_default_timeout(8000)

    def mode(value):
        page.select_option("#mode", value)

    def download(selector):
        with page.expect_download() as result:
            page.click(selector)
        return result.value.path().read_bytes()

    def approve():
        page.click('[data-action="Approved"]')
        page.click("#prev")

    assert page.input_value("#mode") == "verify"
    assert not page.is_editable(".source")
    page.click("#alignment")
    assert page.is_hidden("#tools")
    page.click("#wordTab")
    target = "#targets button:nth-child(2)"
    assert page.is_disabled(target)
    mode("links")
    page.click(target)
    assert page.locator("#targets [aria-pressed=true]").count() == 2
    page.click("#undo")
    page.click("#redo")
    approve()

    mode("text")
    original = page.input_value(".source")
    for button in ("#cancel", "#commit"):
        assert page.input_value(".source") == original
        page.click("#editText")
        page.locator("#draft textarea").first.fill("Hello कइसन बानी?")
        assert "2 removed" in page.inner_text("#impact")
        page.click(button)
    assert page.input_value(".source").startswith("Hello")
    page.click("#undo")
    assert page.input_value(".source") == original
    page.click("#redo")

    mode("structure")
    page.click("#tokenTab")
    page.locator("#value").evaluate("e => e.setSelectionRange(2,2)")
    page.click("text=Split token")
    assert page.locator("#sources button").count() == 4
    page.click("text=Merge with next")
    assert page.locator("#sources button").count() == 3
    page.click("#alignment")
    page.click('[data-action="Insert"]')
    assert page.locator("nav button").count() == 4
    page.click("#undo")
    page.reload()
    assert page.input_value("#mode") == "verify"
    assert page.is_disabled("#redo")
    mode("structure")
    page.click("#redo")
    page.click("#undo")

    mode("verify")
    page.click("#translation")
    approve()
    page.click("#alignment")
    approve()
    assert json.loads(download("#export"))["source"] == "Hello कइसन बानी?"
    page.click("#wordTab")
    approve()
    assert b"NULL ({ 1 })" in download("#a3")
    assert download("#pharaoh").strip() == b"1-1 2-2"
    data = download("#save")
    mode("structure")
    page.set_input_files("#file", {
        "name": "again.json", "mimeType": "application/json", "buffer": data,
    })
    page.wait_for_selector("text=again.json")
    assert page.input_value("#mode") == "verify"
    assert json.loads(download("#save")) == json.loads(data)
    page.set_viewport_size({"width": 390, "height": 844})
    for tab in ("#translation", "#alignment", "#wordTab", "#tokenTab"):
        page.click(tab)
        assert page.evaluate("document.body.scrollWidth <= innerWidth"), tab
    assert not errors, errors


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    with Popen([executable, "-m", "bhaashik.align.review", "--port", "0"],
               cwd=root / "src", stdout=PIPE, text=True) as server:
        try:
            url = next(line.split()[-1] for line in server.stdout
                       if line.startswith("Review at "))
            with sync_playwright() as playwright:
                browser = playwright.chromium.launch(executable_path=shutil.which("chromium"))
                page = browser.new_page()
                page.goto(url)
                exercise(page)
                browser.close()
        finally:
            server.terminate()
