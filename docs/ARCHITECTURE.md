# Design and verification notes — v0.2.0

## Core user journey
1. Select one of six hand-authored synthetic infrastructure situations.
2. Inspect four summary signals, baseline/recent chart, queue chart, and an evidence ledger.
3. The deterministic engine identifies plausible bottlenecks from aggregate samples. Several hypotheses can survive together; the model cannot create a new evidence ID.
4. Calculate proposed PHP workers under explicitly adjustable system reserve, other account budget, P95 RSS, request rate and service time. A conservative memory budget is not automatically a capacity recommendation. For infrastructure contention, memory pressure, multi-cause or CPU saturation, the UI recommends holding worker growth regardless of arithmetic.
5. Compare keep-current, demand-target, operator-proposed and illustrative memory-ceiling plans. A high-risk infrastructure signal dominates all worker arithmetic; if the current protected path already fits, prefer avoiding unnecessary changes. Rehearse improved, unchanged or regressed *fictional observed* outcomes at matched or unmatched demand. The acceptance check rejects unmatched demand and distinguishes better latency/queue from renewed infrastructure pressure.
6. Optionally authorize exactly one direct Nebius Token Factory request. The model chooses a supported first check, cites evidence and allowed action IDs, and chooses an allowed decision ID (investigate, keep, or demand). After a regressed/inconclusive replay it is constrained to investigate. It states uncertainty. The local process validates the result before displaying it. The model has no server credentials, tools or write privileges.
7. Download a deterministic operator brief. Read-only check suggestions and assumptions remain reviewable, even offline.

## Trust boundaries
```text
Synthetic fixtures -> deterministic summary -> evidence ledger -> capacity what-if
                                                        |
                                explicit, opt-in JSON POST with bounded fields
                                                        |
                                 server-held Token Factory key (never browser)
                                                        |
                                   official direct HTTPS inference
                                                        |
                                 schema + evidence/action ID validation
                                                        |
                                 AI explanation label / rejected response
```

Only finite allowed numeric planner values and built-in scenario IDs are accepted; raw data imports are not supported. The server sends a small synthetic aggregate, has no shell access to real servers, and disables provider calls by default. Local attempt limit counts errors; no automatic retry. Fixed hostname and loopback binding mitigate local cross-site requests; this is not a hardened public hosting application. Real production integration would require dedicated auth, tenant isolation, consent and metric sanitization, usage/cost enforcement, and independently reviewed configuration controls.

## Demonstration acceptance cases
| Case | Expected screening outcome | Planner |
|---|---|---|
| The noisy neighbour | Hypervisor contention | Hold, even with estimated capacity |
| The full PHP pool | PHP pool saturation | Memory cap and demand proxy; compare 12/16/30 worker scenarios |
| The memory squeeze | Memory pressure | Hold; do not infer worker caps alone |
| The compute ceiling | Execution CPU saturation | Hold; profile CPU workload |
| A healthy baseline | Healthy in window | Estimate only; no change recommended automatically |
| A compound bottleneck | Mixed | Hold; rank corroborating read-only checks |

For each case, compare expected classification, evidence IDs, selected action and capacity outcome. The six cases are curated test cases, not a statistically representative evaluation of real hosting workloads. The scripted provider test validates the request/response contract only, not the live model. Future live evaluation should record measured latency, model ID, token usage, accepted/cited evidence, and invalid outputs without disclosing keys or spending beyond explicit approval.

## New development versus prior contest
Earlier project: [CWP7 Resource Shield AI](https://devpost.com/software/cwp7-resource-shield-ai), a security incident analyst with Nebius + Nemotron. The Copilot is independent new source built on December 27, 2026 after the Nebius AI Builder Hackathon opened. It addresses resource-performance triage and capacity counterfactuals, not attack severity, threat indicators, blocking, or security response. No prior repository or proprietary detection logic was copied. The new product can later inform a commercial hosting support workflow, while the independent contest implementation remains separate.

## Portable offline lab

The build script embeds the canonical Python fixtures, analyses, replay observations, bounds, and message constants into a single HTML file. The static JS planner mirrors the bounded arithmetic and candidate selection. A seeded parity harness compares 840 outputs against Python. Actual file:// browser tests verify no external requests, no page errors, functional comparison/replay/export, and disabled live inference. The full loopback server is required for genuine direct Nebius inference. The static demo must never be represented as a live model demo.
