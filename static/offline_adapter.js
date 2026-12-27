/* Portable lab: fixture data and messages generated from the Python implementation.
 * Only capacity arithmetic is mirrored; tests compare the two implementations.
 * No external network or model calls are permitted in this static artifact.
 */
(function(root){
"use strict";
function offlineFactory(bundle){
 const clone=v=>JSON.parse(JSON.stringify(v));
 const provider={enabled:false,configured:false,offline_demo:true,model:"nvidia/Nemotron-3.5-Super-VL",remaining_attempts:0,provider:"Nebius Token Factory",note:"Offline portable lab; no model calls."};
 function planFor(entry,inputs={}){
   const f=entry.fixture, base=entry.capacity;
   if(inputs===null||typeof inputs!=="object"||Array.isArray(inputs))throw Error("Invalid planner inputs");
   if(Object.keys(inputs).some(k=>!(k in base.inputs)))throw Error("Unexpected planner field");
   const a={...base.inputs,...inputs};
   for(const [k,[lo,hi]] of Object.entries(bundle.bounds)){
     const v=a[k];if(typeof v!=="number"||!Number.isFinite(v)||v<lo||v>hi)throw Error(k+" outside permitted range");
     if(["reserve_mib","other_budget_mib","rss_p95_mib","proposed_workers"].includes(k)&&!Number.isInteger(v))throw Error(k+" must be an integer");
   }
   const pool_budget_mib=Math.max(0,f.host.ram_mib-a.reserve_mib-a.other_budget_mib);
   const max=Math.floor(pool_budget_mib/a.rss_p95_mib),demand=Math.ceil(a.rps*a.service_seconds_p95*a.burst_factor);
   const proposed=a.proposed_workers,margin=pool_budget_mib-proposed*a.rss_p95_mib;
   const blocked=base.blocked_by_diagnostic;
   const status=blocked?"hold":margin<0?"exceeds":proposed<demand?"under_demand":"fits";
   return {inputs:a,host_ram_mib:f.host.ram_mib,reserve_mib:a.reserve_mib,other_budget_mib:a.other_budget_mib,
     pool_budget_mib,current_workers:f.pool.max_children,proposed_workers:proposed,current_ceiling_mib:f.pool.max_children*a.rss_p95_mib,
     proposed_ceiling_mib:proposed*a.rss_p95_mib,estimated_worker_ceiling:max,estimated_demand_workers:demand,
     proposed_margin_mib:margin,status,message:bundle.capacity_messages[status],blocked_by_diagnostic:blocked,
     formulae:base.formulae,limitations:base.limitations};
 }
 function decisionFor(entry,plan){
   const cur=plan.current_workers,dem=plan.estimated_demand_workers;
   const candidates=[["keep","Keep current",cur],["demand","Meet demand estimate",dem],["proposal","Operator proposal",plan.proposed_workers],["ceiling","Memory ceiling (illustrative)",plan.estimated_worker_ceiling]].map(([id,label,n])=>{
     if(n<1||n>512)return {id,label,workers:n,status:"outside_bounds",margin_mib:null,demand_gap:dem-n,message:"Outside demo worker bounds; not a viable candidate."};
     const p=planFor(entry,{...plan.inputs,proposed_workers:n});
     return {id,label,workers:n,status:p.status,margin_mib:p.proposed_margin_mib,demand_gap:dem-n,message:p.message};
   });
   const by=Object.fromEntries(candidates.map(x=>[x.id,x]));
   const selected=plan.blocked_by_diagnostic?"investigate":by.keep.status==="fits"?"keep":by.demand.status==="fits"?"demand":"investigate";
   const why=plan.blocked_by_diagnostic?bundle.decision_messages.pressure:selected==="investigate"?bundle.decision_messages.no_fit:bundle.decision_messages[selected];
   return {selected_id:selected,selected_label:selected==="investigate"?"Investigate first":by[selected].label,why,candidates,
     allowed_ai_decisions:selected==="investigate"?["investigate"]:["investigate",selected],note:bundle.decision_note};
 }
 function withDecision(entry,inputs){
   const p=planFor(entry,inputs);p.decision=decisionFor(entry,p);return p;
 }
 function api(url,body){
   if(url==="/api/scenarios")return clone({scenarios:bundle.catalog,provider,replay_profiles:bundle.profiles});
   if(url.startsWith("/api/scenario/")){
     const id=url.split("/").pop(),entry=bundle.scenarios[id];
     if(!entry)throw Error("Unknown synthetic scenario");
     return clone({fixture:entry.fixture,analysis:entry.analysis,capacity:entry.capacity,provider});
   }
   const entry=bundle.scenarios[body?.scenario_id];
   if(!entry)throw Error("Unknown synthetic scenario");
   const plan=withDecision(entry,body.inputs||{});
   if(url==="/api/capacity")return clone(plan);
   if(url==="/api/nebius")return clone({inference:{ok:false,status:"disabled",message:"Portable demo: live inference is disabled."},provider});
   if(url==="/api/rehearse"){
     if(!["improved","unchanged","regressed"].includes(body.profile)||typeof body.matched!=="boolean")throw Error("Invalid rehearsal selection");
     const replay=clone(entry.replays[body.profile+":"+String(body.matched)]);
     const round=v=>Math.round((v+Number.EPSILON)*100)/100;
     replay.before.rps=round(plan.inputs.rps);replay.after.rps=round(replay.before.rps*(body.matched?1:1.4));
     return replay;
   }
   throw Error("Unknown local route");
 }
 return api;
}
if(typeof module!=="undefined"&&module.exports)module.exports=offlineFactory;
else root.COPILOT_OFFLINE=offlineFactory(root.COPILOT_BUNDLE);
})(typeof window!=="undefined"?window:globalThis);
