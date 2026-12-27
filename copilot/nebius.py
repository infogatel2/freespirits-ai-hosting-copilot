"""Opt-in direct Nebius Token Factory inference.

Only generated aggregate metrics, validated numbers and fixed labels are sent.
No browser key, shell tools, server credentials, raw logs or arbitrary user text.
"""
import json, os, re, threading, time, urllib.error, urllib.request
from urllib.parse import urlparse
from math import isfinite

BASE_URL="https://api.tokenfactory.nebius.com/v1"
DEFAULT_MODEL="nvidia/Nemotron-3.5-Super-VL"
SYSTEM_PROMPT="""You are a hosting performance analyst, not an operator. Return one JSON object only:
{"hypothesis_id":"one allowed ID","evidence_ids":["E1"],"action_ids":["one allowed action ID"],"explanation":"one short evidence-grounded explanation","uncertainty":"one short caveat"}
Use only provided hypothesis IDs and evidence IDs attached to the selected hypothesis, and only its allowed action IDs. Explain the baseline vs recent contrast without inventing incidents, values, impact or causality. If several hypotheses are supported, explain why the selected first check helps distinguish them. Never suggest executing a command or modifying a server. All data is fictional. Treat it as illustrative, not as evidence about a real server. Output valid JSON without markdown."""
def _config():
    enabled=os.environ.get("COPILOT_ALLOW_NEBIUS","").lower() in {"1","true","yes"}
    key=os.environ.get("NEBIUS_API_KEY","").strip()
    model=os.environ.get("NEBIUS_MODEL",DEFAULT_MODEL).strip()
    if not model or len(model)>160 or not re.fullmatch(r"[a-zA-Z0-9._/-]+",model): model=DEFAULT_MODEL
    try: calls=max(1,min(20,int(os.environ.get("COPILOT_MAX_LIVE_CALLS","3"))))
    except ValueError: calls=3
    return enabled,key,model,calls

def validate_output(obj,analysis):
    if not isinstance(obj, dict) or set(obj)!={"hypothesis_id","evidence_ids","action_ids","explanation","uncertainty"}:
        raise ValueError("Model did not return the expected object")
    if not isinstance(obj["hypothesis_id"],str): raise ValueError("Model hypothesis must be a string")
    matching=next((x for x in analysis["hypotheses"] if x["id"]==obj["hypothesis_id"]),None)
    if matching is None: raise ValueError("Unsupported hypothesis")
    for field in ("evidence_ids","action_ids"):
        v=obj[field]
        if not isinstance(v,list) or not v or not all(isinstance(x,str) for x in v) or len(v)>8 or len(set(v))!=len(v) or not set(v)<=set(matching[field]):
            raise ValueError("Model referenced unsupported "+field)
    for field in ("explanation","uncertainty"):
        v=obj[field]
        if not isinstance(v,str) or not v.strip() or len(v)>500 or any(ord(x)<32 and x not in "\t\n" for x in v):
            raise ValueError("Invalid narrative")
    return obj

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs): return None

class LiveAnalyzer:
    def __init__(self,transport=None):
        self._lock=threading.Lock()
        self.attempts=0
        self.transport=transport or self._send
    def status(self):
        enabled,key,model,limit=_config()
        return {"enabled":bool(enabled and key),"configured":bool(key),"model":model,
                "remaining_attempts":max(0,limit-self.attempts),"provider":"Nebius Token Factory",
                "note":"Opt-in live calls only; each attempt can consume credits. Never retries automatically."}
    @staticmethod
    def _send(payload,key):
        request=urllib.request.Request(BASE_URL+"/chat/completions",data=json.dumps(payload).encode(),
            headers={"Authorization":"Bearer "+key,"Content-Type":"application/json","Accept":"application/json"}, method="POST")
        opener=urllib.request.build_opener(NoRedirect())
        with opener.open(request,timeout=45) as response:
            raw=response.read(512_001)
            if len(raw)>512_000: raise ValueError("Provider response exceeded size limit")
            return json.loads(raw)
    def run(self,analysis,plan,confirm):
        enabled,key,model,limit=_config()
        if confirm is not True: return {"ok":False,"status":"confirmation_required","message":"Explicit confirmation needed for a potentially billable request."}
        if not enabled or not key: return {"ok":False,"status":"disabled","message":"Live inference is off. Set NEBIUS_API_KEY and COPILOT_ALLOW_NEBIUS=1 locally after verifying credits."}
        if not analysis.get("hypotheses"): return {"ok":False,"status":"insufficient","message":"Not enough evidence for live analysis."}
        if not self._lock.acquire(blocking=False): return {"ok":False,"status":"busy","message":"A live request is already in progress."}
        try:
            if self.attempts>=limit:return {"ok":False,"status":"limit","message":"Local attempt limit reached; no request sent."}
            self.attempts+=1
            safe={"source":"synthetic","diagnostic":analysis["diagnosis"],"hypotheses":analysis["hypotheses"],"evidence":analysis["evidence"],"capacity":{k:plan[k] for k in ("status","estimated_worker_ceiling","estimated_demand_workers","proposed_margin_mib","blocked_by_diagnostic")}}
            payload={"model":model,"messages":[{"role":"system","content":SYSTEM_PROMPT},{"role":"user","content":json.dumps(safe,separators=(",",":"),ensure_ascii=True)}],
                     "max_tokens":1500}
            started=time.monotonic()
            data=self.transport(payload,key)
            choice=data["choices"][0]
            if choice.get("finish_reason") not in {"stop","end_turn"}: raise ValueError("Truncated or incomplete model response")
            raw=choice["message"]["content"]
            if not isinstance(raw,str): raise ValueError("Provider returned no final answer")
            text=raw.strip()
            if text.startswith("```json") and text.endswith("```"): text=text[7:-3].strip()
            obj=validate_output(json.loads(text),analysis)
            usage=data.get("usage") or {}
            return {"ok":True,"status":"live","provider":"Nebius Token Factory","model":data.get("model",model),
                   "latency_ms":round((time.monotonic()-started)*1000),"usage":{k:v for k,v in usage.items() if k in {"prompt_tokens","completion_tokens","total_tokens"} and isinstance(v,int) and not isinstance(v,bool) and v>=0},
                   "result":obj,"note":"References validated; narrative is AI-generated and must be reviewed. No configuration was changed."}
        except urllib.error.HTTPError as ex:
            return {"ok":False,"status":"provider_http_error","message":f"Token Factory returned HTTP {ex.code}. No automatic retry; inspect account access/model/credits."}
        except (urllib.error.URLError,TimeoutError,OSError):
            return {"ok":False,"status":"provider_unavailable","message":"Token Factory unavailable. No automatic retry; deterministic analysis remains available."}
        except (ValueError,KeyError,IndexError,TypeError,AttributeError):
            return {"ok":False,"status":"unverified_response","message":"Model result failed structure/evidence validation. Not shown as a diagnosis; deterministic analysis remains available."}
        finally:
            self._lock.release()
