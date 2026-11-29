"""Synthetic economic receipt tests; no provider or consumer data."""
import copy
import importlib.util
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
PATH = ROOT/'scripts'/'ci_cost_model.py'
if not PATH.exists():
    PATH = Path(__file__).with_name('ci_cost_model.py')
spec = importlib.util.spec_from_file_location('cost', PATH)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


def job(i, name='gate', seconds='01:01', **changes):
    row = dict(id=i, run_id=1, head='a'*40, name=name, labels=['synthetic','linux'], runner_id=10, sku='fictional-x64', started_at='2026-01-01T00:00:00Z', completed_at='2026-01-01T00:'+seconds+'Z', status='completed', conclusion='success')
    row.update(changes)
    return row


def envelope(a, rows):
    return dict(run_id=1, attempt=a, head='a'*40, total_count=len(rows), per_page=100, pages=[dict(page=1,total_count=len(rows),jobs=rows)])


def case():
    old = job(1)
    fail = job(2, 'native', '00:20', conclusion='failure')
    carry = job(3, labels=['linux','synthetic'])
    retry = job(4,'native','02:00',started_at='2026-01-01T00:01:00Z',sku='fictional-native')
    idle = job(5,'idle','00:30',runner_id=0,sku=None,conclusion='cancelled')
    return dict(schema_version=1,provider='fictional-provider',repository='fictional/repo',inventory=[dict(run_id=1,head='a'*40,attempt_count=2)],attempts=[envelope(1,[old,fail,idle]),envelope(2,[carry,retry])],pricing=dict(source='fictional rate card',retrieved_on='2026-01-01',currency='USD',rates_micros_per_minute={'fictional-x64':6000,'fictional-native':10000}))


class EconomicReceiptTests(unittest.TestCase):
    def test_round_each_execution_and_deduplicate(self):
        r=m.evaluate(case())
        self.assertEqual(r['totals']['executions'],3)
        self.assertEqual(r['totals']['carried'],1)
        self.assertEqual(r['totals']['allocated_micros'],141000000)
        self.assertEqual(r['totals']['rounded_minutes'],4)
        self.assertEqual(r['modeled_compute_micros'],28000)
        self.assertEqual(r['totals']['unallocated_cancel_interval_micros'],30000000)
        self.assertFalse(r['queue_time_verified'])
        self.assertIsNone(r['actual_invoice'])
        self.assertFalse(r['qualification_authorized'])

    def test_missing_price_not_zero(self):
        d=case();d['pricing']=None
        r=m.evaluate(d)
        self.assertIsNone(r['modeled_compute_micros'])
        self.assertEqual(r['totals']['executions'],3)

    def test_unknown_sku_refuses_pricing(self):
        d=case();del d['pricing']['rates_micros_per_minute']['fictional-native']
        with self.assertRaisesRegex(m.Hold,'unknown runner SKU'):m.evaluate(d)

    def test_empty_attempt_explicit(self):
        d=case();d['attempts'][0]=envelope(1,[])
        self.assertEqual(m.evaluate(d)['attempts'],2)
        d['attempts'].pop(0)
        with self.assertRaisesRegex(m.Hold,'missing attempt'):m.evaluate(d)

    def test_duplicate_later_carry_refused(self):
        d=case();a=d['attempts'][1];a['pages'][0]['jobs'].append(job(6));a['total_count']=a['pages'][0]['total_count']=3
        with self.assertRaisesRegex(m.Hold,'ambiguous carried'):m.evaluate(d)

    def test_changed_carry_fields_refused(self):
        for patch in (dict(conclusion='failure'),dict(runner_id=11),dict(sku='fictional-native'),dict(labels=['other'])):
            d=case();d['attempts'][1]['pages'][0]['jobs'][0].update(patch)
            with self.subTest(patch=patch),self.assertRaisesRegex(m.Hold,'ambiguous carried'):m.evaluate(d)

    def test_same_provider_row_id_carried(self):
        d=case();d['attempts'][1]['pages'][0]['jobs'][0]['id']=1
        self.assertEqual(m.evaluate(d)['totals']['carried'],1)

    def test_negative_idle_not_used(self):
        d=case();j=d['attempts'][0]['pages'][0]['jobs'][2];j['started_at']='2026-01-01T00:01:00Z'
        r=m.evaluate(d);self.assertEqual(r['totals']['unallocated_negative_intervals'],1);self.assertEqual(r['totals']['unallocated_cancel_interval_micros'],0)

    def test_allocated_malformed_refused(self):
        for patch in (dict(runner_id=True),dict(runner_id=-1),dict(completed_at='2025-01-01T00:00:00Z'),dict(started_at='2026-01-01T00:00:00'),dict(status='running'),dict(head='b'*40),dict(run_id=2)):
            d=case();d['attempts'][0]['pages'][0]['jobs'][0].update(patch)
            with self.subTest(patch=patch),self.assertRaises(ValueError):m.evaluate(d)

    def test_unallocated_success_refused(self):
        d=case();d['attempts'][0]['pages'][0]['jobs'][2]['conclusion']='success'
        with self.assertRaisesRegex(m.Hold,'invalid unallocated'):m.evaluate(d)

    def test_inventory_and_page_integrity(self):
        for change in ('duplicate','wrong_count','missing_row','wrong_page','boolean_attempt','foreign_attempt','duplicate_job'):
            d=case();a=d['attempts'][0];p=a['pages'][0]
            if change=='duplicate':d['inventory'].append(copy.deepcopy(d['inventory'][0]))
            elif change=='wrong_count':p['total_count']=99
            elif change=='missing_row':p['jobs'].pop()
            elif change=='wrong_page':p['page']=2
            elif change=='boolean_attempt':a['attempt']=True
            elif change=='foreign_attempt':a['attempt']=3
            else:p['jobs'][1]['id']=p['jobs'][0]['id']
            with self.subTest(change=change),self.assertRaises(m.Hold):m.evaluate(d)

    def test_overlap_refused(self):
        d=case();d['attempts'][1]['pages'][0]['jobs'][0]['completed_at']='2026-01-01T00:01:02Z'
        with self.assertRaisesRegex(m.Hold,'overlapping execution'):m.evaluate(d)

    def test_duplicate_json(self):
        with self.assertRaisesRegex(m.Hold,'duplicate JSON'):m.unique([('x',1),('x',2)])

    def test_zero_rate_is_explicit_not_unknown(self):
        d=case();d['pricing']['rates_micros_per_minute']={k:0 for k in d['pricing']['rates_micros_per_minute']}
        self.assertEqual(m.evaluate(d)['modeled_compute_micros'],0)
        self.assertIsNone(m.evaluate(d)['actual_invoice'])



class DiskCapacityTests(unittest.TestCase):
    def fixture(self):
        return dict(schema_version=1,source_revision='a'*40,run_id=1,attempt=1,job_id=2,
                    topology_complete=True,domains=[
                        dict(id='workspace',backing_id='volume-a',effective_free_bytes=100,
                             reserve_bytes=10,inode_state='known',effective_free_inodes=100,
                             reserve_inodes=10,quota_known=True),
                        dict(id='temp',backing_id='volume-b',effective_free_bytes=1000,
                             reserve_bytes=10,inode_state='not_applicable',effective_free_inodes=None,
                             reserve_inodes=None,quota_known=True)],
                    expected_demands=[dict(phase='compile',domain='workspace'),
                                      dict(phase='extract',domain='workspace'),
                                      dict(phase='archive',domain='temp')],
                    demands=[dict(phase='compile',domain='workspace',additional_bytes=40,
                                  additional_inodes=20,evidence='bounded_estimate'),
                             dict(phase='extract',domain='workspace',additional_bytes=30,
                                  additional_inodes=20,evidence='observed_upper_bound'),
                             dict(phase='archive',domain='temp',additional_bytes=50,
                                  additional_inodes=None,evidence='bounded_estimate')])

    def test_fit_is_conservative_and_never_authorizes(self):
        r=m.disk_capacity(self.fixture())
        self.assertEqual(r['status'],'CAPACITY_ENVELOPE_FITS_AS_SUPPLIED')
        w=next(x for x in r['domains'] if x['domain']=='workspace')
        self.assertEqual(w['byte_headroom_after_reserve'],20)
        self.assertEqual(w['inode_headroom_after_reserve'],50)
        self.assertFalse(r['actual_peak_measured'])
        self.assertFalse(r['cleanup_authorized'])
        self.assertIsNone(r['actual_storage_billing'])

    def test_free_space_elsewhere_cannot_rescue_workspace(self):
        d=self.fixture();d['demands'][0]['additional_bytes']=80
        self.assertIn('DISK_BYTE_RESERVE_BREACH:workspace',m.disk_capacity(d)['issues'])

    def test_inode_exhaustion_with_free_bytes(self):
        d=self.fixture();d['demands'][0]['additional_inodes']=80
        self.assertIn('DISK_INODE_RESERVE_BREACH:workspace',m.disk_capacity(d)['issues'])

    def test_unknown_quota_or_topology_holds(self):
        d=self.fixture();d['domains'][0]['quota_known']=False;d['topology_complete']=False
        r=m.disk_capacity(d)
        self.assertIn('DISK_TOPOLOGY_INCOMPLETE',r['issues'])
        self.assertIn('EFFECTIVE_DISK_CAPACITY_UNKNOWN:workspace',r['issues'])

    def test_same_backing_cannot_be_counted_twice(self):
        d=self.fixture();d['domains'][1]['backing_id']='volume-a'
        self.assertIn('SHARED_BACKING_UNRESOLVED',m.disk_capacity(d)['issues'])

    def test_missing_and_foreign_demand_hold(self):
        d=self.fixture();d['demands'][0]['phase']='wrong'
        r=m.disk_capacity(d)
        self.assertIn('MISSING_DISK_DEMAND',r['issues'])
        self.assertIn('FOREIGN_DISK_DEMAND',r['issues'])
        self.assertIsNone(next(x for x in r['domains'] if x['domain']=='workspace')['byte_headroom_after_reserve'])

    def test_unknown_demand_is_not_zero(self):
        d=self.fixture();d['demands'][0]['additional_bytes']=None
        self.assertIn('DISK_DEMAND_UNKNOWN:workspace',m.disk_capacity(d)['issues'])

    def test_negative_reclaim_and_duplicate_refused(self):
        d=self.fixture();d['demands'][0]['additional_bytes']=-100
        with self.assertRaises(m.Hold):m.disk_capacity(d)
        d=self.fixture();d['demands'].append(copy.deepcopy(d['demands'][0]))
        with self.assertRaises(m.Hold):m.disk_capacity(d)

    def test_unknown_inode_capacity_and_boolean_values(self):
        d=self.fixture();d['domains'][0].update(inode_state='unknown',effective_free_inodes=None,reserve_inodes=None)
        self.assertIn('INODE_CAPACITY_UNKNOWN:workspace',m.disk_capacity(d)['issues'])
        d=self.fixture();d['domains'][0]['effective_free_bytes']=True
        with self.assertRaises(m.Hold):m.disk_capacity(d)

    def test_cli_hold_and_fit(self):
        import json, subprocess, sys, tempfile
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'disk.json';d=self.fixture()
            cmd=[sys.executable,str(PATH),'--disk-capacity',str(p)]
            p.write_text(json.dumps(d))
            self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,0)
            d['demands'].pop();p.write_text(json.dumps(d))
            run=subprocess.run(cmd,capture_output=True,text=True)
            self.assertEqual(run.returncode,3,run.stderr)
            self.assertEqual(json.loads(run.stdout)['status'],'HOLD')



class DiskTraceTests(unittest.TestCase):
    def fixture(self):
        cap=DiskCapacityTests().fixture()
        phases=[dict(phase='compile',domain='workspace',start_ms=0,end_ms=10),
                dict(phase='extract',domain='workspace',start_ms=10,end_ms=20),
                dict(phase='archive',domain='temp',start_ms=0,end_ms=20)]
        samples=[]
        for d in cap['domains']:
            for t in (0,10,20):
                samples.append(dict(source_revision=cap['source_revision'],run_id=1,attempt=1,job_id=2,
                    clock='runner-clock',domain=d['id'],backing_id=d['backing_id'],at_ms=t,
                    effective_free_bytes=d['effective_free_bytes']-(20 if t==10 else 0),
                    effective_free_inodes=(d['effective_free_inodes']-(10 if t==10 else 0)
                                           if d['inode_state']=='known' else None)))
        return dict(schema_version=1,capacity=cap,clock='runner-clock',job_start_ms=0,
                    job_end_ms=20,max_gap_ms=10,phases=phases,samples=samples)

    def test_complete_trace_is_sampled_not_peak(self):
        r=m.disk_trace(self.fixture())
        self.assertEqual(r['status'],'SAMPLED_TRACE_RECONCILED_AS_SUPPLIED')
        w=next(x for x in r['domains'] if x['domain']=='workspace')
        self.assertEqual(w['minimum_sampled_free_bytes'],80)
        self.assertEqual(len(w['phase_samples']),2)
        self.assertFalse(r['actual_peak_measured'])
        self.assertFalse(r['qualification_authorized'])

    def test_recovered_disk_breach_not_erased(self):
        d=self.fixture();d['samples'][1]['effective_free_bytes']=5
        r=m.disk_trace(d)
        self.assertEqual(r['status'],'HOLD')
        self.assertIn('SAMPLED_BYTE_RESERVE_BREACH:workspace',r['issues'])
        self.assertEqual(next(x for x in r['domains'] if x['domain']=='workspace')['minimum_sampled_free_bytes'],5)

    def test_inode_breach_with_healthy_bytes(self):
        d=self.fixture();d['samples'][1]['effective_free_inodes']=1
        self.assertIn('SAMPLED_INODE_RESERVE_BREACH:workspace',m.disk_trace(d)['issues'])

    def test_gap_and_missing_boundary_hold(self):
        d=self.fixture();d['samples'].pop(1)
        r=m.disk_trace(d)
        self.assertIn('TRACE_SAMPLE_GAP:workspace',r['issues'])
        self.assertIn('TRACE_PHASE_BOUNDARY_MISSING:compile:workspace',r['issues'])

    def test_foreign_attempt_clock_or_backing_hold(self):
        for field,value,issue in [('attempt',2,'TRACE_SAMPLE_IDENTITY_MISMATCH'),
            ('clock','foreign','TRACE_SAMPLE_IDENTITY_MISMATCH'),
            ('backing_id','volume-x','TRACE_BACKING_MISMATCH')]:
            with self.subTest(field=field):
                d=self.fixture();d['samples'][1][field]=value
                self.assertIn(issue,m.disk_trace(d)['issues'])

    def test_baseline_drift_and_unknown_sample_hold(self):
        d=self.fixture();d['samples'][0]['effective_free_bytes']=99
        d['samples'][1]['effective_free_bytes']=None
        r=m.disk_trace(d)
        self.assertIn('TRACE_BASELINE_DRIFT:workspace',r['issues'])
        self.assertIn('TRACE_BYTE_CAPACITY_UNKNOWN:workspace',r['issues'])

    def test_duplicate_instant_and_invalid_bounds_refused(self):
        d=self.fixture();d['samples'].append(copy.deepcopy(d['samples'][0]))
        with self.assertRaises(m.Hold):m.disk_trace(d)
        d=self.fixture();d['phases'][0]['end_ms']=21
        with self.assertRaises(m.Hold):m.disk_trace(d)

    def test_missing_phase_and_preflight_hold_survive_good_samples(self):
        d=self.fixture();d['phases'].pop()
        d['capacity']['demands'][0]['additional_bytes']=100
        r=m.disk_trace(d)
        self.assertIn('TRACE_PHASE_COVERAGE_MISMATCH',r['issues'])
        self.assertIn('DECLARED_CAPACITY_PREFLIGHT_HOLD',r['issues'])

    def test_cli_returns_hold_for_gap(self):
        import json, subprocess, sys, tempfile
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'trace.json';d=self.fixture();d['samples'].pop(1)
            p.write_text(json.dumps(d))
            run=subprocess.run([sys.executable,str(PATH),'--disk-trace',str(p)],
                               capture_output=True,text=True)
            self.assertEqual(run.returncode,3,run.stderr)
            self.assertEqual(json.loads(run.stdout)['status'],'HOLD')
