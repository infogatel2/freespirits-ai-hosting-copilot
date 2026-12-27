# Verification — 2026-12-27, v0.1.0

- Python unit/HTTP/contract suite: **20 of 20 passed**.
- Actual headless Chromium desktop (1440×1000) and mobile (390×844) smoke: **passed**. Verified all six scenario selections, nine evidence ledger rows, memory estimate recalculation including 30-worker exceeds / 16-worker fits, deterministic operator brief download, no horizontal overflow on the mobile viewport, and disabled live inference in offline mode. No page errors.
- Additional actual headless Chromium integration test with an explicitly injected mock provider: **passed**. Verified opt-in checkbox, API round trip, validated evidence IDs E2/E7, mocked model label, local attempt limit and credential absent from request payload. This is a mock provider integration test, **not** an actual Nebius call.
- Syntax: Python compile and JavaScript syntax passed.
- No live API call, API key access, deployment, production changes, public repository publication, or Devpost submission occurred.
- Pending: owner approves public MIT-licensed repository; actual authenticated Token Factory inference with a scoped key and verified available credits; model ID, latency, token usage and evidence-validation acceptance from real provider; contest video and final submission.

## Reproduce

```bash
python -m unittest discover -s tests -v
```

Optional browser smoke tests use Playwright as a test-only dependency, not an application dependency. Install a supported Chromium for Playwright or set `COPILOT_BROWSER_EXECUTABLE` to an existing supported Chromium binary. Run from the repository root:

```bash
PYTHONPATH=. python tests/browser_smoke.py
PYTHONPATH=. python tests/browser_mock_inference.py
```

The desktop/mobile screenshots were captured from the real local UI in offline mode, not fabricated model results. The browser test clears real key variables and disables live calls; the mock-provider test supplies a fake local transport.

