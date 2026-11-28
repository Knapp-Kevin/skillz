import importlib.util
from pathlib import Path
import copy
import unittest

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('metrics',ROOT/'scripts/compare_ci_runs.py')
m=importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


def run(run_id, job_minutes, seconds):
    return {'run_id':str(run_id),'attempt':1,'head':'1'*40,
            'scenario':'passive-docs','runner_profile':'ubuntu-large','cache_class':'cold',
            'protected_status':'success','jobs':[{
            'name':'required-gate','needs':[],'started_at':'2026-11-20T00:00:00Z',
            'completed_at':'2026-11-20T00:00:%02dZ'%seconds,
            'billed_runner_minutes':job_minutes,'result':'success'}]}

class MeasuredBudgetTests(unittest.TestCase):
    def test_paired_actual_receipts_compute_billed_and_critical_separately(self):
        payload={'schema_version':1,'pairs':[{'baseline':run(1,9,50),'optimized':run(2,3,20)}]}
        result=m.compare(payload)
        self.assertEqual(result['sum_runner_minutes_saved'],6)
        self.assertEqual(result['median_critical_seconds_saved'],30)
        self.assertIn('NOT_EXTERNALLY_AUTHENTICATED',result['provenance'])

    def test_missing_or_unpaired_data_is_not_a_saving(self):
        with self.assertRaises(m.EvidenceError):m.compare({'schema_version':1,'pairs':[]})
        with self.assertRaises(m.EvidenceError):m.compare({'schema_version':1,'pairs':[{'baseline':run(1,9,50)}]})

    def test_different_cache_platform_revision_not_comparable(self):
        for key,value in [('head','2'*40),('cache_class','warm'),('runner_profile','windows')]:
            bad=run(2,3,20);bad[key]=value
            with self.subTest(key=key),self.assertRaises(m.EvidenceError):
                m.compare({'schema_version':1,'pairs':[{'baseline':run(1,9,50),'optimized':bad}]})

    def test_missing_billed_minutes_and_failed_gate_refused(self):
        for key,value in [('billed_runner_minutes',None),('result','skipped')]:
            bad=run(1,9,50);bad['jobs'][0][key]=value
            with self.subTest(key=key),self.assertRaises(m.EvidenceError):
                m.compare({'schema_version':1,'pairs':[{'baseline':bad,'optimized':run(2,3,20)}]})

    def test_same_run_duplicated_refused(self):
        with self.assertRaises(m.EvidenceError):
            m.compare({'schema_version':1,'pairs':[{'baseline':run(1,9,50),'optimized':run(1,3,20)}]})


class CriticalPathIntegrityTests(unittest.TestCase):
    def test_parallel_jobs_are_not_summed_as_critical_path(self):
        baseline = run(1, 9, 50)
        extra = dict(baseline['jobs'][0])
        extra['name'] = 'parallel-docs'
        extra['billed_runner_minutes'] = 4
        baseline['jobs'].append(extra)
        result=m.summarize_run(baseline)
        self.assertEqual(result['critical_path_seconds'],50)
        self.assertEqual(result['qualification_elapsed_seconds'],50)
        self.assertEqual(result['billed_runner_minutes'],13)

    def test_missing_cross_workflow_dependency_is_not_an_accepted_critical_path(self):
        baseline=run(1,9,50)
        baseline['jobs'][0]['needs']=['other-workflow-required-check']
        with self.assertRaises(m.EvidenceError):
            m.summarize_run(baseline)

    def test_job_graph_cycle_is_refused(self):
        baseline=run(1,9,50)
        baseline['jobs'][0]['needs']=['required-gate']
        with self.assertRaises(m.EvidenceError):
            m.summarize_run(baseline)


def receipt(run_id, attempt=1):
    return {'run_id': str(run_id), 'attempt': attempt, 'head': '1'*40,
            'scenario': 'synthetic', 'runner_profile': 'fictional', 'cache_class': 'cold',
            'protected_status': 'success', 'jobs': [{'name': 'gate', 'needs': [],
                'started_at': '2026-01-01T00:00:00Z', 'completed_at': '2026-01-01T00:00:30Z',
                'billed_runner_minutes': 1, 'result': 'success'}]}


def pair(a, b):
    return {'baseline': a, 'optimized': b}


def compare(*pairs):
    return m.compare({'schema_version': 1, 'pairs': list(pairs)})


class ReceiptIntegrity(unittest.TestCase):
    def test_independent_pairs(self):
        self.assertEqual(compare(pair(receipt(1), receipt(2)), pair(receipt(3), receipt(4)))['count'], 2)

    def test_exact_duplicate(self):
        p = pair(receipt(1), receipt(2))
        with self.assertRaises(m.EvidenceError):
            compare(p, copy.deepcopy(p))

    def test_shared_baseline(self):
        with self.assertRaises(m.EvidenceError):
            compare(pair(receipt(1), receipt(2)), pair(receipt(1), receipt(3)))

    def test_shared_optimized(self):
        with self.assertRaises(m.EvidenceError):
            compare(pair(receipt(1), receipt(2)), pair(receipt(3), receipt(2)))

    def test_cross_role_reuse(self):
        with self.assertRaises(m.EvidenceError):
            compare(pair(receipt(1), receipt(2)), pair(receipt(2), receipt(3)))

    def test_same_run_alternate_attempt(self):
        with self.assertRaises(m.EvidenceError):
            compare(pair(receipt(1), receipt(1, 2)))

    def test_same_run_alternate_attempt_across_pairs(self):
        with self.assertRaises(m.EvidenceError):
            compare(pair(receipt(1), receipt(2)), pair(receipt(1, 2), receipt(3)))

    def test_attempt_exact_type(self):
        for a in (0, -1, True, 1.0, '1', None):
            with self.subTest(attempt=a), self.assertRaises(m.EvidenceError):
                m.summarize_run(receipt(1, a))

    def test_nonempty_run_identity(self):
        with self.assertRaises(m.EvidenceError):
            m.summarize_run(receipt(' '))

    def test_unqualified_billing_stays_unknown(self):
        r = receipt(1)
        r['jobs'][0]['billed_runner_minutes'] = None
        with self.assertRaises(m.EvidenceError):
            compare(pair(r, receipt(2)))
        self.assertIsNone(m.summarize_run(r, allow_missing_billing=True)['billed_runner_minutes'])


class ChronologyIntegrity(unittest.TestCase):
    def graph(self, child_start):
        r = receipt(1)
        child = copy.deepcopy(r['jobs'][0])
        child.update(name='child', needs=['gate'], started_at=child_start, completed_at='2026-01-01T00:00:50Z')
        r['jobs'].append(child)
        return r

    def test_valid_blocking_edge(self):
        result = m.summarize_run(self.graph('2026-01-01T00:00:30Z'))
        self.assertEqual(result['critical_path_seconds'], 50)
        self.assertEqual(result['qualification_elapsed_seconds'], 50)

    def test_queue_gap_is_not_executed_path(self):
        result = m.summarize_run(self.graph('2026-01-01T00:00:40Z'))
        self.assertEqual(result['critical_path_seconds'], 40)
        self.assertEqual(result['qualification_elapsed_seconds'], 50)

    def test_impossible_edge(self):
        with self.assertRaises(m.EvidenceError):
            m.summarize_run(self.graph('2026-01-01T00:00:00Z'))

    def test_parallel_overlap_allowed(self):
        r = self.graph('2026-01-01T00:00:00Z')
        r['jobs'][1]['needs'] = []
        self.assertEqual(m.summarize_run(r)['critical_path_seconds'], 50)

    def test_missing_and_cycle_refused(self):
        for needs in (['absent'], ['child']):
            r = self.graph('2026-01-01T00:00:30Z')
            r['jobs'][1]['needs'] = needs
            with self.subTest(needs=needs), self.assertRaises(m.EvidenceError):
                m.summarize_run(r)
