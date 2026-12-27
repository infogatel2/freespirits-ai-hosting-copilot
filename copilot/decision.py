"""Conservative decision comparison and synthetic observation rehearsal.

Neither module predicts real changes or executes actions. The comparison uses the
same capacity engine for every candidate. A rehearsal checks synthetic *observed*
follow-up evidence, including matched-load eligibility, not a forecast.
"""
from copilot.engine import capacity, analyze

DECISION_MESSAGES={
    "pressure":"A resource-pressure signal overrides memory arithmetic. Keep production unchanged and investigate the underlying constraint.",
    "keep":"The current ceiling already fits the modeled memory budget and demand proxy. Avoid an unnecessary configuration change; verify the observed queue independently.",
    "demand":"The smallest modeled ceiling meeting the demand proxy fits the conservative memory budget. Consider only an independently approved, controlled test at that ceiling.",
    "no_fit":"No demand-target option fits the modeled constraints. Review service time, worker RSS, memory budget and bottlenecks before any change.",
}
DECISION_NOTE="A cautious candidate, not an instruction to apply it. The memory ceiling is a boundary, not a recommended target."

def decision_matrix(fixture, plan):
    args=plan["inputs"].copy()
    current=plan["current_workers"]
    demand=plan["estimated_demand_workers"]
    ceil=plan["estimated_worker_ceiling"]
    proposed=plan["proposed_workers"]
    options=[("keep","Keep current",current),("demand","Meet demand estimate",demand),
             ("proposal","Operator proposal",proposed),("ceiling","Memory ceiling (illustrative)",ceil)]
    candidates=[]
    for id,label,n in options:
        if n<1 or n>512:
            candidates.append({"id":id,"label":label,"workers":n,"status":"outside_bounds",
                "margin_mib":None,"demand_gap":demand-n,"message":"Outside demo worker bounds; not a viable candidate."})
        else:
            p=capacity(fixture,{**args,"proposed_workers":n})
            candidates.append({"id":id,"label":label,"workers":n,"status":p["status"],"margin_mib":p["proposed_margin_mib"],
                               "demand_gap":demand-n,"message":p["message"]})
    by_id={c["id"]:c for c in candidates}
    if plan["blocked_by_diagnostic"]:
        selected="investigate"
        rationale=DECISION_MESSAGES["pressure"]
    elif by_id["keep"]["status"]=="fits":
        selected="keep"
        rationale=DECISION_MESSAGES["keep"]
    elif by_id["demand"]["status"]=="fits":
        selected="demand"
        rationale=DECISION_MESSAGES["demand"]
    else:
        selected="investigate"
        rationale=DECISION_MESSAGES["no_fit"]
    allowed=["investigate"] if selected=="investigate" else ["investigate",selected]
    return {"selected_id":selected,"selected_label":("Investigate first" if selected=="investigate" else by_id[selected]["label"]),
            "why":rationale,"candidates":candidates,"allowed_ai_decisions":allowed,
            "note":DECISION_NOTE}

PROFILES={
    "improved":{"label":"Improved synthetic observation","description":"An illustrative follow-up window shows lower latency and less queueing."},
    "unchanged":{"label":"No meaningful change","description":"A follow-up window shows comparable pressure and latency."},
    "regressed":{"label":"Regressed synthetic observation","description":"A follow-up window shows higher latency and worse pressure."},
}

def rehearse(fixture, plan, profile, matched):
    if profile not in PROFILES or type(matched) is not bool: raise ValueError("Invalid rehearsal selection")
    a=analyze(fixture)
    if a["diagnosis"]=="insufficient":raise ValueError("Not enough synthetic telemetry")
    evidence={e["metric"]:e["recent"] for e in a["evidence"]}
    b={"latency_s":round(evidence["response_p95_seconds"],2),"queue":round(evidence["php_queue"],2),
        "memory_pct":round(evidence["memory_available_pct"],2),"steal_pct":round(evidence["cpu_steal_pct"],2),
        "swap_kib_s":round(evidence["swap_in_kib_s"],2),"cpu_pct":round(evidence["cpu_execution_pct"],2),
        "rps":round(plan["inputs"]["rps"],2)}
    after=dict(b)
    if profile=="improved":
        after.update(latency_s=round(max(.05,b["latency_s"]*.55),2),queue=round(b["queue"]*.18,2),
                     memory_pct=round(max(b["memory_pct"],min(100,30)),2),steal_pct=round(min(b["steal_pct"],2),2),
                     swap_kib_s=0,cpu_pct=round(min(b["cpu_pct"],75),2))
    elif profile=="regressed":
        after.update(latency_s=round(b["latency_s"]*1.6,2),queue=round(b["queue"]+4,2),
                     memory_pct=round(min(b["memory_pct"],8),2),steal_pct=round(max(b["steal_pct"],12),2),
                     swap_kib_s=round(max(b["swap_kib_s"],18),2),cpu_pct=round(max(b["cpu_pct"],92),2))
    # Explicit synthetic mismatched load makes changed averages incomparable.
    if not matched:after["rps"]=round(b["rps"]*1.4,2)
    latency_delta=(after["latency_s"]-b["latency_s"])/max(b["latency_s"],.01)*100
    queue_ok=after["queue"]<b["queue"] or (after["queue"]==b["queue"]==0)
    infra_ok=after["steal_pct"]<10 and after["memory_pct"]>10 and after["swap_kib_s"]<5 and after["cpu_pct"]<90
    load_match=matched and abs(after["rps"]-b["rps"])/max(b["rps"],.01)<=.10
    conditions=[
        {"id":"R1","label":"Within 10% of baseline demand","passed":load_match},
        {"id":"R2","label":"At least 20% lower P95 latency","passed":latency_delta<=-20},
        {"id":"R3","label":"Queue lower or still empty","passed":queue_ok},
        {"id":"R4","label":"No screened infrastructure pressure","passed":infra_ok},
    ]
    if not load_match:
        outcome="inconclusive";message="Traffic differs materially; do not credit or blame a change. Collect a matched-load comparison."
    elif a["diagnosis"]=="healthy" and profile!="regressed":
        outcome="baseline";message="The initial case is healthy under the screening rules. No corrective change is warranted by this lab."
    elif all(x["passed"] for x in conditions):
        outcome="verified_in_lab";message="All illustrative acceptance checks pass in this synthetic replay. This does not verify a real intervention."
    elif latency_delta>20 or after["queue"]>b["queue"] or (profile=="regressed" and not infra_ok):
        outcome="regressed";message="Follow-up metrics worsened in the synthetic replay. Stop the proposed test and review the evidence before an independently approved rollback."
    else:
        outcome="no_verified_gain";message="No verified improvement in this synthetic replay. Keep the decision under review; gather new evidence."
    return {"source":"synthetic_replay","profile":profile,"profile_label":PROFILES[profile]["label"],"before":b,"after":after,
            "conditions":conditions,"outcome":outcome,"message":message,"latency_change_pct":round(latency_delta,1),
            "note":"These follow-up values are deliberately authored fictional observations, not a forecast, measurement, or causal attribution. No server changes occurred."}
