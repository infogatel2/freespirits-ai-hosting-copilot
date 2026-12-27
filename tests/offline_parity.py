"""Cross-language parity for portable offline arithmetic; deterministic seed."""
import json,random,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.build_offline_demo import bundle
from copilot.fixtures import SCENARIOS,fixture
from copilot.engine import capacity
from copilot.decision import decision_matrix,rehearse

rng=random.Random(20261227)
cases=[]
for id in SCENARIOS:
 f=fixture(id)
 for i in range(20):
  a=dict(f["planner_defaults"]) if i==0 else {
    "reserve_mib":rng.randint(0,10000),"other_budget_mib":rng.randint(0,10000),"rss_p95_mib":rng.randint(32,1024),
    "rps":round(rng.uniform(.1,50),2),"service_seconds_p95":round(rng.uniform(.1,2),2),"burst_factor":round(rng.uniform(1,3),2),
    "proposed_workers":rng.randint(1,48)}
  p=capacity(f,a);p["decision"]=decision_matrix(f,p)
  cases.append({"id":id,"inputs":a,"want":p})
  for profile in ["improved","unchanged","regressed"]:
   for match in [True,False]:
    r=rehearse(f,p,profile,match)
    cases.append({"id":id,"inputs":a,"profile":profile,"matched":match,"want":r})
js="""const fs=require('fs');const factory=require('./static/offline_adapter.js');const data=JSON.parse(fs.readFileSync(0,'utf-8'));const api=factory(data.bundle);
for(const c of data.cases){const body={scenario_id:c.id,inputs:c.inputs};if(c.profile){body.profile=c.profile;body.matched=c.matched;}const actual=api(c.profile?'/api/rehearse':'/api/capacity',body);const want=c.want;
function compare(a,b,path){if(typeof a==='number'&&typeof b==='number'){if(Math.abs(a-b)>0.011)throw Error(path+':'+a+'!='+b);return;}if(a===null||b===null||typeof a!=='object'||typeof b!=='object'){if(a!==b)throw Error(path+':'+a+'!='+b);return;}if(Object.keys(a).sort().join()!==Object.keys(b).sort().join())throw Error('keys '+path);for(const k of Object.keys(a))compare(a[k],b[k],path+'.'+k);}
compare(actual,want,c.id+':'+(c.profile||'capacity'));}
console.log('PASS '+data.cases.length+' portable / Python capacity and rehearsal comparisons');"""
p=subprocess.run(["node","-e",js],cwd=ROOT,input=json.dumps({"bundle":bundle(),"cases":cases}),text=True,capture_output=True)
print(p.stdout,end="");print(p.stderr,end="")
if p.returncode:raise SystemExit(p.returncode)
