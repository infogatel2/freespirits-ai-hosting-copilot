"""Reproducible, entirely synthetic five-minute telemetry windows.

All labels are fictional. No actual hosts, accounts, logs, or users are involved.
"""
from datetime import datetime, timedelta, timezone

SCENARIOS = {
    "steal": {
        "title": "The noisy neighbour", "subtitle": "CPU steal with latency spikes",
        "summary": "A busy virtual machine shows slow responses even though service CPU consumption is moderate.",
        "expected": "hypervisor_contention", "vcpus": 4, "ram_mib": 8192,
        "baseline": (42, 0.8, 41, 0, 5, 175, 0.3, 0),
        "recent": (52, 18, 33, 2, 9, 185, 2.4, 0),
        "pool_max": 12,
        "planner": {"reserve_mib": 2700, "other_budget_mib": 2600, "rss_p95_mib": 175, "rps": 11, "service_seconds_p95": .75, "burst_factor": 1.3, "proposed_workers": 18},
    },
    "php": {
        "title": "The full PHP pool", "subtitle": "Per-account queue saturation",
        "summary": "One pool is consistently at its worker limit while the host still has spare capacity.",
        "expected": "php_pool_saturation", "vcpus": 4, "ram_mib": 8192,
        "baseline": (35, 0.5, 45, 0, 4, 146, .25, 0),
        "recent": (51, .9, 35, 8, 12, 150, 2.1, 0),
        "pool_max": 12,
        "planner": {"reserve_mib": 2700, "other_budget_mib": 2000, "rss_p95_mib": 150, "rps": 14, "service_seconds_p95": .8, "burst_factor": 1.35, "proposed_workers": 16},
    },
    "memory": {
        "title": "The memory squeeze", "subtitle": "Low available RAM and active swapping",
        "summary": "Expensive concurrent workers increase memory pressure; raising the worker cap may make the host worse.",
        "expected": "memory_pressure", "vcpus": 4, "ram_mib": 8192,
        "baseline": (38, .4, 37, 0, 6, 185, .3, 0),
        "recent": (58, .7, 7, 9, 11, 315, 3.2, 38),
        "pool_max": 12,
        "planner": {"reserve_mib": 2600, "other_budget_mib": 2600, "rss_p95_mib": 315, "rps": 12, "service_seconds_p95": 1.0, "burst_factor": 1.3, "proposed_workers": 16},
    },
    "cpu": {
        "title": "The compute ceiling", "subtitle": "Execution CPU saturated, little steal",
        "summary": "The workload uses nearly all available compute while available RAM remains comfortable.",
        "expected": "execution_cpu_saturation", "vcpus": 4, "ram_mib": 8192,
        "baseline": (44, .6, 45, 0, 5, 170, .3, 0),
        "recent": (95, 1.0, 31, 5, 10, 178, 2.7, 0),
        "pool_max": 12,
        "planner": {"reserve_mib": 2500, "other_budget_mib": 2000, "rss_p95_mib": 178, "rps": 13, "service_seconds_p95": .95, "burst_factor": 1.3, "proposed_workers": 18},
    },
    "healthy": {
        "title": "A healthy baseline", "subtitle": "No sustained resource pressure",
        "summary": "Small bursts clear without queue growth, swapping or persistent CPU pressure.",
        "expected": "healthy", "vcpus": 4, "ram_mib": 8192,
        "baseline": (36, .3, 46, 0, 4, 145, .24, 0),
        "recent": (42, .5, 41, 0, 5, 150, .32, 0),
        "pool_max": 12,
        "planner": {"reserve_mib": 2500, "other_budget_mib": 1800, "rss_p95_mib": 150, "rps": 5, "service_seconds_p95": .5, "burst_factor": 1.3, "proposed_workers": 12},
    },
    "mixed": {
        "title": "A compound bottleneck", "subtitle": "Memory pressure and host contention",
        "summary": "Multiple signals deteriorate together. A single-cause diagnosis would be misleading.",
        "expected": "mixed", "vcpus": 4, "ram_mib": 8192,
        "baseline": (42, .5, 36, 0, 5, 180, .3, 0),
        "recent": (58, 15, 8, 10, 12, 275, 3.8, 26),
        "pool_max": 12,
        "planner": {"reserve_mib": 2600, "other_budget_mib": 2400, "rss_p95_mib": 275, "rps": 12, "service_seconds_p95": 1.0, "burst_factor": 1.3, "proposed_workers": 15},
    },
}

def fixture(scenario: str) -> dict:
    src = SCENARIOS[scenario]
    rows = []
    base_dt = datetime(2026, 12, 27, 8, 0, tzinfo=timezone.utc)
    pattern = [-2, 0, 1, -1, 2, 0, 1, -1, 0, 2, -2, 1]
    for i in range(24):
        phase = "baseline" if i < 12 else "recent"
        c, steal, avail, queue, active, rss, latency, swap = src[phase]
        j = pattern[i % 12]
        rows.append({
            "at": (base_dt + timedelta(minutes=5*i)).isoformat(),
            "phase":phase, "cpu_execution_pct": round(max(0,min(100,c+j)), 2),
            "cpu_steal_pct": round(max(0,steal+j*.12), 2),
            "memory_available_pct": round(max(0,avail+j*.6), 2),
            "php_queue": max(0,queue+(j if queue>0 else 0)),
            "php_active": max(0,min(src["pool_max"],active+(j//2 if active<src["pool_max"] else 0))),
            "php_max": src["pool_max"], "worker_rss_p95_mib": round(rss+j*3,2),
            "response_p95_seconds": round(max(.05,latency+j*.025),3),
            "swap_in_kib_s": max(0,swap+(j if swap else 0)),
        })
    # Data represents only synthetic aggregated telemetry.
    return {"scenario_id":scenario,"source":"synthetic","host":{"label":"LAB-01","vcpus":src["vcpus"],"ram_mib":src["ram_mib"]},
            "title":src["title"],"subtitle":src["subtitle"],"summary":src["summary"],
            "pool":{"label":"DEMO-PHP","max_children":src["pool_max"]},"samples":rows,
            "planner_defaults":src["planner"].copy()}

def catalog():
    return [{"id":k,"title":v["title"],"subtitle":v["subtitle"],"summary":v["summary"]} for k,v in SCENARIOS.items()]
