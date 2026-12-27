"""Actual self-contained file:// demo without local server or external requests."""
import os,re
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"test-output";OUT.mkdir(exist_ok=True)
with sync_playwright() as p:
    path=os.environ.get("COPILOT_BROWSER_EXECUTABLE")
    browser=p.chromium.launch(executable_path=path,headless=True,args=["--no-sandbox"] if path else [])
    page=browser.new_page(viewport={"width":1440,"height":1000},accept_downloads=True)
    network=[];errors=[]
    page.on("request",lambda r:network.append(r.url) if r.url.startswith(("http://","https://")) else None)
    page.on("pageerror",lambda e: errors.append(str(e)))
    page.goto((ROOT/"docs/offline-demo.html").as_uri())
    expect(page.locator("#provider-pill")).to_have_text("Portable lab · offline only")
    expect(page.locator("#diagnosis-title")).to_have_text("Hypervisor contention")
    page.locator('button[data-id="php"]').click()
    expect(page.locator("#decision-title")).to_have_text("Meet demand estimate")
    page.locator('input[name="proposed_workers"]').fill("30")
    page.get_by_role("button",name="Calculate scenario").click()
    expect(page.locator("#plan-status")).to_have_class(re.compile("exceeds"))
    page.locator('input[name="proposed_workers"]').fill("16")
    page.get_by_role("button",name="Calculate scenario").click()
    expect(page.locator("#plan-status")).to_have_class(re.compile("fits"))
    page.get_by_role("button",name="Run synthetic verification").click()
    expect(page.locator("#replay-result")).to_have_class(re.compile("verified_in_lab"))
    # Select a demonstrated inconclusive observation; guarded AI remains disabled.
    page.locator("#matched-workload").uncheck();page.get_by_role("button",name="Run synthetic verification").click()
    expect(page.locator("#replay-result")).to_have_class(re.compile("inconclusive"))
    assert page.locator("#run-live").is_disabled()
    with page.expect_download() as dl:page.get_by_role("button",name="Download operator brief (.md)").click()
    report=Path(dl.value.path()).read_text()
    assert "inconclusive" in report and "Decision comparison" in report
    page.locator("#matched-workload").check()
    page.get_by_role("button",name="Run synthetic verification").click()
    expect(page.locator("#replay-result")).to_have_class(re.compile("verified_in_lab"))
    page.screenshot(path=str(OUT/"portable-demo.png"),full_page=True)
    assert not network,network
    assert not errors,errors
    browser.close()
    print("PASS: file:// portable demo, decision matrix, guardrails, replay, export; no HTTP requests and no page errors.")
