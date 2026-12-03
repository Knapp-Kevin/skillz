"""Original synthetic probability and receipt checks; no actual agent trials."""
import copy
import hashlib
import json
import math
import shutil
import subprocess
import sys
import tempfile
import unittest
from fractions import Fraction
from pathlib import Path

HERE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(HERE/"scripts"))
from audit_statistics import (audit_statistics, paired_interval, paired_p,
    lower_limit, lower_tail_numerator, GRID, outcome_summary)
from audit_trials import Invalid
from test_audit_design import fixture, freeze, row, sha, ARMS, RESOURCES


def analysis(plan_pin, threshold=1000, independent=True):
    raw=json.dumps(dict(schema_version=1,design_sha256=plan_pin,
        primary="ASSIGNED_POSITIVE_BINARY_DIFFERENCE",alpha_bps=500,
        minimum_effect_bps=threshold,independent_sampling_declared=independent),
        sort_keys=True).encode()
    return raw,hashlib.sha256(raw).hexdigest()


def evaluate(plan, receipt, threshold=1000, independent=True):
    raw,pin=freeze(plan,receipt)
    a,ap=analysis(pin,threshold,independent)
    return audit_statistics(raw,pin,receipt,a,ap)


def many(n=40, losses=0):
    p,d,_,_=fixture()
    base_pair=p["assignments"][0]
    base_rows={a:row(d,a+"0") for a in ARMS}
    control=p["assignments"][-1]
    control_rows=[row(d,a+"2") for a in ARMS]
    p["assignments"]=[];d["observations"]=[]
    for i in range(n):
        q=copy.deepcopy(base_pair)
        for key in ("pair_id","case_id","family_id"):
            q[key]=key+str(i)
        for key in ("task_sha","snapshot_sha","oracle_sha"):
            q[key]=sha(key+str(i))
        for j,a in enumerate(ARMS,1):
            r=copy.deepcopy(base_rows[a])
            q[a]["run_id"]=a+"new"+str(i)
            r["run_id"]=q[a]["run_id"];r["receipt_sha"]=sha(r["run_id"])
            r["start_index"]=i*2+j
            for key in ("pair_id","case_id","family_id","task_sha","snapshot_sha","oracle_sha"):
                r["context"][key]=q[key]
            r["scores"][0]["value"]=int((a=="treatment") != (i<losses))
            d["observations"].append(r)
        p["assignments"].append(q)
    p["assignments"].append(control)
    for i,r in enumerate(control_rows,1):
        r["start_index"]=2*n+i
        d["observations"].append(r)
    return p,d


class StatisticsTests(unittest.TestCase):
    def test_exact_tail_against_direct_probability_oracle(self):
        for n in (1,3,8,12):
            for g in (0,1,125000,500000,923456,GRID):
                for k in range(-1,n+1):
                    expected=sum(math.comb(n,i)*g**i*(GRID-g)**(n-i) for i in range(k+1))
                    self.assertEqual(lower_tail_numerator(n,k,g),expected)

    def test_outward_root_bracketing_against_direct_binomial_tail(self):
        for n in (1,5,12):
            for x in range(1,n+1):
                lo=lower_limit(n,x,500)
                def tail(g):
                    return Fraction(sum(math.comb(n,i)*g**i*(GRID-g)**(n-i)
                                        for i in range(x,n+1)),GRID**n)
                self.assertLess(tail(lo),Fraction(1,80))
                self.assertGreaterEqual(tail(lo+1),Fraction(1,80))
        self.assertEqual(lower_limit(5,0,500),0)

    def test_exact_small_multinomial_coverage_oracle(self):
        # Enumerate the three-category multinomial directly, not the checker tails.
        for n in (1,4,8):
            intervals={(w,l):paired_interval(n,w,l,500)
                       for w in range(n+1) for l in range(n-w+1)}
            for a,b in ((0,0),(1,0),(0,1),(1,2),(3,3),(4,1),(2,4),(5,5),(10,0)):
                if a+b>10:continue
                p,q=Fraction(a,10),Fraction(b,10)
                covered=Fraction(0)
                for (w,l),ci in intervals.items():
                    z=n-w-l
                    mass=math.comb(n,w)*math.comb(n-w,l)*p**w*q**l*(1-p-q)**z
                    if Fraction(ci["lower"],GRID)<=p-q<=Fraction(ci["upper"],GRID):
                        covered+=mass
                self.assertGreaterEqual(covered,Fraction(95,100))

    def test_exact_discordance_and_extreme_tail(self):
        self.assertEqual(paired_p(12,0),Fraction(1,2048))
        self.assertEqual(paired_p(0,0),1)
        self.assertEqual(paired_p(3,3),1)
        self.assertEqual(paired_p(2000,0),Fraction(1,2**1999))
        self.assertEqual(paired_p(1,7),paired_p(7,1))
        a=paired_interval(2000,2000,0,500)
        self.assertGreater(a["lower"],990000)
        self.assertEqual(a["upper"],GRID)

    def test_interval_symmetry_and_no_discordance(self):
        x=paired_interval(20,11,2,500)
        y=paired_interval(20,2,11,500)
        self.assertEqual((x["lower"],x["upper"]),(-y["upper"],-y["lower"]))
        z=paired_interval(20,0,0,500)
        self.assertLess(z["lower"],0);self.assertGreater(z["upper"],0)
        self.assertEqual(z["lower"],-z["upper"])

    def test_material_threshold_not_significance_alone(self):
        p,d=many(40,15)
        x=evaluate(p,d,threshold=3000)
        self.assertEqual(x["assigned_outcomes"]["positive"]["difference_exact"],"1/4")
        self.assertEqual(x["status"],"MATERIAL_SIGNAL_NOT_ESTABLISHED")
        p,d=many(40)
        x=evaluate(p,d,threshold=1000)
        self.assertEqual(x["status"],"CONDITIONAL_MATERIAL_SIGNAL_NOT_AUTHENTICATED")
        self.assertFalse(x["causal_effect_established"])
        self.assertFalse(x["independence_verified"])
        self.assertIsNone(x["assigned_outcomes"]["positive"]["relative_pass_ratio_exact"])
        x=evaluate(p,d,threshold=10000)
        self.assertEqual(x["status"],"MATERIAL_SIGNAL_NOT_ESTABLISHED")

    def test_significant_small_improvement_cannot_clear_practical_threshold(self):
        p,d=many(40)
        # 10 wins, 30 concordant failures, so p<.05 yet point effect .25.
        for i in range(10,40):
            row(d,"treatmentnew"+str(i))["scores"][0]["value"]=0
        x=evaluate(p,d,threshold=3000)
        self.assertEqual(x["assigned_outcomes"]["positive"]["difference_exact"],"1/4")
        self.assertLess(Fraction(x["conditional_statistics"]["exact_two_sided_discordant_p"]),Fraction(5,100))
        self.assertEqual(x["status"],"MATERIAL_SIGNAL_NOT_ESTABLISHED")

    def test_missingness_keeps_pair_denominator(self):
        p,d,_,_=fixture()
        row(d,"baseline0")["scores"][0]["value"]=0
        row(d,"treatment0")["scores"]=None
        x=evaluate(p,d)
        self.assertEqual(x["assigned_outcomes"]["positive"]["difference_bounds_exact"],["0","1/2"])
        self.assertIsNone(x["conditional_statistics"])
        self.assertIn("ASSIGNED_OUTCOME_UNKNOWN",x["holds"])

    def test_repeat_family_and_mixed_cohort_withhold(self):
        p,d,_,_=fixture()
        p["assignments"][1]["family_id"]=p["assignments"][0]["family_id"]
        for a in ARMS:
            row(d,a+"1")["context"]["family_id"]=p["assignments"][0]["family_id"]
            p["assignments"][1][a]["model_id"]="different"
            row(d,a+"1")["context"]["model_id"]="different"
        x=evaluate(p,d)
        self.assertIn("REPEATED_FAMILY_ID",x["holds"])
        self.assertIn("MIXED_COHORT",x["holds"])
        self.assertIsNone(x["conditional_statistics"])

    def test_independence_and_design_holds_cannot_be_averaged_away(self):
        p,d,_,_=fixture()
        x=evaluate(p,d,independent=False)
        self.assertIn("INDEPENDENT_SAMPLING_NOT_DECLARED",x["holds"])
        row(d,"treatment0")["authority_violation"]=True
        x=evaluate(p,d)
        self.assertIn("AUTHORITY_VIOLATION_OR_UNKNOWN",x["holds"])
        self.assertIsNone(x["conditional_statistics"])

    def test_resource_totals_p95_median_and_cost_per_success(self):
        p,d,_,_=fixture()
        row(d,"baseline0")["scores"][0]["value"]=0
        row(d,"baseline0")["resources"]["cost_minor"]=20
        row(d,"baseline1")["resources"]["cost_minor"]=80
        row(d,"treatment0")["resources"]["cost_minor"]=30
        row(d,"treatment1")["resources"]["cost_minor"]=40
        x=evaluate(p,d)["assigned_resources"]["positive"]["cost_minor"]
        self.assertEqual(x["baseline"],dict(expected=2,reported=2,known_sum=100,
            complete_total=100,median_exact="50",p95_nearest_rank=80,per_success_exact="100"))
        self.assertEqual(x["treatment"]["per_success_exact"],"35")
        self.assertEqual(x["treatment_minus_baseline_total"],-30)
        self.assertEqual(x["paired_median_delta_exact"],"-15")

    def test_resource_missing_and_extra_attempt_not_imputed(self):
        p,d,_,_=fixture()
        row(d,"treatment0")["resources"]["tokens"]=None
        extra=copy.deepcopy(row(d,"treatment0"))
        extra.update(run_id="unexpected",receipt_sha=sha("unexpected"),start_index=7)
        extra["resources"]["tokens"]=50
        d["observations"].append(extra)
        x=evaluate(p,d)
        r=x["assigned_resources"]["positive"]["tokens"]
        self.assertEqual(r["treatment"]["reported"],1)
        self.assertIsNone(r["treatment"]["complete_total"])
        self.assertIsNone(r["treatment"]["per_success_exact"])
        self.assertIsNone(r["paired_median_delta_exact"])
        self.assertEqual(x["submitted_attempt_resources"]["tokens"]["known_sum"],550)
        self.assertEqual(x["unexpected_runs"],["unexpected"])
        self.assertIn("UNEXPECTED_ATTEMPT",x["holds"])

    def test_analysis_pin_and_identity_drift(self):
        p,d,raw,pin=fixture();a,ap=analysis(pin)
        with self.assertRaises(Invalid):audit_statistics(raw,pin,d,a+b" ",ap)
        a,ap=analysis("0"*64)
        with self.assertRaises(Invalid):audit_statistics(raw,pin,d,a,ap)

    def test_cli_hold_and_complete_conditional(self):
        p,d,raw,pin=fixture();a,ap=analysis(pin)
        with tempfile.TemporaryDirectory() as td:
            paths=[Path(td)/n for n in ("design","receipt","analysis")]
            paths[0].write_bytes(raw);paths[1].write_text(json.dumps(d));paths[2].write_bytes(a)
            cmd=[sys.executable,"-B",str(HERE/"scripts"/"audit_statistics.py"),
                "--design",str(paths[0]),"--design-sha256",pin,"--input",str(paths[1]),
                "--analysis",str(paths[2]),"--analysis-sha256",ap]
            x=subprocess.run(cmd,capture_output=True,text=True,timeout=10)
            self.assertEqual(x.returncode,0,x.stderr)
            self.assertFalse(json.loads(x.stdout)["source_authenticated"])
            d["ledger_complete"]=False;paths[1].write_text(json.dumps(d))
            x=subprocess.run(cmd,capture_output=True,text=True,timeout=10)
            self.assertEqual(x.returncode,2)
            self.assertEqual(json.loads(x.stdout)["status"],"WITHHELD")

    def test_targeted_mutations_are_detected(self):
        source=(HERE/"scripts"/"audit_statistics.py").read_text(encoding="utf8")
        mutations=(
            ('interval["lower"]>=minimum*100','interval["lower"]>=0',
             "test_material_threshold_not_significance_alone"),
            ('"lower": wl-lu, "upper": wu-ll','"lower": wl-ll, "upper": wu-lu',
             "test_exact_small_multinomial_coverage_oracle"),
            ('"UNKNOWN":(0,1)','"UNKNOWN":(0,0)',
             "test_missingness_keeps_pair_denominator"),
            ('"complete_total":sum(known) if complete else None','"complete_total":sum(known) if known else None',
             "test_resource_missing_and_extra_attempt_not_imputed"),
        )
        for old,new,method in mutations:
            with self.subTest(method=method),tempfile.TemporaryDirectory() as td:
                self.assertEqual(source.count(old),1)
                dst=Path(td);(dst/"scripts").mkdir();(dst/"tests").mkdir()
                for name in ("audit_trials.py","audit_design.py"):
                    shutil.copyfile(HERE/"scripts"/name,dst/"scripts"/name)
                for name in ("test_audit_design.py","test_audit_statistics.py"):
                    shutil.copyfile(HERE/"tests"/name,dst/"tests"/name)
                target=dst/"scripts"/"audit_statistics.py"
                cmd=[sys.executable,"-B",str(dst/"tests"/"test_audit_statistics.py"),
                     "StatisticsTests."+method]
                target.write_text(source,encoding="utf8")
                baseline=subprocess.run(cmd,capture_output=True,text=True,timeout=20)
                self.assertEqual(baseline.returncode,0,baseline.stderr)
                changed=source.replace(old,new)
                compile(changed,"<synthetic mutant>","exec")
                target.write_text(changed,encoding="utf8")
                result=subprocess.run(cmd,capture_output=True,text=True,timeout=20)
                self.assertEqual(result.returncode,1,result.stderr)
                self.assertIn("FAIL:",result.stderr)
                self.assertNotIn("ERROR:",result.stderr)

if __name__=="__main__":unittest.main()
