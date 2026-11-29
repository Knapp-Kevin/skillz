"""Synthetic host reconciliation negative controls; no GitHub network actions."""
import copy
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import ci_host_reconcile as audit
import ci_scenario as sim

FIXTURE=ROOT/"examples"/"ci-scenario-fixture.json"
RUN=73
SHA="a"*40


def story():
    doc=json.loads(FIXTURE.read_text(encoding="utf8"))
    return sim.run(doc)


def mapping():
    return {
        "schema_version":1,"repository":"fictional-org/fictional-repo",
        "source_revision":SHA,"scenario_id":"postmerge-push",
        "design_id":"split-independent","expected_event":"push",
        "workflow_runs":[{
            "workflow":"forward","workflow_file":".github/workflows/forward.yml",
            "run_id":RUN,"attempt":1,"jobs":{"forward":"forward-port simulation"}}]}


def observed(run_id=RUN, event="push", outcome="success"):
    return {
        "schema_version":1,"repository":"fictional-org/fictional-repo",
        "workflow_runs":[{
            "attempt":1,
            "run":{"id":run_id,"head_sha":SHA,"event":event,
                   "status":"completed","conclusion":outcome,
                   "path":".github/workflows/forward.yml@refs/heads/main",
                   "run_attempt":1},
            "jobs":[{"id":991,"run_id":RUN,"name":"forward-port simulation",
                     "status":"completed","conclusion":outcome,
                     "started_at":"2026-11-22T12:00:10Z",
                     "completed_at":"2026-11-22T12:00:16Z"}]
        }]}


class HostEvidenceTests(unittest.TestCase):
    def test_host_run_job_reconciles_without_falsely_certifying_assurance(self):
        result=audit.reconcile(story(),mapping(),observed())
        self.assertEqual(result["status"],"HOST_JOB_RECONCILED")
        self.assertEqual(result["issues"],[])
        self.assertEqual(result["observed_executed_job_seconds"],6)
        self.assertEqual(result["observed_job_wall_envelope_seconds"],6)
        self.assertEqual(result["observation_provenance"],
                         "OBSERVED_AS_SUPPLIED_NOT_AUTHENTICATED")
        self.assertEqual(result["provider_dispatch_causality"],"NOT_VERIFIED")
        self.assertEqual(result["old_workflow_absence"],"NOT_VERIFIED")
        self.assertFalse(result["end_to_end_ci_qualified"])
        self.assertFalse(result["automatic_cutover_authorized"])

    def test_direct_host_fetch_reports_limited_live_observation_not_cutover(self):
        calls=[]
        o=observed()
        def fake(url,token):
            calls.append((url,token))
            if "/jobs?" in url:return {"total_count":1,"jobs":o["workflow_runs"][0]["jobs"]}
            return o["workflow_runs"][0]["run"]
        result=audit.observe_live(mapping(),token="never-print-secret",getter=fake)
        self.assertEqual(result["workflow_runs"][0]["jobs"][0]["id"],991)
        self.assertEqual(len(calls),2)
        self.assertIn("/attempts/1",calls[0][0])
        self.assertTrue(all(url.startswith("https://api.github.com/repos/fictional-org/fictional-repo/actions/runs/73")
                            for url,_ in calls))
        self.assertIn("/attempts/1/jobs?per_page=100&page=1",calls[-1][0])
        report=audit.reconcile(story(),mapping(),result,live=True)
        self.assertEqual(report["observation_provenance"],"OBSERVED_GITHUB_API_DIRECT")
        self.assertFalse(report["end_to_end_ci_qualified"])

    def test_host_source_mismatch_is_hard_refusal(self):
        o=observed();o["workflow_runs"][0]["run"]["head_sha"]="b"*40
        with self.assertRaisesRegex(audit.Hold,"HOST_SOURCE_REVISION_MISMATCH"):
            audit.reconcile(story(),mapping(),o)

    def test_scenario_mapping_source_mismatch_is_refusal(self):
        m=mapping();m["source_revision"]="b"*40
        with self.assertRaisesRegex(audit.Hold,"source revision mismatches"):
            audit.reconcile(story(),m,observed())

    def test_provider_event_mismatch_is_refusal(self):
        with self.assertRaisesRegex(audit.Hold,"HOST_EVENT_MISMATCH"):
            audit.reconcile(story(),mapping(),observed(event="release"))


    def test_old_attempt_cannot_inherit_later_successful_rerun_conclusion(self):
        o=observed()
        o["workflow_runs"][0]["run"]["run_attempt"]=2
        with self.assertRaisesRegex(audit.Hold,"HOST_RUN_NOT_COMPLETED_OR_ATTEMPT_STALE"):
            audit.reconcile(story(),mapping(),o)

    def test_stale_or_incomplete_run_attempt_refused(self):
        for key,value in [("run_attempt",0),("status","in_progress")]:
            with self.subTest(key=key):
                o=observed();o["workflow_runs"][0]["run"][key]=value
                with self.assertRaises(audit.Hold):
                    audit.reconcile(story(),mapping(),o)

    def test_missing_job_holds_not_fake_success(self):
        o=observed();o["workflow_runs"][0]["jobs"]=[]
        x=audit.reconcile(story(),mapping(),o)
        self.assertEqual(x["status"],"HOLD")
        self.assertIn("MISSING_HOST_JOB:forward",x["issues"])

    def test_extra_unmapped_host_job_holds_and_discloses(self):
        o=observed()
        extra=copy.deepcopy(o["workflow_runs"][0]["jobs"][0])
        extra["id"]=992;extra["name"]="unmapped-signed-native"
        o["workflow_runs"][0]["jobs"].append(extra)
        x=audit.reconcile(story(),mapping(),o)
        self.assertEqual(x["status"],"HOLD")
        self.assertIn("UNMAPPED_OR_MISSING_HOST_JOBS:forward",x["issues"])

    def test_duplicate_provider_name_or_identity_refused(self):
        for change in ("name","id"):
            with self.subTest(change=change):
                o=observed()
                extra=copy.deepcopy(o["workflow_runs"][0]["jobs"][0])
                extra[change]=("different-name" if change=="name" else extra["id"])
                if change=="name": extra["id"]=992
                o["workflow_runs"][0]["jobs"].append(extra)
                if change=="name":
                    x=audit.reconcile(story(),mapping(),o)
                    self.assertEqual(x["status"],"HOLD")
                else:
                    with self.assertRaisesRegex(audit.Hold,"duplicate global provider job"):
                        audit.reconcile(story(),mapping(),o)

    def test_host_job_failure_is_not_synthetic_success(self):
        o=observed(outcome="failure")
        x=audit.reconcile(story(),mapping(),o)
        self.assertEqual(x["status"],"HOLD")
        self.assertIn("HOST_JOB_OUTCOME_DRIFT:forward",x["issues"])

    def test_skipped_and_pending_provider_jobs_cannot_become_green(self):
        for status,conclusion in (("completed","skipped"),("in_progress",None),
                                  ("completed","neutral")):
            with self.subTest(conclusion=conclusion):
                o=observed()
                j=o["workflow_runs"][0]["jobs"][0]
                j["status"]=status;j["conclusion"]=conclusion
                x=audit.reconcile(story(),mapping(),o)
                self.assertEqual(x["status"],"HOLD")


    def test_all_jobs_green_but_workflow_failed_is_not_success(self):
        o=observed()
        o["workflow_runs"][0]["run"]["conclusion"]="failure"
        x=audit.reconcile(story(),mapping(),o)
        self.assertEqual(x["status"],"HOLD")
        self.assertIn("HOST_WORKFLOW_OUTCOME_DRIFT:forward",x["issues"])

    def test_incomplete_workflow_conclusion_holds(self):
        o=observed()
        o["workflow_runs"][0]["run"]["conclusion"]=None
        x=audit.reconcile(story(),mapping(),o)
        self.assertEqual(x["status"],"HOLD")
        self.assertIn("HOST_WORKFLOW_INCOMPLETE_OR_UNSUPPORTED:forward",x["issues"])

    def test_workflow_file_identity_is_source_bound(self):
        o=observed();o["workflow_runs"][0]["run"]["path"]=".github/workflows/not-the-same.yml"
        with self.assertRaisesRegex(audit.Hold,"HOST_WORKFLOW_PATH_MISMATCH"):
            audit.reconcile(story(),mapping(),o)

    def test_duplicate_simulated_job_or_host_name_mapping_rejected(self):
        m=mapping()
        m["workflow_runs"][0]["jobs"]["second"]="forward-port simulation"
        with self.assertRaisesRegex(audit.Hold,"duplicate provider job"):
            audit.parse_mapping(m)
        m=mapping()
        m["workflow_runs"].append(copy.deepcopy(m["workflow_runs"][0]))
        with self.assertRaisesRegex(audit.Hold,"duplicate workflow"):
            audit.parse_mapping(m)

    def test_partial_simulator_or_manual_false_green_not_accepted(self):
        for change in ("pending","unqualified","forged"):
            with self.subTest(change=change):
                s=story()
                if change=="pending":s["status"]="HOLD"
                elif change=="unqualified":next(x for x in s["results"] if x["design"]=="split-independent" and x["scenario"]=="postmerge-push")["matches_expected"]=False
                else:s["host_execution_proven"]=True
                with self.assertRaises(audit.Hold):
                    audit.reconcile(s,mapping(),observed())

    def test_workflow_run_coverage_cannot_be_declared_without_actual_jobs(self):
        m=mapping();m["workflow_runs"][0]["jobs"]={"fake":"madeup"}
        with self.assertRaisesRegex(audit.Hold,"every scheduled normalized job"):
            audit.reconcile(story(),m,observed())

    def test_wrong_run_id_and_attempt_receipts_refused(self):
        with self.assertRaisesRegex(audit.Hold,"expected run/attempt absent"):
            audit.reconcile(story(),mapping(),observed(run_id=74))
        o=observed();o["workflow_runs"][0]["attempt"]=2
        with self.assertRaisesRegex(audit.Hold,"expected run/attempt absent"):
            audit.reconcile(story(),mapping(),o)

    def test_job_from_different_provider_run_refused(self):
        o=observed();o["workflow_runs"][0]["jobs"][0]["run_id"]=999
        with self.assertRaisesRegex(audit.Hold,"job attached to other run"):
            audit.reconcile(story(),mapping(),o)

    def test_missing_timestamps_not_savings_evidence(self):
        o=observed();o["workflow_runs"][0]["jobs"][0]["started_at"]=None
        x=audit.reconcile(story(),mapping(),o)
        self.assertEqual(x["status"],"HOLD")
        self.assertIsNone(x["observed_job_wall_envelope_seconds"])
        self.assertIn("HOST_JOB_TIMESTAMPS_MISSING:forward",x["issues"])

    def test_negative_duration_is_refused(self):
        o=observed();o["workflow_runs"][0]["jobs"][0]["completed_at"]="2026-11-22T11:00:16Z"
        with self.assertRaisesRegex(audit.Hold,"negative observed host duration"):
            audit.reconcile(story(),mapping(),o)

    def test_live_pagination_is_bounded_and_never_combines_attempts(self):
        calls=[]
        def fake(url,token):
            calls.append(url)
            if "/jobs?" not in url:return observed()["workflow_runs"][0]["run"]
            return {"total_count":201,"jobs":[{"id":i+1} for i in range(100)]}
        with self.assertRaisesRegex(audit.Hold,"too many jobs"):
            audit.observe_live(mapping(),getter=fake)
        self.assertTrue(all("/attempts/1/jobs?" in x for x in calls[1:]))

    def test_pagination_short_first_page_with_declared_more_jobs_holds(self):
        old=observed()
        def fake(url,token):
            if "/jobs?" not in url:return old["workflow_runs"][0]["run"]
            return {"total_count":2,"jobs":old["workflow_runs"][0]["jobs"]}
        with self.assertRaisesRegex(audit.Hold,"incomplete provider pagination"):
            audit.observe_live(mapping(),getter=fake)

    def test_pagination_missing_noninteger_or_negative_total_count_holds(self):
        old=observed()
        for total in (None,True,"1",-1,1.5):
            with self.subTest(total=total):
                def fake(url,token):
                    if "/jobs?" not in url:return old["workflow_runs"][0]["run"]
                    return {"total_count":total,"jobs":old["workflow_runs"][0]["jobs"]}
                with self.assertRaisesRegex(audit.Hold,"total_count"):
                    audit.observe_live(mapping(),getter=fake)

    def test_pagination_rejects_changed_total_count_between_pages(self):
        old=observed()
        def fake(url,token):
            if "/jobs?" not in url:return old["workflow_runs"][0]["run"]
            if "&page=1" in url:
                return {"total_count":101,"jobs":[{"id":i+1} for i in range(100)]}
            return {"total_count":100,"jobs":[{"id":101}]}
        with self.assertRaisesRegex(audit.Hold,"changed between pages"):
            audit.observe_live(mapping(),getter=fake)

    def test_pagination_rejects_duplicate_ids_across_pages(self):
        old=observed()
        def fake(url,token):
            if "/jobs?" not in url:return old["workflow_runs"][0]["run"]
            if "&page=1" in url:
                return {"total_count":101,"jobs":[{"id":i+1} for i in range(100)]}
            return {"total_count":101,"jobs":[{"id":100}]}
        with self.assertRaisesRegex(audit.Hold,"duplicate provider job ID"):
            audit.observe_live(mapping(),getter=fake)

    def test_exact_101_jobs_requires_two_pages_not_three(self):
        old=observed();seen=[]
        def fake(url,token):
            seen.append(url)
            if "/jobs?" not in url:return old["workflow_runs"][0]["run"]
            if "&page=1" in url:
                return {"total_count":101,"jobs":[{"id":i+1} for i in range(100)]}
            if "&page=2" in url:
                return {"total_count":101,"jobs":[{"id":101}]}
            raise AssertionError("unexpected third API request")
        result=audit.observe_live(mapping(),getter=fake)
        self.assertEqual(len(result["workflow_runs"][0]["jobs"]),101)
        self.assertEqual(len(seen),3)

    def test_transient_second_page_discards_all_partial_rows(self):
        old=observed(); calls=[]
        def fake(url,token):
            calls.append(url)
            if "/jobs?" not in url:return old["workflow_runs"][0]["run"]
            if "per_page=100" in url:
                if "&page=1" in url:return {"total_count":101,"jobs":[{"id":i+1000} for i in range(100)]}
                raise audit.TransientRead("gateway")
            if "&page=1" in url:return {"total_count":51,"jobs":[{"id":i+1} for i in range(50)]}
            return {"total_count":51,"jobs":[{"id":51}]}
        result=audit.observe_live(mapping(),getter=fake)
        self.assertEqual([j["id"] for j in result["workflow_runs"][0]["jobs"]],list(range(1,52)))
        self.assertIn("per_page=50&page=1",calls[3])

    def test_persistent_transient_errors_exhaust_bounded_whole_reads(self):
        old=observed(); calls=[]
        def fake(url,token):
            if "/jobs?" not in url:return old["workflow_runs"][0]["run"]
            calls.append(url)
            raise audit.TransientRead("gateway")
        with self.assertRaisesRegex(audit.Hold,"exhausted bounded"):
            audit.observe_live(mapping(),getter=fake)
        self.assertEqual([x.split("?")[1] for x in calls],
                         ["per_page=100&page=1","per_page=50&page=1","per_page=25&page=1"])

    def test_invalid_partial_page_does_not_retry_as_transport(self):
        old=observed(); calls=[]
        def fake(url,token):
            if "/jobs?" not in url:return old["workflow_runs"][0]["run"]
            calls.append(url)
            return {"total_count":2,"jobs":[{"id":1}]}
        with self.assertRaises(audit.Hold):audit.observe_live(mapping(),getter=fake)
        self.assertEqual(len(calls),1)

    def test_live_run_identity_refused_before_job_pages(self):
        old=observed()
        for field,value in (("head_sha","b"*40),("event","release"),
                            ("path",".github/workflows/other.yml"),
                            ("run_attempt",2),("status","in_progress"),
                            ("id",9999)):
            with self.subTest(field=field):
                run=copy.deepcopy(old["workflow_runs"][0]["run"])
                run[field]=value
                seen=[]
                def fake(url,token):
                    seen.append(url)
                    if "/jobs?" in url:raise AssertionError("should refuse before job read")
                    return run
                with self.assertRaises(audit.Hold):
                    audit.observe_live(mapping(),getter=fake)
                self.assertEqual(len(seen),1)

    def test_live_job_source_and_future_attempt_refused(self):
        old=observed()
        for name,bad in (("head_sha","b"*40),("run_id",9999),
                         ("run_attempt",2)):
            with self.subTest(name=name):
                row=copy.deepcopy(old["workflow_runs"][0]["jobs"][0])
                row[name]=bad
                def fake(url,token):
                    if "/jobs?" not in url:return old["workflow_runs"][0]["run"]
                    return {"total_count":1,"jobs":[row]}
                with self.assertRaises(audit.Hold):
                    audit.observe_live(mapping(),getter=fake)

    def test_offline_job_source_and_future_attempt_refused(self):
        for name,bad in (("head_sha","b"*40),("run_attempt",3)):
            with self.subTest(name=name):
                receipt=observed()
                receipt["workflow_runs"][0]["jobs"][0][name]=bad
                with self.assertRaises(audit.Hold):
                    audit.reconcile(story(),mapping(),receipt)

    def test_bounded_api_rows_do_not_imply_billed_minutes(self):
        old=observed()
        def fake(url,token):
            if "/jobs?" not in url:return old["workflow_runs"][0]["run"]
            return {"total_count":1,"jobs":old["workflow_runs"][0]["jobs"]}
        report=audit.reconcile(story(),mapping(),
                               audit.observe_live(mapping(),getter=fake),live=True)
        self.assertEqual(report["status"],"HOST_JOB_RECONCILED")
        self.assertEqual(report["provider_billed_minutes"],"NOT_MEASURED")
        self.assertFalse(report["end_to_end_ci_qualified"])
        self.assertFalse(report["automatic_cutover_authorized"])

    def test_invalid_repo_or_workflow_path_cannot_request_arbitrary_hosts(self):
        for badrepo in ("../evil", "org/..", "org/.", "./repo", "example.com/a/b", "a:b/c", "evil/../../escape"):
            with self.subTest(repo=badrepo):
                m=mapping();m["repository"]=badrepo
                with self.assertRaises(audit.Hold):
                    audit.parse_mapping(m)
        m=mapping();m["workflow_runs"][0]["workflow_file"]="../../secrets.yaml"
        with self.assertRaises(audit.Hold):
            audit.parse_mapping(m)

    def test_cli_offline_reads_synthetic_receipts_without_host_claims(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            for name,data in (("s.json",story()),("m.json",mapping()),("o.json",observed())):
                (root/name).write_text(json.dumps(data),encoding="utf8")
            cmd=[sys.executable,str(ROOT/"scripts"/"ci_host_reconcile.py"),
                 "--simulator-results",str(root/"s.json"),
                 "--mapping",str(root/"m.json"),
                 "--observations",str(root/"o.json"),"--require-pass"]
            run=subprocess.run(cmd,capture_output=True,text=True)
            self.assertEqual(run.returncode,0,run.stderr)
            report=json.loads(run.stdout)
            self.assertEqual(report["status"],"HOST_JOB_RECONCILED")
            self.assertFalse(report["host_api_transport_verified_at_read"])
            self.assertEqual(report["provider_billed_minutes"],"NOT_MEASURED")

    def test_cli_offline_holds_on_mismatched_receipt(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            bad=observed();bad["workflow_runs"][0]["jobs"]=[]
            for name,data in (("s.json",story()),("m.json",mapping()),("o.json",bad)):
                (root/name).write_text(json.dumps(data),encoding="utf8")
            run=subprocess.run([sys.executable,str(ROOT/"scripts"/"ci_host_reconcile.py"),
                   "--simulator-results",str(root/"s.json"),
                   "--mapping",str(root/"m.json"),
                   "--observations",str(root/"o.json"),"--require-pass"],
                   capture_output=True,text=True)
            self.assertEqual(run.returncode,3,run.stderr)

    def test_source_fixture_is_not_real_provider_evidence(self):
        report=audit.reconcile(story(),mapping(),observed())
        self.assertNotIn("PROVED",json.dumps(report))
        self.assertFalse(report["source_simulator_authenticated"])
        self.assertEqual(report["provider_dispatch_causality"],"NOT_VERIFIED")



def retry_story_and_mapping():
    """Completely fictional 3-job retry; numbers are not provider traces."""
    m=mapping()
    m["workflow_runs"][0]["attempt"]=2
    m["workflow_runs"][0]["jobs"]={
        "forward":"synthetic compile", "audit":"synthetic audit",
        "format":"synthetic format"
    }
    x=story()
    selected=next(z for z in x["results"] if
                  z["design"]==m["design_id"] and
                  z["scenario"]==m["scenario_id"])
    selected["scheduled_jobs"]=["forward","audit","format"]
    selected["statuses"]={j:"success" for j in m["workflow_runs"][0]["jobs"]}
    return x,m


def retry_pair():
    old=observed(outcome="failure")
    row=old["workflow_runs"][0]
    row["jobs"][0]["name"]="synthetic compile"
    row["jobs"][0]["run_attempt"]=1
    row["jobs"].append({
        "id":992, "run_id":RUN, "run_attempt":1,
        "name":"synthetic audit", "status":"completed",
        "conclusion":"success",
        "started_at":"2026-11-20T09:00:00Z",
        "completed_at":"2026-11-20T09:00:08Z"
    })
    row["jobs"].append({
        "id":993, "run_id":RUN, "run_attempt":1,
        "name":"synthetic format", "status":"completed",
        "conclusion":"success",
        "started_at":"2026-11-20T09:01:00Z",
        "completed_at":"2026-11-20T09:01:04Z"
    })
    newer=copy.deepcopy(old)
    newrow=newer["workflow_runs"][0]
    newrow["attempt"]=2
    newrow["run"]["run_attempt"]=2
    newrow["run"]["conclusion"]="success"
    for job in newrow["jobs"]:
        job["id"]+=100
        job["run_attempt"]=2
    changed=newrow["jobs"][0]
    changed["conclusion"]="success"
    changed["started_at"]="2026-11-22T12:01:00Z"
    changed["completed_at"]="2026-11-22T12:01:10Z"
    return old,newer


class RetryReceiptTests(unittest.TestCase):
    def report(self,old=None,new=None,m=None,scenario=None):
        source,mm=retry_story_and_mapping()
        before,after=retry_pair()
        return audit.reconcile_targeted_retry(
            scenario or source,m or mm,
            old if old is not None else before,
            new if new is not None else after)

    def test_carries_old_success_without_counting_new_runner_time(self):
        outcome=self.report()
        self.assertEqual(outcome["status"],"RETRY_ACCOUNTING_RECONCILED")
        self.assertEqual(outcome["newly_reexecuted_jobs"],["synthetic compile"])
        self.assertEqual(outcome["carried_forward_jobs"],
                         ["synthetic audit","synthetic format"])
        self.assertEqual(outcome["inferred_new_execution_seconds"],10)
        self.assertEqual(outcome["provider_billed_minutes"],"NOT_MEASURED")
        self.assertFalse(outcome["runner_occupancy_proven"])
        self.assertFalse(outcome["end_to_end_ci_qualified"])
        self.assertEqual(outcome["downstream_release_or_tag_retriggered"],
                         "NOT_VERIFIED")

    def test_changed_api_ids_on_carry_forward_are_accepted(self):
        old,new=retry_pair()
        self.assertTrue(all(a["id"]!=b["id"] for a,b in
                         zip(old["workflow_runs"][0]["jobs"],
                             new["workflow_runs"][0]["jobs"])))
        self.assertEqual(self.report(old,new)["required_job_count"],3)

    def test_false_green_prior_failure_rejected(self):
        old,new=retry_pair()
        old["workflow_runs"][0]["run"]["conclusion"]="success"
        with self.assertRaisesRegex(audit.Hold,"expected completed state"):
            self.report(old,new)

    def test_in_progress_or_false_green_target_rejected(self):
        for key,value in (("status","in_progress"),("conclusion","failure"),
                          ("run_attempt",1)):
            with self.subTest(key=key):
                old,new=retry_pair()
                new["workflow_runs"][0]["run"][key]=value
                with self.assertRaises(audit.Hold):
                    self.report(old,new)

    def test_missing_or_extra_required_status_rejected(self):
        for action in ("drop","duplicate","rename"):
            with self.subTest(action=action):
                old,new=retry_pair()
                jobs=new["workflow_runs"][0]["jobs"]
                if action=="drop":jobs.pop()
                if action=="duplicate":jobs.append(copy.deepcopy(jobs[-1]))
                if action=="rename":jobs[-1]["name"]="unexpected job"
                with self.assertRaises(audit.Hold):self.report(old,new)

    def test_changed_carried_forward_interval_rejected(self):
        old,new=retry_pair()
        new["workflow_runs"][0]["jobs"][1]["started_at"]="2026-11-20T09:00:01Z"
        with self.assertRaisesRegex(audit.Hold,"changed execution window"):
            self.report(old,new)

    def test_retried_failure_must_have_new_execution_interval(self):
        for defect in ("same_id","same_window","early"):
            with self.subTest(defect=defect):
                old,new=retry_pair()
                previous=old["workflow_runs"][0]["jobs"][0]
                retried=new["workflow_runs"][0]["jobs"][0]
                if defect=="same_id":retried["id"]=previous["id"]
                if defect=="same_window":
                    retried["started_at"]=previous["started_at"]
                    retried["completed_at"]=previous["completed_at"]
                if defect=="early":
                    retried["started_at"]="2026-11-22T11:59:00Z"
                with self.assertRaisesRegex(audit.Hold,"distinct later retry"):
                    self.report(old,new)

    def test_cross_revision_run_identity_and_workflow_refused(self):
        for defect in ("head_sha","id","event","path"):
            with self.subTest(defect=defect):
                old,new=retry_pair()
                new["workflow_runs"][0]["run"][defect]={
                    "head_sha":"b"*40, "id":9999, "event":"release",
                    "path":".github/workflows/evil.yml"}[defect]
                with self.assertRaises(audit.Hold):self.report(old,new)

    def test_cross_attempt_or_cross_run_job_refused(self):
        for defect in ("run_attempt","run_id"):
            with self.subTest(defect=defect):
                old,new=retry_pair()
                new["workflow_runs"][0]["jobs"][1][defect]=555
                with self.assertRaises(audit.Hold):self.report(old,new)

    def test_incomplete_retry_page_or_extra_envelope_refused(self):
        old,new=retry_pair()
        new["workflow_runs"].append(copy.deepcopy(new["workflow_runs"][0]))
        with self.assertRaisesRegex(audit.Hold,"one complete workflow"):
            self.report(old,new)

    def test_skipped_or_still_failed_job_is_not_accepted(self):
        for status,conclusion in (("completed","skipped"),
                                  ("in_progress",None),
                                  ("completed","failure")):
            with self.subTest(status=status,conclusion=conclusion):
                old,new=retry_pair()
                new["workflow_runs"][0]["jobs"][0]["status"]=status
                new["workflow_runs"][0]["jobs"][0]["conclusion"]=conclusion
                with self.assertRaises(audit.Hold):self.report(old,new)

    def test_prior_attempt_gaps_and_multiple_mapped_runs_refused(self):
        scenario,m=retry_story_and_mapping()
        old,new=retry_pair()
        m["workflow_runs"][0]["attempt"]=3
        with self.assertRaises(audit.Hold):
            self.report(old,new,m=m,scenario=scenario)
        scenario,m=retry_story_and_mapping()
        m["workflow_runs"].append(copy.deepcopy(m["workflow_runs"][0]))
        with self.assertRaises(audit.Hold):
            self.report(old,new,m=m,scenario=scenario)

    def test_forged_local_simulator_proof_refused(self):
        scenario,m=retry_story_and_mapping()
        scenario["host_execution_proven"]=True
        with self.assertRaisesRegex(audit.Hold,"self-authentication"):
            self.report(m=m,scenario=scenario)

    def test_retry_job_head_and_strict_attempt_types(self):
        for defect in ({"head_sha":"b"*40},{"run_attempt":True},{"run_attempt":0}):
            with self.subTest(defect=defect):
                old,new=retry_pair();new["workflow_runs"][0]["jobs"][1].update(defect)
                with self.assertRaises(audit.Hold):self.report(old,new)

    def test_carried_original_attempt_allowed_but_fresh_attempt_must_match(self):
        old,new=retry_pair();new["workflow_runs"][0]["jobs"][1]["run_attempt"]=1
        self.assertEqual(self.report(old,new)["status"],"RETRY_ACCOUNTING_RECONCILED")
        new["workflow_runs"][0]["jobs"][0]["run_attempt"]=1
        with self.assertRaisesRegex(audit.Hold,"distinct later retry"):self.report(old,new)

    def test_retained_runner_identity_and_label_drift(self):
        for defect in ("runner_id","labels","missing"):
            with self.subTest(defect=defect):
                old,new=retry_pair()
                a=old["workflow_runs"][0]["jobs"][1];b=new["workflow_runs"][0]["jobs"][1]
                a.update(runner_id=7,labels=["linux","x64"]);b.update(runner_id=7,labels=["x64","linux"])
                self.assertEqual(self.report(old,new)["status"],"RETRY_ACCOUNTING_RECONCILED")
                if defect=="runner_id":b["runner_id"]=8
                elif defect=="labels":b["labels"]=["linux","arm64"]
                else:b.pop("runner_id")
                with self.assertRaises(audit.Hold):self.report(old,new)

    def test_reassigned_provider_id_rejected(self):
        old,new=retry_pair()
        new["workflow_runs"][0]["jobs"][1]["id"]=old["workflow_runs"][0]["jobs"][2]["id"]
        with self.assertRaisesRegex(audit.Hold,"reassigned"):self.report(old,new)

    def test_new_execution_cannot_precede_last_prior_job_completion(self):
        old,new=retry_pair()
        old["workflow_runs"][0]["jobs"][2]["completed_at"]="2026-11-22T12:02:00Z"
        new["workflow_runs"][0]["jobs"][2]["completed_at"]="2026-11-22T12:02:00Z"
        with self.assertRaisesRegex(audit.Hold,"distinct later retry"):self.report(old,new)

    def test_retry_and_live_conflict_refused_before_network_read(self):
        scenario,m=retry_story_and_mapping()
        old,_=retry_pair()
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            for name,data in (("s",scenario),("m",m),("old",old)):
                (root/(name+".json")).write_text(json.dumps(data),encoding="utf8")
            cmd=[sys.executable,str(ROOT/"scripts"/"ci_host_reconcile.py"),
                 "--simulator-results",str(root/"s.json"),
                 "--mapping",str(root/"m.json"),
                 "--retry-previous-observations",str(root/"old.json"),
                 "--live","--require-pass"]
            run=subprocess.run(cmd,capture_output=True,text=True,timeout=8)
            self.assertEqual(run.returncode,2)
            self.assertIn("two supplied offline observation files",run.stderr)
            self.assertNotIn("GitHub API read failed",run.stderr)

    def test_cli_two_offline_files_never_upgrade_provenance(self):
        scenario,m=retry_story_and_mapping()
        old,new=retry_pair()
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            for name,content in (("s",scenario),("m",m),("old",old),("new",new)):
                (root/(name+".json")).write_text(json.dumps(content),encoding="utf8")
            cmd=[sys.executable,str(ROOT/"scripts"/"ci_host_reconcile.py"),
                 "--simulator-results",str(root/"s.json"),
                 "--mapping",str(root/"m.json"),
                 "--retry-previous-observations",str(root/"old.json"),
                 "--observations",str(root/"new.json"),"--require-pass"]
            result=subprocess.run(cmd,capture_output=True,text=True)
            self.assertEqual(result.returncode,0,result.stderr)
            report=json.loads(result.stdout)
            self.assertEqual(report["status"],"RETRY_ACCOUNTING_RECONCILED")
            self.assertEqual(report["observation_provenance"],
                             "OBSERVED_AS_SUPPLIED_NOT_AUTHENTICATED")
            self.assertFalse(report["automatic_cutover_authorized"])


class RetryPreflightTests(unittest.TestCase):
    def fixture(self):
        source,m=retry_story_and_mapping()
        m["workflow_runs"][0]["attempt"]=1
        x=next(z for z in source["results"] if z["design"]==m["design_id"] and z["scenario"]==m["scenario_id"])
        x["executed_side_effects"]={}
        x["activated_workflows"]=["forward"]
        old,_=retry_pair()
        plan=dict(schema_version=1,repository=m["repository"],source_revision=SHA,run_id=RUN,
                  attempt=1,scope=dict(authority_ref="fictional-approval",job_ids=[991],
                    max_attempt=2,max_seconds=30,used_seconds=0),
                  dependency_inventory_complete=True,side_effects_excluded=True,
                  targets=[dict(job_id=991,classification="transient-provider",
                                evidence_ref="fictional-provider-incident",estimated_seconds=10,requires=[])],
                  artifacts=[])
        return source,m,old,plan

    def report(self,edit=None,root=None):
        args=self.fixture()
        if edit:edit(*args)
        return audit.retry_preflight(*args,artifact_root=root)

    def archive(self,root,plan,content=b"fictional archive bytes"):
        import hashlib
        path=root/"cache.zip";path.write_bytes(content)
        digest=hashlib.sha256(content).hexdigest()
        plan["targets"][0]["requires"]=["cache"]
        plan["artifacts"]=[dict(id="cache",producer_job_id=992,source_revision=SHA,
                                run_id=RUN,attempt=1,path="cache.zip",
                                producer_sha256=digest,consumer_sha256=digest)]
        return path

    def test_ready_is_not_retry_authority(self):
        result=self.report()
        self.assertEqual(result["status"],"RETRY_PREFLIGHT_READY_AS_SUPPLIED")
        self.assertFalse(result["retry_authorized"])
        self.assertFalse(result["owner_authorization_verified"])
        self.assertFalse(result["failure_classification_verified"])

    def test_deterministic_or_unknown_failure_and_scope_hold(self):
        for value in ("deterministic","unknown"):
            result=self.report(lambda s,m,o,p:p["targets"][0].update(classification=value))
            self.assertIn("FAILURE_REQUIRES_DIAGNOSIS:991",result["issues"])
        self.assertIn("RETRY_SCOPE_MISMATCH",self.report(lambda s,m,o,p:p["scope"].update(job_ids=[992]))["issues"])

    def test_budget_attempt_and_seconds_exhausted(self):
        result=self.report(lambda s,m,o,p:p["scope"].update(max_attempt=1,used_seconds=25))
        self.assertIn("RETRY_ATTEMPT_BUDGET_EXHAUSTED",result["issues"])
        self.assertIn("RETRY_SECONDS_BUDGET_EXHAUSTED",result["issues"])

    def test_side_effects_and_dependency_closure_hold(self):
        def edit(s,m,o,p):
            p["dependency_inventory_complete"]=False
            next(z for z in s["results"] if z["design"]==m["design_id"] and z["scenario"]==m["scenario_id"])["executed_side_effects"]={"tag":["success"]}
        result=self.report(edit)
        self.assertIn("SIDE_EFFECT_RETRY_UNPROVEN",result["issues"])
        self.assertIn("DEPENDENCY_CLOSURE_UNPROVEN",result["issues"])

    def test_incomplete_job_receipts_hold(self):
        result=self.report(lambda s,m,o,p:o["workflow_runs"][0]["jobs"].pop())
        self.assertEqual(result["status"],"HOLD")
        self.assertTrue(any(x.startswith("PRIOR_RECEIPT:") for x in result["issues"]))

    def test_action_required_is_not_green_or_retryable_failure(self):
        def edit(s,m,o,p):
            o["workflow_runs"][0]["run"]["conclusion"]="action_required"
            o["workflow_runs"][0]["jobs"]=[]
        result=self.report(edit)
        self.assertIn("PRIOR_RUN_NOT_TERMINAL_FAILURE",result["issues"])
        self.assertIn("NO_FAILED_JOB",result["issues"])

    def test_archive_bytes_verified_independently_of_reported_agreement(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);s,m,o,p=self.fixture();path=self.archive(root,p)
            result=audit.retry_preflight(s,m,o,p,root)
            self.assertEqual(result["status"],"RETRY_PREFLIGHT_READY_AS_SUPPLIED")
            self.assertTrue(result["artifact_checks"][0]["local_bytes_match_producer"])
            self.assertTrue(result["artifact_checks"][0]["producer_consumer_reported_match"])
            self.assertFalse(result["provider_artifact_origin_verified"])
            path.write_bytes(b"tampered")
            result=audit.retry_preflight(s,m,o,p,root)
            self.assertIn("INDEPENDENT_ARTIFACT_DIGEST_MISMATCH:cache",result["issues"])
            self.assertTrue(result["artifact_checks"][0]["producer_consumer_reported_match"])

    def test_reported_agreement_without_bytes_holds(self):
        with tempfile.TemporaryDirectory() as tmp:
            s,m,o,p=self.fixture();self.archive(Path(tmp),p)
            result=audit.retry_preflight(s,m,o,p)
            self.assertIn("INDEPENDENT_ARTIFACT_BYTES_UNAVAILABLE:cache",result["issues"])

    def test_wrong_producer_attempt_or_digest_holds(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);s,m,o,p=self.fixture();self.archive(root,p)
            p["artifacts"][0].update(producer_job_id=991,attempt=2,consumer_sha256="0"*64)
            result=audit.retry_preflight(s,m,o,p,root)
            for marker in ("ARTIFACT_PRODUCER_CUSTODY_UNPROVEN:cache","STALE_ARTIFACT:cache",
                           "REPORTED_ARTIFACT_DIGEST_DISAGREEMENT:cache"):
                self.assertIn(marker,result["issues"])

    def test_extra_archive_and_missing_dependency_hold(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);s,m,o,p=self.fixture();self.archive(root,p)
            (root/"extra.zip").write_bytes(b"extra")
            p["targets"][0]["requires"].append("missing")
            result=audit.retry_preflight(s,m,o,p,root)
            self.assertIn("ARTIFACT_DIRECTORY_INVENTORY_MISMATCH",result["issues"])
            self.assertIn("ARTIFACT_REQUIREMENT_COVERAGE_MISMATCH",result["issues"])

    def test_path_traversal_and_stale_plan_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);s,m,o,p=self.fixture();self.archive(root,p)
            p["artifacts"][0]["path"]="../cache.zip"
            with self.assertRaises(audit.Hold):audit.retry_preflight(s,m,o,p,root)
        with self.assertRaises(audit.Hold):
            self.report(lambda s,m,o,p:p.update(source_revision="b"*40))

    def test_cli_preflight_offline_and_live_conflict(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);s,m,o,p=self.fixture()
            for name,data in (("s",s),("m",m),("o",o),("p",p)):
                (root/(name+".json")).write_text(json.dumps(data),encoding="utf8")
            cmd=[sys.executable,str(ROOT/"scripts"/"ci_host_reconcile.py"),
                 "--simulator-results",str(root/"s.json"),"--mapping",str(root/"m.json"),
                 "--retry-preflight",str(root/"p.json"),"--require-pass"]
            result=subprocess.run(cmd+["--observations",str(root/"o.json")],capture_output=True,text=True)
            self.assertEqual(result.returncode,0,result.stderr)
            self.assertFalse(json.loads(result.stdout)["retry_authorized"])
            result=subprocess.run(cmd+["--live"],capture_output=True,text=True)
            self.assertEqual(result.returncode,2)
            self.assertFalse(result.stdout)


if __name__=="__main__":
    unittest.main()
