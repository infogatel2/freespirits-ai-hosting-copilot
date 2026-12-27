"""Local actual browser + fake provider, never live or billable."""
import json,os,threading
from playwright.sync_api import sync_playwright,expect
from copilot.nebius import LiveAnalyzer
from server import CopilotServer

os.environ["COPILOT_ALLOW_NEBIUS"]="1"
os.environ["NEBIUS_API_KEY"]="fake-test-not-a-key"
os.environ["COPILOT_MAX_LIVE_CALLS"]="1"
called=[]
def fake_provider(payload,key):
    called.append(payload)
    return {"model":"mock-contract-only","choices":[{"finish_reason":"stop","message":{"content":json.dumps({"hypothesis_id":"hypervisor_contention","evidence_ids":["E2","E7"],"action_ids":["host_provider"],"explanation":"The synthetic CPU steal and latency increase in the recent window.","uncertainty":"Compare with provider capacity before making adjustments.","decision_id":"investigate"})}}],"usage":{"total_tokens":123}}
with CopilotServer(("127.0.0.1",0),LiveAnalyzer(fake_provider)) as h:
    t=threading.Thread(target=h.serve_forever,daemon=True);t.start()
    try:
        with sync_playwright() as p:
            executable=os.environ.get("COPILOT_BROWSER_EXECUTABLE")
            browser=p.chromium.launch(executable_path=executable,headless=True,args=["--no-sandbox"] if executable else [])
            page=browser.new_page(viewport={"width":1280,"height":800})
            errors=[];page.on("pageerror",lambda e: errors.append(str(e)))
            page.goto(f"http://127.0.0.1:{h.server_port}",wait_until="networkidle")
            expect(page.locator("#diagnosis-title")).to_have_text("Hypervisor contention")
            assert not called
            assert page.locator("#run-live").is_disabled()
            page.locator("#confirm-live").check()
            assert page.locator("#run-live").is_enabled()
            page.locator("#run-live").click()
            expect(page.locator("#ai-result")).to_contain_text("Validated references: E2, E7")
            expect(page.locator("#ai-result")).to_contain_text("mock-contract-only")
            expect(page.locator("#ai-result")).to_contain_text("AI decision: Investigate first")
            assert len(called)==1
            assert page.locator("#run-live").is_disabled()
            assert "fake-test-not-a-key" not in json.dumps(called)
            assert not errors,errors
            browser.close()
            print("PASS: actual browser consent and mocked provider contract; display validated references, one attempt, no networking.")
    finally:h.shutdown();t.join(timeout=3)
