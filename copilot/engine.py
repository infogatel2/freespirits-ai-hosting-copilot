"""Evidence-first deterministic screening and transparent capacity estimates."""
from statistics import mean
from math import ceil, floor, isfinite
from typing import Any

ACTIONS = {
    "host_provider": {"title":"Compare host-side contention", "detail":"Collect another matched CPU-steal and latency window, then compare with physical-host provider metrics. Do not treat more guest workers as a fix."},
    "pool_measure": {"title":"Validate the affected PHP pool", "detail":"Compare active workers, max_children, request queue and per-worker P95 RSS. Confirm the bottleneck in the same time window."},
    "memory_measure": {"title":"Investigate memory pressure", "detail":"Compare MemAvailable, swap-in/out, P95 worker RSS and other services. Treat configured Cgroup limits as ceilings, not reservations."},
    "cpu_profile": {"title":"Profile application CPU work", "detail":"Compare CPU execution, expensive requests and response latency before allocating more concurrency."},
    "baseline": {"title":"Keep the current baseline", "detail":"Continue observing matched windows; no sustained bottleneck is demonstrated."},
    "retest": {"title":"Run a controlled comparison", "detail":"After an independently approved change, compare the same metrics at equivalent traffic levels. No production changes are performed by this app."},
}

LABELS = {
  "hypervisor_contention":"Hypervisor contention",
  "php_pool_saturation":"PHP pool saturation",
  "memory_pressure":"Memory pressure",
  "execution_cpu_saturation":"Execution CPU saturation",
  "mixed":"Multiple simultaneous signals",
  "healthy":"Healthy in this window",
  "insufficient":"Insufficient evidence",
}
METRICS = {
    "cpu_execution_pct":("CPU execution","%"),
    "cpu_steal_pct":("CPU steal","%"),
    "memory_available_pct":("Available memory","%"),
    "php_queue":("PHP listen queue"," requests"),
    "php_active":("Active PHP workers"," workers"),
    "worker_rss_p95_mib":("P95 worker RSS"," MiB"),
    "response_p95_seconds":("P95 response time"," s"),
    "swap_in_kib_s":("Swap-in rate"," KiB/s"),
}

def _stat(samples, field):
    values=[row[field] for row in samples]
    if not values or any(isinstance(v,bool) or not isinstance(v,(int,float)) or not isfinite(v) for v in values):
        raise ValueError("Invalid metric")
    return round(mean(values),2)

def analyze(fixture: dict) -> dict:
    samples=fixture.get("samples",[])
    b=[r for r in samples if r.get("phase")=="baseline"]
    r=[r for r in samples if r.get("phase")=="recent"]
    if len(b)<6 or len(r)<6:
        return {"diagnosis":"insufficient","label":LABELS["insufficient"],"risk":"unknown","hypotheses":[],"evidence":[],"actions":[],"summary":"Need at least six samples in both comparison windows."}
    try:
        stats={k:{"baseline":_stat(b,k),"recent":_stat(r,k),"label":v[0],"unit":v[1]} for k,v in METRICS.items()}
        maxs=[x["php_max"] for x in b+r]
        if any(isinstance(x,bool) or not isinstance(x,int) or x<=0 for x in maxs): raise ValueError("Invalid pool ceiling")
        if any(x["php_active"]<0 or x["php_active"]>x["php_max"] for x in b+r): raise ValueError("Invalid active workers")
        utilization=round(mean(x["php_active"]/x["php_max"] for x in r)*100,2)
        baseline_utilization=round(mean(x["php_active"]/x["php_max"] for x in b)*100,2)
    except (ValueError,TypeError,KeyError,ZeroDivisionError):
        return {"diagnosis":"insufficient","label":LABELS["insufficient"],"risk":"unknown","hypotheses":[],"evidence":[],"actions":[],"summary":"A required metric is missing or invalid; do not infer a cause."}
    # IDs are stable and tied directly to arithmetic, not model-generated.
    evidence=[]
    for i,(k,v) in enumerate(stats.items(),1):
        evidence.append({"id":f"E{i}","metric":k,**v,"delta":round(v["recent"]-v["baseline"],2)})
    evidence.append({"id":"E9","metric":"pool_utilization_pct","label":"Pool utilization","unit":"%","recent":utilization,
                     "baseline":baseline_utilization})
    m=lambda k:stats[k]["recent"]
    hypotheses=[]
    def add(id,eids,detail,action):
        hypotheses.append({"id":id,"label":LABELS[id],"evidence_ids":eids,"detail":detail,"action_ids":[action,"retest"]})
    if m("cpu_steal_pct")>=10:
        add("hypervisor_contention",["E1","E2","E7"],"Recent mean steal ≥ 10%; provider contention is plausible even if guest execution has headroom.","host_provider")
    if m("memory_available_pct")<=10 and m("swap_in_kib_s")>=5:
        add("memory_pressure",["E3","E6","E8"],"Available memory ≤ 10% and active swap-in ≥ 5 KiB/s; these are screening thresholds, not a diagnosis of a specific process.","memory_measure")
    if m("cpu_execution_pct")>=90 and m("cpu_steal_pct")<10:
        add("execution_cpu_saturation",["E1","E2","E7"],"Guest execution CPU averages ≥ 90% with low steal.","cpu_profile")
    if utilization>=90 and m("php_queue")>=2:
        add("php_pool_saturation",["E4","E5","E9"],"Pool utilization ≥ 90% and mean queue ≥ 2 requests; a saturated pool may be primary or secondary.","pool_measure")
    primary=[x for x in hypotheses if x["id"]!="php_pool_saturation"]
    if len(primary)>=2:
        diagnosis="mixed"
        summary="Multiple independent pressure signals are present; do not choose a single root cause without more evidence."
    elif primary:
        diagnosis=primary[0]["id"]
        summary="Infrastructure pressure precedes increasing PHP concurrency. Review the corroborating evidence first."
    elif hypotheses:
        diagnosis=hypotheses[0]["id"]
        summary="The PHP pool appears constrained; confirm memory and CPU headroom before proposing a worker change."
    else:
        diagnosis="healthy"
        hypotheses=[{"id":"healthy","label":LABELS["healthy"],"evidence_ids":["E1","E2","E3","E4","E8"],"action_ids":["baseline"],"detail":"No configured screening threshold was sustained; this is not a guarantee of health outside this window."}]
        summary="No sustained bottleneck meets the demo thresholds in the observed window."
    risk="normal" if diagnosis=="healthy" else ("high" if diagnosis in {"mixed","memory_pressure","hypervisor_contention","execution_cpu_saturation"} else "review")
    action_ids=list(dict.fromkeys(a for h in hypotheses for a in h["action_ids"]))
    return {"diagnosis":diagnosis,"label":LABELS[diagnosis],"risk":risk,"summary":summary,
            "hypotheses":hypotheses,"evidence":evidence,"actions":[{"id":a,**ACTIONS[a]} for a in action_ids],
            "comparison":{"baseline_samples":len(b),"recent_samples":len(r),"unit":"5-minute aggregates"},
            "limitations":["Synthetic telemetry; threshold screening is not proof of root cause.","Compare equivalent traffic and measure again before any approved change."]}

CAPACITY_MESSAGES={
    "hold":"Infrastructure pressure or insufficient evidence: do not increase worker limits based on this estimate.",
    "exceeds":"Proposed worker ceiling exceeds the conservative memory budget.",
    "under_demand":"Memory estimate fits, but proposed concurrency is below the illustrative demand target.",
    "fits":"Estimate fits the modeled memory budget and demand target; validate CPU, latency and live RSS before approval.",
}

PLANNER_BOUNDS={
    "reserve_mib":(0,65536), "other_budget_mib":(0,65536), "rss_p95_mib":(32,16384),
    "rps":(.01,10000), "service_seconds_p95":(.01,120), "burst_factor":(1,3),
    "proposed_workers":(1,512),
}
def capacity(fixture:dict, candidate:dict[str,Any]|None=None) -> dict:
    args=fixture["planner_defaults"].copy()
    if candidate is not None:
        if not isinstance(candidate,dict) or set(candidate)-set(args): raise ValueError("Unexpected planner field")
        args.update(candidate)
    for k,(lo,hi) in PLANNER_BOUNDS.items():
        v=args[k]
        if isinstance(v,bool) or not isinstance(v,(float,int)) or not isfinite(v) or not lo<=v<=hi:
            raise ValueError(f"{k} must be between {lo} and {hi}")
    for k in ("reserve_mib","other_budget_mib","rss_p95_mib","proposed_workers"):
        if int(args[k])!=args[k]: raise ValueError(f"{k} must be an integer")
        args[k]=int(args[k])
    host_ram=fixture["host"]["ram_mib"]
    current=fixture["pool"]["max_children"]
    total_reserved=args["reserve_mib"]+args["other_budget_mib"]
    pool_budget=max(0,host_ram-total_reserved)
    max_workers=floor(pool_budget/args["rss_p95_mib"])
    required=ceil(args["rps"]*args["service_seconds_p95"]*args["burst_factor"])
    proposed=args["proposed_workers"]
    current_mib=current*args["rss_p95_mib"]
    proposed_mib=proposed*args["rss_p95_mib"]
    margin=pool_budget-proposed_mib
    diagnostic=analyze(fixture)
    blocked=diagnostic["diagnosis"] in {"hypervisor_contention","memory_pressure","execution_cpu_saturation","mixed","insufficient"}
    if blocked:
        status="hold"
        message=CAPACITY_MESSAGES["hold"]
    elif margin<0:
        status="exceeds"
        message=CAPACITY_MESSAGES["exceeds"]
    elif proposed<required:
        status="under_demand"
        message=CAPACITY_MESSAGES["under_demand"]
    else:
        status="fits"
        message=CAPACITY_MESSAGES["fits"]
    return {"inputs":args,"host_ram_mib":host_ram,"reserve_mib":args["reserve_mib"],"other_budget_mib":args["other_budget_mib"],
            "pool_budget_mib":pool_budget,"current_workers":current,"proposed_workers":proposed,
            "current_ceiling_mib":current_mib,"proposed_ceiling_mib":proposed_mib,
            "estimated_worker_ceiling":max_workers,"estimated_demand_workers":required,"proposed_margin_mib":margin,
            "status":status,"message":message,"blocked_by_diagnostic":blocked,
            "formulae":{"memory":"host RAM − system reserve − other account budget","worker_ceiling":"floor(pool budget ÷ worker P95 RSS)","demand":"ceil(requests/s × P95 service time × burst factor)"},
            "limitations":["Illustrative upper-bound estimate, not a reservation or Cgroup hard limit.","P95 RSS may double-count shared pages. Use PSS or measured cgroup/account memory where possible.","Demand is estimated using P95 service time as a conservative proxy, not a queuing model or measured throughput.","CPU, I/O, cache behavior and concurrent workloads may limit capacity; no automatic configuration is applied."]}
