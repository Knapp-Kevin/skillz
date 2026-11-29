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
