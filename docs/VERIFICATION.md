# Verification — v0.2.0, 2026-12-27

## Confirmed locally

- **33/33 Python tests passed**: fixture diagnosis, bounded arithmetic, decision policy, controlled candidate selection, replay outcomes and matched-load guard, HTTP origin/host checks, and model response validation with fake transport.
- **840 portable/Python parity comparisons passed**: 120 seeded capacity/decision cases (20 per fixture) and 720 associated matched/unmatched follow-up replay outcomes. Numeric UI values agree within the stated rounding tolerance. These are software consistency checks, not 840 real incidents, model evaluations or medical/engineering guarantees.
- Actual headless Chromium desktop and mobile: all six scenarios, 9 evidence references, capacity recalculation including overbudget/fits, decision table, three follow-up outcomes, deterministic Markdown export, offline provider disabled, no page errors or mobile horizontal overflow.
- Separate actual Chromium + injected **mock provider**: one explicit consent, successful JSON and evidence/decision validation, process limit, no real provider networking.
- Portable file:// demo: actual browser opened directly from disk, comparison, rehearsal and export passed, live inference disabled, zero HTTP requests, no page errors.
- Python compile, JavaScript syntax, generated file, and ZIP integrity checked.
- The demo includes original synthetic numerical cases; follow-up values are scripted observations, **not inferred future outcomes**.

## Not verified

No actual authenticated Token Factory inference, current credits, model catalog access or paid call. Public static hosting is not enabled. The full local server is ready for an authorized live inference test after credits/model access are verified. No production changes, live server credentials, customer telemetry, or external deployment are involved. The previous commercial and competition code was not modified; this repository is separate.

## Reproduce

```bash
python -m unittest discover -s tests -v
python scripts/build_offline_demo.py
python tests/offline_parity.py
```

For optional Chromium smoke tests install Playwright's browser or supply the path to a supported Chromium executable via COPILOT_BROWSER_EXECUTABLE. Run from repository root:

```bash
PYTHONPATH=. python tests/browser_smoke.py
PYTHONPATH=. python tests/browser_mock_inference.py
PYTHONPATH=. python tests/browser_portable.py
```

Mock-provider evidence is intentionally kept separate from real-provider evidence. No screenshot is presented as proof of live inference. User-facing browser screenshots were obtained from the actual offline UI.

