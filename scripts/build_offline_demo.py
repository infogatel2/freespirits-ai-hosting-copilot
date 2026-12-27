"""Generate a dependency-free portable HTML lab; all fixture facts from Python."""
import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from copilot.fixtures import SCENARIOS,fixture,catalog
from copilot.engine import analyze,capacity,PLANNER_BOUNDS,CAPACITY_MESSAGES
from copilot.decision import decision_matrix,rehearse,PROFILES,DECISION_MESSAGES,DECISION_NOTE

def bundle():
    entries={}
    for id in SCENARIOS:
        f=fixture(id);p=capacity(f);p["decision"]=decision_matrix(f,p)
        entries[id]={"fixture":f,"analysis":analyze(f),"capacity":p,"replays":{profile+":"+str(matched).lower():rehearse(f,p,profile,matched) for profile in PROFILES for matched in (True,False)}}
    return {"catalog":catalog(),"scenarios":entries,"profiles":PROFILES,"bounds":PLANNER_BOUNDS,"capacity_messages":CAPACITY_MESSAGES,
            "decision_messages":DECISION_MESSAGES,"decision_note":DECISION_NOTE}

def main():
    src=ROOT/"static"
    # Script contents are source files authored in this repo; replace only the known asset tags.
    data=json.dumps(bundle(),ensure_ascii=True,separators=(",",":")).replace("<","\\u003c")
    html=(src/"index.html").read_text()
    html=html.replace('<link rel="stylesheet" href="/styles.css">',"<style>\n"+(src/"styles.css").read_text()+"\n</style>")
    html=html.replace('<script src="/app.js" defer></script>',"")
    scripts="<script>\nwindow.COPILOT_BUNDLE="+data+";\n"+(src/"offline_adapter.js").read_text()+"\n"+(src/"app.js").read_text()+"\n</script>"
    assert "</script>" not in data and "</script>" not in (src/"app.js").read_text()
    html=html.replace("</body>",scripts+"\n</body>")
    (ROOT/"docs/offline-demo.html").write_text(html)
    print("Portable demo generated; no network calls, no API key.",len(html.encode()),"bytes")
if __name__=="__main__":main()
