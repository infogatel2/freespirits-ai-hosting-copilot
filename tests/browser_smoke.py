"""Optional actual Chromium UI smoke; requires Playwright + Chromium."""
import os, re, threading
from pathlib import Path
from playwright.sync_api import sync_playwright, expect
from server import CopilotServer

os.environ["COPILOT_ALLOW_NEBIUS"]="0"
os.environ.pop("NEBIUS_API_KEY",None)
out=Path("test-output");out.mkdir(exist_ok=True)
httpd=CopilotServer(("127.0.0.1",0));t=threading.Thread(target=httpd.serve_forever,daemon=True);t.start()
base=f"http://127.0.0.1:{httpd.server_port}"
errors=[]
try:
    with sync_playwright() as p:
        executable=os.environ.get("COPILOT_BROWSER_EXECUTABLE")
        browser=p.chromium.launch(executable_path=executable,headless=True,args=["--no-sandbox"] if executable else [])
        page=browser.new_page(viewport={"width":1440,"height":1000},accept_downloads=True)
        page.on("pageerror",lambda e: errors.append(str(e)))
        page.goto(base,wait_until="networkidle")
        expect(page.locator("#diagnosis-title")).to_have_text("Hypervisor contention")
        assert page.locator("#run-live").is_disabled()
        page.screenshot(path=str(out/"desktop-initial.png"),full_page=True)
        for id,expected in {"php":"PHP pool saturation","memory":"Memory pressure","cpu":"Execution CPU saturation","healthy":"Healthy in this window","mixed":"Multiple simultaneous signals","steal":"Hypervisor contention"}.items():
            page.locator(f'button[data-id="{id}"]').click()
            expect(page.locator("#diagnosis-title")).to_have_text(expected)
            assert page.locator("#evidence tr").count()==9
        page.locator('button[data-id="php"]').click()
        expect(page.locator("#diagnosis-title")).to_have_text("PHP pool saturation")
        page.locator('input[name="proposed_workers"]').fill("30")
        page.get_by_role("button",name="Calculate scenario").click()
        expect(page.locator("#plan-status")).to_have_class(re.compile(r"exceeds"))
        assert "exceeds" in page.locator("#plan-status").inner_text().lower()
        page.locator('input[name="proposed_workers"]').fill("16")
        page.get_by_role("button",name="Calculate scenario").click()
        expect(page.locator("#plan-status")).to_have_class(re.compile(r"fits"))
        assert "fits" in page.locator("#plan-status").inner_text().lower()
        expect(page.locator("#decision-title")).to_have_text("Meet demand estimate")
        expect(page.locator("#decision-options tr")).to_have_count(4)
        page.get_by_role("button",name="Run synthetic verification").click()
        expect(page.locator("#replay-result")).to_have_class(re.compile("verified_in_lab"))
        page.locator("#replay-profile").select_option("regressed")
        page.get_by_role("button",name="Run synthetic verification").click()
        expect(page.locator("#replay-result")).to_have_class(re.compile("regressed"))
        page.locator("#matched-workload").uncheck()
        page.get_by_role("button",name="Run synthetic verification").click()
        expect(page.locator("#replay-result")).to_have_class(re.compile("inconclusive"))
        page.locator("#matched-workload").check()
        page.locator("#replay-profile").select_option("improved")
        page.get_by_role("button",name="Run synthetic verification").click()
        expect(page.locator("#replay-result")).to_have_class(re.compile("verified_in_lab"))
        page.screenshot(path=str(out/"desktop-php.png"),full_page=True)
        page.locator("#decision-card").screenshot(path=str(out/"decision-card.png"))
        with page.expect_download() as dl:
            page.get_by_role("button",name="Download operator brief (.md)").click()
        brief=Path(dl.value.path()).read_text()
        assert "Synthetic scenario" in brief and "Worker ceiling: 23" in brief and "Estimated margin: 1092 MiB" in brief and "Decision comparison" in brief and "verified_in_lab" in brief
        mobile=browser.new_page(viewport={"width":390,"height":844},is_mobile=True,has_touch=True,device_scale_factor=1)
        mobile.on("pageerror",lambda e:errors.append(str(e)))
        mobile.goto(base,wait_until="networkidle")
        expect(mobile.locator("#diagnosis-title")).to_have_text("Hypervisor contention")
        width=mobile.evaluate("({scroll:document.documentElement.scrollWidth,client:document.documentElement.clientWidth})")
        assert width["scroll"]<=width["client"]+1,width
        mobile.screenshot(path=str(out/"mobile.png"),full_page=True)
        assert not errors,errors
        print("PASS: real Chromium six scenarios, 9 evidence references, capacity comparison, 3 rehearsal outcomes, export, disabled live button, mobile viewport; no page errors.")
        browser.close()
finally:
    httpd.shutdown();httpd.server_close();t.join(timeout=3)
