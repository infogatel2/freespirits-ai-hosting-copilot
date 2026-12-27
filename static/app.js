"use strict";
const $=id=>document.getElementById(id);
const app={scenario:null,data:null,plan:null,provider:null,seq:0,pending:false,dirty:false,planVersion:0};
const el=(tag,cls,text)=>{const n=document.createElement(tag);if(cls)n.className=cls;if(text!==undefined)n.textContent=text;return n};
const fmt=(n,d=1)=>Number(n).toLocaleString("en-US",{maximumFractionDigits:d});
const setText=(id,text)=>{$(id).textContent=text};
const replace=(node,...items)=>node.replaceChildren(...items);
async function api(url,body){
  const res=await fetch(url,body===undefined?{}:{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(body)});
  const data=await res.json();
  if(!res.ok)throw new Error(data.error||"Request failed");
  return data;
}
function error(msg){$("error").hidden=!msg;$("error").textContent=msg||""}
function rounded(v,u){return fmt(v,2)+u}
function statusPill(node,text,kind){node.className="pill"+(kind?" "+kind:"");node.textContent=text}
function renderProvider(){
 const p=app.provider;if(!p)return;
 statusPill($("provider-pill"),p.enabled?"Nebius configured · opt-in":"Offline diagnostics",p.enabled?"live":"");
 setText("provider-status",p.enabled?"Ready for explicit live inference · "+p.model:"Live Nebius off · no API call has been made");
 setText("attempts",p.enabled?fmt(p.remaining_attempts,0)+" local attempts remaining · model "+p.model:"Set API key and enable live mode locally. See README. No browser key.");
 $("run-live").disabled=!p.enabled||!p.remaining_attempts||!$("confirm-live").checked||app.pending||app.dirty;
 $("confirm-live").disabled=!p.enabled||!p.remaining_attempts||app.pending||app.dirty;
}
function svg(tag,attrs={},text){
 const n=document.createElementNS("http://www.w3.org/2000/svg",tag);
 Object.entries(attrs).forEach(([k,v])=>n.setAttribute(k,String(v)));
 if(text!==undefined)n.textContent=text;
 return n;
}
function drawTrend(samples){
 const chart=$("trend");replace(chart);
 const left=34,right=626,top=18,bottom=188,w=right-left,h=bottom-top;
 const x=i=>left+w*i/(samples.length-1);
 const y=v=>bottom-h*v/100;
 chart.append(svg("rect",{x:x(11.5),y:top,width:right-x(11.5),height:h,fill:"#264440",opacity:.60}));
 for(let v=0;v<=100;v+=25){chart.append(svg("line",{x1:left,y1:y(v),x2:right,y2:y(v),stroke:"#42556a","stroke-width":1,"stroke-dasharray":v===0?"0":"3 5"}),svg("text",{x:left-6,y:y(v)+4,fill:"#a9bdcc","text-anchor":"end","font-size":10},v+"%"))}
 chart.append(svg("text",{x:left+7,y:top+13,fill:"#a9bdcc","font-size":11,"font-weight":600},"BASELINE"),svg("text",{x:x(11.5)+9,y:top+13,fill:"#66dec7","font-size":11,"font-weight":600},"RECENT"));
 for(const [field,color] of [["cpu_execution_pct","#77a9ff"],["cpu_steal_pct","#ffc27b"],["memory_available_pct","#66dec7"]]){
  chart.append(svg("polyline",{points:samples.map((r,i)=>x(i)+","+y(r[field])).join(" "),fill:"none",stroke:color,"stroke-width":3,"stroke-linejoin":"round","stroke-linecap":"round"}));
 }
 for(let i of [0,6,12,18,23])chart.append(svg("text",{x:x(i),y:211,fill:"#a9bdcc","font-size":10,"text-anchor":i===0?"start":i===23?"end":"middle"},samples[i].at.slice(11,16)));
 const q=$("queue");replace(q);
 const maximum=Math.max(1,...samples.map(r=>r.php_queue));setText("queue-range",fmt(maximum,0)+" max");
 const bw=(right-left)/samples.length;
 samples.forEach((r,i)=>{const height=r.php_queue/maximum*49;let bar=svg("rect",{x:left+i*bw+1,y:61-height,width:bw-3,height:Math.max(height,1),rx:2,fill:i<12?"#51657a":"#ffc27b"});bar.append(svg("title",{},r.at.slice(11,16)+": "+r.php_queue+" queued"));q.append(bar)});
 q.append(svg("line",{x1:left,y1:62,x2:right,y2:62,stroke:"#42556a"}));
}
function renderScenario(){
 const {fixture:f,analysis:a}=app.data;
 setText("incident-label",f.host.label+" · "+f.host.vcpus+" vCPU · "+fmt(f.host.ram_mib/1024,1)+" GiB · "+f.pool.label);
 setText("incident-title",f.title);setText("incident-summary",f.summary);
 statusPill($("risk"),a.risk==="normal"?"Normal window":a.risk==="high"?"High pressure · review":"Review needed",a.risk);
 setText("diagnosis-title",a.label);setText("diagnosis-summary",a.summary);
 const metricKeys=["cpu_steal_pct","cpu_execution_pct","memory_available_pct","response_p95_seconds"];
 replace($("metrics"),...metricKeys.map(key=>{
   const m=a.evidence.find(x=>x.metric===key);const n=el("div","metric");
   n.append(el("span","metric-label",m.label),el("strong",((key==="cpu_steal_pct"&&m.recent>=10)||(key==="cpu_execution_pct"&&m.recent>=90)||(key==="memory_available_pct"&&m.recent<=10)||(key==="response_p95_seconds"&&m.recent>=1))?"attention":"",rounded(m.recent,m.unit)),el("small",null,"Baseline "+rounded(m.baseline,m.unit)));
   return n;
 }));
 drawTrend(f.samples);
 replace($("hypotheses"),...a.hypotheses.map(h=>{
   const n=el("div","hypothesis");n.append(el("strong",null,h.label),el("p",null,h.detail),el("span","codes",h.evidence_ids.join(" · ")));return n;
 }));
 replace($("actions"),...a.actions.map(x=>{const n=el("li");n.append(el("strong",null,x.title),document.createTextNode(x.detail));return n}));
 replace($("evidence"),...a.evidence.map(e=>{
   const row=el("tr");
   const diff=e.recent-e.baseline;
   for(const val of [e.id,e.label,rounded(e.baseline,e.unit),rounded(e.recent,e.unit),(diff>0?"+":"")+rounded(diff,e.unit)])row.append(el("td",null,val));
   return row;
 }));
 setInputs(app.plan.inputs);renderPlan();
 $("confirm-live").checked=false;
 setText("ai-result","No model output yet. The evidence-first analysis above is deterministic and works offline.");
 renderProvider();
}
function setInputs(data){for(const [k,v] of Object.entries(data))$("planner-form").elements[k].value=v}
function readInputs(){return Object.fromEntries([...new FormData($("planner-form"))].map(([k,v])=>[k,v===""?NaN:Number(v)]))}
function renderPlan(){
 const p=app.plan;if(!p)return;
 const st=$("plan-status");st.className="plan-status "+p.status;st.textContent=p.message;
 const d=[["Estimated ceiling",fmt(p.estimated_worker_ceiling,0)+" workers"],["Illustrative demand",fmt(p.estimated_demand_workers,0)+" workers"],["Proposed vs current",p.proposed_workers+" vs "+p.current_workers],["Estimated margin",fmt(p.proposed_margin_mib,0)+" MiB"]];
 replace($("plan-metrics"),...d.map(([k,v])=>{const n=el("div");n.append(el("span",null,k),el("strong",null,v));return n}));
 setText("budget-total",fmt(p.host_ram_mib,0)+" MiB");
 const chart=$("budget");replace(chart);chart.append(svg("rect",{x:0,y:5,width:500,height:24,rx:4,fill:"#344a5c"}));
 let offset=0;
 for(const [label,val,col] of [["System",p.reserve_mib,"#64748b"],["Other accounts",p.other_budget_mib,"#77a9ff"],["Proposed pool",p.proposed_ceiling_mib,"#66dec7"]]){
  const width=Math.max(0,Math.min(500-offset,500*val/p.host_ram_mib));
  if(width>0){const s=svg("rect",{x:offset,y:5,width,height:24,rx:1,fill:col});s.append(svg("title",{},label+" "+val+" MiB"));chart.append(s)}
  offset+=width;
 }
 if(p.reserve_mib+p.other_budget_mib+p.proposed_ceiling_mib>p.host_ram_mib)chart.append(svg("rect",{x:484,y:3,width:16,height:28,fill:"#ffc27b",opacity:.9}));
 replace($("limitations"),...Object.entries(p.formulae).map(([k,v])=>el("li",null,k.replaceAll("_"," ")+": "+v)),...p.limitations.map(x=>el("li",null,x)));
 app.dirty=false;renderProvider();
}
async function loadScenario(id){
 const seq=++app.seq;app.planVersion++;app.scenario=id;app.dirty=false;error("");$("workspace").setAttribute("aria-busy","true");
 for(const n of $("scenarios").children)n.setAttribute("aria-pressed",n.dataset.id===id?"true":"false");
 try{
   const data=await api("/api/scenario/"+encodeURIComponent(id));
   if(seq!==app.seq)return;
   app.data=data;app.plan=data.capacity;app.provider=data.provider;renderScenario();
 }catch(e){if(seq===app.seq){app.dirty=true;app.plan=null;error(e.message)}}
 finally{if(seq===app.seq)$("workspace").setAttribute("aria-busy","false")}
}
async function calculate(e){
 e?.preventDefault();
 if(!$("planner-form").reportValidity()||!app.data)return;
 const seq=app.seq,version=++app.planVersion;
 try{
   error("");
   const plan=await api("/api/capacity",{scenario_id:app.scenario,inputs:readInputs()});
   if(seq!==app.seq||version!==app.planVersion)return;
   app.plan=plan;setText("ai-result","Plan changed. Run a fresh optional live explanation for this capacity estimate.");$("confirm-live").checked=false;renderPlan();
 }catch(err){if(seq===app.seq&&version===app.planVersion)error(err.message)}
}
async function live(){
 if($("run-live").disabled||app.pending||app.dirty||!app.data)return;
 const seq=app.seq,version=app.planVersion;
 app.pending=true;$("confirm-live").checked=false;renderProvider();
 setText("ai-result","Waiting for a direct Nebius Token Factory response…");
 try{
  const result=await api("/api/nebius",{scenario_id:app.scenario,inputs:app.plan.inputs,confirm:true});
  if(seq!==app.seq||version!==app.planVersion){
    app.provider=result.provider;return;
  }
  app.provider=result.provider;
  const r=result.inference,node=$("ai-result");
  if(!r.ok){setText("ai-result",r.message);return}
  const h=el("h4",null,"Live inference · "+r.provider);
  const c=el("p","codes",r.model+" · "+fmt(r.latency_ms,0)+" ms");
  const refs=el("p","codes","Validated references: "+r.result.evidence_ids.join(", ")+" | "+r.result.action_ids.join(", "));
  const selected=app.data.analysis.hypotheses.find(h=>h.id===r.result.hypothesis_id);
  replace(node,h,c,el("p",null,"AI-selected first check: "+(selected?.label||r.result.hypothesis_id)),el("p",null,r.result.explanation),refs,el("p",null,"Uncertainty: "+r.result.uncertainty),
        el("p","small",r.note+(r.usage.total_tokens!==undefined?" Tokens: "+r.usage.total_tokens+".":"")));
 }catch(e){if(seq===app.seq&&version===app.planVersion)setText("ai-result","Request failed: "+e.message+". Deterministic analysis remains available.")}
 finally{app.pending=false;renderProvider()}
}
function exportBrief(){
 if(!app.data||!app.plan||app.dirty){error("Calculate the current planner inputs before exporting.");return}
 const {fixture:f,analysis:a}=app.data,p=app.plan;
 const lines=["# Freespirits Hosting Copilot — operator brief","","> Synthetic scenario. Read-only decision support; no actual server data.","", "## "+f.title,"", f.summary,"", "**Deterministic diagnosis:** "+a.label,"",a.summary,"","## Evidence ledger","","| ID | Signal | Baseline | Recent |","|---|---|---:|---:|",
  ...a.evidence.map(x=>"| "+x.id+" | "+x.label+" | "+rounded(x.baseline,x.unit)+" | "+rounded(x.recent,x.unit)+" |"),
  "","## Read-only checks","",...a.actions.map(x=>"- **"+x.title+":** "+x.detail),"","## Capacity estimate","",p.message,"","- Worker ceiling: "+p.estimated_worker_ceiling,"- Demand proxy: "+p.estimated_demand_workers,"- Proposed vs current: "+p.proposed_workers+" vs "+p.current_workers,"- Estimated margin: "+p.proposed_margin_mib+" MiB","","## Assumptions","",...p.limitations.map(x=>"- "+x),"","This brief contains deterministic results only; model narratives, if requested, are not treated as verified facts."];
 const blob=new Blob([lines.join("\n")],{type:"text/markdown;charset=utf-8"}),url=URL.createObjectURL(blob),aTag=el("a");
 aTag.href=url;aTag.download="hosting-copilot-"+app.scenario+".md";document.body.append(aTag);aTag.click();aTag.remove();setTimeout(()=>URL.revokeObjectURL(url),2000);
}
$("planner-form").addEventListener("submit",calculate);
$("planner-form").addEventListener("input",()=>{app.planVersion++;app.dirty=true;$("confirm-live").checked=false;renderProvider();setText("plan-status","Inputs changed. Calculate the scenario before relying on the estimate.");});
$("reset-plan").addEventListener("click",()=>{if(app.data){setInputs(app.data.fixture.planner_defaults);calculate()}});
$("confirm-live").addEventListener("change",renderProvider);
$("run-live").addEventListener("click",live);
$("export").addEventListener("click",exportBrief);
async function init(){
 try{
  const data=await api("/api/scenarios");app.provider=data.provider;renderProvider();
  replace($("scenarios"),...data.scenarios.map((s,i)=>{const n=el("button","scenario");n.type="button";n.dataset.id=s.id;n.setAttribute("aria-pressed","false");n.append(el("span","scenario-index","CASE 0"+(i+1)),el("strong",null,s.title),el("small",null,s.subtitle));n.addEventListener("click",()=>loadScenario(s.id));return n}));
  await loadScenario(data.scenarios[0].id);
 }catch(e){error(e.message);$("workspace").setAttribute("aria-busy","false")}
}
init();
