# Freespirits AI Hosting Copilot

**Evidence-first performance triage, capacity decisions and verification rehearsal.**

Release **v0.2.0 — Decision Workbench**.

Hosting teams repeatedly need to decide whether a slow application reflects hypervisor contention, a saturated PHP-FPM pool, memory pressure or CPU execution saturation. Increasing worker limits in the wrong incident can worsen the problem. This prototype presents a reproducible synthetic incident lab, deterministic evidence, a conservative memory/concurrency estimator, and an optional Nebius reasoning layer that selects a supported hypothesis and evidence IDs. It compares four candidate PHP-worker ceilings under identical guardrails, rehearses matched-load verification using fictional follow-up observations, and produces a reproducible local operator brief. No live server access or configuration changes are possible.

## Open the one-file offline lab — no install

Download [docs/offline-demo.html](docs/offline-demo.html) and open it directly in a modern browser. All six incident cases, calculations, candidate comparisons, follow-up verification and report export work without a web server or Internet connection. The portable file has **no live inference** and cannot request an API key. It is generated from the same Python fixture data; arithmetic and replay parity are verified.

For the genuine Nebius integration, run the full local app below.

## Run locally (no dependencies, API keys or billing)

Python 3.10+ and a modern browser.

```bash
python server.py
```

Open **http://127.0.0.1:8090**. On Windows, use `py -3 server.py` if needed. The service intentionally binds to loopback; **do not expose it directly on the Internet**. Default mode is deterministic, with no external network calls. Browse six fictional cases, compare baseline and recent telemetry, change a proposed worker budget, and download an operator brief.

## Live Nebius analysis (optional and potentially billable)

Source: [Nebius Token Factory official cookbook (OpenAI-compatible endpoint and current model selection)](https://github.com/nebius/token-factory-cookbook/blob/main/api/comparing-models/README.md).

1. Confirm a valid Token Factory project, balance/credits and model access in your own console. The configured default model is the organizer's recommended NVIDIA model ID as listed in the cookbook, **`nvidia/Nemotron-3.5-Super-VL`**; actual availability and pricing for your project must be verified. Set `NEBIUS_MODEL` to an exact authorized model if necessary, without claiming NVIDIA partner eligibility until its use is demonstrated.
2. Use a scoped key stored **only locally** in the process environment. Never paste it into chat, a GitHub file, or the browser. Do not rely on a shared production key.
3. Start the server with explicit live mode and a small attempt limit. Each model call consumes tokens and may cost money; there is no automatic call or retry. The process-level limit is not a provider spending cap. Check balance/limits independently.

Linux/macOS (Bash; input is hidden):

```bash
read -rs -p "Token Factory key: " NEBIUS_API_KEY; echo
export NEBIUS_API_KEY
export NEBIUS_MODEL="nvidia/Nemotron-3.5-Super-VL"
export COPILOT_ALLOW_NEBIUS=1
export COPILOT_MAX_LIVE_CALLS=3
python server.py
```

Windows PowerShell:

```powershell
$secure = Read-Host "Token Factory key" -AsSecureString
$env:NEBIUS_API_KEY = [System.Net.NetworkCredential]::new("", $secure).Password
$env:NEBIUS_MODEL = "nvidia/Nemotron-3.5-Super-VL"
$env:COPILOT_ALLOW_NEBIUS = "1"
$env:COPILOT_MAX_LIVE_CALLS = "3"
py -3 server.py
```

Select a scenario, calculate your what-if scenario, compare the candidate paths, optionally run a synthetic follow-up verification, then tick the explicit consent checkbox and run live Nebius analysis. Successful requests use the official HTTPS `api.tokenfactory.nebius.com/v1/chat/completions` endpoint directly. Failed or unsupported model output is rejected; the offline diagnosis still works. No router, model fallback, external tool calls, or hidden inference. When finished, close the server and clear the environment variable.

**Verification status:** The local mock transport and request/response contract are tested. Actual authenticated provider inference, account credit balance, model ID availability and NVIDIA partner qualification **are not verified yet**. This prototype is not a final contest submission.

## What this project does differently

The earlier public CWP7 Resource Shield AI entry was a security incident analyst. This is a separate, newly written performance & capacity planning application. No commercial CWP7 source or earlier contest source is included. The new interaction centers on matched baseline/recent comparisons, hypothesis prioritization, interactive RAM/worker budgets, four risk-gated what-if alternatives, synthetic matched-load verification rehearsals, and reproducible export. The model chooses only a deterministic allowed decision or further investigation, with stricter choices after inconclusive or regressed observations. The fixtures are original synthetic numerical data, not extracted or anonymized customer telemetry. See [architecture](docs/ARCHITECTURE.md).

## Scope and safeguards

- Six fictional telemetry cases, 24 samples each; no incoming log upload or arbitrary prompts.
- Thresholds are transparent heuristic screens, not general production recommendations.
- Candidate comparisons share one estimate engine. The illustrative memory ceiling is never an AI-selectable recommendation.
- Rehearsal profiles are deliberately fictional follow-up observations; they do not model or predict outcomes of changing limits. Traffic mismatch makes verification inconclusive.
- Configured caps are ceilings, **not RAM reservations**. P95 RSS may count shared pages more than once. Estimate only; validate PSS/cgroup accounting, CPU, throughput and I/O independently.
- Fixed read-only suggestions; actual server administration is entirely out of scope.
- Validated model output references supported hypotheses/actions, allowed decision IDs and known evidence IDs. Its narrative is unverified AI text, not a second deterministic measurement.
- Export contains deterministic results only; no secrets or provider credentials.
- No persistence, accounts, remote destinations, or arbitrary shell commands. Local host and origin checks reject foreign host headers and cross-origin POSTs.
- Open-source demo: MIT. Live hosting, production access, and official Devpost submission remain separate decisions.

## Test

```bash
python -m unittest discover -s tests -v
```

Tests include six known fixture diagnoses, capacity arithmetic and guards, invalid metrics, direct model contract with a fake transport, reject-on-unsupported-evidence, local HTTP routes and cross-origin protections. No paid networking during test. The 33 tests passed; 840 deterministic portable/Python capacity and rehearsal parity comparisons passed. Actual desktop/mobile Chromium, offline file:// interactions, and a separate mocked-provider browser flow passed too. See [verification](docs/VERIFICATION.md) for reproduction and the important distinction from live model testing.

## Rebuild portable demo and parity test

From the repository root, `python scripts/build_offline_demo.py` regenerates the single HTML file. `python tests/offline_parity.py` uses Node.js to compare 840 seeded portable/Python outputs and verifier outcomes. No live inference or network calls.

## Hackathon readiness

Official Devpost entry requires actual runtime use of Nebius Token Factory or AI Cloud, working demo/test instructions, public OSI-licensed repository with README, English explanation, and public YouTube video under three minutes. The contest's official rules and submission form prevail. See [Nebius AI Builder Hackathon rules](https://nebiusaibuilderhackathon.devpost.com/rules). Public code repository is available; real provider verification, contest demo video, and official project submission have not been completed. Do not claim or submit until confirmed.

