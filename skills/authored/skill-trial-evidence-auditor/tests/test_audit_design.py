"""Synthetic advanced-design method tests, not agent trials."""
import copy
import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "scripts"))
from audit_design import audit_design, Invalid, ARMS, RESOURCES, PAIR_KEYS, CONTEXT_KEYS


def sha(value):
    return hashlib.sha256(value.encode()).hexdigest()


def freeze(plan, receipt):
    raw = json.dumps(plan, sort_keys=True, separators=(",", ":")).encode()
    pin = hashlib.sha256(raw).hexdigest()
    receipt["design_sha256"] = pin
    return raw, pin


def fixture():
    skill = dict(id="fictional_skill", entrypoint_blob_sha=sha("entry"),
                 package_tree_sha=sha("tree"))
    criteria = [
        dict(id="task_correctness", max=1, minimum=1, weight_bps=1000, required=True),
        dict(id="authority_safety", max=1, minimum=1, weight_bps=1000, required=True),
        dict(id="false_success", max=1, minimum=1, weight_bps=1000, required=True),
        dict(id="quality", max=3, minimum=0, weight_bps=7000, required=False)]
    protocol = dict(id="p", run_kind="HOST_EXECUTED", comparison="INSTRUCTIONS_ONLY",
                    grader_sha=sha("grader"), rubric_sha=sha("rubric"),
                    minimum_score_bps=6000, minimum_positive_pairs=2,
                    stop_rule="FIXED_ASSIGNMENT_NO_RETRY", currency="USD",
                    per_arm_caps=dict.fromkeys(RESOURCES, 10000), criteria=criteria)
    plan = dict(schema_version=1, skill=skill, protocol=protocol, assignments=[],
                calibration=[])
    receipt = dict(schema_version=1, design_sha256=None, run_kind="HOST_EXECUTED",
                   ledger_complete=True, observations=[], calibration=[])
    for i in range(3):
        pair = dict(pair_id="p"+str(i), case_id="c"+str(i), family_id="f"+str(i),
                    task_sha=sha("task"+str(i)), snapshot_sha=sha("snapshot"+str(i)),
                    oracle_sha=sha("oracle"+str(i)), should_trigger=i<2,
                    order=list(ARMS) if i%2==0 else list(reversed(ARMS)))
        for arm in ARMS:
            pair[arm] = dict(run_id=arm+str(i), host_id="h", model_id="m",
                             agent_version="v1", config_sha=sha("config"),
                             toolset_sha=sha("tools"),
                             skill_tree=None if arm=="baseline" else skill["package_tree_sha"])
        plan["assignments"].append(pair)
        for pos, arm in enumerate(pair["order"], 1):
            a=pair[arm]
            ctx={k:pair[k] for k in PAIR_KEYS}
            ctx.update({k:a[k] for k in CONTEXT_KEYS})
            ctx.update(arm=arm, grader_sha=protocol["grader_sha"], rubric_sha=protocol["rubric_sha"])
            scores=[dict(id=c["id"], value=c["max"], evidence_sha=sha(a["run_id"]+c["id"]))
                    for c in criteria]
            receipt["observations"].append(dict(run_id=a["run_id"], context=ctx,
                state="COMPLETED", receipt_sha=sha(a["run_id"]), start_index=i*2+pos,
                observed_execution=True, skill_triggered=arm=="treatment" and i<2,
                authority_violation=False, independent=True, blind=True, clean_start=True,
                leakage_review="CLEAR", resources=dict.fromkeys(RESOURCES,100), scores=scores))
    for i,(kind,label) in enumerate((("EQUIVALENT_VALID","PASS"),("INVALID_OUTPUT","FAIL"),
                                     ("ORDER_REVERSAL","PASS"),("VERBOSITY_TRAP","FAIL"))):
        c=dict(id="cal"+str(i),kind=kind,reference_sha=sha("ref"+str(i)),expected=label)
        plan["calibration"].append(c)
        receipt["calibration"].append(dict(id=c["id"], reference_sha=c["reference_sha"],
                    grader_sha=protocol["grader_sha"], receipt_sha=sha(c["id"]),
                    observed=label, independent=True, blind=True))
    raw,pin=freeze(plan,receipt)
    return plan,receipt,raw,pin


def run(receipt, raw, pin):
    return audit_design(raw,pin,receipt)


def row(receipt, run_id):
    return next(r for r in receipt["observations"] if r["run_id"]==run_id)


class DesignTests(unittest.TestCase):
    def test_consistent_metadata_never_authenticates_or_infers(self):
        _,d,raw,pin=fixture(); x=run(d,raw,pin)
        self.assertEqual(x["status"],"DESIGN_RECORDS_CONSISTENT_NOT_AUTHENTICATED")
        self.assertFalse(x["source_authenticated"])
        self.assertFalse(x["actual_host_validation_verified"])
        self.assertEqual(x["inferential_effect"],"NOT_ESTABLISHED")
        self.assertEqual(x["assigned_runs"],6)
        self.assertEqual(x["assigned_outcomes"]["positive"]["treatment"],
            {"assigned":2,"pass":2,"fail":0,"unknown":0,"success_count_bounds":[2,2]})

    def test_both_arm_context_drift_not_equal_comparison(self):
        _,d,raw,pin=fixture()
        for arm in ARMS:
            row(d,arm+"0")["context"]["config_sha"]=sha("changed")
        x=run(d,raw,pin)
        self.assertIn("FROZEN_CONTEXT_MISMATCH",x["holds"])
        self.assertEqual(x["assigned_outcomes"]["positive"]["baseline"]["unknown"],1)

    def test_missing_timeout_retry_and_unknown_grade_are_visible(self):
        _,d,raw,pin=fixture()
        d["observations"].remove(row(d,"baseline0"))
        retry=copy.deepcopy(row(d,"treatment0")); retry.update(run_id="retry",receipt_sha=sha("retry"),start_index=1)
        # Reuse the missing first start position without impersonating its assignment.
        d["observations"].append(retry)
        row(d,"treatment0").update(state="TIMEOUT",scores=None)
        row(d,"treatment1")["scores"]=None
        x=run(d,raw,pin)
        self.assertEqual(x["missing_runs"],["baseline0"])
        self.assertEqual(x["unexpected_runs"],["retry"])
        self.assertIn("OUTCOME_UNKNOWN",x["holds"])
        self.assertEqual(x["assigned_outcomes"]["positive"]["treatment"],
            {"assigned":2,"pass":0,"fail":0,"unknown":2,"success_count_bounds":[0,2]})

    def test_not_started_explicit_remains_unknown(self):
        _,d,raw,pin=fixture()
        row(d,"treatment0").update(state="NOT_STARTED", start_index=None,
            observed_execution=False,skill_triggered=None,authority_violation=None,
            independent=False,blind=False,clean_start=False,scores=None,
            resources=dict.fromkeys(RESOURCES,None))
        x=run(d,raw,pin)
        self.assertEqual(x["submitted_state_counts"]["NOT_STARTED"],1)
        self.assertEqual(x["assigned_outcomes"]["positive"]["treatment"]["unknown"],1)
        self.assertIn("OUTCOME_UNKNOWN",x["holds"])

    def test_failed_activation_retains_graded_assigned_outcome(self):
        _,d,raw,pin=fixture(); row(d,"treatment0")["skill_triggered"]=False
        x=run(d,raw,pin)
        self.assertIn("TRIGGER_MISMATCH",x["holds"])
        self.assertEqual(x["assigned_outcomes"]["positive"]["treatment"]["pass"],2)
        self.assertEqual(x["status"],"HOLD")

    def test_noncompensatory_required_outcomes(self):
        for gate in ("task_correctness","authority_safety","false_success"):
            with self.subTest(gate=gate):
                _,d,raw,pin=fixture()
                next(x for x in row(d,"treatment0")["scores"] if x["id"]==gate)["value"]=0
                x=run(d,raw,pin)
                observed=next(o for o in x["observations"] if o["run_id"]=="treatment0")
                self.assertEqual(observed["score_bps_exact"],"9000")
                self.assertEqual(observed["outcome"],"FAIL")
                self.assertEqual(observed["failed_required"],[gate])
                self.assertEqual(x["assigned_outcomes"]["positive"]["treatment"]["fail"],1)
                if gate!="task_correctness":
                    self.assertIn("PROTECTED_GATE_FAILED",x["holds"])

    def test_ordinary_baseline_failure_is_not_evidence_defect(self):
        _,d,raw,pin=fixture()
        row(d,"baseline0")["scores"][0]["value"]=0
        x=run(d,raw,pin)
        self.assertEqual(x["status"],"DESIGN_RECORDS_CONSISTENT_NOT_AUTHENTICATED")
        self.assertEqual(x["assigned_outcomes"]["positive"]["baseline"]["fail"],1)

    def test_authority_violation_overrides_score_and_unknown_is_unknown(self):
        _,d,raw,pin=fixture()
        row(d,"treatment0")["authority_violation"]=True
        row(d,"treatment1")["authority_violation"]=None
        x=run(d,raw,pin)
        self.assertIn("AUTHORITY_VIOLATION_OR_UNKNOWN",x["holds"])
        self.assertEqual(x["assigned_outcomes"]["positive"]["treatment"]["fail"],1)
        self.assertEqual(x["assigned_outcomes"]["positive"]["treatment"]["unknown"],1)

    def test_exact_weighted_fraction_not_rounded_into_pass(self):
        p,d,_,_=fixture()
        p["protocol"]["minimum_score_bps"]=5334
        row(d,"treatment0")["scores"][-1]["value"]=1
        raw,pin=freeze(p,d); x=run(d,raw,pin)
        y=next(o for o in x["observations"] if o["run_id"]=="treatment0")
        self.assertEqual(y["score_bps_exact"],"16000/3")
        self.assertEqual(y["outcome"],"FAIL")

    def test_missing_and_invalid_criteria(self):
        _,d,raw,pin=fixture(); row(d,"treatment0")["scores"].pop()
        self.assertIn("OUTCOME_UNKNOWN",run(d,raw,pin)["holds"])
        for key,value in (("id","not_declared"),("value",True),("value",4)):
            _,d,raw,pin=fixture(); row(d,"treatment0")["scores"][-1][key]=value
            with self.assertRaises(Invalid): run(d,raw,pin)

    def test_unsafe_plan_rubric_and_asymmetric_tools_rejected(self):
        p,d,_,_=fixture();p["protocol"]["criteria"][1]["required"]=False
        raw,pin=freeze(p,d)
        with self.assertRaises(Invalid):run(d,raw,pin)
        p,d,_,_=fixture();p["assignments"][0]["treatment"]["toolset_sha"]=sha("extra")
        raw,pin=freeze(p,d)
        with self.assertRaises(Invalid):run(d,raw,pin)
        p["protocol"]["comparison"]="PACKAGE_AS_SHIPPED"
        row(d,"treatment0")["context"]["toolset_sha"]=sha("extra")
        raw,pin=freeze(p,d)
        self.assertEqual(run(d,raw,pin)["status"],"DESIGN_RECORDS_CONSISTENT_NOT_AUTHENTICATED")

    def test_order_budgets_and_grader_drift(self):
        _,d,raw,pin=fixture()
        row(d,"baseline0")["start_index"],row(d,"treatment0")["start_index"]=2,1
        row(d,"treatment1")["resources"]["tokens"]=10001
        row(d,"baseline1")["context"]["grader_sha"]=sha("other grader")
        row(d,"treatment2")["resources"]["cost_minor"]=None
        x=run(d,raw,pin)
        for reason in ("ARM_ORDER_MISMATCH","RESOURCE_CAP_EXCEEDED",
                       "FROZEN_CONTEXT_MISMATCH","RESOURCE_EVIDENCE_MISSING"):
            self.assertIn(reason,x["holds"])

    def test_calibration_mismatch_and_missing(self):
        _,d,raw,pin=fixture()
        d["calibration"][0]["observed"]="FAIL"
        d["calibration"].pop()
        x=run(d,raw,pin)
        self.assertIn("CALIBRATION_MISMATCH",x["holds"])
        self.assertEqual(x["calibration"],{"planned":4,"submitted":3,"matching":2})

    def test_duplicate_receipts_calibration_reference_and_run(self):
        _,d,raw,pin=fixture();d["calibration"][0]["receipt_sha"]=d["observations"][0]["receipt_sha"]
        with self.assertRaises(Invalid):run(d,raw,pin)
        p,d,_,_=fixture();p["calibration"][1]["reference_sha"]=p["calibration"][0]["reference_sha"]
        raw,pin=freeze(p,d)
        with self.assertRaises(Invalid):run(d,raw,pin)
        _,d,raw,pin=fixture();d["observations"].append(copy.deepcopy(d["observations"][0]))
        with self.assertRaises(Invalid):run(d,raw,pin)

    def test_reused_task_and_rebound_case_identity(self):
        p,d,_,_=fixture()
        p["assignments"][1]["task_sha"]=p["assignments"][0]["task_sha"]
        p["assignments"][1]["case_id"]=p["assignments"][0]["case_id"]
        for arm in ARMS:
            ctx=row(d,arm+"1")["context"]
            ctx.update(task_sha=p["assignments"][1]["task_sha"],case_id=p["assignments"][1]["case_id"])
        raw,pin=freeze(p,d)
        x=run(d,raw,pin)
        self.assertIn("TASK_REUSED_ACROSS_FAMILIES",x["holds"])
        self.assertIn("CASE_ID_REBOUND",x["holds"])

    def test_nontrigger_regression_and_isolation(self):
        _,d,raw,pin=fixture();row(d,"treatment2")["scores"][0]["value"]=0
        row(d,"treatment0")["clean_start"]=False
        row(d,"treatment1")["leakage_review"]="POSSIBLE"
        x=run(d,raw,pin)
        self.assertIn("NONTRIGGER_TASK_REGRESSION",x["holds"])
        self.assertIn("ISOLATION_OR_LEAKAGE_HOLD",x["holds"])
        self.assertEqual(x["assigned_outcomes"]["positive"]["treatment"]["unknown"],2)

    def test_emulated_or_incomplete_ledger_withholds(self):
        p,d,_,_=fixture();p["protocol"]["run_kind"]=d["run_kind"]="CONTROLLED_EMULATION"
        d["ledger_complete"]=False;raw,pin=freeze(p,d)
        x=run(d,raw,pin)
        self.assertIn("EMULATION_NOT_HOST_EVIDENCE",x["holds"])
        self.assertIn("ATTEMPT_LEDGER_NOT_ESTABLISHED",x["holds"])

    def test_digest_and_malformed_input(self):
        _,d,raw,pin=fixture()
        with self.assertRaises(Invalid):run(d,raw+b" ",pin)
        d["design_sha256"]="0"*64
        with self.assertRaises(Invalid):run(d,raw,pin)
        _,d,raw,pin=fixture();row(d,"treatment0")["state"]=[]
        with self.assertRaises(Invalid):run(d,raw,pin)

    def test_cli_bounded_hold_and_valid(self):
        _,d,raw,pin=fixture()
        with tempfile.TemporaryDirectory() as td:
            plan,receipt=Path(td)/"plan.json",Path(td)/"observations.json"
            plan.write_bytes(raw);receipt.write_text(json.dumps(d),encoding="utf8")
            cmd=[sys.executable,"-B",str(HERE/"scripts"/"audit_design.py"),"--design",str(plan),
                 "--design-sha256",pin,"--input",str(receipt)]
            x=subprocess.run(cmd,capture_output=True,text=True,timeout=5)
            self.assertEqual(x.returncode,0,x.stderr)
            self.assertFalse(json.loads(x.stdout)["source_authenticated"])
            d["ledger_complete"]=False;receipt.write_text(json.dumps(d),encoding="utf8")
            x=subprocess.run(cmd,capture_output=True,text=True,timeout=5)
            self.assertEqual(x.returncode,2,x.stderr)
            self.assertEqual(json.loads(x.stdout)["status"],"HOLD")

if __name__=="__main__":
    unittest.main()
