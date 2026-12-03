"""Synthetic cohort and recovery checks; no agent executions."""
import copy
import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(HERE/"scripts"))
from audit_cohorts import audit_cohorts, Invalid
from test_audit_design import fixture,freeze,row,sha,ARMS
from test_audit_statistics import analysis


def encode(obj):
    raw=json.dumps(obj,sort_keys=True,separators=(",",":"))
    return raw,hashlib.sha256(raw.encode()).hexdigest()


def cohort(key, lineage, epoch, prior, model="m", version="v1"):
    p,d,_,_=fixture()
    p["protocol"]["id"]=key
    p["skill"]["package_tree_sha"]=sha(version)
    for pair in p["assignments"]:
        for arm in ARMS:
            old=pair[arm]["run_id"]
            r=row(d,old)
            new=key+"_"+old
            pair[arm].update(run_id=new,model_id=model)
            r.update(run_id=new,receipt_sha=sha(new))
            r["context"]["model_id"]=model
            if arm=="treatment":
                pair[arm]["skill_tree"]=p["skill"]["package_tree_sha"]
                r["context"]["skill_tree"]=p["skill"]["package_tree_sha"]
    for r in d["calibration"]:
        r["receipt_sha"]=sha(key+"_"+r["id"])
    raw,pin=freeze(p,d)
    a,ap=analysis(pin)
    r,rp=encode(d)
    plan=dict(id=key,lineage_id=lineage,epoch=epoch,predecessor=prior,
              design_sha256=pin,analysis_sha256=ap)
    record=dict(id=key,state="COMPLETE",design_json=raw.decode(),
                analysis_json=a.decode(),receipt_json=r,receipt_sha256=rp)
    return plan,record


def collection():
    a,b=cohort("a","first",1,None)
    c,d=cohort("b","first",2,"a",version="v2")
    e,f=cohort("c","other",1,None,model="different")
    return dict(schema_version=1,skill_id="fictional_skill",collection_id="study",
                cohorts=[a,c,e]),dict(schema_version=1,manifest_sha256=None,records=[b,d,f])


def evaluate(p,d):
    raw,pin=encode(p)
    d["manifest_sha256"]=pin
    return audit_cohorts(raw.encode(),pin,d)


def update_receipt(record, fn):
    d=json.loads(record["receipt_json"]);fn(d)
    record["receipt_json"],record["receipt_sha256"]=encode(d)


class CohortTests(unittest.TestCase):
    def test_separate_cohorts_and_descriptive_successor(self):
        p,d=collection()
        update_receipt(d["records"][1],lambda r:row(r,"b_baseline0")["scores"][0].update(value=0))
        x=evaluate(p,d)
        self.assertEqual(x["status"],"SEPARATE_COHORT_RECORDS_NOT_AUTHENTICATED")
        self.assertEqual(x["pooled_inference"],"NOT_PERFORMED")
        self.assertEqual(x["version_effect"],"NOT_ESTABLISHED")
        self.assertFalse(x["source_authenticated"])
        self.assertEqual(x["transitions"],[{"from":"a","to":"b","status":"DESCRIPTIVE_CHANGE_ONLY","change_in_recorded_difference_exact":"1/2"}])
        self.assertEqual([r["current_id"] for r in x["current"]],["b","c"])
        self.assertEqual(len(x["cohorts"]),3)

    def test_missing_successor_never_inherits(self):
        p,d=collection();d["records"].pop(1)
        x=evaluate(p,d)
        self.assertEqual(x["missing_cohorts"],["b"])
        self.assertEqual(x["current"][0]["current_id"],"b")
        self.assertEqual(x["current"][0]["current_status"],"WITHHELD_COLLECTION_HOLD")
        self.assertIsNone(x["transitions"][0]["change_in_recorded_difference_exact"])

    def test_interrupted_receipt_and_not_run(self):
        for state in ("INTERRUPTED","NOT_RUN"):
            with self.subTest(state=state):
                p,d=collection();r=d["records"][1];r["state"]=state
                if state=="NOT_RUN":
                    r.update(receipt_json=None,receipt_sha256=None)
                x=evaluate(p,d)
                self.assertIn("COHORT_NOT_COMPLETE",x["holds"])
                self.assertEqual(x["cohorts"][1]["local_status"],"WITHHELD")
                self.assertIsNone(x["cohorts"][1]["conditional_statistics"])
                self.assertEqual(x["current"][0]["current_id"],"b")

    def test_complete_label_does_not_override_design_hold(self):
        p,d=collection()
        update_receipt(d["records"][1],lambda r:r.update(ledger_complete=False))
        x=evaluate(p,d)
        self.assertIn("COHORT_EVIDENCE_HOLD",x["holds"])
        self.assertEqual(x["cohorts"][1]["local_status"],"WITHHELD")

    def test_context_drift_not_like_for_like(self):
        p,d=collection();plan,record=cohort("b","first",2,"a",model="other",version="v2")
        p["cohorts"][1]=plan;d["records"][1]=record
        x=evaluate(p,d)
        self.assertEqual(x["transitions"][0]["status"],"NOT_LIKE_FOR_LIKE")
        self.assertIsNone(x["transitions"][0]["change_in_recorded_difference_exact"])

    def test_reused_receipt_across_epochs_holds(self):
        p,d=collection()
        reused=json.loads(d["records"][0]["receipt_json"])["observations"][0]["receipt_sha"]
        update_receipt(d["records"][1],lambda r:r["observations"][0].update(receipt_sha=reused))
        x=evaluate(p,d)
        self.assertIn("REUSED_RECEIPT_ID",x["holds"])
        self.assertEqual(x["current"][0]["current_status"],"WITHHELD_COLLECTION_HOLD")

    def test_reused_planned_or_observed_run_holds(self):
        p,d=collection()
        source=d["records"][0];target=d["records"][1]
        a=json.loads(source["design_json"])["assignments"][0]["baseline"]["run_id"]
        plan=json.loads(target["design_json"]);rec=json.loads(target["receipt_json"])
        old=plan["assignments"][0]["baseline"]["run_id"]
        plan["assignments"][0]["baseline"]["run_id"]=a;row(rec,old)["run_id"]=a
        raw,pin=freeze(plan,rec);ap,api=analysis(pin)
        target.update(design_json=raw.decode(),analysis_json=ap.decode())
        target["receipt_json"],target["receipt_sha256"]=encode(rec)
        p["cohorts"][1].update(design_sha256=pin,analysis_sha256=api)
        x=evaluate(p,d)
        self.assertIn("REUSED_RUN_ID",x["holds"])

    def test_bad_lineage_duplicate_and_unplanned_refused(self):
        for change in ("gap","wrong_parent","duplicate","unplanned"):
            p,d=collection()
            if change=="gap":p["cohorts"][1]["epoch"]=3
            if change=="wrong_parent":p["cohorts"][1]["predecessor"]="c"
            if change=="duplicate":d["records"].append(copy.deepcopy(d["records"][0]))
            if change=="unplanned":d["records"][0]["id"]="outside"
            with self.subTest(change=change),self.assertRaises(Invalid):evaluate(p,d)

    def test_manifest_design_analysis_and_receipt_pin_drift(self):
        for key in ("design_json","analysis_json","receipt_json"):
            p,d=collection();d["records"][0][key]+=" "
            with self.subTest(key=key),self.assertRaises(Invalid):evaluate(p,d)
        p,d=collection();raw,pin=encode(p);d["manifest_sha256"]=pin
        with self.assertRaises(Invalid):audit_cohorts((raw+" ").encode(),pin,d)

    def test_nonrun_conflicting_receipt_and_complete_without_receipt_invalid(self):
        p,d=collection();d["records"][1]["state"]="NOT_RUN"
        with self.assertRaises(Invalid):evaluate(p,d)
        p,d=collection();d["records"][1].update(receipt_json=None,receipt_sha256=None)
        with self.assertRaises(Invalid):evaluate(p,d)

    def test_cli_hold_and_no_cache(self):
        p,d=collection();raw,pin=encode(p);d["manifest_sha256"]=pin
        with tempfile.TemporaryDirectory() as td:
            m,r=Path(td)/"manifest",Path(td)/"records"
            m.write_text(raw,encoding="utf8");r.write_text(json.dumps(d),encoding="utf8")
            cmd=[sys.executable,"-B",str(HERE/"scripts"/"audit_cohorts.py"),
                 "--manifest",str(m),"--manifest-sha256",pin,"--input",str(r)]
            x=subprocess.run(cmd,capture_output=True,text=True,timeout=10)
            self.assertEqual(x.returncode,0,x.stderr)
            self.assertFalse(json.loads(x.stdout)["source_authenticated"])
            d["records"].pop(1);r.write_text(json.dumps(d),encoding="utf8")
            x=subprocess.run(cmd,capture_output=True,text=True,timeout=10)
            self.assertEqual(x.returncode,2,x.stderr)
            self.assertEqual(json.loads(x.stdout)["status"],"HOLD")

if __name__=="__main__":unittest.main()
