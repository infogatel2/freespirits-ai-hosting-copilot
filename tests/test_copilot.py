import copy, json, os, threading, unittest
from unittest.mock import patch
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from copilot.fixtures import SCENARIOS, fixture
from copilot.engine import analyze, capacity
from copilot.nebius import LiveAnalyzer, validate_output
from server import CopilotServer

class EvidenceTests(unittest.TestCase):
    def test_six_labeled_scenarios(self):
        for k,v in SCENARIOS.items():
            with self.subTest(scenario=k):
                f=fixture(k);a=analyze(f)
                self.assertEqual(a["diagnosis"],v["expected"])
                self.assertEqual(f["source"],"synthetic")
                ids={x["id"] for x in a["evidence"]}
                action_ids={x["id"] for x in a["actions"]}
                for h in a["hypotheses"]:
                    self.assertLessEqual(set(h["evidence_ids"]),ids)
                    self.assertLessEqual(set(h["action_ids"]),action_ids)
                self.assertEqual(len(f["samples"]),24)
    def test_insufficient_samples(self):
        f=fixture("php"); f["samples"]=f["samples"][:5]
        self.assertEqual(analyze(f)["diagnosis"],"insufficient")
    def test_invalid_baseline_max(self):
        f=fixture("php"); f["samples"][0]["php_max"]=0
        self.assertEqual(analyze(f)["diagnosis"],"insufficient")
    def test_missing_metric(self):
        f=fixture("cpu");del f["samples"][-1]["cpu_steal_pct"]
        self.assertEqual(analyze(f)["diagnosis"],"insufficient")
    def test_phi_saturation_is_not_primary_when_memory(self):
        a=analyze(fixture("mixed"))
        self.assertEqual(a["diagnosis"],"mixed")
        self.assertIn("hypervisor_contention",[h["id"] for h in a["hypotheses"]])
        self.assertIn("memory_pressure",[h["id"] for h in a["hypotheses"]])
    def test_pure_estimate_and_formula(self):
        f=fixture("php");p=capacity(f)
        self.assertEqual(p["pool_budget_mib"],3492)
        self.assertEqual(p["estimated_worker_ceiling"],23)
        self.assertEqual(p["estimated_demand_workers"],16)
        self.assertEqual(p["proposed_margin_mib"],1092)
        self.assertEqual(p["status"],"fits")
        self.assertEqual(capacity(f,{"proposed_workers":30})["status"],"exceeds")
        self.assertEqual(capacity(f,{"proposed_workers":9})["status"],"under_demand")
        self.assertEqual(f["planner_defaults"]["proposed_workers"],16)
    def test_infrastructure_hold(self):
        for id in ["steal","memory","cpu","mixed"]:
            with self.subTest(id=id): self.assertEqual(capacity(fixture(id),{"proposed_workers":3})["status"],"hold")
    def test_reject_invalid_values(self):
        for params in [{"rss_p95_mib":0},{"rps":float("nan")},{"proposed_workers":2.5},{"proposed_workers":True},{"unknown":1},{"burst_factor":4}]:
            with self.subTest(params=params),self.assertRaises(ValueError):capacity(fixture("php"),params)
    def test_capacity_never_negative_ceiling(self):
        p=capacity(fixture("php"),{"reserve_mib":10000})
        self.assertEqual(p["estimated_worker_ceiling"],0)
        self.assertLess(p["proposed_margin_mib"],0)

class NebiusTests(unittest.TestCase):
    def setUp(self):
        self.f=fixture("php");self.a=analyze(self.f);self.p=capacity(self.f)
        self.good={"hypothesis_id":"php_pool_saturation","evidence_ids":["E4","E9"],"action_ids":["pool_measure"],"explanation":"The synthetic queue and utilization increased together.","uncertainty":"Check the pool at matched traffic."}
        self.calls=[]
    def mock(self,payload,key):
        self.calls.append(payload)
        return {"model":"test/model","choices":[{"finish_reason":"stop","message":{"content":json.dumps(self.good)}}],"usage":{"total_tokens":350}}
    def test_disabled_no_request(self):
        with patch.dict(os.environ,{"NEBIUS_API_KEY":"","COPILOT_ALLOW_NEBIUS":"0"},clear=False):
            l=LiveAnalyzer(self.mock);self.assertEqual(l.run(self.a,self.p,True)["status"],"disabled")
            self.assertEqual(len(self.calls),0)
    def test_confirmation_and_mocked_contract(self):
        with patch.dict(os.environ,{"NEBIUS_API_KEY":"fake-test-not-a-key","COPILOT_ALLOW_NEBIUS":"1","COPILOT_MAX_LIVE_CALLS":"1"},clear=False):
            l=LiveAnalyzer(self.mock)
            self.assertEqual(l.run(self.a,self.p,False)["status"],"confirmation_required")
            self.assertEqual(len(self.calls),0)
            r=l.run(self.a,self.p,True)
            self.assertTrue(r["ok"])
            self.assertEqual(r["result"]["evidence_ids"],["E4","E9"])
            self.assertEqual(r["usage"]["total_tokens"],350)
            payload=json.dumps(self.calls[0])
            self.assertNotIn("fake-test-not-a-key",payload)
            self.assertNotIn("LAB-01",payload)
            self.assertNotIn("samples",payload)
            self.assertEqual(l.run(self.a,self.p,True)["status"],"limit")
            self.assertEqual(len(self.calls),1)
    def test_unsupported_evidence_and_action(self):
        for changes in [{"evidence_ids":["E2"]},{"action_ids":["host_provider"]},{"hypothesis_id":"not_a_diagnosis"},{"action_ids":["reboot"]},{"evidence_ids":[]},{"explanation":"x"*501}]:
            with self.subTest(changes=changes),self.assertRaises(ValueError):validate_output({**self.good,**changes}, self.a)
    def test_truncated_result_never_claims_success(self):
        with patch.dict(os.environ,{"NEBIUS_API_KEY":"fake-test-not-a-key","COPILOT_ALLOW_NEBIUS":"1"},clear=False):
            l=LiveAnalyzer(lambda p,k:{"choices":[{"finish_reason":"length","message":{"content":None}}]})
            self.assertEqual(l.run(self.a,self.p,True)["status"],"unverified_response")
            self.assertEqual(l.attempts,1)
    def test_malformed_provider_data_fails_closed(self):
        with patch.dict(os.environ,{"NEBIUS_API_KEY":"fake-test-not-a-key","COPILOT_ALLOW_NEBIUS":"1"},clear=False):
            l=LiveAnalyzer(lambda p,k:{"choices":[{"finish_reason":"stop","message":{"content":"This is not JSON"}}]})
            self.assertEqual(l.run(self.a,self.p,True)["status"],"unverified_response")

class HttpTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server=CopilotServer(("127.0.0.1",0))
        cls.thread=threading.Thread(target=cls.server.serve_forever,daemon=True);cls.thread.start()
        cls.base=f"http://127.0.0.1:{cls.server.server_port}"
    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown();cls.server.server_close();cls.thread.join(timeout=3)
    def test_ui_security_headers(self):
        with urlopen(self.base+"/") as r:
            self.assertEqual(r.status,200);self.assertIn("frame-ancestors 'none'",r.headers["Content-Security-Policy"])
            self.assertIn(b"Hosting Copilot",r.read())
    def post(self,path,data,origin=None):
        headers={"Content-Type":"application/json"}
        if origin:headers["Origin"]=origin
        request=Request(self.base+path,data=json.dumps(data).encode(),headers=headers,method="POST")
        with urlopen(request) as r:return r.status,json.load(r)
    def test_scenario_api(self):
        with urlopen(self.base+"/api/scenario/steal") as r:
            d=json.load(r);self.assertEqual(d["analysis"]["diagnosis"],"hypervisor_contention")
    def test_capacity_api(self):
        status,d=self.post("/api/capacity",{"scenario_id":"php","inputs":{"proposed_workers":30}})
        self.assertEqual(status,200);self.assertEqual(d["status"],"exceeds")
    def test_arbitrary_payload_and_origin_rejected(self):
        for data,origin,expected in [({"scenario_id":"php","logs":"secret"},None,400),({"scenario_id":"php"},"https://evil.example",403)]:
            with self.subTest(expected=expected),self.assertRaises(HTTPError) as cm:self.post("/api/nebius",data,origin)
            self.assertEqual(cm.exception.code,expected)
    def test_non_loopback_host_rejected(self):
        with self.assertRaises(HTTPError) as cm:urlopen(Request(self.base+"/api/health",headers={"Host":"evil.example"}))
        self.assertEqual(cm.exception.code,403)
    def test_nebius_offline_endpoint_no_network(self):
        with patch.dict(os.environ,{"COPILOT_ALLOW_NEBIUS":"0","NEBIUS_API_KEY":""},clear=False):
            status,d=self.post("/api/nebius",{"scenario_id":"php","inputs":{},"confirm":True})
            self.assertEqual(status,200);self.assertEqual(d["inference"]["status"],"disabled")

if __name__=="__main__":unittest.main()
