# Freespirits AI Hosting Copilot

**Evidence-first performance triage and capacity what-if planning.**

Hosting teams repeatedly need to decide whether a slow application reflects hypervisor contention, a saturated PHP-FPM pool, memory pressure or CPU execution saturation. Increasing worker limits in the wrong incident can worsen the problem. This prototype presents a reproducible synthetic incident lab, deterministic evidence, a conservative memory/concurrency estimator, and an optional Nebius reasoning layer that selects a supported hypothesis and evidence IDs. It produces a local, copyable operator brief. No live server access or configuration changes are possible.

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

Select a scenario, calculate your what-if scenario, tick the explicit consent checkbox and run live Nebius analysis. Successful requests use the official HTTPS `api.tokenfactory.nebius.com/v1/chat/completions` endpoint directly. Failed or unsupported model output is rejected; the offline diagnosis still works. No router, model fallback, external tool calls, or hidden inference. When finished, close the server and clear the environment variable.

**Verification status:** The local mock transport and request/response contract are tested. Actual authenticated provider inference, account credit balance, model ID availability and NVIDIA partner qualification **are not verified yet**. This prototype is not a final contest submission.

## What this project does differently

The earlier public CWP7 Resource Shield AI entry was a security incident analyst. This is a separate, newly written performance & capacity planning application. No commercial CWP7 source or earlier contest source is included. The new interaction centers on matched baseline/recent comparisons, hypothesis prioritization, interactive RAM/worker budgets, risk-gated what-if calculations, and reproducible export. The fixtures are original synthetic numerical data, not extracted or anonymized customer telemetry. See [architecture](docs/ARCHITECTURE.md).

## Scope and safeguards

- Six fictional telemetry cases, 24 samples each; no incoming log upload or arbitrary prompts.
- Thresholds are transparent heuristic screens, not general production recommendations.
- Configured caps are ceilings, **not RAM reservations**. P95 RSS may count shared pages more than once. Estimate only; validate PSS/cgroup accounting, CPU, throughput and I/O independently.
- Fixed read-only suggestions; actual server administration is entirely out of scope.
- Validated model output references supported hypotheses/actions and known evidence IDs. Its narrative is unverified AI text, not a second deterministic measurement.
- Export contains deterministic results only; no secrets or provider credentials.
- No persistence, accounts, remote destinations, or arbitrary shell commands. Local host and origin checks reject foreign host headers and cross-origin POSTs.
- Prospective open-source release: MIT. A public release and official submission require the owner's separate approval.

## Test

```bash
python -m unittest discover -s tests -v
```

Tests include six known fixture diagnoses, capacity arithmetic and guards, invalid metrics, direct model contract with a fake transport, reject-on-unsupported-evidence, local HTTP routes and cross-origin protections. No paid networking during test. The 20 tests passed; actual desktop/mobile Chromium interactions and a separate mocked-provider browser flow passed too. See [verification](docs/VERIFICATION.md) for reproduction and the important distinction from live model testing.

## Hackathon readiness

Official Devpost entry requires actual runtime use of Nebius Token Factory or AI Cloud, working demo/test instructions, public OSI-licensed repository with README, English explanation, and public YouTube video under three minutes. The contest's official rules and submission form prevail. See [Nebius AI Builder Hackathon rules](https://nebiusaibuilderhackathon.devpost.com/rules). Real provider verification and public repo/video have not been completed. Do not claim or submit until confirmed.

