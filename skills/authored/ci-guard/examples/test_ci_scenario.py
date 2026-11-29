"""Executable adversarial, offline normal-form CI architecture scenario tests."""
import copy
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
SPEC=importlib.util.spec_from_file_location('ci_scenario',ROOT/'scripts'/'ci_scenario.py')
sim=importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(sim)
FIXTURE=ROOT/'examples'/'ci-scenario-fixture.json'

def case():
    return json.loads(FIXTURE.read_text(encoding='utf-8'))

def result_for(result,design,scenario):
    return next(x for x in result['results'] if x['design']==design and x['scenario']==scenario)

def add_dispatch_chain(doc):
    """Expand each fictional graph with an explicit, source-bound dispatch hop."""
    for design in doc['designs']:
        source=next(j for j in design['jobs'] if j['id']=='forward')
        source['dispatch_target']='forward-relay'
        source['emitted_event']='dispatch'
        design['workflows'].append({
            'id':'forward-relay','events':['dispatch'],'paths':['**'],
            'trigger_from':'forward','token_semantics':'EXTERNAL_DISPATCH_DECLARED'})
        design['jobs'].insert(0,{
            'id':'forward-relay-job','workflow':'forward-relay','needs':[],
            'condition':'success','conformance_condition':'success',
            'conformance_needs':[],'routes':['full'],'eligible_events':['dispatch'],
            'role':'other','lane':'other','seconds':2,'matrix':['default'],
            'side_effect':'forward-relay-reconciled','effect_kind':'forward'})
        design['normative_side_effects']['push'].append('forward-relay-reconciled')
    next(s for s in doc['scenarios'] if s['id']=='postmerge-push'
         )['required_side_effects'].append('forward-relay-reconciled')

class ScenarioTests(unittest.TestCase):
    def run_doc(self,edit=None):
        d=case()
        if edit:edit(d)
        return sim.run(d)

    def test_two_designs_eleven_scenarios_twenty_two_expected_outcomes(self):
        r=self.run_doc()
        self.assertEqual(r['status'],'STRUCTURAL_PASS',r['issues'])
        self.assertEqual(len(r['results']),22)
        self.assertTrue(all(x['matches_expected'] for x in r['results']))
        self.assertEqual(len(case()['designs'][0]['workflows']),8)
        self.assertFalse(r['real_provider_semantics_authenticated'])
        self.assertFalse(r['host_execution_proven'])

    def test_selective_producer_dependency_shortens_estimated_critical_path(self):
        r=self.run_doc()
        blanket=result_for(r,'blanket-barrier','ready-full')
        split=result_for(r,'split-independent','ready-full')
        self.assertEqual(blanket['estimated_runner_seconds'],split['estimated_runner_seconds'])
        self.assertGreater(blanket['estimated_critical_path_seconds'],
                           split['estimated_critical_path_seconds'])
        self.assertEqual(blanket['scheduled_start_seconds']['independent-full'],1800)
        self.assertEqual(split['scheduled_start_seconds']['independent'],0)
        self.assertEqual(split['scheduled_start_seconds']['dependent'],1800)
        self.assertEqual(r['observed_runner_savings'],'NOT_MEASURED')
        self.assertFalse(r['automatic_best_design_selected'])

    def test_draft_event_does_not_allocate_verifier_runners(self):
        r=self.run_doc()
        for d in ('blanket-barrier','split-independent'):
            x=result_for(r,d,'draft-full')
            self.assertEqual(x['scheduled_jobs'],[])
            self.assertFalse(x['actual_qualifies'])

    def test_ready_on_same_source_revision_recomputes_proof(self):
        r=self.run_doc()
        for d in ('blanket-barrier','split-independent'):
            self.assertTrue(result_for(r,d,'ready-full')['actual_qualifies'])
            self.assertFalse(result_for(r,d,'draft-full')['actual_qualifies'])
            self.assertFalse(result_for(r,d,'stale-ready-receipt')['actual_qualifies'])

    def test_intentionally_skipped_producer_keeps_lightweight_checks(self):
        r=self.run_doc()
        for d in ('blanket-barrier','split-independent'):
            x=result_for(r,d,'ready-light')
            self.assertTrue(x['actual_qualifies'])
            self.assertEqual(x['statuses']['producer'],'skipped')
            self.assertEqual(x['statuses']['lint'],'success')
            self.assertEqual(x['statuses']['independent' if d=='split-independent' else 'independent-light'],'success')

    def test_producer_failure_holds_full_qualification(self):
        r=self.run_doc()
        for d in ('blanket-barrier','split-independent'):
            x=result_for(r,d,'producer-failed')
            self.assertFalse(x['actual_qualifies'])
            self.assertEqual(x['statuses']['dependent'],'skipped')
            self.assertTrue(any('MISSING_OR_FAILED_OBLIGATION:proof-' in k for k in x['issues']))

    def test_one_failed_matrix_shard_cannot_be_smoothed_into_success(self):
        r=self.run_doc()
        for d in ('blanket-barrier','split-independent'):
            x=result_for(r,d,'proof-shard-failed')
            self.assertEqual(x['shard_states']['dependent']['a'],'success')
            self.assertEqual(x['shard_states']['dependent']['b'],'failure')
            self.assertIn('proof-b/generic/default',x['missing'])
            self.assertFalse(x['actual_qualifies'])

    def test_indirect_export_attempt_in_independent_lane_is_failure(self):
        r=self.run_doc()
        for d in ('blanket-barrier','split-independent'):
            x=result_for(r,d,'independent-api-violation')
            self.assertFalse(x['actual_qualifies'])
            self.assertTrue(any('INDEPENDENT_ARTIFACT_EXPORT_ATTEMPT' in k for k in x['issues']))

    def test_remove_independent_lane_runtime_guard_fails_source_review(self):
        def edit(doc):
            for d in doc['designs']:
                for job in d['jobs']:
                    if job['lane']=='independent':job['runtime_guard']=False
        r=self.run_doc(edit)
        self.assertEqual(r['status'],'HOLD')
        self.assertTrue(any('INDEPENDENT_LANE_GUARD_ABSENT' in k for k in r['issues']))

    def test_producer_dependency_missing_is_detected_even_when_job_runs(self):
        def edit(doc):
            for d in doc['designs']:
                for j in d['jobs']:
                    if j['id']=='dependent':j['needs']=[];j['conformance_needs']=[]
        r=self.run_doc(edit)
        self.assertEqual(r['status'],'HOLD')
        self.assertTrue(any('EXPECTED_SCENARIO_MISMATCH' in k for k in r['issues']))
        self.assertTrue(any('ARTIFACT_PRODUCER_NOT_IN_NEEDS' in i
                            for x in r['results'] for i in x['issues']))

    def test_deliberately_wrong_guard_disagrees_with_source_oracle(self):
        def edit(doc):doc['designs'][1]['jobs'][0]['condition']='always'
        r=self.run_doc(edit)
        self.assertEqual(r['status'],'HOLD')
        self.assertTrue(any('VALIDATOR_DRIFT' in x for x in r['issues']))

    def test_oracle_deleted_without_reference_is_not_proof(self):
        def edit(doc):doc['inventory']['conformance_tests_checked']=False
        self.assertIn('INVENTORY_INCOMPLETE:conformance_tests_checked',
                      self.run_doc(edit)['issues'])

    def test_policy_or_source_inventory_incomplete_holds(self):
        def edit(doc):doc['inventory']['complete']=False;doc['inventory']['unresolved']=['subworkflow not read']
        self.assertIn('UNRESOLVED_PATH_OR_ORACLE',self.run_doc(edit)['issues'])

    def test_wrong_revision_policy_receipt_holds(self):
        def edit(doc):doc['scenarios'][0]['status_checks']['lint/generic/default']['revision']='b'*40
        r=self.run_doc(edit)
        self.assertTrue(any('EXPECTED_SCENARIO_MISMATCH' in i for i in r['issues']))

    def test_draft_green_only_context_never_qualifies(self):
        def edit(doc):doc['scenarios'][0]['status_checks']['lint/generic/default']['kind']='DRAFT_DEFERRED_NOT_QUALIFIED'
        r=self.run_doc(edit)
        self.assertEqual(r['status'],'HOLD')
        self.assertIn('DRAFT_OR_NONVERIFIER_STATUS_REUSED:lint/generic/default',
                      result_for(r,'split-independent','ready-full')['issues'])

    def test_missing_required_status_cannot_qualify(self):
        def edit(doc):doc['scenarios'][0]['status_checks'].pop('native/native/security')
        r=self.run_doc(edit)
        self.assertIn('REQUIRED_STATUS_ABSENT:native/native/security',
                      result_for(r,'split-independent','ready-full')['issues'])

    def test_skipped_failed_cancelled_protected_statuses_fail(self):
        for state in ('skipped','failure','cancelled'):
            with self.subTest(state=state):
                def edit(doc):doc['scenarios'][0]['status_checks']['security/generic/high']['conclusion']=state
                self.assertIn('REQUIRED_STATUS_UNQUALIFIED:security/generic/high',
                   result_for(self.run_doc(edit),'split-independent','ready-full')['issues'])

    def test_success_claim_for_failed_verifier_is_spoofed(self):
        r=self.run_doc()
        x=result_for(r,'split-independent','proof-shard-failed')
        self.assertIn('REQUIRED_STATUS_SPOOFED:proof-b/generic/default',x['issues'])

    def test_duplicate_same_obligation_is_not_false_assurance(self):
        def edit(doc):
            for d in doc['designs']:
                j=copy.deepcopy(next(x for x in d['jobs'] if x['id']=='lint'))
                j['id']='duplicate-lint';d['jobs'].append(j)
        r=self.run_doc(edit)
        self.assertEqual(r['status'],'HOLD')
        self.assertTrue(any('DUPLICATE_UNIQUE_OBLIGATION' in k
                            for x in r['results'] for k in x['issues']))

    def test_distinct_platform_and_trust_is_not_false_duplicate(self):
        def edit(doc):
            for d in doc['designs']:
                j=copy.deepcopy(next(x for x in d['jobs'] if x['id']=='lint'))
                j.update(id='other-platform-lint',platform='windows',trust='other')
                d['jobs'].append(j)
                d['normative_obligations']['full'].append('lint/windows/other')
                d['normative_obligations']['light'].append('lint/windows/other')
            for s in doc['scenarios']:
                s['required_obligations'].append('lint/windows/other')
                s['status_checks']['lint/windows/other']={
                    'revision':doc['source_revision'],
                    'conclusion':'success','kind':'EXECUTED_VERIFIER'}
        r=self.run_doc(edit)
        self.assertEqual(r['status'],'STRUCTURAL_PASS',r['issues'])
        self.assertFalse(any(x['duplicate'] for x in r['results']))

    def test_expected_failure_cannot_hide_normative_obligation_drift(self):
        doc=case()
        doc['scenarios']=[s for s in doc['scenarios'] if s['id']=='draft-full']
        doc['scenarios'][0]['required_obligations'].remove('native/native/security')
        result=sim.run(doc)
        self.assertTrue(all(x['matches_expected'] for x in result['results']))
        self.assertEqual(result['status'],'HOLD')
        self.assertTrue(any('NORMATIVE_OBLIGATIONS_DRIFT' in i for i in result['issues']))

    def test_expected_failure_cannot_hide_unmapped_normative_route(self):
        doc=case()
        doc['scenarios']=[s for s in doc['scenarios'] if s['id']=='draft-full']
        del doc['designs'][1]['normative_obligations']['full']
        result=sim.run(doc)
        self.assertTrue(all(x['matches_expected'] for x in result['results']))
        self.assertEqual(result['status'],'HOLD')
        self.assertTrue(any('NORMATIVE_ROUTE_NOT_MAPPED' in i for i in result['issues']))

    def test_matrix_expansion_unmapped_source_holds(self):
        def edit(doc):doc['designs'][0]['jobs'][2]['matrix_source']='unknown-plan'
        with self.assertRaisesRegex(sim.Invalid,'dynamic matrix source unmapped'):
            self.run_doc(edit)

    def test_matrix_source_revision_mismatch_refused(self):
        def edit(doc):doc['designs'][0]['jobs'][2]['matrix_source']='producer';doc['designs'][0]['jobs'][2]['matrix_revision']='b'*40
        with self.assertRaisesRegex(sim.Invalid,'revision stale'):
            self.run_doc(edit)

    def test_cross_workflow_needs_invalid_not_normalized_as_github_job_dependency(self):
        def edit(doc):
            for d in doc['designs']:
                x=next(j for j in d['jobs'] if j['id']=='lint')
                x['needs']=['producer'];x['conformance_needs']=['producer']
        with self.assertRaisesRegex(sim.Invalid,'cross-workflow needs'):
            self.run_doc(edit)

    def test_cycle_is_rejected_before_scheduling(self):
        def edit(doc):
            for d in doc['designs']:
                x=next(j for j in d['jobs'] if j['id']=='producer')
                x['needs']=['dependent'];x['conformance_needs']=['dependent']
        with self.assertRaisesRegex(sim.Invalid,'dependency cycle'):
            self.run_doc(edit)

    def test_unsupported_github_expression_holds(self):
        def edit(doc):doc['designs'][0]['jobs'][0]['condition']='github.event.pull_request.draft == false'
        with self.assertRaisesRegex(sim.Invalid,'unsupported job condition'):
            self.run_doc(edit)

    def test_unknown_github_trigger_token_rule_holds(self):
        def edit(doc):
            add_dispatch_chain(doc)
            doc['designs'][0]['workflows'][-1]['token_semantics']='GITHUB_TOKEN_PUSH'
        r=self.run_doc(edit)
        self.assertEqual(r['status'],'HOLD')
        self.assertTrue(any('UNSUPPORTED_TRIGGER_CHAIN' in i for i in r['issues']))
        self.assertNotIn('forward-relay-job',result_for(r,'blanket-barrier','postmerge-push')['scheduled_jobs'])

    def test_release_tag_and_forward_side_effect_cannot_qualify_proof(self):
        r=self.run_doc()
        for d in ('blanket-barrier','split-independent'):
            for scenario in ('release-without-gate','postmerge-push'):
                x=result_for(r,d,scenario)
                self.assertFalse(x['actual_qualifies'])
                self.assertTrue(x['missing'])

    def test_live_metrics_and_provider_authentication_explicitly_unknown(self):
        r=self.run_doc()
        self.assertEqual(r['observed_critical_path_delta'],'NOT_MEASURED')
        self.assertEqual(r['observed_runner_savings'],'NOT_MEASURED')
        self.assertFalse(r['real_provider_semantics_authenticated'])
        self.assertFalse(r['automatic_best_design_selected'])

    def test_changed_source_revision_holds(self):
        def edit(doc):doc['scenarios'][0]['source_revision']='b'*40
        self.assertIn('SCENARIO_REVISION_STALE:ready-full',self.run_doc(edit)['issues'])

    def test_manifest_must_pin_complete_inventory_and_at_least_two_designs(self):
        def edit(doc):doc['designs'].pop()
        with self.assertRaisesRegex(sim.Invalid,'two to four'):
            self.run_doc(edit)

    def test_unknown_forced_result_job_refused(self):
        def edit(doc):doc['scenarios'][0]['forced_outcomes']['fake-shard']='success'
        with self.assertRaisesRegex(sim.Invalid,'not in candidate union'):
            self.run_doc(edit)

    def test_duplicate_json_keys_refused(self):
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/'input.json';path.write_text('{"schema_version":1,"schema_version":1}')
            p=subprocess.run([sys.executable,str(ROOT/'scripts'/'ci_scenario.py'),
                             '--input',str(path)],capture_output=True,text=True)
            self.assertEqual(p.returncode,2)
            self.assertIn('duplicate JSON key',p.stderr)

    def test_cli_complete_offline_fixture_exit_and_no_writes(self):
        with tempfile.TemporaryDirectory() as td:
            src=Path(td)/'input.json';src.write_text(json.dumps(case()),encoding='utf8')
            before=set(Path(td).iterdir())
            p=subprocess.run([sys.executable,str(ROOT/'scripts'/'ci_scenario.py'),
                             '--input',str(src),'--require-pass'],capture_output=True,text=True)
            self.assertEqual(p.returncode,0,p.stderr)
            self.assertEqual(json.loads(p.stdout)['status'],'STRUCTURAL_PASS')
            self.assertEqual(before,set(Path(td).iterdir()))

    def test_cli_symlink_file_and_parent_refused(self):
        with tempfile.TemporaryDirectory() as td:
            folder=Path(td);real=folder/'actual';real.mkdir()
            original=real/'input.json';original.write_text(json.dumps(case()))
            alias=folder/'alias';alias.symlink_to(original)
            parent=folder/'linked';parent.symlink_to(real,target_is_directory=True)
            for path in (alias,parent/'input.json'):
                with self.subTest(path=path):
                    p=subprocess.run([sys.executable,str(ROOT/'scripts'/'ci_scenario.py'),
                                      '--input',str(path)],capture_output=True,text=True)
                    self.assertEqual(p.returncode,2)
                    self.assertIn('symlinked',p.stderr)

    def test_cli_oversized_manifest_refused(self):
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/'large.json';path.write_bytes(b' '*(sim.MAX_BYTES+1))
            p=subprocess.run([sys.executable,str(ROOT/'scripts'/'ci_scenario.py'),
                             '--input',str(path)],capture_output=True,text=True)
            self.assertEqual(p.returncode,2)
            self.assertIn('too large',p.stderr)

    def test_ambiguous_github_style_path_glob_requires_normalization(self):
        def edit(doc):
            for d in doc['designs']:
                d['workflows'][0]['paths']=['src/*']
        with self.assertRaisesRegex(sim.Invalid,'UNSUPPORTED_SEMANTICS'):
            self.run_doc(edit)

    def test_qualifying_job_cannot_run_before_prerequisite_verifiers(self):
        def edit(doc):
            for d in doc['designs']:
                gate=next(j for j in d['jobs'] if j['id']=='gate-full')
                gate['needs']=[]
                gate['conformance_needs']=[]
        r=self.run_doc(edit)
        self.assertEqual(r['status'],'HOLD')
        self.assertTrue(any('QUALIFICATION_GATE_MISSING_PREREQUISITES' in i
                            for x in r['results'] for i in x['issues']))


    def test_push_release_dispatch_effects_independent_of_pr_gate(self):
        result=self.run_doc()
        for design in ('blanket-barrier','split-independent'):
            for scenario,effect in (('postmerge-push','forward-port'),
                                    ('release-without-gate','tag-validation'),
                                    ('dispatch-regeneration','regenerate-assets')):
                with self.subTest(design=design,scenario=scenario):
                    row=result_for(result,design,scenario)
                    self.assertFalse(row['actual_qualifies'])
                    self.assertEqual(row['required_side_effects'],[effect])
                    self.assertEqual(row['executed_side_effects'][effect],['success'])
                    self.assertFalse(any('SIDE_EFFECT' in issue for issue in row['issues']))

    def test_missing_forward_effect_holds_even_when_gate_intentionally_false(self):
        def edit(doc):
            for design in doc['designs']:
                next(j for j in design['jobs'] if j['id']=='forward')['routes']=['light']
        result=self.run_doc(edit)
        self.assertEqual(result['status'],'HOLD')
        for design in ('blanket-barrier','split-independent'):
            self.assertIn('MISSING_OR_FAILED_SIDE_EFFECT:forward-port',
                          result_for(result,design,'postmerge-push')['issues'])

    def test_duplicate_tag_effect_is_not_extra_assurance(self):
        def edit(doc):
            for design in doc['designs']:
                duplicate=copy.deepcopy(next(j for j in design['jobs'] if j['id']=='tag'))
                duplicate['id']='tag-copy'
                design['jobs'].append(duplicate)
        result=self.run_doc(edit)
        self.assertEqual(result['status'],'HOLD')
        self.assertIn('DUPLICATE_SIDE_EFFECT:tag-validation',
                      result_for(result,'split-independent','release-without-gate')['issues'])

    def test_unexpected_effect_requires_policy_approval(self):
        def edit(doc):
            for design in doc['designs']:
                next(j for j in design['jobs'] if j['id']=='forward')['side_effect']='unexpected-forward'
        result=self.run_doc(edit)
        self.assertEqual(result['status'],'HOLD')
        row=result_for(result,'split-independent','postmerge-push')
        self.assertIn('UNEXPECTED_SIDE_EFFECT:unexpected-forward',row['issues'])
        self.assertIn('MISSING_OR_FAILED_SIDE_EFFECT:forward-port',row['issues'])

    def test_failed_effect_does_not_count_as_done(self):
        def edit(doc):
            next(s for s in doc['scenarios'] if s['id']=='release-without-gate')['forced_outcomes']['tag']='failure'
        result=self.run_doc(edit)
        self.assertEqual(result['status'],'HOLD')
        self.assertIn('MISSING_OR_FAILED_SIDE_EFFECT:tag-validation',
                      result_for(result,'split-independent','release-without-gate')['issues'])

    def test_normative_effects_cannot_be_edited_away_with_candidate(self):
        def edit(doc):
            for design in doc['designs']:design['normative_side_effects']['push']=[]
        result=self.run_doc(edit)
        self.assertEqual(result['status'],'HOLD')
        self.assertIn('NORMATIVE_SIDE_EFFECTS_DRIFT',
                      result_for(result,'split-independent','postmerge-push')['issues'])

    def test_missing_scenario_side_effect_inventory_is_invalid(self):
        def edit(doc):doc['scenarios'][0].pop('required_side_effects')
        with self.assertRaisesRegex(sim.Invalid,'missing required fields'):
            self.run_doc(edit)

    def test_other_job_requires_explicit_effect_kind(self):
        def edit(doc):
            for design in doc['designs']:
                next(j for j in design['jobs'] if j['id']=='forward').pop('effect_kind')
        with self.assertRaisesRegex(sim.Invalid,'explicit effect_kind'):
            self.run_doc(edit)


    def test_declared_event_chain_runs_only_after_successful_emitter(self):
        result=self.run_doc(add_dispatch_chain)
        self.assertEqual(result['status'],'STRUCTURAL_PASS',result['issues'])
        for design in ('blanket-barrier','split-independent'):
            x=result_for(result,design,'postmerge-push')
            self.assertEqual(x['statuses']['forward'],'success')
            self.assertEqual(x['statuses']['forward-relay-job'],'success')
            self.assertIn('forward-relay',x['activated_workflows'])
            self.assertEqual(x['scheduled_start_seconds']['forward-relay-job'],4)
            self.assertEqual(x['modeled_dispatch_edges'],[
                {'from_job':'forward','to_workflow':'forward-relay',
                 'event':'dispatch','provider_authenticated':False}])
            self.assertEqual(x['executed_side_effects']['forward-relay-reconciled'],['success'])
        self.assertFalse(result['event_chains_provider_authenticated'])

    def test_failed_emitter_does_not_allocate_downstream_runner(self):
        def edit(doc):
            add_dispatch_chain(doc)
            next(s for s in doc['scenarios'] if s['id']=='postmerge-push')['forced_outcomes']['forward']='failure'
        result=self.run_doc(edit)
        self.assertEqual(result['status'],'HOLD')
        x=result_for(result,'split-independent','postmerge-push')
        self.assertEqual(x['statuses']['forward-relay-job'],'skipped')
        self.assertNotIn('forward-relay-job',x['scheduled_jobs'])
        self.assertNotIn('forward-relay',x['activated_workflows'])
        self.assertIn('MISSING_OR_FAILED_SIDE_EFFECT:forward-relay-reconciled',x['issues'])

    def test_direct_dispatch_does_not_forge_an_emitted_workflow(self):
        result=self.run_doc(add_dispatch_chain)
        for design in ('blanket-barrier','split-independent'):
            x=result_for(result,design,'dispatch-regeneration')
            self.assertEqual(x['statuses']['forward'],'skipped')
            self.assertEqual(x['statuses']['forward-relay-job'],'skipped')
            self.assertNotIn('forward-relay',x['activated_workflows'])
            self.assertEqual(x['statuses']['regenerate'],'success')

    def test_missing_dispatch_target_refused(self):
        def edit(doc):
            add_dispatch_chain(doc)
            next(j for j in doc['designs'][0]['jobs'] if j['id']=='forward').pop('dispatch_target')
        with self.assertRaisesRegex(sim.Invalid,'explicit dispatch'):
            self.run_doc(edit)

    def test_orphaned_dispatch_target_refused(self):
        def edit(doc):
            add_dispatch_chain(doc)
            # Preserve the receiver and its job; orphan only the event edge.
            receiver=doc['designs'][0]['workflows'][-1]
            receiver.pop('trigger_from')
            receiver.pop('token_semantics')
        with self.assertRaisesRegex(sim.Invalid,'unmapped or contradictory dispatch target'):
            self.run_doc(edit)

    def test_bad_emitter_identity_refused(self):
        def edit(doc):
            add_dispatch_chain(doc)
            doc['designs'][0]['workflows'][-1]['trigger_from']='not-a-job'
        with self.assertRaisesRegex(sim.Invalid,'unmapped event emitter'):
            self.run_doc(edit)

    def test_cross_workflow_needs_remains_forbidden_with_dispatch_edge(self):
        def edit(doc):
            add_dispatch_chain(doc)
            j=next(j for j in doc['designs'][0]['jobs'] if j['id']=='forward-relay-job')
            j['needs']=['forward'];j['conformance_needs']=['forward']
        with self.assertRaisesRegex(sim.Invalid,'cross-workflow needs'):
            self.run_doc(edit)

    def test_emitter_must_be_non_verifier_job(self):
        def edit(doc):
            add_dispatch_chain(doc)
            next(j for j in doc['designs'][0]['jobs'] if j['id']=='forward')['role']='verify'
        with self.assertRaises(sim.Invalid):
            self.run_doc(edit)

    def test_predecessor_cancellation_does_not_trigger_dispatch(self):
        def edit(doc):
            add_dispatch_chain(doc)
            next(s for s in doc['scenarios'] if s['id']=='postmerge-push')['forced_outcomes']['forward']='cancelled'
        result=self.run_doc(edit)
        self.assertEqual(result['status'],'HOLD')
        x=result_for(result,'split-independent','postmerge-push')
        self.assertEqual(x['statuses']['forward-relay-job'],'skipped')
        self.assertNotIn('forward-relay-job',x['scheduled_jobs'])

    def test_normalized_dispatch_requires_explicit_supported_event(self):
        def edit(doc):
            add_dispatch_chain(doc)
            doc['designs'][0]['workflows'][-1]['events']=['push','dispatch']
        with self.assertRaisesRegex(sim.Invalid,'only supports dispatch'):
            self.run_doc(edit)

class NativePartitionTests(unittest.TestCase):
    def fixture(self, receipts=True):
        rev="a"*40
        def item(target,kind="test",name="shared",platform="windows",occurrence=1):
            return dict(platform=platform,target=target,kind=kind,test=name,occurrence=occurrence)
        a=item("crate-a"); b=item("crate-b"); d=item("crate-a","doctest","doc"); r=item("crate-a",occurrence=2)
        lanes=[dict(id="first",platform="windows",items=[a,r]),
               dict(id="second",platform="windows",items=[b,d])]
        rows=[dict(lane=l["id"],source_revision=rev,run_id=10,attempt=1,job_id=i+20,
                   artifact_path="native/"+l["id"]+".json",conclusion="success",
                   test_exit_code=0,monitor_status="ok",items=copy.deepcopy(l["items"]))
              for i,l in enumerate(lanes)]
        return dict(schema_version=1,source_revision=rev,inventory=copy.deepcopy([a,b,d,r]),
                    lanes=lanes,run=dict(run_id=10,attempt=1) if receipts else None,
                    receipts=rows if receipts else None)

    def test_exact_roster_and_repeated_names_across_targets(self):
        result=sim.native_partition(self.fixture())
        self.assertEqual(result["status"],"NATIVE_RECEIPTS_RECONCILED_AS_SUPPLIED")
        self.assertEqual(result["expected_test_instances"],4)
        self.assertFalse(result["host_execution_proven"])
        self.assertFalse(result["qualification_authorized"])
        self.assertFalse(result["artifact_bytes_verified"])

    def test_plan_only_is_distinct_from_receipts(self):
        result=sim.native_partition(self.fixture(False))
        self.assertEqual(result["status"],"NATIVE_PLAN_COVERAGE_MATCHED")
        self.assertFalse(result["receipts_supplied"])

    def test_same_total_wrong_lane_swap(self):
        data=self.fixture()
        a,b=data["receipts"]
        a["items"][0],b["items"][0]=b["items"][0],a["items"][0]
        result=sim.native_partition(data)
        self.assertEqual(result["status"],"HOLD")
        self.assertIn("LANE_MEMBERSHIP_MISMATCH:first",result["issues"])
        self.assertIn("LANE_MEMBERSHIP_MISMATCH:second",result["issues"])

    def test_missing_doctest_even_when_other_tests_pass(self):
        data=self.fixture()
        data["lanes"][1]["items"].pop()
        data["receipts"][1]["items"].pop()
        self.assertIn("MISSING_ASSIGNMENT",sim.native_partition(data)["issues"])

    def test_duplicate_assignment_and_foreign_inventory(self):
        data=self.fixture()
        data["lanes"][1]["items"][0]=copy.deepcopy(data["lanes"][0]["items"][0])
        self.assertIn("DUPLICATE_ASSIGNMENT:second",sim.native_partition(data)["issues"])
        data=self.fixture()
        data["lanes"][0]["items"][0]["target"]="foreign"
        self.assertIn("FOREIGN_ASSIGNMENT:first",sim.native_partition(data)["issues"])

    def test_wrong_platform(self):
        data=self.fixture()
        data["lanes"][0]["platform"]="linux"
        self.assertIn("PLATFORM_MISMATCH:first",sim.native_partition(data)["issues"])

    def test_missing_duplicate_foreign_receipts(self):
        for edit,marker in (
            (lambda d:d["receipts"].pop(),"MISSING_LANE_RECEIPT"),
            (lambda d:d["receipts"].append(copy.deepcopy(d["receipts"][0])),"DUPLICATE_LANE_RECEIPT:first"),
            (lambda d:d["receipts"][0].update(lane="producer"),"FOREIGN_LANE_RECEIPT:producer"),
            (lambda d:d["receipts"][1].update(job_id=d["receipts"][0]["job_id"]),"DUPLICATE_JOB_RECEIPT")):
            with self.subTest(marker=marker):
                data=self.fixture();edit(data)
                self.assertIn(marker,sim.native_partition(data)["issues"])

    def test_source_run_attempt_mismatch(self):
        for edit in ({"source_revision":"b"*40},{"run_id":11},{"attempt":2}):
            with self.subTest(edit=edit):
                data=self.fixture();data["receipts"][0].update(edit)
                self.assertIn("STALE_OR_FOREIGN_RECEIPT:first",sim.native_partition(data)["issues"])

    def test_invalid_attempt_and_identity_types(self):
        for value in (0,-1,True,1.0,"1"):
            with self.subTest(value=value):
                data=self.fixture();data["receipts"][0]["attempt"]=value
                with self.assertRaises(sim.Invalid):sim.native_partition(data)

    def test_failed_test_cannot_be_masked_by_monitor(self):
        data=self.fixture();data["receipts"][0]["test_exit_code"]=1
        self.assertIn("TEST_NOT_SUCCESSFUL:first",sim.native_partition(data)["issues"])
        data=self.fixture();data["receipts"][0]["monitor_status"]="failed"
        self.assertEqual(sim.native_partition(data)["status"],"NATIVE_RECEIPTS_RECONCILED_AS_SUPPLIED")
        for state in ("failure","cancelled","skipped","timed_out"):
            data=self.fixture();data["receipts"][0]["conclusion"]=state
            self.assertIn("TEST_NOT_SUCCESSFUL:first",sim.native_partition(data)["issues"])

    def test_extra_artifact_path_and_duplicate_test(self):
        data=self.fixture();data["receipts"][0]["artifact_path"]="../native/first.json"
        self.assertIn("UNEXPECTED_ARTIFACT_PATH:first",sim.native_partition(data)["issues"])
        data=self.fixture();data["receipts"][0]["items"].append(copy.deepcopy(data["receipts"][0]["items"][0]))
        with self.assertRaises(sim.Invalid):sim.native_partition(data)

    def test_cli_malformed_and_hold(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"input.json"
            cmd=[sys.executable,str(ROOT/"scripts"/"ci_scenario.py"),"--native-partition",str(path),"--require-pass"]
            path.write_text(json.dumps(self.fixture(False)),encoding="utf8")
            self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,0)
            data=self.fixture();data["receipts"].pop()
            path.write_text(json.dumps(data),encoding="utf8")
            r=subprocess.run(cmd,capture_output=True,text=True)
            self.assertEqual(r.returncode,3)
            self.assertEqual(json.loads(r.stdout)["status"],"HOLD")
            path.write_text("{broken",encoding="utf8")
            r=subprocess.run(cmd,capture_output=True,text=True)
            self.assertEqual(r.returncode,2)
            self.assertFalse(r.stdout)


class NativeEvidenceTests(unittest.TestCase):
    def fixture(self):
        return NativePartitionTests().fixture()

    def inventory(self):
        d=self.fixture()
        rows={}
        for x in d["inventory"]:
            key=(x["platform"],x["target"],x["kind"])
            rows.setdefault(key,[]).append(x["test"])
        rows[("windows","empty","doctest")]=[]
        targets=[dict(platform=k[0],target=k[1],kind=k[2]) for k in rows]
        return dict(schema_version=1,source_revision=d["source_revision"],
                    roster_origin="workspace-roster",enumerator_origin="independent-listing",
                    planner_origin="lane-plan",targets=targets,
                    listings=[dict(**r,source_revision=d["source_revision"],exit_code=0,
                                   complete=True,count=len(v),names=v) for r,v in zip(targets,rows.values())])

    def resources(self):
        d=self.fixture()
        return dict(schema_version=1,source_revision=d["source_revision"],run_id=10,attempt=1,
                    domains=[dict(id="runner",clock="clock",slots=4,memory_mib=100)],
                    requirements=[dict(lane="first",domain="runner",exclusive_keys=["cache"]),
                                  dict(lane="second",domain="runner",exclusive_keys=["cache"])],
                    observations=[dict(lane=r["lane"],job_id=r["job_id"],domain="runner",clock="clock",
                                       process="proc-"+r["lane"],start_ms=i*10,end_ms=(i+1)*10,
                                       slots=2,memory_mib=50,guard_scope="domain",exclusive_keys=["cache"])
                                  for i,r in enumerate(d["receipts"])])

    def test_independent_listing_preserves_repeated_names_and_empty_target(self):
        result=sim.native_inventory(self.fixture(),self.inventory())
        self.assertEqual(result["status"],"NATIVE_INVENTORY_RECONCILED_AS_SUPPLIED")
        self.assertEqual(result["enumerated_test_instances"],4)
        self.assertEqual(result["target_count"],4)
        self.assertFalse(result["independence_authenticated"])

    def test_missing_empty_target_and_stale_or_failed_listing_hold(self):
        for edit,issue in (
            (lambda e:e["listings"].pop(),"MISSING_TARGET_LISTING"),
            (lambda e:e["listings"][0].update(source_revision="b"*40),"STALE_TARGET_LISTING"),
            (lambda e:e["listings"][0].update(exit_code=1),"ENUMERATION_INCOMPLETE"),
            (lambda e:e["listings"][0].update(complete=False),"ENUMERATION_INCOMPLETE"),
            (lambda e:e["listings"][0].update(count=0),"ENUMERATION_COUNT_MISMATCH")):
            with self.subTest(issue=issue):
                e=self.inventory();edit(e)
                self.assertIn(issue,sim.native_inventory(self.fixture(),e)["issues"])

    def test_same_count_wrong_test_and_doctest_missing_hold(self):
        e=self.inventory();e["listings"][0]["names"][0]="wrong"
        self.assertIn("DERIVED_INVENTORY_MISMATCH",sim.native_inventory(self.fixture(),e)["issues"])
        e=self.inventory()
        x=next(r for r in e["listings"] if r["kind"]=="doctest" and r["count"])
        x.update(names=[],count=0)
        self.assertIn("DERIVED_INVENTORY_MISMATCH",sim.native_inventory(self.fixture(),e)["issues"])

    def test_duplicate_targets_or_same_declared_origin_refused(self):
        e=self.inventory();e["targets"].append(copy.deepcopy(e["targets"][0]))
        with self.assertRaises(sim.Invalid):sim.native_inventory(self.fixture(),e)
        e=self.inventory();e["enumerator_origin"]=e["planner_origin"]
        with self.assertRaises(sim.Invalid):sim.native_inventory(self.fixture(),e)

    def test_resource_sequential_boundary_passes_only_as_supplied(self):
        result=sim.native_resources(self.fixture(),self.resources())
        self.assertEqual(result["status"],"NATIVE_RESOURCE_RESERVATIONS_RECONCILED_AS_SUPPLIED")
        self.assertFalse(result["actual_resource_isolation_verified"])
        self.assertFalse(result["measured_memory_or_cpu_pressure"])

    def test_process_local_guard_cannot_claim_domain_isolation(self):
        e=self.resources();e["observations"][0]["guard_scope"]="process"
        self.assertIn("CROSS_PROCESS_GUARD_UNPROVEN:first",sim.native_resources(self.fixture(),e)["issues"])

    def test_concurrent_exclusive_collision_and_capacity_pressure(self):
        e=self.resources();e["observations"][1].update(start_ms=5,end_ms=15,slots=3,memory_mib=60)
        result=sim.native_resources(self.fixture(),e)
        for issue in ("RESOURCE_EXCLUSIVE_OVERLAP:runner","RESOURCE_SLOT_OVERCOMMIT:runner",
                      "RESOURCE_MEMORY_OVERCOMMIT:runner"):
            self.assertIn(issue,result["issues"])

    def test_wrong_clock_job_and_missing_observation_hold(self):
        for edit,issue in (
            (lambda e:e["observations"][0].update(clock="other"),"RESOURCE_CLOCK_MISMATCH:first"),
            (lambda e:e["observations"][0].update(job_id=999),"RESOURCE_JOB_MISMATCH:first"),
            (lambda e:e["observations"].pop(),"RESOURCE_OBSERVATION_COVERAGE_MISMATCH"),
            (lambda e:e["observations"][0].update(exclusive_keys=[]),"RESOURCE_REQUIREMENT_MISMATCH:first")):
            with self.subTest(issue=issue):
                e=self.resources();edit(e)
                self.assertIn(issue,sim.native_resources(self.fixture(),e)["issues"])

    def test_stale_resource_attempt_and_plan_only_refused(self):
        e=self.resources();e["attempt"]=2
        with self.assertRaises(sim.Invalid):sim.native_resources(self.fixture(),e)
        with self.assertRaises(sim.Invalid):
            sim.native_resources(NativePartitionTests().fixture(False),self.resources())

    def test_cli_separate_digest_bound_inventory_and_resource_hold(self):
        import hashlib
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); p=root/"partition.json"; i=root/"inventory.json"; r=root/"resources.json"
            p.write_text(json.dumps(self.fixture()),encoding="utf8")
            i.write_text(json.dumps(self.inventory()),encoding="utf8")
            e=self.resources();e["observations"][0]["guard_scope"]="process"
            r.write_text(json.dumps(e),encoding="utf8")
            cmd=[sys.executable,str(ROOT/"scripts"/"ci_scenario.py"),"--native-partition",str(p),
                 "--inventory-evidence",str(i),"--inventory-sha256",hashlib.sha256(i.read_bytes()).hexdigest(),
                 "--resource-evidence",str(r),"--resource-sha256",hashlib.sha256(r.read_bytes()).hexdigest(),
                 "--require-pass"]
            run=subprocess.run(cmd,capture_output=True,text=True)
            self.assertEqual(run.returncode,3,run.stderr)
            result=json.loads(run.stdout)
            self.assertEqual(result["partition_status"],"NATIVE_RECEIPTS_RECONCILED_AS_SUPPLIED")
            self.assertEqual(result["inventory_evidence"]["status"],"NATIVE_INVENTORY_RECONCILED_AS_SUPPLIED")
            self.assertEqual(result["resource_evidence"]["status"],"HOLD")
            i.write_text("{}",encoding="utf8")
            run=subprocess.run(cmd,capture_output=True,text=True)
            self.assertEqual(run.returncode,2)
            self.assertFalse(run.stdout)


class LaneHealthTests(unittest.TestCase):
    def fixture(self):
        e=dict(lane="linux",run_id=1,attempt=1,job_id=1,source_revision="a"*40,comparison_sha256="b"*64)
        o=dict(e,outcome="success",duration_ms=80,min_available_memory_bytes=100,peak_swap_bytes=0,
               telemetry_complete=True,phases=[dict(id="compile",basis="inferred",method="completion-interval",
                                                    duration_ms=50,evidence_sha256="c"*64)])
        return dict(schema_version=1,policy_origin="owner-policy",policies=[
            dict(lane="linux",comparison_sha256="b"*64,timeout_ms=100,timeout_warning_bps=8000,
                 min_available_memory_bytes=50,max_swap_bytes=10)],expected=[e],observations=[o])

    def test_single_warning_profiles_not_reopens(self):
        r=sim.lane_health(self.fixture())
        self.assertEqual(r["status"],"LANE_HEALTH_RECONCILED_AS_SUPPLIED")
        self.assertEqual(r["observations"][0]["next_action"],"profile the dominant case")
        self.assertFalse(r["lanes"][0]["reopen_recommended"])

    def test_two_distinct_comparable_runs_reopen(self):
        d=self.fixture()
        d["expected"].append(dict(d["expected"][0],run_id=2,job_id=2))
        d["observations"].append(dict(d["observations"][0],run_id=2,job_id=2))
        r=sim.lane_health(d)
        self.assertEqual(r["status"],"HOLD")
        self.assertIn("two-comparable-warning-runs",r["lanes"][0]["reasons"])
        d["expected"][1]["run_id"]=1;d["expected"][1]["attempt"]=2
        d["observations"][1]["run_id"]=1;d["observations"][1]["attempt"]=2
        self.assertFalse(sim.lane_health(d)["lanes"][0]["reopen_recommended"])

    def test_correctness_timeout_oom_reopen_even_missing_telemetry(self):
        for outcome in ("correctness-failure","timeout","oom"):
            d=self.fixture();d["observations"][0].update(outcome=outcome,telemetry_complete=False,duration_ms=None)
            r=sim.lane_health(d)
            self.assertTrue(r["lanes"][0]["reopen_recommended"])
            self.assertIn("LANE_TELEMETRY_INCOMPLETE:linux",r["issues"])

    def test_memory_and_swap_boundary_warnings(self):
        d=self.fixture();d["observations"][0].update(duration_ms=79,min_available_memory_bytes=50,peak_swap_bytes=10)
        self.assertEqual(sim.lane_health(d)["observations"][0]["warnings"],["memory-warning","swap-warning"])

    def test_incomparable_or_missing_coverage_holds(self):
        d=self.fixture();d["expected"][0]["comparison_sha256"]="d"*64
        d["observations"][0]["comparison_sha256"]="d"*64
        r=sim.lane_health(d)
        self.assertIn("LANE_COMPARABILITY_UNESTABLISHED:linux",r["issues"])
        self.assertEqual(r["lanes"][0]["warning_run_count"],0)
        d=self.fixture();d["observations"]=[]
        self.assertIn("LANE_OBSERVATION_COVERAGE_MISMATCH",sim.lane_health(d)["issues"])

    def test_inferred_phase_never_relabelled_direct(self):
        d=self.fixture()
        self.assertEqual(sim.lane_health(d)["observations"][0]["phases"][0]["basis"],"inferred")
        d["observations"][0]["phases"][0]["basis"]="measured"
        with self.assertRaisesRegex(sim.Invalid,"contradicts"):sim.lane_health(d)

    def test_pinned_cli_and_reopen(self):
        import hashlib
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"health.json";d=self.fixture();d["observations"][0]["outcome"]="oom"
            p.write_text(json.dumps(d),encoding="utf8")
            cmd=[sys.executable,str(ROOT/"scripts"/"ci_scenario.py"),"--lane-health",str(p),
                 "--health-sha256",hashlib.sha256(p.read_bytes()).hexdigest(),"--require-pass"]
            run=subprocess.run(cmd,capture_output=True,text=True)
            self.assertEqual(run.returncode,3,run.stderr)
            self.assertTrue(json.loads(run.stdout)["lanes"][0]["reopen_recommended"])
            p.write_bytes(p.read_bytes()+b" ")
            run=subprocess.run(cmd,capture_output=True,text=True)
            self.assertEqual(run.returncode,2)
            self.assertFalse(run.stdout)


if __name__=='__main__':unittest.main()
