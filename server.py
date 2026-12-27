"""Loopback-only local web application; dependency-free Python 3.10+."""
import argparse, json, pathlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit
from copilot.fixtures import SCENARIOS, fixture, catalog
from copilot.engine import analyze, capacity
from copilot.nebius import LiveAnalyzer
from copilot.decision import decision_matrix, rehearse, PROFILES

STATIC=pathlib.Path(__file__).resolve().parent/"static"
FILES={"/":("index.html","text/html; charset=utf-8"),"/app.js":("app.js","text/javascript; charset=utf-8"),"/styles.css":("styles.css","text/css; charset=utf-8")}

class CopilotServer(ThreadingHTTPServer):
    daemon_threads=True
    def __init__(self,address,analyzer=None):
        self.analyzer=analyzer or LiveAnalyzer()
        super().__init__(address,Handler)

class Handler(BaseHTTPRequestHandler):
    server_version="HostingCopilot/0.2"
    def log_message(self,format,*args):
        # Do not log request content or provider responses.
        pass
    def _allowed_host(self):
        port=self.server.server_port
        return self.headers.get("Host","").lower() in {f"127.0.0.1:{port}",f"localhost:{port}"}
    def _reply(self,status,body,mime="application/json; charset=utf-8"):
        self.send_response(status)
        self.send_header("Content-Type",mime)
        self.send_header("Content-Length",str(len(body)))
        self.send_header("Cache-Control","no-store")
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("X-Frame-Options","DENY")
        self.send_header("Referrer-Policy","no-referrer")
        self.send_header("Content-Security-Policy","default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
        self.end_headers()
        self.wfile.write(body)
    def _json(self,status,data):
        self._reply(status,json.dumps(data,ensure_ascii=False,allow_nan=False).encode("utf-8"))
    def _reject(self,status,message):
        self._json(status,{"error":message})
    def do_GET(self):
        if not self._allowed_host(): return self._reject(403,"Loopback host required")
        p=urlsplit(self.path).path
        if p in FILES:
            name,mime=FILES[p]
            return self._reply(200,(STATIC/name).read_bytes(),mime)
        if p=="/api/scenarios": return self._json(200,{"scenarios":catalog(),"provider":self.server.analyzer.status(),"replay_profiles":PROFILES})
        if p.startswith("/api/scenario/"):
            id=p.rsplit("/",1)[-1]
            if id not in SCENARIOS:return self._reject(404,"Unknown synthetic scenario")
            f=fixture(id)
            plan=capacity(f);plan["decision"]=decision_matrix(f,plan)
            return self._json(200,{"fixture":f,"analysis":analyze(f),"capacity":plan,"provider":self.server.analyzer.status()})
        if p=="/api/health":return self._json(200,{"status":"ok","mode":"synthetic-only"})
        return self._reject(404,"Not found")
    def do_POST(self):
        if not self._allowed_host(): return self._reject(403,"Loopback host required")
        port=self.server.server_port
        origin=self.headers.get("Origin","")
        if origin not in {"",f"http://127.0.0.1:{port}",f"http://localhost:{port}"}:
            return self._reject(403,"Cross-origin request rejected")
        if self.headers.get("Content-Type","").split(";")[0]!="application/json":
            return self._reject(415,"JSON required")
        try:
            n=int(self.headers.get("Content-Length","0"))
            if not 0<n<=8192:return self._reject(413,"Request too large or empty")
            body=json.loads(self.rfile.read(n))
            if not isinstance(body,dict):raise ValueError("Object required")
            p=urlsplit(self.path).path
            if p not in {"/api/capacity","/api/nebius","/api/rehearse"}:return self._reject(404,"Not found")
            allowed={"scenario_id","inputs"}|({"confirm","profile","matched"} if p=="/api/nebius" else ({"profile","matched"} if p=="/api/rehearse" else set()))
            if set(body)-allowed or type(body.get("scenario_id")) is not str or body["scenario_id"] not in SCENARIOS:
                raise ValueError("Only supported synthetic scenario IDs and planner inputs are accepted")
            f=fixture(body["scenario_id"])
            plan=capacity(f,body.get("inputs"));plan["decision"]=decision_matrix(f,plan)
            if p=="/api/capacity":return self._json(200,plan)
            if p=="/api/rehearse":return self._json(200,rehearse(f,plan,body.get("profile"),body.get("matched")))
            replay=rehearse(f,plan,body["profile"],body.get("matched")) if "profile" in body else None
            result=self.server.analyzer.run(analyze(f),plan,body.get("confirm"),replay)
            return self._json(200,{"inference":result,"provider":self.server.analyzer.status()})
        except (ValueError,TypeError,KeyError,UnicodeDecodeError):
            return self._reject(400,"Invalid planner input or unsupported request")
def main():
    parser=argparse.ArgumentParser(description="Freespirits AI Hosting Copilot (synthetic local demo)")
    parser.add_argument("--port",type=int,default=8090)
    args=parser.parse_args()
    with CopilotServer(("127.0.0.1",args.port)) as httpd:
        print(f"Freespirits AI Hosting Copilot — http://127.0.0.1:{httpd.server_port}",flush=True)
        try:httpd.serve_forever()
        except KeyboardInterrupt:pass
if __name__=="__main__":main()
