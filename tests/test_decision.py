import os,json,unittest
from unittest.mock import patch
from copilot.fixtures import fixture,SCENARIOS
from copilot.engine import capacity,analyze
from copilot.decision import decision_matrix,rehearse
from copilot.nebius import LiveAnalyzer,validate_output

class DecisionTests(unittest.TestCase):
    def test_selected_policy_all_scenarios(self):
        expected={"steal":"investigate","php":"demand","memory":"investigate","cpu":"investigate","healthy":"keep","mixed":"investigate"}
        for k,want in expected.items():
            f=fixture(k);d=decision_matrix(f,capacity(f))
            with self.subTest(id=k):
                self.assertEqual(d["selected_id"],want)
                self.assertIn(want,d["allowed_ai_decisions"])
                self.assertNotIn("ceiling",d["allowed_ai_decisions"])
    def test_all_candidates_share_canonical_arithmetic(self):
        f=fixture("php");plan=capacity(f,{"proposed_workers":30});d=decision_matrix(f,plan)
        for c in d["candidates"]:
            p=capacity(f,{**plan["inputs"],"proposed_workers":c["workers"]})
            self.assertEqual(c["margin_mib"],p["proposed_margin_mib"])
            self.assertEqual(c["status"],p["status"])
    def test_unachievable_demand_investigate(self):
        f=fixture("php");p=capacity(f,{"rps":10000,"service_seconds_p95":120})
        d=decision_matrix(f,p)
        self.assertEqual(d["selected_id"],"investigate")
        self.assertEqual(d["candidates"][1]["status"],"outside_bounds")
    def test_zero_memory_no_candidate(self):
        f=fixture("php");d=decision_matrix(f,capacity(f,{"reserve_mib":10000}))
        self.assertEqual(d["selected_id"],"investigate")
        self.assertEqual(d["candidates"][-1]["workers"],0)
    def test_guardrails_override_arithmetic(self):
        f=fixture("steal");d=decision_matrix(f,capacity(f,{"proposed_workers":2}))
        self.assertEqual(d["allowed_ai_decisions"],["investigate"])
        self.assertTrue(all(c["status"]=="hold" for c in d["candidates"]))
    def test_current_fits_no_unnecessary_change(self):
        f=fixture("healthy");d=decision_matrix(f,capacity(f,{"proposed_workers":20}))
        self.assertEqual(d["selected_id"],"keep")
    def test_replay_three_outcomes(self):
        f=fixture("php");p=capacity(f)
        for profile,want in [("improved","verified_in_lab"),("unchanged","no_verified_gain"),("regressed","regressed")]:
            with self.subTest(profile=profile):self.assertEqual(rehearse(f,p,profile,True)["outcome"],want)
    def test_unmatched_workload_never_passes(self):
        f=fixture("php")
        for rate in [.01,14,1000]:
            r=rehearse(f,capacity(f,{"rps":rate}),"improved",False)
            self.assertEqual(r["outcome"],"inconclusive")
            self.assertFalse(r["conditions"][0]["passed"])
    def test_healthy_baseline_never_claims_corrective_gain(self):
        f=fixture("healthy");self.assertEqual(rehearse(f,capacity(f),"improved",True)["outcome"],"baseline")
    def test_replay_not_prediction_mutation(self):
        f=fixture("php");p=capacity(f);before=json.dumps(f);r=rehearse(f,p,"improved",True)
        self.assertEqual(json.dumps(f),before)
        self.assertEqual(r["source"],"synthetic_replay")
        self.assertIn("not a forecast",r["note"])
    def test_invalid_replay_profile(self):
        f=fixture("php")
        with self.assertRaises(ValueError):rehearse(f,capacity(f),"unknown",True)
        with self.assertRaises(ValueError):rehearse(f,capacity(f),"improved","true")
    def test_model_cannot_select_unsafe_plan(self):
        f=fixture("steal");a=analyze(f);p=capacity(f);d=decision_matrix(f,p)
        good={"hypothesis_id":"hypervisor_contention","evidence_ids":["E2"],"action_ids":["host_provider"],"explanation":"Synthetic steal is high.","uncertainty":"Compare provider observations.","decision_id":"investigate"}
        self.assertEqual(validate_output(good,a,d)["decision_id"],"investigate")
        with self.assertRaises(ValueError):validate_output({**good,"decision_id":"ceiling"},a,d)
    def test_adapter_includes_replay_and_decision_and_rejects_bad_choice(self):
        f=fixture("php");a=analyze(f);plan=capacity(f);plan["decision"]=decision_matrix(f,plan);r=rehearse(f,plan,"regressed",True)
        calls=[]
        def fake(payload,key):
            calls.append(json.loads(payload["messages"][1]["content"]))
            return {"model":"mock-contract","choices":[{"finish_reason":"stop","message":{"content":json.dumps({"hypothesis_id":"php_pool_saturation","evidence_ids":["E4","E9"],"action_ids":["pool_measure"],"explanation":"Queue and utilization suggest a constrained pool.","uncertainty":"The synthetic replay worsens; inspect first.","decision_id":"investigate"})}}]}
        with patch.dict(os.environ,{"NEBIUS_API_KEY":"fake-test-not-a-key","COPILOT_ALLOW_NEBIUS":"1"},clear=False):
            l=LiveAnalyzer(fake);x=l.run(a,plan,True,r)
            self.assertTrue(x["ok"]);self.assertIn("decision",calls[0]);self.assertEqual(calls[0]["synthetic_rehearsal"]["outcome"],"regressed")
            self.assertNotIn("fake-test-not-a-key",json.dumps(calls))
