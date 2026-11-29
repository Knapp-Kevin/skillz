"""Synthetic matched trace tests. No provider or consumer data."""
import copy
import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location('matched', Path(__file__).resolve().parents[1]/'scripts'/'ci_matched_strategy.py')
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


def member(name, failed=False, urgent=False):
    return dict(id=name, gate_seconds=100, extra_seconds=10, repair_gate_seconds=100 if failed else 0, post_seconds=20, failed=failed, urgent=urgent)


def group(*names, composite=None, extra=0, wait=0):
    return dict(members=list(names), admitted=True, composite_seconds=composite, extra_seconds=extra, waits_seconds={x:wait for x in names})


def case(failed=False):
    return dict(schema_version=1, revision='a'*40, scenarios=[dict(id='s', members=[member('a',failed),member('b')])], strategies=[dict(id='direct',kind='direct',traces=[dict(scenario='s',groups=[group('a'),group('b')])]),dict(id='batch',kind='batch',traces=[dict(scenario='s',groups=[group('a','b',composite=120,extra=10,wait=60)])])])


class MatchedTests(unittest.TestCase):
    def test_identical_strategy_exact_zero(self):
        for failed in (False,True):
            r=m.evaluate(case(failed))['strategies'][0]
            self.assertEqual(r['delta_seconds'],0)
            self.assertEqual(r['fraction_traces_lower_compute'],0)

    def test_successful_batch(self):
        r=m.evaluate(case())['strategies'][1]
        self.assertEqual(r['baseline_seconds'],260)
        self.assertEqual(r['modeled_seconds'],170)
        self.assertEqual(r['delta_seconds'],-90)
        self.assertEqual(r['mean_member_wait_seconds'],60)

    def test_failed_batch_pays_full_split_and_repair(self):
        r=m.evaluate(case(True))['strategies'][1]
        self.assertEqual(r['baseline_seconds'],360)
        self.assertEqual(r['modeled_seconds'],490)
        self.assertEqual(r['delta_seconds'],130)

    def test_correlated_outcomes_same_trace(self):
        d=case(True);d['scenarios'][0]['members'][1]=member('b',True)
        r=m.evaluate(d)['strategies'][1]
        self.assertEqual(r['delta_seconds'],130)
        self.assertEqual(r['baseline_seconds'],460)

    def test_speculative_extra_is_explicit_not_predicted(self):
        d=case();d['strategies'][1].update(kind='speculative',traces=[dict(scenario='s',groups=[group('a'),group('b',extra=40)])])
        r=m.evaluate(d)['strategies'][1]
        self.assertEqual(r['delta_seconds'],40)

    def test_urgent_bypass_and_all_member_waits(self):
        d=case();d['scenarios'][0]['members'][0]['urgent']=True
        with self.assertRaisesRegex(m.Hold,'urgent'):m.evaluate(d)
        d['strategies'][1]['traces'][0]['groups']=[group('a'),group('b',wait=60)]
        r=m.evaluate(d)['strategies'][1]
        self.assertEqual(r['mean_member_wait_seconds'],30)
        self.assertEqual(r['delta_seconds'],0)

    def test_missing_trace_refused(self):
        d=case();d['scenarios'].append(dict(id='t',members=[member('a')]))
        with self.assertRaisesRegex(m.Hold,'incomplete matched'):m.evaluate(d)

    def test_missing_duplicate_foreign_members(self):
        for groups in ([group('a')],[group('a'),group('a')],[group('a'),group('z')]):
            d=case();d['strategies'][1]['traces'][0]['groups']=groups
            with self.subTest(groups=groups),self.assertRaises(m.Hold):m.evaluate(d)

    def test_unadmitted_batch_refused(self):
        d=case();d['strategies'][1]['traces'][0]['groups'][0]['admitted']=False
        with self.assertRaisesRegex(m.Hold,'admission'):m.evaluate(d)

    def test_bad_cost_and_repair_refused(self):
        for v in (-1,True,1.1):
            d=case();d['scenarios'][0]['members'][0]['gate_seconds']=v
            with self.subTest(v=v),self.assertRaises(m.Hold):m.evaluate(d)
        d=case(True);d['scenarios'][0]['members'][0]['repair_gate_seconds']=0
        with self.assertRaisesRegex(m.Hold,'repair'):m.evaluate(d)

    def test_no_qualification_or_observed_claim(self):
        r=m.evaluate(case())
        self.assertFalse(r['qualification_authorized'])
        self.assertFalse(r['provider_semantics_verified'])
        self.assertIsNone(r['observed_savings'])

    def test_incomplete_wait_and_direct_identity_refused(self):
        d=case();del d['strategies'][1]['traces'][0]['groups'][0]['waits_seconds']['a']
        with self.assertRaisesRegex(m.Hold,'waits'):m.evaluate(d)
        d=case();d['strategies'][0]['traces'][0]['groups'][0]['extra_seconds']=1
        with self.assertRaisesRegex(m.Hold,'direct identity'):m.evaluate(d)

    def test_two_shared_traces_not_independent_random_draws(self):
        d=case();e=case(True)
        e['scenarios'][0]['id']='t';d['scenarios']+=e['scenarios']
        for a,b in zip(d['strategies'],e['strategies']):
            b['traces'][0]['scenario']='t';a['traces']+=b['traces']
        r=m.evaluate(d)['strategies'][1]
        self.assertEqual(r['delta_seconds'],40)
        self.assertEqual(r['fraction_traces_lower_compute'],.5)

    def test_duplicate_json_refused(self):
        with self.assertRaisesRegex(m.Hold,'duplicate JSON'):m.unique([('x',1),('x',2)])


def capacity_case(failed=False, slots=1):
    return dict(schema_version=2,matched=case(failed),
                capacity=[dict(scenario='s',pools=[dict(id='linux',slots=slots)],
                               members=[dict(id=x,arrival_seconds=0,pool='linux') for x in ('a','b')])])


class CapacityTests(unittest.TestCase):
    def result(self,d,strategy=1):
        return m.capacity_evaluate(d)['strategies'][strategy]['traces'][0]

    def test_direct_serial_and_parallel_capacity(self):
        a=self.result(capacity_case(slots=1),0)
        b=self.result(capacity_case(slots=2),0)
        self.assertEqual(a['modeled_runner_seconds'],260)
        self.assertEqual(a['modeled_lifecycle_makespan_seconds'],260)
        self.assertEqual(b['modeled_lifecycle_makespan_seconds'],130)
        self.assertGreater(a['modeled_queue_seconds'],b['modeled_queue_seconds'])
        self.assertEqual(a['delta_runner_seconds'],0)
        self.assertEqual(a['delta_lifecycle_makespan_seconds'],0)

    def test_batch_compute_win_can_be_latency_loss(self):
        r=self.result(capacity_case(slots=2))
        self.assertEqual(r['delta_runner_seconds'],-90)
        self.assertGreater(r['delta_lifecycle_makespan_seconds'],0)
        self.assertEqual(r['modeled_failed_composite_seconds'],0)

    def test_failed_composite_charges_split_repair_post_and_failure(self):
        r=self.result(capacity_case(True,slots=1))
        self.assertEqual(r['modeled_runner_seconds'],490)
        self.assertEqual(r['delta_runner_seconds'],130)
        self.assertEqual(r['modeled_failed_composite_seconds'],120)
        self.assertEqual(r['modeled_first_failure_at_seconds'],190)

    def test_urgent_ready_priority_not_preemption(self):
        d=capacity_case()
        d['matched']['scenarios'][0]['members'][1]['urgent']=True
        d['matched']['strategies'][1]['traces'][0]['groups']=[group('a'),group('b')]
        r=self.result(d,0)
        self.assertEqual(r['members'][1]['modeled_gate_latency_seconds'],110)
        d['capacity'][0]['members'][1]['arrival_seconds']=1
        r=self.result(d,0)
        self.assertEqual(r['members'][1]['modeled_gate_latency_seconds'],219)

    def test_arrivals_and_release_coherence(self):
        d=capacity_case()
        d['capacity'][0]['members'][1]['arrival_seconds']=20
        with self.assertRaisesRegex(m.Hold,'release'):self.result(d)
        d['matched']['strategies'][1]['traces'][0]['groups'][0]['waits_seconds']['b']=40
        self.assertEqual(self.result(d)['members'][1]['staging_seconds'],40)

    def test_cross_pool_composite_refused(self):
        d=capacity_case()
        d['capacity'][0]['pools'].append(dict(id='windows',slots=1))
        d['capacity'][0]['members'][1]['pool']='windows'
        with self.assertRaisesRegex(m.Hold,'crosses runner pools'):self.result(d)
        d['matched']['strategies'][1]['traces'][0]['groups']=[group('a'),group('b')]
        self.assertEqual(self.result(d)['modeled_lifecycle_makespan_seconds'],130)

    def test_missing_members_unknown_pool_and_invalid_capacity(self):
        for edit in (lambda d:d['capacity'][0]['members'].pop(),
                     lambda d:d['capacity'][0]['members'][0].update(pool='unknown'),
                     lambda d:d['capacity'][0]['pools'][0].update(slots=True),
                     lambda d:d['capacity'][0]['members'][0].update(arrival_seconds=-1)):
            d=capacity_case();edit(d)
            with self.assertRaises(m.Hold):self.result(d)

    def test_speculative_extra_is_serial_not_prediction(self):
        d=capacity_case()
        d['matched']['strategies'][1].update(kind='speculative',traces=[dict(scenario='s',groups=[group('a'),group('b',extra=40)])])
        r=self.result(d)
        self.assertEqual(r['supplied_strategy_extra_seconds'],40)
        self.assertEqual(r['delta_runner_seconds'],40)

    def test_zero_post_duration_and_no_failure(self):
        d=capacity_case()
        for member in d['matched']['scenarios'][0]['members']:member['post_seconds']=0
        r=self.result(d)
        self.assertIsNone(r['modeled_first_failure_at_seconds'])
        self.assertEqual(r['modeled_runner_seconds'],130)

    def test_no_authority_or_observed_savings(self):
        r=m.capacity_evaluate(capacity_case())
        self.assertFalse(r['qualification_authorized'])
        self.assertFalse(r['provider_semantics_verified'])
        self.assertIsNone(r['observed_savings'])
        d=capacity_case();d['matched']['strategies'][1]=copy.deepcopy(d['matched']['strategies'][0]);d['matched']['strategies'][1]['id']='other'
        with self.assertRaisesRegex(m.Hold,'one direct'):m.capacity_evaluate(d)


class ElapsedInvalidationTests(unittest.TestCase):
    def fixture(self):
        d=case(True)
        d['strategies'][1].update(kind='speculative',traces=[dict(scenario='s',groups=[group('a'),group('b')])])
        return dict(schema_version=3,matched=d,windows=[dict(scenario='s',
            basis='arrival-plus-span-proxy',ancestry_complete=True,members=[
            dict(id='a',arrival_seconds=0,span_seconds=600,start_seconds=None,end_seconds=None,predecessors=[]),
            dict(id='b',arrival_seconds=300,span_seconds=600,start_seconds=None,end_seconds=None,predecessors=['a'])])])

    def result(self,d):
        return m.elapsed_invalidation(d)['traces'][0]

    def test_compute_does_not_determine_elapsed_edges(self):
        d=self.fixture();d['windows'][0]['members'][1]['arrival_seconds']=1200
        d['matched']['scenarios'][0]['members'][0]['gate_seconds']=60000
        self.assertEqual(self.result(d)['overlap_edges'],[])
        d['matched']['scenarios'][0]['members'][0]['gate_seconds']=100
        self.assertEqual(self.result(d)['overlap_edges'],[])

    def test_half_open_touching_windows_are_not_overlap(self):
        d=self.fixture();d['windows'][0]['members'][1]['arrival_seconds']=600
        self.assertEqual(self.result(d)['overlap_edges'],[])
        d['windows'][0]['members'][1]['arrival_seconds']=599
        self.assertEqual(len(self.result(d)['overlap_edges']),1)

    def test_per_edge_and_coalesced_distinct_on_two_failures(self):
        d=self.fixture();d['matched']['scenarios'][0]['members'][1]=member('b',True)
        d['matched']['scenarios'][0]['members'].append(member('c'))
        for s in d['matched']['strategies']:s['traces'][0]['groups'].append(group('c'))
        d['windows'][0]['members'].append(dict(id='c',arrival_seconds=400,span_seconds=600,
            start_seconds=None,end_seconds=None,predecessors=['a','b']))
        r=self.result(d)
        self.assertEqual(len(r['failed_predecessor_edges']),3)
        self.assertEqual(r['per_edge']['additional_full_gates'],3)
        self.assertEqual(r['coalesced']['additional_full_gates'],2)
        self.assertEqual(r['per_edge']['additional_runner_seconds'],330)
        self.assertEqual(r['coalesced']['additional_runner_seconds'],220)
        # Isolate two failed predecessors of a single successor.
        d['windows'][0]['members'][1]['predecessors']=[]
        r=self.result(d)
        self.assertEqual(r['per_edge']['additional_full_gates'],2)
        self.assertEqual(r['coalesced']['additional_full_gates'],1)

    def test_no_failures_is_compute_identity(self):
        d=self.fixture();d['matched']['scenarios'][0]['members'][0]=member('a')
        r=self.result(d)
        self.assertEqual(len(r['overlap_edges']),1)
        self.assertEqual(r['failed_predecessor_edges'],[])
        for k in ('per_edge','coalesced'):
            self.assertEqual(r[k]['modeled_runner_seconds'],r['direct_runner_seconds'])

    def test_historical_intervals_distinct_from_proxy(self):
        d=self.fixture();w=d['windows'][0];w['basis']='historical-half-open'
        for t,a,b in zip(w['members'],[0,600],[600,1200]):
            t.update(span_seconds=None,start_seconds=a,end_seconds=b)
        self.assertEqual(self.result(d)['overlap_edges'],[])
        w['members'][1]['start_seconds']=599
        self.assertEqual(len(self.result(d)['overlap_edges']),1)
        w['members'][1]['span_seconds']=600
        with self.assertRaisesRegex(m.Hold,'mix proxy'):self.result(d)

    def test_missing_dependency_or_member_coverage_refused(self):
        d=self.fixture();d['windows'][0]['ancestry_complete']=False
        with self.assertRaisesRegex(m.Hold,'ancestry coverage'):self.result(d)
        d=self.fixture();d['windows'][0]['members'].pop()
        with self.assertRaisesRegex(m.Hold,'member coverage'):self.result(d)
        d=self.fixture();d['windows'][0]['members'][0]['predecessors']=['b']
        with self.assertRaisesRegex(m.Hold,'predecessor inventory'):self.result(d)

    def test_missing_transitive_dependency_refused(self):
        d=self.fixture();d['matched']['scenarios'][0]['members'].append(member('c'))
        for s in d['matched']['strategies']:s['traces'][0]['groups'].append(group('c'))
        d['windows'][0]['members'].append(dict(id='c',arrival_seconds=400,span_seconds=600,
            start_seconds=None,end_seconds=None,predecessors=['b']))
        with self.assertRaisesRegex(m.Hold,'transitive'):self.result(d)

    def test_urgent_and_double_charged_extra_refused(self):
        d=self.fixture();d['matched']['scenarios'][0]['members'][1]['urgent']=True
        with self.assertRaisesRegex(m.Hold,'urgent bypass'):self.result(d)
        d=self.fixture();d['matched']['strategies'][1]['traces'][0]['groups'][1]['extra_seconds']=20
        with self.assertRaisesRegex(m.Hold,'double-count'):self.result(d)

    def test_cli_and_no_observed_claim(self):
        import json,tempfile,subprocess,sys
        d=self.fixture();r=m.elapsed_invalidation(d)
        self.assertIsNone(r['observed_savings'])
        self.assertFalse(r['actual_invalidation_verified'])
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'elapsed.json';p.write_text(json.dumps(d))
            script=Path(__file__).resolve().parents[1]/'scripts'/'ci_matched_strategy.py'
            cmd=[sys.executable,str(script),'--input',str(p)]
            good=subprocess.run(cmd,capture_output=True,text=True,timeout=10)
            self.assertEqual(good.returncode,0,good.stderr)
            self.assertEqual(json.loads(good.stdout)['status'],'MODELED_MATCHED_ELAPSED_INVALIDATION')
            d['windows'][0]['members'][1]['span_seconds']=True;p.write_text(json.dumps(d))
            bad=subprocess.run(cmd,capture_output=True,text=True,timeout=10)
            self.assertEqual(bad.returncode,2);self.assertEqual(bad.stdout,'')


class GovernedBatchingTests(unittest.TestCase):
    def fixture(self,failed=False):
        d=case(failed)
        # Existing fixture has ten seconds of group overhead; bind to a
        # common exogenous incident considered by both strategies.
        causes=[dict(id=x,cause='deterministic' if x=='a' and failed else 'none',
                     evidence='fictional-cause',gate_obligations=['verify-'+x],
                     post_obligations=['publish-'+x]) for x in ('a','b')]
        ev=dict(scenario='s',members=causes,incidents=[dict(id='conflict',kind='conflict',
                    affected_members=['a'],evidence='fictional-event')])
        receipt=dict(members=['a','b'],tree='b'*40,gate_obligations=['verify-a','verify-b'],
                     evidence='fictional-custody',resolution='split-full' if failed else 'none',
                     resolution_tree=None,resolution_seconds=None,resolution_obligations=[],
                     post_policy='per-member',post_seconds=None,post_obligations=['publish-a','publish-b'])
        return dict(schema_version=4,matched=d,input_basis='cohort-proxy',evidence='fictional',
                    scenarios=[ev],plans=[
                    dict(strategy='direct',traces=[dict(scenario='s',groups=[],incident_effects=[
                        dict(id='conflict',charges=[],reason='not-staged')])]),
                    dict(strategy='batch',traces=[dict(scenario='s',groups=[receipt],incident_effects=[
                        dict(id='conflict',charges=[dict(members=['a','b'],seconds=10)],reason='staging-work')])])])

    def test_matched_distribution_and_proxy_caveat(self):
        r=m.governed_batching(self.fixture())
        direct,batch=r['strategies']
        self.assertEqual(direct['win_tie_loss']['ties'],1)
        self.assertEqual(direct['mean_trial_cost_ratio'],dict(numerator=1,denominator=1))
        self.assertEqual(batch['compute_delta_seconds']['mean'],-90)
        self.assertEqual(batch['staging_batched_members_seconds']['p95'],60)
        self.assertIsNone(direct['staging_batched_members_seconds'])
        self.assertTrue(r['proxy_caveat'])
        self.assertEqual(r['recommendation'],'DIRECT_DEFAULT_UNTIL_INDEPENDENT_VALIDATION')

    def test_ratios_and_spread_over_matched_heterogeneous_trials(self):
        d=self.fixture();e=self.fixture(True)
        e['matched']['scenarios'][0]['id']='t';e['scenarios'][0]['scenario']='t'
        d['matched']['scenarios']+=e['matched']['scenarios'];d['scenarios']+=e['scenarios']
        for a,b in zip(d['matched']['strategies'],e['matched']['strategies']):
            b['traces'][0]['scenario']='t';a['traces']+=b['traces']
        for a,b in zip(d['plans'],e['plans']):
            b['traces'][0]['scenario']='t';a['traces']+=b['traces']
        r=m.governed_batching(d)['strategies'][1]
        self.assertEqual(r['win_tie_loss']['win_fraction'],.5)
        self.assertEqual(r['win_tie_loss']['loss_fraction'],.5)
        self.assertEqual(r['compute_delta_seconds']['population_stddev'],110)
        self.assertNotEqual(r['mean_trial_cost_ratio'],r['ratio_of_mean_costs'])

    def test_exact_composite_and_resolution_cost(self):
        d=self.fixture(True);c=d['plans'][1]['traces'][0]['groups'][0]
        r=m.governed_batching(d)['strategies'][1]['traces'][0]
        self.assertEqual(r['modeled_seconds'],490)
        c.update(resolution='retry-composite',resolution_tree='c'*40,resolution_seconds=120,
                 resolution_obligations=['verify-a','verify-b'])
        r=m.governed_batching(d)['strategies'][1]['traces'][0]
        self.assertEqual(r['modeled_seconds'],290)
        c['resolution_tree']=c['tree']
        with self.assertRaisesRegex(m.Hold,'new composite tree'):m.governed_batching(d)

    def test_missing_composite_or_obligations_refused(self):
        d=self.fixture();d['plans'][1]['traces'][0]['groups']=[]
        with self.assertRaisesRegex(m.Hold,'receipt coverage'):m.governed_batching(d)
        d=self.fixture();d['plans'][1]['traces'][0]['groups'][0]['gate_obligations']=['verify-a']
        with self.assertRaisesRegex(m.Hold,'obligation mismatch'):m.governed_batching(d)

    def test_postmerge_policy_and_preserved_obligations(self):
        d=self.fixture();c=d['plans'][1]['traces'][0]['groups'][0]
        c.update(post_policy='per-composite',post_seconds=20)
        self.assertEqual(m.governed_batching(d)['strategies'][1]['traces'][0]['modeled_seconds'],150)
        c['post_obligations']=[]
        with self.assertRaisesRegex(m.Hold,'postmerge obligation'):m.governed_batching(d)

    def test_incident_coverage_and_charge_mismatch(self):
        d=self.fixture();d['plans'][0]['traces'][0]['incident_effects']=[]
        with self.assertRaisesRegex(m.Hold,'incident coverage'):m.governed_batching(d)
        d=self.fixture();d['plans'][1]['traces'][0]['incident_effects'][0]['charges'][0]['seconds']=1
        with self.assertRaisesRegex(m.Hold,'extra accounting'):m.governed_batching(d)

    def test_cause_drift_and_attributed_unknown_refused(self):
        d=self.fixture(True);d['scenarios'][0]['members'][0]['cause']='none'
        with self.assertRaisesRegex(m.Hold,'disagrees'):m.governed_batching(d)
        d=self.fixture(True);d['input_basis']='attributed-member';d['scenarios'][0]['members'][0]['cause']='unknown'
        with self.assertRaisesRegex(m.Hold,'unattributed'):m.governed_batching(d)
