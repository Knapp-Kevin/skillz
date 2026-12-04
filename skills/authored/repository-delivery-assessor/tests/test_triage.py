"""Host-independent read-only behavior checks, not comparative skill-host A/B."""
import copy
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sp = importlib.util.spec_from_file_location('triage', ROOT / 'scripts' / 'triage.py')
engine = importlib.util.module_from_spec(sp)
sp.loader.exec_module(engine)


def base():
    return json.loads((ROOT / 'examples/pr816-public-source-snapshot.json').read_text(encoding='utf-8'))


def pr(doc):
    return doc['repositories'][0]['prs'][0]


def add_check(doc, name, state='success', sha=None):
    pr(doc)['checks'].append({'name':name, 'head_sha':sha or pr(doc)['head_sha'], 'conclusion':state})


class OfflinePulseTests(unittest.TestCase):
    def assert_invalid(self, mutator):
        doc=base();mutator(doc)
        with self.assertRaises(engine.InvalidInput):engine.triage(doc)
    def test_real_pr816_no_inferred_review_request(self):
        r=engine.triage(base())
        self.assertEqual(r['needs_you'],[])
        self.assertEqual(r['results'][0]['open_prs'][0]['required_check_gate'], 'REQUIRED_SET_NOT_VERIFIED')
        self.assertEqual(r['results'][0]['activity'],'UNKNOWN')
    def test_exact_head_socket_checks_preserved(self):
        d=engine.triage(base())['results'][0]['open_prs'][0]['check_evidence']
        self.assertEqual(d['Socket Security: Project Report']['at_head'],'SUCCESS')
        self.assertEqual(d['Socket Security: Pull Request Alerts']['at_head'],'SUCCESS')
    def test_does_not_claim_release_on_green_checks(self):
        self.assertFalse(engine.triage(base())['results'][0]['open_prs'][0]['release_or_user_outcome_verified'])
    def test_explicit_review_request_is_needs_you(self):
        d=base();pr(d)['review_requests']=['Knapp-Kevin']
        self.assertEqual(len(engine.triage(d)['needs_you']),1)
    def test_unrequested_open_pr_not_needs_you(self):
        d=base();pr(d)['review_requests']=['another-maintainer']
        self.assertEqual(engine.triage(d)['needs_you'],[])
    def test_draft_review_request_not_needs_you(self):
        d=base();pr(d)['review_requests']=['Knapp-Kevin'];pr(d)['draft']=True
        self.assertEqual(engine.triage(d)['needs_you'],[])
    def test_case_insensitive_operator_login(self):
        d=base();pr(d)['review_requests']=['knapp-kevin']
        self.assertEqual(len(engine.triage(d)['needs_you']),1)
    def test_stale_green_check_rejected(self):
        d=base();pr(d)['required_checks_verified']=True;pr(d)['checks_complete']=True
        pr(d)['required_checks']=['Socket Security: Project Report'];pr(d)['checks'][1]['head_sha']='a'*40
        p=engine.triage(d)['results'][0]['open_prs'][0]
        self.assertEqual(p['required_check_gate'],'REQUIRED_CHECK_UNVERIFIED')
        self.assertEqual(p['check_evidence']['Socket Security: Project Report']['at_head'],'STALE_ONLY')
    def test_current_required_failure_blocks(self):
        d=base();pr(d)['required_checks_verified']=True;pr(d)['checks_complete']=True
        pr(d)['required_checks']=['Socket Security: Project Report'];pr(d)['checks'][1]['conclusion']='failure'
        self.assertEqual(engine.triage(d)['results'][0]['open_prs'][0]['required_check_gate'],'REQUIRED_CHECK_FAILED')
    def test_current_required_timeout_blocks(self):
        d=base();pr(d)['required_checks_verified']=True;pr(d)['checks_complete']=True
        pr(d)['required_checks']=['Socket Security: Project Report'];pr(d)['checks'][1]['conclusion']='timed_out'
        self.assertEqual(engine.triage(d)['results'][0]['open_prs'][0]['required_check_gate'],'REQUIRED_CHECK_FAILED')
    def test_pending_stays_pending(self):
        d=base();pr(d)['required_checks_verified']=True;pr(d)['checks_complete']=True
        pr(d)['required_checks']=['Socket Security: Project Report'];pr(d)['checks'][1]['conclusion']='in_progress'
        self.assertEqual(engine.triage(d)['results'][0]['open_prs'][0]['required_check_gate'],'REQUIRED_CHECK_PENDING')
    def test_skipped_required_check_not_green(self):
        d=base();pr(d)['required_checks_verified']=True;pr(d)['checks_complete']=True
        pr(d)['required_checks']=['Socket Security: Project Report'];pr(d)['checks'][1]['conclusion']='skipped'
        self.assertEqual(engine.triage(d)['results'][0]['open_prs'][0]['required_check_gate'],'REQUIRED_CHECK_UNVERIFIED')
    def test_neutral_required_check_not_green(self):
        d=base();pr(d)['required_checks_verified']=True;pr(d)['checks_complete']=True
        pr(d)['required_checks']=['Socket Security: Project Report'];pr(d)['checks'][1]['conclusion']='neutral'
        self.assertEqual(engine.triage(d)['results'][0]['open_prs'][0]['required_check_gate'],'REQUIRED_CHECK_UNVERIFIED')
    def test_current_green_required_checks_only(self):
        d=base();pr(d)['required_checks_verified']=True;pr(d)['checks_complete']=True
        pr(d)['required_checks']=['Socket Security: Project Report','Socket Security: Pull Request Alerts']
        self.assertEqual(engine.triage(d)['results'][0]['open_prs'][0]['required_check_gate'],'REQUIRED_CHECK_PUBLISHER_UNVERIFIED')
    def test_verified_empty_required_set_is_not_green(self):
        d=base();pr(d)["required_checks_verified"]=True;pr(d)["checks_complete"]=True
        self.assertEqual(engine.triage(d)["results"][0]["open_prs"][0]["required_check_gate"],"NO_REQUIRED_CHECKS_DEFINED")
    def test_required_set_unknown_never_proves_green(self):
        d=base();pr(d)['checks_complete']=True
        self.assertEqual(engine.triage(d)['results'][0]['open_prs'][0]['required_check_gate'],'REQUIRED_SET_NOT_VERIFIED')
    def test_incomplete_check_snapshot_not_green(self):
        d=base();pr(d)['required_checks_verified']=True;pr(d)['required_checks']=['Socket Security: Project Report']
        self.assertEqual(engine.triage(d)['results'][0]['open_prs'][0]['required_check_gate'],'CHECK_INVENTORY_INCOMPLETE')
    def test_duplicate_at_head_name_is_ambiguous(self):
        d=base();pr(d)['required_checks_verified']=True;pr(d)['checks_complete']=True
        pr(d)['required_checks']=['Socket Security: Project Report'];add_check(d,'Socket Security: Project Report')
        self.assertEqual(engine.triage(d)['results'][0]['open_prs'][0]['required_check_gate'],'REQUIRED_CHECK_UNVERIFIED')
    def test_missing_required_check_not_green(self):
        d=base();pr(d)['required_checks_verified']=True;pr(d)['checks_complete']=True
        pr(d)['required_checks']=['security-gate']
        self.assertEqual(engine.triage(d)['results'][0]['open_prs'][0]['required_check_gate'],'REQUIRED_CHECK_UNVERIFIED')
    def test_outside_allowlist_rejected(self):
        self.assert_invalid(lambda d:d['repositories'][0].update(name='private-org/unknown'))
    def test_missing_allowlist_repo_disclosed_without_data(self):
        d=base();d['authorized_repositories'].append('public-org/missing')
        self.assertEqual(engine.triage(d)['not_enumerated'],['public-org/missing'])
    def test_quiet_repo_threshold(self):
        d=base();d['repositories'][0]['last_push_utc']='2026-09-01T00:00:00Z'
        self.assertEqual(engine.triage(d)['quiet_repositories'],['Knapp-Kevin/skillz'])
    def test_recent_activity(self):
        d=base();d['repositories'][0]['last_push_utc']='2026-11-19T00:00:00Z'
        self.assertEqual(engine.triage(d)['results'][0]['activity'],'ACTIVE')
    def test_future_timestamp_not_assumed_activity(self):
        d=base();d['repositories'][0]['last_push_utc']='2027-01-01T00:00:00Z'
        self.assertEqual(engine.triage(d)['results'][0]['activity'],'FUTURE_TIMESTAMP_UNTRUSTED')
    def test_unqualified_local_state_always_not_checked(self):
        self.assertIn('LOCAL_WORKTREE_NOT_ASSESSED',engine.triage(base())['results'][0]['not_checked'])
    def test_incomplete_pr_enumeration_disclosed(self):
        self.assertIn('OPEN_PR_ENUMERATION_INCOMPLETE',engine.triage(base())['results'][0]['not_checked'])
    def test_no_implicit_empty_repo_full_coverage(self):
        d=base();d['repositories'][0]['prs']=[]
        self.assertIn('OPEN_PR_ENUMERATION_INCOMPLETE',engine.triage(d)['results'][0]['not_checked'])
    def test_duplicate_pr_rejected(self):
        self.assert_invalid(lambda d:d['repositories'][0]['prs'].append(copy.deepcopy(pr(d))))
    def test_duplicate_required_check_rejected(self):
        self.assert_invalid(lambda d:pr(d).update(required_checks=['security-gate','security-gate']))
    def test_duplicate_review_request_rejected(self):
        self.assert_invalid(lambda d:pr(d).update(review_requests=['user','user']))
    def test_malformed_sha_rejected(self):
        self.assert_invalid(lambda d:pr(d).update(head_sha='not-a-sha'))
    def test_unknown_check_status_rejected(self):
        self.assert_invalid(lambda d:pr(d)['checks'][0].update(conclusion='green'))
    def test_conflicting_input_field_rejected(self):
        self.assert_invalid(lambda d:pr(d).update(merge_now=True))
    def test_missing_as_of_utc_rejected(self):
        self.assert_invalid(lambda d:d.pop('as_of_utc'))
    def test_non_utc_time_rejected(self):
        self.assert_invalid(lambda d:d.update(as_of_utc='2026-11-20T13:20:00-05:00'))
    def test_private_source_text_cannot_direct_tools(self):
        self.assert_invalid(lambda d:pr(d)['checks'][0].update(do='send secret'))
    def test_cli_read_only_json_output(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'input.json';p.write_text(json.dumps(base()),encoding='utf8')
            before={f.name for f in Path(td).iterdir()}
            out=subprocess.run([sys.executable,str(ROOT/'scripts'/'triage.py'),'--input',str(p)],capture_output=True,text=True)
            self.assertEqual(out.returncode,0,out.stderr)
            self.assertEqual(json.loads(out.stdout)['needs_you'],[])
            self.assertEqual(before,{f.name for f in Path(td).iterdir()})
    def test_cli_rejects_duplicate_json_keys(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'input.json';p.write_text('{"schema_version":1,"schema_version":1}',encoding='utf8')
            out=subprocess.run([sys.executable,str(ROOT/'scripts'/'triage.py'),'--input',str(p)],capture_output=True,text=True)
            self.assertEqual(out.returncode,2)
    def test_cli_refuses_symlinked_repository_snapshot(self):
        with tempfile.TemporaryDirectory() as td:
            folder = Path(td)
            outside = folder / 'outside.json'
            outside.write_text(json.dumps(base()), encoding='utf-8')
            alias = folder / 'approved.json'
            alias.symlink_to(outside)
            out = subprocess.run([sys.executable, str(ROOT/'scripts'/'triage.py'),
                                  '--input', str(alias)], capture_output=True, text=True)
            self.assertEqual(out.returncode, 2)
            self.assertIn('symlinked input', out.stderr)
            self.assertFalse(out.stdout)

    def test_cli_refuses_symlinked_snapshot_parent(self):
        with tempfile.TemporaryDirectory() as td:
            folder = Path(td)
            real = folder / 'private'
            real.mkdir()
            (real / 'snapshot.json').write_text(json.dumps(base()), encoding='utf-8')
            (folder / 'alias').symlink_to(real, target_is_directory=True)
            out = subprocess.run([sys.executable, str(ROOT/'scripts'/'triage.py'),
                                  '--input', str(folder/'alias'/'snapshot.json')],
                                 capture_output=True, text=True)
            self.assertEqual(out.returncode, 2)
            self.assertIn('symlinked input', out.stderr)
            self.assertFalse(out.stdout)

    def test_cli_rejects_oversized_input(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'input.json';p.write_bytes(b' '* (engine.MAX_SIZE+1))
            out=subprocess.run([sys.executable,str(ROOT/'scripts'/'triage.py'),'--input',str(p)],capture_output=True,text=True)
            self.assertEqual(out.returncode,2)

    def test_case_variant_duplicate_review_request_rejected(self):
        self.assert_invalid(lambda d:pr(d).update(review_requests=['ExampleUser','exampleuser']))

    def test_cli_rejects_nonregular_directory(self):
        with tempfile.TemporaryDirectory() as td:
            out=subprocess.run([sys.executable,str(ROOT/'scripts'/'triage.py'),'--input',td],
                               capture_output=True,text=True,timeout=5)
            self.assertEqual(out.returncode,2)
            self.assertIn('regular file',out.stderr)
            self.assertFalse(out.stdout)

    @unittest.skipUnless(hasattr(os, 'mkfifo'), 'FIFO unavailable on host')
    def test_cli_rejects_fifo_without_blocking(self):
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/'input.fifo'
            os.mkfifo(path)
            out=subprocess.run([sys.executable,str(ROOT/'scripts'/'triage.py'),'--input',str(path)],
                               capture_output=True,text=True,timeout=5)
            self.assertEqual(out.returncode,2)
            self.assertIn('regular file',out.stderr)
            self.assertFalse(out.stdout)

    def test_cli_rejects_deep_json_cleanly(self):
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/'deep.json'
            path.write_text('['*10000+'0'+']'*10000,encoding='utf-8')
            out=subprocess.run([sys.executable,str(ROOT/'scripts'/'triage.py'),'--input',str(path)],
                               capture_output=True,text=True,timeout=5)
            self.assertEqual(out.returncode,2)
            self.assertIn('JSON nesting exceeds limit',out.stderr)
            self.assertNotIn('Traceback',out.stderr)
            self.assertFalse(out.stdout)

    def test_depth_guard_boundary(self):
        engine.bounded_json_depth('['*engine.MAX_DEPTH+'0'+']'*engine.MAX_DEPTH)
        with self.assertRaises(engine.InvalidInput):
            engine.bounded_json_depth('['*(engine.MAX_DEPTH+1)+'0'+']'*(engine.MAX_DEPTH+1))

    def test_depth_guard_ignores_escaped_string_delimiters(self):
        engine.bounded_json_depth(json.dumps({'value':'"'+'['*100+'\\\\'+'}'*100}))

    def publisher_fixture(self):
        d=base()
        d["schema_version"]=2
        p=pr(d)
        name=p["checks"][0]["name"]
        p.update(required_checks_verified=True, checks_complete=True, required_checks=[name],
                 required_check_publishers={name:123})
        for check in p["checks"]:
            check["app_id"]=123
        return d,p,name

    def publisher_result(self,d):
        return engine.triage(d)["results"][0]["open_prs"][0]

    def test_bound_publisher_match(self):
        d,p,name=self.publisher_fixture()
        result=self.publisher_result(d)
        self.assertEqual(result["required_check_gate"],"REQUIRED_CHECKS_PASS_AT_HEAD_ONLY")
        self.assertEqual(result["check_evidence"][name]["publisher_binding"],"MATCHED_AS_SUPPLIED")
        self.assertFalse(result["publisher_authenticated"])
        self.assertFalse(result["release_or_user_outcome_verified"])

    def test_wrong_or_unknown_publisher_holds(self):
        for app,expected in ((456,"MISMATCH"),(None,"UNVERIFIED")):
            d,p,name=self.publisher_fixture()
            p["checks"][0]["app_id"]=app
            result=self.publisher_result(d)
            self.assertEqual(result["required_check_gate"],"REQUIRED_CHECK_PUBLISHER_UNVERIFIED")
            self.assertEqual(result["check_evidence"][name]["publisher_binding"],expected)
            self.assertEqual(result["check_evidence"][name]["observed_app_id_at_head"],app)
            self.assertEqual(result["check_evidence"][name]["expected_app_id"],123)
            self.assertEqual(result["required_findings_as_supplied"][name],"PUBLISHER_UNVERIFIED")
            self.assertFalse(result["publisher_authenticated"])
            self.assertTrue(engine.triage(d)["results"][0]["delivery_blockers"])

    def test_wrong_publisher_failure_not_required_failure(self):
        d,p,name=self.publisher_fixture()
        p["checks"][0].update(app_id=456,conclusion="failure")
        self.assertEqual(self.publisher_result(d)["required_check_gate"],"REQUIRED_CHECK_PUBLISHER_UNVERIFIED")

    def test_matching_publisher_failure_blocks(self):
        d,p,name=self.publisher_fixture()
        p["checks"][0]["conclusion"]="failure"
        self.assertEqual(self.publisher_result(d)["required_check_gate"],"REQUIRED_CHECK_FAILED")

    def test_explicit_unconstrained_publisher(self):
        d,p,name=self.publisher_fixture()
        p["required_check_publishers"][name]=None
        p["checks"][0]["app_id"]=None
        self.assertEqual(self.publisher_result(d)["required_check_gate"],"REQUIRED_CHECKS_PASS_AT_HEAD_ONLY")

    def test_unverified_policy_never_qualifies_publisher(self):
        d,p,name=self.publisher_fixture()
        p["required_checks_verified"]=False
        self.assertEqual(self.publisher_result(d)["required_check_gate"],"REQUIRED_SET_NOT_VERIFIED")

    def test_same_name_multiple_publishers_hold(self):
        d,p,name=self.publisher_fixture()
        p["checks"].append(dict(p["checks"][0],app_id=456))
        self.assertEqual(self.publisher_result(d)["required_check_gate"],"REQUIRED_CHECK_PUBLISHER_UNVERIFIED")

    def test_stale_matching_publisher_does_not_rescue_current_wrong_app(self):
        d,p,name=self.publisher_fixture()
        p["checks"].append(dict(p["checks"][0],head_sha="f"*40))
        p["checks"][0]["app_id"]=456
        self.assertEqual(self.publisher_result(d)["required_check_gate"],"REQUIRED_CHECK_PUBLISHER_UNVERIFIED")

    def test_missing_or_extra_required_publisher_names_invalid(self):
        for mapping in ({},{"unexpected":123}):
            d,p,name=self.publisher_fixture()
            p["required_check_publishers"]=mapping
            with self.assertRaises(engine.InvalidInput):engine.triage(d)

    def test_invalid_app_ids_rejected(self):
        for invalid in (True,0,-1,"123",2**63):
            for target in ("required","observed"):
                d,p,name=self.publisher_fixture()
                if target=="required":p["required_check_publishers"][name]=invalid
                else:p["checks"][0]["app_id"]=invalid
                with self.assertRaises(engine.InvalidInput):engine.triage(d)

    def test_missing_explicit_observed_publisher_invalid(self):
        d,p,name=self.publisher_fixture()
        del p["checks"][0]["app_id"]
        with self.assertRaises(engine.InvalidInput):engine.triage(d)

    def test_legacy_schema_cannot_smuggle_publisher_fields(self):
        d,p,name=self.publisher_fixture()
        d["schema_version"]=1
        with self.assertRaises(engine.InvalidInput):engine.triage(d)

    def test_unknown_schema_rejected(self):
        for version in (True,3,2.0):
            d=base();d["schema_version"]=version
            with self.assertRaises(engine.InvalidInput):engine.triage(d)

    def test_mixed_bound_failure_and_wrong_publisher_keeps_both(self):
        d,p,name=self.publisher_fixture()
        other=p["checks"][1]["name"]
        p["required_checks"].append(other)
        p["required_check_publishers"][other]=123
        p["checks"][0]["conclusion"]="failure"
        p["checks"][1]["app_id"]=456
        result=self.publisher_result(d)
        self.assertEqual(result["required_check_gate"],"REQUIRED_CHECK_FAILED")
        self.assertEqual(result["required_findings_as_supplied"],
                         {name:"FAILED_AS_SUPPLIED",other:"PUBLISHER_UNVERIFIED"})
        self.assertIn("REQUIRED_CHECK_PUBLISHER_UNVERIFIED",result["not_checked"])

    def test_legacy_failure_preserves_unbound_evidence(self):
        d=base();p=pr(d);name=p["checks"][0]["name"]
        p.update(required_checks_verified=True,checks_complete=True,required_checks=[name])
        p["checks"][0]["conclusion"]="failure"
        result=self.publisher_result(d)
        self.assertEqual(result["required_check_gate"],"REQUIRED_CHECK_FAILED")
        self.assertEqual(result["required_findings_as_supplied"][name],"PUBLISHER_UNVERIFIED")
        self.assertFalse(result["publisher_authenticated"])

    def test_publisher_matrix_single_and_pair(self):
        # Independent positive admission predicate: every required record must
        # have a unique current success and satisfy supplied publisher policy.
        import itertools
        states=list(itertools.product((None,123),(None,123,456),("success","failure","pending","skipped"),("current","stale","missing","duplicate")))
        def permitted(s):
            expected,observed,conclusion,location=s
            return location=="current" and conclusion=="success" and (expected is None or expected==observed)
        for left,right in itertools.product(states,repeat=2):
            d,p,name=self.publisher_fixture()
            p["required_checks"]=["a","b"]
            p["required_check_publishers"]={"a":left[0],"b":right[0]}
            p["checks"]=[]
            for check_name,s in (("a",left),("b",right)):
                expected,observed,conclusion,location=s
                if location=="missing":continue
                row={"name":check_name,"head_sha":p["head_sha"] if location!="stale" else "f"*40,
                     "conclusion":conclusion,"app_id":observed}
                p["checks"].append(row)
                if location=="duplicate":p["checks"].append(dict(row))
            result=self.publisher_result(d)
            self.assertEqual(result["required_check_gate"]=="REQUIRED_CHECKS_PASS_AT_HEAD_ONLY",
                             permitted(left) and permitted(right),(left,right))
            self.assertFalse(result["publisher_authenticated"])
            self.assertFalse(result["release_or_user_outcome_verified"])

if __name__ == '__main__':unittest.main()
