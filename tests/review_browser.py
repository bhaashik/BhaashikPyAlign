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
                page = browser.new_context().new_page()
                page.goto(url)
                exercise(page)
                page.wait_for_function("document.querySelector('#saved').textContent.startsWith('Saved in')")
                page.reload()
                page.wait_for_selector("#note")
                other = page.context.new_page()
                other.goto(url)
                other.wait_for_selector("#note")
                before = page.input_value("#note")
                page.fill("#note", "persistent revision")
                page.press("#note", "Tab")
                page.wait_for_function("document.querySelector('#saved').textContent.startsWith('Saved in')")
                other.fill("#note", "stale revision")
                other.press("#note", "Tab")
                other.wait_for_function("document.querySelector('#saved').textContent.includes('Another tab')")
                other.close()
                page.reload()
                assert page.input_value("#note") == "persistent revision"
                page.click("#undo")
                page.wait_for_function("document.querySelector('#saved').textContent.startsWith('Saved in')")
                page.reload()
                assert page.input_value("#note") == before
                page.click("#redo")
                assert page.input_value("#note") == "persistent revision"
                legacy = browser.new_context().new_page()
                legacy.goto(url)
                legacy.wait_for_selector(".source")
                legacy.evaluate("""async () => {
                    const {project} = await import("./model.mjs");
                    const p = project([{source:"legacy",target:"sample"}]);
                    localStorage.setItem("bhaashik.review.v1", JSON.stringify({
                        p, actor:"reviewer", name:"Migrated", i:0
                    }));
                }""")
                legacy.reload()
                legacy.wait_for_function("document.querySelector('#saved').textContent.startsWith('Saved in')")
                legacy.evaluate("localStorage.clear()")
                legacy.reload()
                legacy.wait_for_selector(".source")
                assert legacy.input_value(".source") == "legacy"
                assert legacy.input_value("#actor") == "reviewer"
                legacy.set_viewport_size({"width":390,"height":844})
                legacy.click("#calibrate")
                item = dict(id="one",document_id="d",source="ई बा",target="यह है",
                            source_lang="bho_Deva",target_lang="hin_Deva",
                            parallel=dict(direction=dict(method="markers-v1",source_vote=2,target_vote=2,label="expected")))
                legacy.set_input_files("#blindFile",dict(name="test.jsonl",mimeType="text/plain",buffer=json.dumps(item).encode()))
                legacy.wait_for_selector("#fromText")
                assert legacy.locator("#direction").evaluate("(d)=>d.scrollWidth<=d.clientWidth")
                assert legacy.is_disabled("#fit")
                legacy.click('[data-label="expected"]')
                legacy.fill("#support","1")
                with legacy.expect_download() as labels:
                    legacy.click("#labels")
                label=json.loads(labels.value.path().read_bytes())
                assert label["label"]=="expected" and "votes" not in label
                with legacy.expect_download() as profile:
                    legacy.click("#fit")
                assert json.loads(profile.value.path().read_bytes())["pairs"]["bho-hin"]["threshold"]==4
                legacy.click("#leave")
                assert legacy.input_value(".source")=="legacy"
                def upload(selector,record):
                    legacy.set_input_files(selector,dict(name="review.json",mimeType="application/json",buffer=json.dumps(record).encode()))
                with legacy.expect_download() as saved:
                    legacy.click("#save")
                base=json.loads(saved.value.path().read_bytes())
                legacy.click("#adjudicate")
                upload("#firstProject",base)
                upload("#secondProject",base)
                legacy.check("#includeWords")
                legacy.click("#runCompare")
                legacy.wait_for_selector("#issueTitle")
                assert "legacy" in legacy.inner_text("#leftReview")
                assert legacy.locator("#judge").evaluate("(d)=>d.scrollWidth<=d.clientWidth")
                legacy.select_option("#reasonFilter","unresolved")
                with legacy.expect_download() as issues:
                    legacy.click("#saveIssues")
                assert json.loads(issues.value.path().read_bytes())["words"]
                legacy.click("#openOrigin")
                assert legacy.input_value("#mode")=="verify"
                legacy.click("#adjudicate")
                legacy.click("#directionCases summary")
                upload("#conflictFile",dict(item,reviewers=["A","B"],votes=["expected","reversed"],label="",reason=""))
                legacy.select_option("#verdict","uncertain")
                legacy.fill("#explain","Check both sentences")
                with legacy.expect_download() as resolved:
                    legacy.click("#saveResolution")
                assert resolved.value.suggested_filename=="resolved.jsonl"
                assert json.loads(resolved.value.path().read_bytes())["label"]=="uncertain"
                legacy.click("#judgeClose")
                browser.close()
        finally:
            server.terminate()
