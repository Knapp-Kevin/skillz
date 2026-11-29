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


class DiskSampleTests(unittest.TestCase):
    def fixture(self,root):
        import os
        return dict(schema_version=1,source_revision='a'*40,run_id=1,attempt=1,
                    job_id=2,clock='declared-clock',domains=[
                        dict(id='work',backing_id='volume-a',path=str(root),
                             expected_device=os.stat(root).st_dev)])

    def supported(self):
        import os
        if not (os.name=='posix' and hasattr(os,'fstatvfs') and
                hasattr(os,'O_NOFOLLOW') and hasattr(os,'O_DIRECTORY') and
                os.open in os.supports_dir_fd):
            self.skipTest('POSIX descriptor sampling unavailable')

    def test_real_temporary_directory_snapshot_is_raw_not_effective(self):
        import tempfile
        self.supported()
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp).resolve()
            r=m.disk_sample(self.fixture(root))
            self.assertEqual(len(r['samples']),1)
            s=r['samples'][0]
            self.assertIsInstance(s['filesystem_available_bytes'],int)
            self.assertGreaterEqual(s['sample_end_ns'],s['sample_start_ns'])
            self.assertIsNone(s['effective_free_bytes'])
            self.assertIsNone(s['effective_free_inodes'])
            self.assertNotIn(str(root),str(r))
            self.assertFalse(r['effective_quota_verified'])
            self.assertFalse(r['workload_executed'])
            self.assertFalse(r['cleanup_authorized'])

    def test_wrong_device_and_alias_hold(self):
        import tempfile
        self.supported()
        with tempfile.TemporaryDirectory() as tmp:
            d=self.fixture(Path(tmp).resolve());d['domains'][0]['expected_device']+=1
            self.assertIn('SAMPLE_DEVICE_MISMATCH:work',m.disk_sample(d)['issues'])
            d=self.fixture(Path(tmp).resolve())
            d['domains'].append(dict(d['domains'][0],id='alias',backing_id='volume-b'))
            self.assertIn('SAMPLE_SHARED_BACKING_UNRESOLVED:alias',m.disk_sample(d)['issues'])

    def test_final_and_ancestor_symlinks_refused_without_path_disclosure(self):
        import tempfile
        self.supported()
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp).resolve();real=root/'real';real.mkdir()
            child=real/'child';child.mkdir()
            link=root/'alias';link.symlink_to(real,target_is_directory=True)
            for path in (link,link/'child'):
                d=self.fixture(real);d['domains'][0]['path']=str(path)
                r=m.disk_sample(d)
                self.assertIn('SAMPLE_DIRECTORY_UNAVAILABLE:work',r['issues'])
                self.assertNotIn(str(path),str(r))
                self.assertIsNone(r['samples'][0]['filesystem_available_bytes'])

    def test_file_dot_and_root_paths_refused(self):
        import tempfile
        self.supported()
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp).resolve();file=root/'file';file.write_text('fictional')
            for path in (str(file),str(root)+'/../x','/','relative'):
                d=self.fixture(root);d['domains'][0]['path']=path
                self.assertEqual(m.disk_sample(d)['status'],'HOLD')

    def test_raw_inode_sentinel_is_not_zero_or_effective_capacity(self):
        import tempfile
        from unittest.mock import patch
        from types import SimpleNamespace
        self.supported()
        with tempfile.TemporaryDirectory() as tmp:
            v=SimpleNamespace(f_frsize=4096,f_bsize=4096,f_bavail=100,f_files=0,f_favail=0)
            with patch.object(m.os,'fstatvfs',return_value=v):
                r=m.disk_sample(self.fixture(Path(tmp).resolve()))
            self.assertIn('SAMPLE_RAW_INODES_UNKNOWN:work',r['issues'])
            self.assertEqual(r['samples'][0]['filesystem_available_bytes'],409600)
            self.assertIsNone(r['samples'][0]['filesystem_available_inodes'])

    def test_unsupported_platform_is_explicit_hold(self):
        import tempfile
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as tmp:
            d=self.fixture(Path(tmp).resolve())
            with patch.object(m.os,'supports_dir_fd',set()):
                r=m.disk_sample(d)
            self.assertEqual(r['issues'],['POSIX_FD_SAMPLE_UNSUPPORTED'])
            self.assertEqual(r['samples'],[])

    def test_invalid_identity_duplicate_and_domain_limit_refused(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            d=self.fixture(Path(tmp).resolve());d['job_id']=True
            with self.assertRaises(m.Hold):m.disk_sample(d)
            d=self.fixture(Path(tmp).resolve());d['domains']*=33
            with self.assertRaises(m.Hold):m.disk_sample(d)
            d=self.fixture(Path(tmp).resolve());d['domains']*=2
            with self.assertRaises(m.Hold):m.disk_sample(d)

    def test_cli_sample_is_independent_of_workload_and_reports_hold(self):
        import tempfile,json,subprocess,sys
        self.supported()
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp).resolve();p=root/'sample.json';d=self.fixture(root)
            d['domains'][0]['expected_device']+=1
            p.write_text(json.dumps(d))
            run=subprocess.run([sys.executable,str(PATH),'--disk-sample',str(p)],
                               capture_output=True,text=True,timeout=10)
            self.assertEqual(run.returncode,3,run.stderr)
            self.assertEqual(json.loads(run.stdout)['status'],'HOLD')


class DiskEffectiveTests(unittest.TestCase):
    def fixture(self):
        ids=dict(source_revision='a'*40,run_id=1,attempt=1,job_id=2,clock='fictional-clock')
        raw=dict(schema_version=1,status='RAW_FILESYSTEM_SAMPLE_COLLECTED',issues=[],**ids,
                 samples=[dict(domain='work',backing_id='volume-a',device=7,sample_start_ns=10,
                    sample_end_ns=20,filesystem_available_bytes=100,filesystem_available_inodes=80,
                    effective_free_bytes=None,effective_free_inodes=None)],
                 evidence='LOCAL_FD_FILESYSTEM_COUNTERS_NOT_EFFECTIVE_QUOTA',
                 clock_identity_authenticated=False,provider_authenticated=False,effective_quota_verified=False,
                 actual_peak_measured=False,workload_executed=False,cleanup_authorized=False,
                 qualification_authorized=False,actual_storage_billing=None)
        scope=dict(**ids,topology_complete=True,domains=[dict(domain='work',backing_id='volume-a',
            device=7,expected_constraints=['user','container'])])
        quota=dict(**ids,raw_sha256=m.receipt_digest(raw),domains=[dict(domain='work',
            backing_id='volume-a',device=7,valid_from_ns=5,valid_until_ns=25,complete=True,
            constraints=[dict(id='user',byte_state='limited',remaining_bytes_lower_bound=40,
                inode_state='limited',remaining_inodes_lower_bound=70),
            dict(id='container',byte_state='limited',remaining_bytes_lower_bound=60,
                inode_state='unlimited',remaining_inodes_lower_bound=None)])])
        return dict(schema_version=1,scope=scope,raw_sample=raw,quota_evidence=quota)

    def repin(self,d):
        d['quota_evidence']['raw_sha256']=m.receipt_digest(d['raw_sample'])

    def test_most_restrictive_quota_and_real_window(self):
        r=m.disk_effective(self.fixture())
        self.assertEqual(r['status'],'EFFECTIVE_CAPACITY_RECONCILED_AS_SUPPLIED')
        x=r['domains'][0]
        self.assertEqual((x['effective_free_bytes'],x['effective_free_inodes']),(40,70))
        self.assertEqual((x['sample_start_ns'],x['sample_end_ns']),(10,20))
        self.assertNotIn('at_ms',x)
        self.assertFalse(r['quota_authenticated'])
        self.assertFalse(r['trace_instant_verified'])
        self.assertFalse(r['qualification_authorized'])

    def test_raw_smaller_than_quota_and_explicit_empty_roster(self):
        d=self.fixture();d['raw_sample']['samples'][0]['filesystem_available_bytes']=30
        self.repin(d)
        self.assertEqual(m.disk_effective(d)['domains'][0]['effective_free_bytes'],30)
        d['scope']['domains'][0]['expected_constraints']=[]
        d['quota_evidence']['domains'][0]['constraints']=[]
        self.assertEqual(m.disk_effective(d)['domains'][0]['effective_free_inodes'],80)

    def test_unknown_zero_and_unlimited_are_distinct(self):
        d=self.fixture();c=d['quota_evidence']['domains'][0]['constraints'][0]
        c['remaining_bytes_lower_bound']=0
        self.assertEqual(m.disk_effective(d)['domains'][0]['effective_free_bytes'],0)
        c.update(byte_state='unknown',remaining_bytes_lower_bound=None)
        r=m.disk_effective(d)
        self.assertIn('EFFECTIVE_CAPACITY_UNKNOWN:work',r['issues'])
        self.assertIsNone(r['domains'][0]['effective_free_bytes'])

    def test_partial_window_and_stale_identity_hold(self):
        for field,value in [('valid_from_ns',11),('valid_until_ns',19)]:
            d=self.fixture();d['quota_evidence']['domains'][0][field]=value
            self.assertIn('EFFECTIVE_QUOTA_WINDOW_MISMATCH:work',m.disk_effective(d)['issues'])
        d=self.fixture();d['quota_evidence']['attempt']=2
        self.assertIn('EFFECTIVE_EXECUTION_IDENTITY_MISMATCH',m.disk_effective(d)['issues'])

    def test_missing_constraint_and_same_count_wrong_constraint_hold(self):
        d=self.fixture();d['quota_evidence']['domains'][0]['constraints'].pop()
        self.assertIn('EFFECTIVE_QUOTA_ROSTER_MISMATCH:work',m.disk_effective(d)['issues'])
        d=self.fixture();d['quota_evidence']['domains'][0]['constraints'][0]['id']='foreign'
        self.assertIn('EFFECTIVE_QUOTA_ROSTER_MISMATCH:work',m.disk_effective(d)['issues'])

    def test_digest_binding_and_prepopulated_effective_capacity_hold(self):
        d=self.fixture();d['raw_sample']['samples'][0]['filesystem_available_bytes']=999
        self.assertIn('EFFECTIVE_RAW_DIGEST_MISMATCH',m.disk_effective(d)['issues'])
        d['raw_sample']['samples'][0]['effective_free_bytes']=999;self.repin(d)
        self.assertIn('EFFECTIVE_PREPOPULATED_CAPACITY:work',m.disk_effective(d)['issues'])

    def test_raw_hold_and_false_authority_cannot_be_upgraded(self):
        d=self.fixture();d['raw_sample']['status']='HOLD';d['raw_sample']['provider_authenticated']=True
        self.repin(d);r=m.disk_effective(d)
        self.assertIn('EFFECTIVE_RAW_SAMPLE_HOLD',r['issues'])
        self.assertIn('EFFECTIVE_RAW_AUTHORITY_DRIFT',r['issues'])
        self.assertIsNone(r['domains'][0]['effective_free_bytes'])

    def test_backing_topology_and_quota_completeness_hold(self):
        d=self.fixture();d['scope']['topology_complete']=False
        d['quota_evidence']['domains'][0].update(device=9,complete=False)
        r=m.disk_effective(d)
        for issue in ('EFFECTIVE_TOPOLOGY_INCOMPLETE','EFFECTIVE_BACKING_MISMATCH:work',
                      'EFFECTIVE_QUOTA_INCOMPLETE:work'):
            self.assertIn(issue,r['issues'])

    def test_foreign_domain_and_duplicate_quota_refused(self):
        d=self.fixture();d['quota_evidence']['domains'][0]['domain']='foreign'
        self.assertIn('EFFECTIVE_DOMAIN_COVERAGE_MISMATCH',m.disk_effective(d)['issues'])
        d=self.fixture();d['quota_evidence']['domains'][0]['constraints']*=2
        with self.assertRaises(m.Hold):m.disk_effective(d)

    def test_cli_holds_and_does_not_emit_usable_capacity(self):
        import tempfile,json,subprocess,sys
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'effective.json';d=self.fixture()
            d['quota_evidence']['domains'][0]['complete']=False;p.write_text(json.dumps(d))
            run=subprocess.run([sys.executable,str(PATH),'--disk-effective',str(p)],
                               capture_output=True,text=True,timeout=10)
            self.assertEqual(run.returncode,3,run.stderr)
            self.assertIsNone(json.loads(run.stdout)['domains'][0]['effective_free_bytes'])


class DiskWindowTraceTests(unittest.TestCase):
    def fixture(self):
        template=DiskEffectiveTests().fixture()
        scope=copy.deepcopy(template['scope'])
        cap=dict(schema_version=1,source_revision='a'*40,run_id=1,attempt=1,job_id=2,
                 topology_complete=True,domains=[dict(id='work',backing_id='volume-a',
                     effective_free_bytes=40,reserve_bytes=10,inode_state='known',
                     effective_free_inodes=70,reserve_inodes=10,quota_known=True)],
                 expected_demands=[dict(phase='build',domain='work')],
                 demands=[dict(phase='build',domain='work',additional_bytes=20,
                               additional_inodes=20,evidence='bounded_estimate')])
        bundles=[]
        for lo,hi in ((0,1),(2,3),(10,11),(19,20),(21,22)):
            b=copy.deepcopy(template)
            b['raw_sample']['samples'][0].update(sample_start_ns=lo,sample_end_ns=hi)
            b['quota_evidence']['domains'][0].update(valid_from_ns=lo,valid_until_ns=hi)
            b['quota_evidence']['raw_sha256']=m.receipt_digest(b['raw_sample'])
            bundles.append(b)
        return dict(schema_version=1,capacity=cap,scope=scope,job_start_ns=2,
                    job_end_ns=20,max_gap_ns=12,boundary_slack_ns=2,
                    phases=[dict(phase='build',domain='work',start_ns=2,end_ns=20)],
                    bundles=bundles)

    def test_window_trace_recomputes_and_preserves_real_intervals(self):
        r=m.disk_window_trace(self.fixture())
        self.assertEqual(r['status'],'WINDOW_TRACE_RECONCILED_AS_SUPPLIED')
        d=r['domains'][0]
        self.assertEqual(d['minimum_sampled_capacity_bytes'],40)
        self.assertEqual(d['phase_samples'][0]['contained_reads'],3)
        self.assertEqual(d['read_windows'][1]['sample_start_ns'],2)
        self.assertEqual(d['read_windows'][1]['sample_end_ns'],3)
        self.assertNotIn('at_ms',d['read_windows'][1])
        self.assertFalse(r['actual_peak_measured'])
        self.assertFalse(r['simultaneous_sample_verified'])

    def test_low_quota_bound_survives_recovery_but_not_actual_exhaustion_claim(self):
        d=self.fixture()
        d['bundles'][2]['quota_evidence']['domains'][0]['constraints'][0]['remaining_bytes_lower_bound']=5
        r=m.disk_window_trace(d)
        self.assertIn('WINDOW_BYTE_RESERVE_NOT_ESTABLISHED:work',r['issues'])
        self.assertEqual(r['domains'][0]['minimum_sampled_capacity_bytes'],5)
        self.assertFalse(r['actual_exhaustion_verified'])

    def test_worst_case_gap_not_midpoint_gap(self):
        d=self.fixture();d['max_gap_ns']=9
        self.assertIn('WINDOW_MAX_GAP_EXCEEDED:work',m.disk_window_trace(d)['issues'])

    def test_missing_phase_edges_and_job_boundary_hold(self):
        d=self.fixture();d['bundles'].pop(1);d['bundles'].pop(0)
        r=m.disk_window_trace(d)
        self.assertIn('WINDOW_PHASE_EDGE_COVERAGE_MISSING:build:work',r['issues'])
        self.assertIn('WINDOW_JOB_BOUNDARY_MISSING:work',r['issues'])

    def test_crossing_phase_boundary_does_not_count_as_inside(self):
        d=self.fixture();b=d['bundles'][1]
        b['raw_sample']['samples'][0]['sample_start_ns']=1
        b['quota_evidence']['domains'][0]['valid_from_ns']=1
        b['quota_evidence']['raw_sha256']=m.receipt_digest(b['raw_sample'])
        r=m.disk_window_trace(d)
        self.assertIn('WINDOW_PHASE_EDGE_COVERAGE_MISSING:build:work',r['issues'])
        self.assertIn('WINDOW_OVERLAPPING_READS:work',r['issues'])

    def test_frozen_scope_drift_and_bad_raw_digest_hold(self):
        d=self.fixture();d['bundles'][2]['scope']['clock']='different'
        self.assertIn('WINDOW_FROZEN_SCOPE_DRIFT',m.disk_window_trace(d)['issues'])
        d=self.fixture();d['bundles'][2]['quota_evidence']['raw_sha256']='b'*64
        self.assertIn('WINDOW_EFFECTIVE_RECEIPT_HOLD',m.disk_window_trace(d)['issues'])

    def test_duplicate_raw_and_overlapping_windows_refused(self):
        d=self.fixture();d['bundles'].append(copy.deepcopy(d['bundles'][2]))
        with self.assertRaises(m.Hold):m.disk_window_trace(d)
        d=self.fixture();b=copy.deepcopy(d['bundles'][2])
        b['raw_sample']['samples'][0]['filesystem_available_bytes']=101
        b['quota_evidence']['raw_sha256']=m.receipt_digest(b['raw_sample'])
        d['bundles'].append(b)
        self.assertIn('WINDOW_OVERLAPPING_READS:work',m.disk_window_trace(d)['issues'])

    def test_forecast_and_baseline_hold_cannot_be_waived(self):
        d=self.fixture();d['capacity']['demands'][0]['additional_bytes']=100
        d['capacity']['domains'][0]['effective_free_bytes']=41
        r=m.disk_window_trace(d)
        self.assertIn('WINDOW_PREFLIGHT_HOLD',r['issues'])
        self.assertIn('WINDOW_BASELINE_DRIFT:work',r['issues'])

    def test_wrong_phase_roster_and_backing_hold(self):
        d=self.fixture();d['phases'][0]['phase']='foreign'
        d['capacity']['domains'][0]['backing_id']='foreign'
        r=m.disk_window_trace(d)
        self.assertIn('WINDOW_PHASE_COVERAGE_MISMATCH',r['issues'])
        self.assertIn('WINDOW_SCOPE_COVERAGE_MISMATCH',r['issues'])

    def test_cli_window_hold(self):
        import tempfile,json,subprocess,sys
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'window.json';d=self.fixture();d['bundles'].pop()
            p.write_text(json.dumps(d))
            run=subprocess.run([sys.executable,str(PATH),'--disk-window-trace',str(p)],
                               capture_output=True,text=True,timeout=10)
            self.assertEqual(run.returncode,3,run.stderr)
            self.assertEqual(json.loads(run.stdout)['status'],'HOLD')


class DiskLifetimeTests(unittest.TestCase):
    def fixture(self):
        cap=dict(schema_version=1,source_revision='a'*40,run_id=1,attempt=1,job_id=2,
                 topology_complete=True,domains=[dict(id='work',backing_id='volume-a',
                 effective_free_bytes=100,reserve_bytes=10,inode_state='known',
                 effective_free_inodes=100,reserve_inodes=10,quota_known=True)],
                 expected_demands=[dict(phase=p,domain='work') for p in ('compile','test')],
                 demands=[dict(phase=p,domain='work',additional_bytes=60,additional_inodes=60,
                               evidence='bounded_estimate') for p in ('compile','test')])
        return dict(schema_version=1,capacity=cap,capacity_sha256=m.receipt_digest(cap),
                    horizon_ms=40,writers_complete=True,
                    phases=[dict(phase=p,domain='work',earliest_start_ms=lo,latest_end_ms=hi)
                            for p,lo,hi in [('compile',0,10),('test',20,30)]],
                    expected_allocations=[dict(id='scratch',phase='compile',domain='work',
                        consumers=[],retention='release_candidate'),dict(id='test-out',phase='test',
                        domain='work',consumers=[],retention='through_job')],
                    allocations=[dict(id='scratch',bytes_upper_bound=60,inodes_upper_bound=60,
                        release_latest_ms=15,release_evidence='declared-enforced-release'),
                        dict(id='test-out',bytes_upper_bound=60,inodes_upper_bound=60,
                        release_latest_ms=None,release_evidence=None)])

    def test_conditional_fit_preserves_conservative_hold(self):
        r=m.disk_lifetimes(self.fixture())
        self.assertEqual(r['status'],'CONDITIONAL_LIFETIME_ENVELOPE_FITS_AS_SUPPLIED')
        self.assertEqual(r['conservative_status'],'HOLD')
        self.assertEqual(r['domains'][0]['conditional_peak_bytes'],60)
        self.assertEqual(r['domains'][0]['byte_headroom_after_reserve'],30)
        self.assertFalse(r['actual_reclamation_verified'])
        self.assertFalse(r['qualification_authorized'])

    def test_missing_release_retains_allocation(self):
        d=self.fixture();d['allocations'][0].update(release_latest_ms=None,release_evidence=None)
        r=m.disk_lifetimes(d)
        self.assertEqual(r['domains'][0]['conditional_peak_bytes'],120)
        self.assertIn('LIFETIME_BYTE_RESERVE_BREACH:work',r['issues'])
        self.assertIn('scratch',r['retained_allocations'])

    def test_same_tick_addition_before_release(self):
        d=self.fixture();d['allocations'][0]['release_latest_ms']=20
        r=m.disk_lifetimes(d)
        self.assertEqual(r['domains'][0]['conditional_peak_bytes'],120)
        self.assertIn('LIFETIME_INODE_RESERVE_BREACH:work',r['issues'])

    def test_later_consumer_protects_output(self):
        d=self.fixture();d['expected_allocations'][0]['consumers']=['test']
        r=m.disk_lifetimes(d)
        self.assertIn('LIFETIME_UNSAFE_RELEASE:scratch',r['issues'])
        self.assertIsNone(r['domains'][0]['conditional_peak_bytes'])

    def test_retained_output_cannot_be_released(self):
        d=self.fixture();d['expected_allocations'][0]['retention']='through_job'
        self.assertIn('LIFETIME_UNSAFE_RELEASE:scratch',m.disk_lifetimes(d)['issues'])

    def test_concurrent_producer_windows_overlap(self):
        d=self.fixture();d['phases'][1]['earliest_start_ms']=5
        r=m.disk_lifetimes(d)
        self.assertEqual(r['domains'][0]['conditional_peak_bytes'],120)
        self.assertEqual(r['status'],'HOLD')

    def test_missing_roster_and_amount_mismatch_hold(self):
        d=self.fixture();d['allocations'].pop()
        r=m.disk_lifetimes(d)
        self.assertIn('LIFETIME_ALLOCATION_COVERAGE_MISMATCH',r['issues'])
        d=self.fixture();d['allocations'][0]['bytes_upper_bound']=1
        self.assertIn('LIFETIME_DEMAND_TOTAL_MISMATCH:compile:work',m.disk_lifetimes(d)['issues'])

    def test_unknown_writers_and_stale_capacity_hold(self):
        d=self.fixture();d['writers_complete']=False;d['capacity']['domains'][0]['quota_known']=False
        r=m.disk_lifetimes(d)
        self.assertIn('LIFETIME_WRITER_COVERAGE_INCOMPLETE',r['issues'])
        self.assertIn('LIFETIME_CAPACITY_DIGEST_MISMATCH',r['issues'])
        self.assertIn('LIFETIME_PREFLIGHT:EFFECTIVE_DISK_CAPACITY_UNKNOWN:work',r['issues'])
        self.assertIsNone(r['domains'][0]['byte_headroom_after_reserve'])

    def test_unknown_consumer_and_missing_release_evidence(self):
        d=self.fixture();d['expected_allocations'][0]['consumers']=['missing']
        self.assertIn('LIFETIME_UNKNOWN_PRODUCER_OR_CONSUMER',m.disk_lifetimes(d)['issues'])
        d=self.fixture();d['allocations'][0]['release_evidence']=None
        with self.assertRaises(m.Hold):m.disk_lifetimes(d)

    def test_independent_inode_peak_and_cli_hold(self):
        import tempfile,json,subprocess,sys
        d=self.fixture();d['capacity']['domains'][0]['effective_free_inodes']=50
        d['capacity_sha256']=m.receipt_digest(d['capacity'])
        r=m.disk_lifetimes(d)
        self.assertIn('LIFETIME_INODE_RESERVE_BREACH:work',r['issues'])
        self.assertEqual(r['domains'][0]['byte_headroom_after_reserve'],30)
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'life.json';p.write_text(json.dumps(d))
            run=subprocess.run([sys.executable,str(PATH),'--disk-lifetimes',str(p)],
                               capture_output=True,text=True,timeout=10)
            self.assertEqual(run.returncode,3,run.stderr)
            self.assertEqual(json.loads(run.stdout)['status'],'HOLD')


class StorageUsageTests(unittest.TestCase):
    def fixture(self):
        objects=[dict(repository='repo-a',kind='artifact',id='archive',stored_bytes=100,
                      created_s=0,removed_s=1800,lifecycle_known=True),
                 dict(repository='repo-a',kind='cache',id='old',stored_bytes=80,
                      created_s=0,removed_s=1800,lifecycle_known=True),
                 dict(repository='repo-a',kind='cache',id='new',stored_bytes=90,
                      created_s=1800,removed_s=None,lifecycle_known=True),
                 dict(repository='repo-b',kind='cache',id='old',stored_bytes=70,
                      created_s=0,removed_s=None,lifecycle_known=True)]
        return dict(schema_version=1,provider='github-actions',basis='historical_as_supplied',
                    window_start_s=0,window_end_s=7200,repositories=[
                    dict(repository='repo-a',history_complete=True,cache_allowance_bytes=60),
                    dict(repository='repo-b',history_complete=True,cache_allowance_bytes=100)],
                    inventory=[{k:x[k] for k in ('repository','kind','id')} for x in objects],
                    objects=objects,pricing=None)

    def test_artifact_removal_preserves_accrual_and_cache_hourly_peak(self):
        r=m.storage_usage(self.fixture())
        self.assertEqual(r['status'],'STORAGE_EXPOSURE_MODELED_AS_SUPPLIED')
        a,b=r['repositories']
        self.assertEqual(a['artifact_byte_seconds'],180000)
        self.assertEqual(a['artifact_live_at_end_bytes'],0)
        self.assertEqual(a['cache_peak_byte_hours'],180)
        self.assertEqual(a['cache_above_allowance_byte_hours'],60)
        self.assertEqual(b['cache_peak_byte_hours'],140)
        self.assertEqual(b['cache_above_allowance_byte_hours'],0)
        self.assertIsNone(r['actual_invoice'])
        self.assertIsNone(r['artifact_net_billable'])
        self.assertFalse(r['cleanup_authorized'])

    def test_coexisting_cache_peak_not_sum_of_independent_peaks(self):
        d=self.fixture();d['objects'][2]['created_s']=1799
        a=m.storage_usage(d)['repositories'][0]
        self.assertEqual(a['cache_max_hourly_peak_bytes'],170)
        self.assertEqual(a['cache_peak_byte_hours'],260)
        self.assertEqual(a['cache_above_allowance_byte_hours'],140)

    def test_hour_boundary_and_carry_in(self):
        d=self.fixture();d.update(window_start_s=3600,window_end_s=10800)
        d['objects'][0]['removed_s']=7200
        d['objects'][1]['removed_s']=7200
        d['objects'][2]['created_s']=7200
        a=m.storage_usage(d)['repositories'][0]
        self.assertEqual(a['artifact_byte_seconds'],360000)
        self.assertEqual(a['cache_peak_byte_hours'],170)

    def test_end_removal_not_live_and_no_retroactive_refund(self):
        d=self.fixture();d['objects'][0]['removed_s']=7200
        a=m.storage_usage(d)['repositories'][0]
        self.assertEqual(a['artifact_byte_seconds'],720000)
        self.assertEqual(a['artifact_live_at_end_bytes'],0)

    def test_missing_historical_object_or_incomplete_scope_nulls_totals(self):
        d=self.fixture();d['objects'].pop()
        r=m.storage_usage(d)
        self.assertIn('STORAGE_INVENTORY_MISMATCH',r['issues'])
        self.assertIsNone(r['repositories'][0]['artifact_byte_seconds'])
        d=self.fixture();d['repositories'][1]['history_complete']=False
        self.assertEqual(m.storage_usage(d)['status'],'HOLD')

    def test_unknown_lifecycle_is_not_zero_or_expiry(self):
        d=self.fixture();d['objects'][0]['lifecycle_known']=False
        r=m.storage_usage(d)
        self.assertIn('STORAGE_LIFECYCLE_UNKNOWN:repo-a',r['issues'])
        self.assertIsNone(r['repositories'][0]['artifact_byte_seconds'])

    def test_unknown_allowance_retains_gross_only(self):
        d=self.fixture();d['repositories'][0]['cache_allowance_bytes']=None
        a=m.storage_usage(d)['repositories'][0]
        self.assertEqual(a['cache_peak_byte_hours'],180)
        self.assertIsNone(a['cache_above_allowance_byte_hours'])

    def test_dated_rate_sensitivity_exact_rational_not_invoice(self):
        d=self.fixture();d['pricing']=dict(source='fictional-rate',retrieved_on='2026-01-01',
            currency='USD',bytes_per_gb=10**9,artifact_micros_per_gb_hour=100,
            cache_micros_per_gb_hour=200)
        a=m.storage_usage(d)['repositories'][0]
        self.assertEqual(a['artifact_gross_rate_sensitivity'],dict(numerator=18000000,denominator=3600000000000))
        self.assertEqual(a['cache_above_allowance_rate_sensitivity'],dict(numerator=12000,denominator=1000000000))

    def test_duplicate_and_bad_lifetime_or_window_refused(self):
        d=self.fixture();d['objects'].append(copy.deepcopy(d['objects'][0]))
        with self.assertRaises(m.Hold):m.storage_usage(d)
        d=self.fixture();d['objects'][0]['removed_s']=0
        with self.assertRaises(m.Hold):m.storage_usage(d)
        d=self.fixture();d['window_start_s']=1
        with self.assertRaises(m.Hold):m.storage_usage(d)

    def test_explicit_empty_inventory_and_foreign_object(self):
        d=self.fixture();d['inventory']=[];d['objects']=[]
        self.assertEqual(m.storage_usage(d)['repositories'][0]['artifact_byte_seconds'],0)
        d=self.fixture();d['objects'][0]['id']='foreign'
        self.assertIn('STORAGE_FOREIGN_OBJECT',m.storage_usage(d)['issues'])

    def test_cli_hold_and_scenario_label(self):
        import tempfile,json,subprocess,sys
        d=self.fixture();d['basis']='conditional_scenario'
        self.assertEqual(m.storage_usage(d)['basis'],'conditional_scenario')
        d['objects'][0]['stored_bytes']=None
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'storage.json';p.write_text(json.dumps(d))
            run=subprocess.run([sys.executable,str(PATH),'--storage-usage',str(p)],
                               capture_output=True,text=True,timeout=10)
            self.assertEqual(run.returncode,3,run.stderr)
            self.assertIsNone(json.loads(run.stdout)['actual_savings'])


class CacheTradeoffTests(unittest.TestCase):
    def fixture(self):
        storage=dict(schema_version=1,provider='github-actions',basis='conditional_scenario',
            window_start_s=0,window_end_s=3600,repositories=[
            dict(repository='repo',history_complete=True,cache_allowance_bytes=0)],
            inventory=[dict(repository='repo',kind='cache',id='c')],
            objects=[dict(repository='repo',kind='cache',id='c',stored_bytes=10**9,
                          created_s=0,removed_s=None,lifecycle_known=True)],
            pricing=dict(source='fictional',retrieved_on='2026-01-01',currency='USD',
                         bytes_per_gb=10**9,artifact_micros_per_gb_hour=0,cache_micros_per_gb_hour=100))
        job=dict(id='build',start_s=100,outcome='hit',cache_id='c',restore_seconds=10,
                 rebuild_seconds=0,save_seconds=0,queue_seconds=0,transfer_micros=0,obligations=['test'])
        baseline=dict(workload_sha256='a'*64,storage=storage,jobs=[job])
        candidate=copy.deepcopy(baseline)
        candidate['storage'].update(inventory=[],objects=[])
        candidate['jobs'][0].update(outcome='bypass',cache_id=None,restore_seconds=0,rebuild_seconds=120)
        return dict(schema_version=1,workload_sha256='a'*64,scope_complete=True,
                    expected_jobs=[dict(id='build',repository='repo',sku='linux',fixed_work_seconds=20,
                         max_latency_seconds=200,obligations=['test'],eligible_cache_ids=['c'])],
                    compute_pricing=dict(source='fictional',retrieved_on='2026-01-01',currency='USD',
                                         rates_micros_per_minute={'linux':100}),
                    baseline=baseline,candidate=candidate)

    def test_retention_cheaper_than_rebuild_despite_storage_cost(self):
        r=m.cache_tradeoff(self.fixture())
        self.assertEqual(r['status'],'CACHE_TRADEOFF_MODELED_AS_SUPPLIED')
        self.assertEqual(r['lower_modeled_rate_sensitivity'],'baseline')
        self.assertEqual(r['baseline_minus_candidate_micros'],dict(numerator=-100,denominator=1))
        self.assertEqual(r['policies'][0]['allocated_seconds'],30)
        self.assertIsNone(r['actual_savings'])
        self.assertFalse(r['obligations_verified'])

    def test_expensive_cache_changes_preference(self):
        d=self.fixture()
        for k in ('baseline','candidate'):d[k]['storage']['pricing']['cache_micros_per_gb_hour']=1000
        r=m.cache_tradeoff(d)
        self.assertEqual(r['lower_modeled_rate_sensitivity'],'candidate')
        self.assertEqual(r['baseline_minus_candidate_micros']['numerator'],800)

    def test_allowance_and_transfer_change_cost_not_minutes(self):
        d=self.fixture()
        for k in ('baseline','candidate'):d[k]['storage']['repositories'][0]['cache_allowance_bytes']=10**9
        d['baseline']['jobs'][0]['transfer_micros']=300
        r=m.cache_tradeoff(d)
        self.assertEqual(r['lower_modeled_rate_sensitivity'],'candidate')
        self.assertEqual(r['policies'][0]['cache_rate_sensitivity']['numerator'],0)
        self.assertEqual(r['policies'][0]['allocated_seconds'],30)

    def test_missing_job_or_changed_obligations_holds(self):
        d=self.fixture();d['candidate']['jobs'][0]['obligations']=[]
        r=m.cache_tradeoff(d)
        self.assertIn('CACHE_OBLIGATION_DRIFT:candidate:build',r['issues'])
        self.assertIsNone(r['baseline_minus_candidate_micros'])
        d=self.fixture();d['expected_jobs'].append(dict(d['expected_jobs'][0],id='other'))
        self.assertIn('CACHE_JOB_COVERAGE_MISMATCH:candidate',m.cache_tradeoff(d)['issues'])

    def test_latency_budget_and_unknown_transfer_hold(self):
        d=self.fixture();d['candidate']['jobs'][0].update(queue_seconds=90,transfer_micros=None)
        r=m.cache_tradeoff(d)
        self.assertIn('CACHE_LATENCY_BUDGET_EXCEEDED:candidate:build',r['issues'])
        self.assertIn('CACHE_TRANSFER_COST_UNKNOWN:candidate:build',r['issues'])

    def test_ineligible_future_or_evicted_cache_cannot_support_hit(self):
        for patch in (dict(created_s=101),dict(removed_s=105)):
            d=self.fixture();d['baseline']['storage']['objects'][0].update(patch)
            self.assertIn('CACHE_HIT_NOT_SUPPORTED:baseline:build',m.cache_tradeoff(d)['issues'])
        d=self.fixture();d['expected_jobs'][0]['eligible_cache_ids']=[]
        self.assertIn('CACHE_HIT_NOT_SUPPORTED:baseline:build',m.cache_tradeoff(d)['issues'])

    def test_artifact_retention_cannot_fund_cache_policy(self):
        d=self.fixture();s=d['baseline']['storage']
        s['inventory'].append(dict(repository='repo',kind='artifact',id='protected'))
        s['objects'].append(dict(repository='repo',kind='artifact',id='protected',
            stored_bytes=100,created_s=0,removed_s=None,lifecycle_known=True))
        self.assertIn('CACHE_ARTIFACT_LIFECYCLE_DRIFT',m.cache_tradeoff(d)['issues'])

    def test_rate_scope_and_window_drift_hold(self):
        d=self.fixture();s=d['candidate']['storage']
        s['repositories'][0]['cache_allowance_bytes']=1
        s['pricing']['cache_micros_per_gb_hour']=0
        s['window_end_s']=7200
        r=m.cache_tradeoff(d)
        for issue in ('CACHE_REPOSITORY_OR_ALLOWANCE_DRIFT','CACHE_STORAGE_PRICING_DRIFT','CACHE_WINDOW_MISMATCH'):
            self.assertIn(issue,r['issues'])

    def test_unknown_storage_and_workload_drift_hold(self):
        d=self.fixture();d['candidate']['workload_sha256']='b'*64
        d['baseline']['storage']['repositories'][0]['history_complete']=False
        r=m.cache_tradeoff(d)
        self.assertIn('CACHE_WORKLOAD_MISMATCH:candidate',r['issues'])
        self.assertIn('CACHE_STORAGE_HOLD:baseline',r['issues'])
        self.assertIsNone(r['policies'][0]['combined_rate_sensitivity'])

    def test_miss_rebuild_cannot_disappear_and_cli_hold(self):
        import tempfile,json,subprocess,sys
        d=self.fixture();d['candidate']['jobs'][0]['rebuild_seconds']=0
        self.assertIn('CACHE_REBUILD_UNACCOUNTED:candidate:build',m.cache_tradeoff(d)['issues'])
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'tradeoff.json';p.write_text(json.dumps(d))
            run=subprocess.run([sys.executable,str(PATH),'--cache-tradeoff',str(p)],
                               capture_output=True,text=True,timeout=10)
            self.assertEqual(run.returncode,3,run.stderr)
            self.assertIsNone(json.loads(run.stdout)['lower_modeled_rate_sensitivity'])


class BoundEconomicReplayTests(unittest.TestCase):
    def lanes(self,d):
        return dict(schema_version=1,provider=d['provider'],repository=d['repository'],
                    run_inventory_sha256=m.receipt_digest(d['inventory']),origin='fictional-independent-roster',
                    rows=[dict(run_id=a['run_id'],attempt=a['attempt'],job_id=j['id'],
                               name=j['name'],lane=j['name'])
                          for a in d['attempts'] for p in a['pages'] for j in p['jobs']])

    def test_stable_lane_separate_from_display_name_and_canonical_time(self):
        d=case();d['attempts'][1]['pages'][0]['jobs'][0]['started_at']='2025-12-31T19:00:00-05:00'
        r=m.evaluate(d,self.lanes(d))
        self.assertEqual(r['totals']['carried'],1)
        self.assertEqual(r['totals']['allocated_micros'],141000000)
        self.assertEqual(r['lane_binding'],'INDEPENDENT_INVENTORY_AS_SUPPLIED')
        self.assertEqual(m.evaluate(d)['lane_binding'],'DISPLAY_NAME_CANDIDATE_ONLY')

    def test_parallel_same_name_distinct_lanes_and_unmapped_relabel(self):
        d=case();a=d['attempts'][0];a['pages'][0]['jobs'].append(job(9))
        a['total_count']=a['pages'][0]['total_count']=4
        lanes=self.lanes(d)
        next(x for x in lanes['rows'] if x['job_id']==9)['lane']='gate-parallel'
        self.assertEqual(m.evaluate(d,lanes)['totals']['executions'],4)
        d['attempts'][1]['pages'][0]['jobs'][0]['name']='fabricated'
        with self.assertRaisesRegex(m.Hold,'lane binding'):m.evaluate(d,lanes)

    def test_foreign_or_duplicate_or_wrong_inventory_lane_refused(self):
        d=case();lanes=self.lanes(d);lanes['rows'].pop()
        with self.assertRaisesRegex(m.Hold,'lane binding'):m.evaluate(d,lanes)
        lanes=self.lanes(d);lanes['rows'].append(dict(lanes['rows'][0],job_id=999))
        with self.assertRaisesRegex(m.Hold,'foreign or missing'):m.evaluate(d,lanes)
        lanes=self.lanes(d);lanes['rows'].append(lanes['rows'][0])
        with self.assertRaisesRegex(m.Hold,'duplicate lane'):m.evaluate(d,lanes)

    def test_attempt_counts_independent_of_rows(self):
        d=case();d['inventory'].append(dict(run_id=2,head='b'*40,attempt_count=1))
        d['attempts'].append(dict(envelope(1,[]),run_id=2,head='b'*40))
        r=m.evaluate(d,self.lanes(d))
        self.assertEqual((r['attempts'],r['attempts_with_job_rows'],r['runs_without_job_rows']),(3,2,1))

    def test_unallocated_identity_collision_in_either_order(self):
        for at in (0,1):
            d=case();a=d['attempts'][at]
            a['pages'][0]['jobs'].append(job(99,runner_id=None,sku=None,conclusion='cancelled'))
            a['total_count']+=1;a['pages'][0]['total_count']+=1
            with self.assertRaisesRegex(m.Hold,'unallocated row conflicts'):m.evaluate(d,self.lanes(d))

    def test_partial_unallocated_timestamp_still_validated(self):
        d=case();j=d['attempts'][0]['pages'][0]['jobs'][2]
        j.update(started_at='2026-01-01T00:00:00',completed_at=None)
        with self.assertRaisesRegex(m.Hold,'timezone'):m.evaluate(d,self.lanes(d))

    def test_fixed_replay_binds_every_file_and_expected_totals(self):
        import hashlib,json,tempfile,subprocess,sys
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);obs=root/'observations.json';lanes=root/'lanes.json';exp=root/'expect.json'
            d=case();l=self.lanes(d)
            def write(p,v):
                p.write_text(json.dumps(v),encoding='utf-8')
                return hashlib.sha256(p.read_bytes()).hexdigest()
            e=dict(schema_version=1,observations_sha256=write(obs,d),lanes_sha256=write(lanes,l),
                   expected_report_sha256=m.receipt_digest(m.evaluate(d,l)))
            pin=write(exp,e)
            cmd=[sys.executable,str(PATH),'--replay',str(obs),'--lanes',str(lanes),
                 '--expect',str(exp),'--expect-sha256',pin]
            good=subprocess.run(cmd,capture_output=True,text=True,timeout=10)
            self.assertEqual(good.returncode,0,good.stderr)
            self.assertEqual(json.loads(good.stdout)['replay_status'],'FIXED_CORPUS_REPRODUCED_AS_SUPPLIED')
            for p in (obs,lanes,exp):
                old=p.read_bytes();p.write_bytes(old+b' ')
                bad=subprocess.run(cmd,capture_output=True,text=True,timeout=10)
                self.assertEqual(bad.returncode,2,bad.stderr)
                self.assertEqual(bad.stdout,'')
                self.assertIn('binding:',bad.stderr)
                p.write_bytes(old)
            e['expected_report_sha256']='0'*64
            pin=write(exp,e)
            with self.assertRaisesRegex(m.Hold,'expected report mismatch'):
                m.replay(obs,lanes,exp,pin)


class TemporalScopeTests(unittest.TestCase):
    def fixture(self,offset=0):
        d=case()
        for r in d['inventory']:r['run_id']+=offset
        for a in d['attempts']:
            a['run_id']+=offset
            for p in a['pages']:
                for j in p['jobs']:j['run_id']+=offset
        l=BoundEconomicReplayTests().lanes(d)
        return dict(schema_version=1,observations=d,lanes=l,accounting_sha256=m.receipt_digest(m.evaluate(d,l)),
                    attribution=dict(complete=True,cohort_origin='fictional-independent',
                        prs=[dict(pr_id=1+offset,match_id='unit-a',workload_sha256='f'*64,
                            final_head='a'*40,merged_at='2026-01-01T00:00:30Z',
                            expected_obligations=['verify'])],
                        runs=[dict(run_id=1+offset,pr_id=1+offset,head='a'*40,event='pull_request')],
                        executions=[dict(run_id=1+offset,attempt=at,job_id=j,obligations=obs)
                                    for at,j,obs in [(1,1,['verify']),(1,2,[]),(2,4,[])]]))

    def test_conservation_and_separate_four_scopes(self):
        r=m.temporal_scopes(self.fixture())
        self.assertEqual(r['scope_totals_allocated_micros'],{
            'exact-final-head':141000000,'strictly-premerge':50000000,
            'obligation-complete':61000000,'full-lifecycle':141000000})
        self.assertEqual(r['prs'][0]['postmerge_micros'],91000000)
        self.assertEqual(len(r['executions']),3)
        for e in r['executions']:
            self.assertEqual(e['premerge_micros']+e['postmerge_micros'],e['allocated_micros'])
        self.assertTrue(r['conservation_verified'])
        self.assertFalse(r['provider_authenticated'])

    def test_merge_boundaries_and_event_not_temporal(self):
        d=self.fixture();d['attribution']['prs'][0]['merged_at']='2025-12-31T19:01:01-05:00'
        d['attribution']['runs'][0]['event']='push'
        r=m.temporal_scopes(d)
        self.assertEqual(r['scope_totals_allocated_micros']['strictly-premerge'],82000000)
        self.assertEqual(r['prs'][0]['postmerge_micros'],59000000)

    def test_old_head_is_full_lifecycle_but_not_final_head(self):
        d=self.fixture();a=dict(envelope(1,[job(9,run_id=2,head='b'*40)]),run_id=2,head='b'*40)
        obs=d['observations'];obs['inventory'].append(dict(run_id=2,head='b'*40,attempt_count=1));obs['attempts'].append(a)
        d['lanes']=BoundEconomicReplayTests().lanes(obs);d['accounting_sha256']=m.receipt_digest(m.evaluate(obs,d['lanes']))
        d['attribution']['runs'].append(dict(run_id=2,pr_id=1,head='b'*40,event='push'))
        d['attribution']['executions'].append(dict(run_id=2,attempt=1,job_id=9,obligations=[]))
        r=m.temporal_scopes(d)
        self.assertEqual(r['scope_totals_allocated_micros']['exact-final-head'],141000000)
        self.assertEqual(r['scope_totals_allocated_micros']['full-lifecycle'],202000000)

    def test_missing_and_carried_execution_attribution_refused(self):
        d=self.fixture();d['attribution']['executions'].pop()
        with self.assertRaisesRegex(m.Hold,'execution attribution coverage'):m.temporal_scopes(d)
        d=self.fixture();d['attribution']['executions'].append(dict(run_id=1,attempt=2,job_id=3,obligations=['verify']))
        with self.assertRaisesRegex(m.Hold,'execution attribution coverage'):m.temporal_scopes(d)

    def test_no_successful_obligation_or_frozen_drift_refused(self):
        d=self.fixture();d['attribution']['executions'][0]['obligations']=[]
        d['attribution']['executions'][1]['obligations']=['verify']
        with self.assertRaisesRegex(m.Hold,'obligation success coverage'):m.temporal_scopes(d)
        d=self.fixture();d['accounting_sha256']='0'*64
        with self.assertRaisesRegex(m.Hold,'frozen accounting'):m.temporal_scopes(d)

    def comparison(self):
        return dict(schema_version=1,baseline_scope='strictly-premerge',candidate_scope='strictly-premerge',
                    comparable_workload=True,baseline=self.fixture(),candidate=self.fixture(10))

    def test_same_scope_comparison_and_cross_scope_refusal(self):
        d=self.comparison()
        self.assertEqual(m.compare_temporal_scopes(d)['baseline_minus_candidate_micros'],0)
        d['candidate_scope']='exact-final-head'
        with self.assertRaisesRegex(m.Hold,'cross-scope'):m.compare_temporal_scopes(d)

    def test_matched_cohort_and_independent_runs_required(self):
        d=self.comparison();d['candidate']['attribution']['prs'][0]['workload_sha256']='e'*64
        with self.assertRaisesRegex(m.Hold,'workload or obligation'):m.compare_temporal_scopes(d)
        d=self.comparison();d['candidate']=copy.deepcopy(d['baseline'])
        with self.assertRaisesRegex(m.Hold,'reused provider run'):m.compare_temporal_scopes(d)

    def test_pinned_cli_refuses_modified_bytes_and_cross_scope_without_totals(self):
        import hashlib,json,tempfile,subprocess,sys
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'scope.json';p.write_text(json.dumps(self.fixture()))
            pin=hashlib.sha256(p.read_bytes()).hexdigest()
            cmd=[sys.executable,str(PATH),'--temporal-scopes',str(p),'--expect-sha256',pin]
            good=subprocess.run(cmd,capture_output=True,text=True,timeout=10)
            self.assertEqual(good.returncode,0,good.stderr)
            self.assertEqual(json.loads(good.stdout)['input_sha256'],pin)
            p.write_bytes(p.read_bytes()+b' ')
            bad=subprocess.run(cmd,capture_output=True,text=True,timeout=10)
            self.assertEqual(bad.returncode,2);self.assertEqual(bad.stdout,'')
            d=self.comparison();d['candidate_scope']='full-lifecycle';p.write_text(json.dumps(d))
            bad=subprocess.run([sys.executable,str(PATH),'--scope-compare',str(p),
                '--expect-sha256',hashlib.sha256(p.read_bytes()).hexdigest()],capture_output=True,text=True,timeout=10)
            self.assertEqual(bad.returncode,2);self.assertEqual(bad.stdout,'')


class CorrectionLedgerTests(unittest.TestCase):
    def fixture(self):
        original=TemporalScopeTests().fixture()
        corrected=copy.deepcopy(original)
        # Synthetic correction: original failed native execution was 20s,
        # independent evidence corrects it to 25s. Do not call it a saving.
        corrected['observations']['attempts'][0]['pages'][0]['jobs'][1]['completed_at']='2026-01-01T00:00:25Z'
        corrected['accounting_sha256']=m.receipt_digest(m.evaluate(corrected['observations'],corrected['lanes']))
        frozen=m.temporal_scopes(original)
        rows=[dict(pr_id=1,metric=k,frozen_micros=v,corrected_micros=v+5000000,
                   delta_micros=5000000,cause='fictional timestamp correction',evidence_sha256='c'*64)
              for k,v in [('exact-final-head',141000000),('strictly-premerge',50000000),
                          ('full-lifecycle',141000000),('exact_head_premerge',50000000)]]
        return dict(schema_version=1,frozen=original,corrected=corrected,scope='full-lifecycle',
                    corrections=rows),m.receipt_digest(frozen)

    def test_frozen_and_corrected_preserved(self):
        d,pin=self.fixture();saved=copy.deepcopy(d)
        r=m.correction_ledger(d,pin)
        self.assertEqual(r['frozen_scope_totals_allocated_micros']['full-lifecycle'],141000000)
        self.assertEqual(r['corrected_scope_totals_allocated_micros']['full-lifecycle'],146000000)
        self.assertEqual(r['corrected_minus_frozen_micros']['obligation-complete'],0)
        self.assertEqual(d,saved)
        self.assertIsNone(r['actual_savings'])
        self.assertFalse(r['overwrite_authorized'])

    def test_missing_duplicate_and_false_delta_refused(self):
        d,pin=self.fixture();d['corrections'].pop()
        with self.assertRaisesRegex(m.Hold,'missing changed figure'):m.correction_ledger(d,pin)
        d,pin=self.fixture();d['corrections'].append(d['corrections'][0])
        with self.assertRaisesRegex(m.Hold,'duplicate'):m.correction_ledger(d,pin)
        d,pin=self.fixture();d['corrections'][0]['delta_micros']=-5000000
        with self.assertRaisesRegex(m.Hold,'arithmetic mismatch'):m.correction_ledger(d,pin)

    def test_missing_cause_and_evidence_refused(self):
        for field,value in [('cause',''),('evidence_sha256','unknown')]:
            d,pin=self.fixture();d['corrections'][0][field]=value
            with self.assertRaisesRegex(m.Hold,'cause and evidence'):m.correction_ledger(d,pin)

    def test_frozen_pin_and_context_drift_refused(self):
        d,pin=self.fixture()
        with self.assertRaisesRegex(m.Hold,'frozen report drift'):m.correction_ledger(d,'0'*64)
        d['corrected']['attribution']['prs'][0]['merged_at']='2026-01-01T00:00:31Z'
        with self.assertRaisesRegex(m.Hold,'measurement context drift'):m.correction_ledger(d,pin)

    def test_cli_pinned_ledger_and_tamper(self):
        import hashlib,json,tempfile,subprocess,sys
        d,pin=self.fixture()
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'correction.json';p.write_text(json.dumps(d))
            cmd=[sys.executable,str(PATH),'--correction-ledger',str(p),
                 '--expect-sha256',hashlib.sha256(p.read_bytes()).hexdigest(),'--frozen-sha256',pin]
            good=subprocess.run(cmd,capture_output=True,text=True,timeout=10)
            self.assertEqual(good.returncode,0,good.stderr)
            p.write_bytes(p.read_bytes()+b' ')
            bad=subprocess.run(cmd,capture_output=True,text=True,timeout=10)
            self.assertEqual(bad.returncode,2)
            self.assertEqual(bad.stdout,'')


class DatedEconomicTests(unittest.TestCase):
    def fixture(self):
        d=case();lanes=BoundEconomicReplayTests().lanes(d);pin=m.receipt_digest(m.evaluate(d,lanes))
        models=[]
        for kind,rate in [('public-standard',0),('private-standard',100),('nominal-larger',200),('self-hosted',50)]:
            models.append(dict(kind=kind,pricing=dict(source='fictional',retrieved_on='2026-02-01',currency='USD',
                rates_micros_per_minute={'target-x64':rate,'target-native':rate*3}),
                effective_from='2026-02-01',effective_through='2026-02-28',
                mapping=[dict(observed_sku='fictional-x64',modeled_sku='target-x64'),
                         dict(observed_sku='fictional-native',modeled_sku='target-native')],
                eligibility_evidence='fictional-policy',infrastructure_tco=None))
        return dict(schema_version=1,observations=d,lanes=lanes,accounting_sha256=pin,models=models)

    def test_four_separate_cost_models_and_dated_sensitivity(self):
        r=m.economic_scenarios(self.fixture())
        self.assertEqual(r['allocated_micros'],141000000)
        self.assertEqual(r['modeled_billable_equivalent_minutes'],4)
        self.assertEqual([x['provider_platform_compute_equivalent_micros'] for x in r['models']],[0,600,1200,300])
        self.assertTrue(all(x['cross_period_rate_sensitivity'] for x in r['models']))
        self.assertTrue(r['models'][2]['nominal_hardware_mapping'])
        self.assertIsNone(r['models'][3]['infrastructure_tco_micros'])
        self.assertIsNone(r['models'][3]['platform_plus_infrastructure_micros'])
        self.assertEqual(r['actual_billed_usage'],'UNAVAILABLE')

    def test_tco_separate_scope_and_currency(self):
        d=self.fixture();x=d['models'][3]
        x['infrastructure_tco']=dict(amount_micros=99,currency='USD',accounting_sha256=d['accounting_sha256'],
            evidence_sha256='b'*64,basis='measured-as-supplied')
        r=m.economic_scenarios(d)['models'][3]
        self.assertEqual(r['infrastructure_tco_micros'],99)
        self.assertEqual(r['platform_plus_infrastructure_micros'],399)
        x['infrastructure_tco']['accounting_sha256']='0'*64
        with self.assertRaisesRegex(m.Hold,'TCO scope'):m.economic_scenarios(d)

    def test_missing_sku_or_public_nonzero_or_currency_drift_refused(self):
        d=self.fixture();d['models'][1]['mapping'].pop()
        with self.assertRaisesRegex(m.Hold,'SKU mapping'):m.economic_scenarios(d)
        d=self.fixture();d['models'][0]['pricing']['rates_micros_per_minute']['target-x64']=1
        with self.assertRaisesRegex(m.Hold,'zero rate'):m.economic_scenarios(d)
        d=self.fixture();d['models'][1]['pricing']['currency']='EUR'
        with self.assertRaisesRegex(m.Hold,'currency mismatch'):m.economic_scenarios(d)

    def test_rate_period_in_scope_and_frozen_digest(self):
        d=self.fixture();d['models'][0].update(effective_from='2026-01-01',effective_through='2026-01-31')
        self.assertFalse(m.economic_scenarios(d)['models'][0]['cross_period_rate_sensitivity'])
        d['accounting_sha256']='0'*64
        with self.assertRaisesRegex(m.Hold,'frozen accounting'):m.economic_scenarios(d)


class AccountingRestatementTests(unittest.TestCase):
    def fixture(self):
        d=case();l=BoundEconomicReplayTests().lanes(d);b=dict(observations=d,lanes=l)
        c=copy.deepcopy(b);c['observations']['attempts'][0]['pages'][0]['jobs'][1]['completed_at']='2026-01-01T00:00:25Z'
        rows=[dict(metric=k,frozen=v,corrected=v+5000000,delta=5000000,cause='timestamp fix',evidence_sha256='c'*64)
              for k,v in [(['totals','allocated_micros'],141000000),(['sku','fictional-x64','allocated_micros'],81000000)]]
        return dict(schema_version=1,frozen=b,corrected=c,mode='same-context',context_changes=[],corrections=rows),m.receipt_digest(m.evaluate(d,l))

    def test_same_context_all_figures_recomputed(self):
        d,pin=self.fixture();r=m.accounting_corrections(d,pin)
        self.assertEqual(r['frozen_report']['totals']['allocated_micros'],141000000)
        self.assertEqual(r['corrected_report']['totals']['allocated_micros'],146000000)
        self.assertTrue(r['comparable_deltas']);self.assertFalse(r['overwrite_authorized'])
        d['corrections'].pop()
        with self.assertRaisesRegex(m.Hold,'missing changed figure'):m.accounting_corrections(d,pin)

    def test_rate_restatement_never_comparably_subtracts(self):
        d,pin=self.fixture();d['corrected']=copy.deepcopy(d['frozen'])
        old=d['frozen']['observations']['pricing'];new=d['corrected']['observations']['pricing']
        new['rates_micros_per_minute']['fictional-native']=11000
        d.update(mode='changed-context-restatement',context_changes=[dict(field='pricing',
            frozen_sha256=m.receipt_digest(old),corrected_sha256=m.receipt_digest(new),
            cause='rate correction',evidence_sha256='a'*64)],corrections=[dict(metric=['modeled_compute_micros'],
            frozen=28000,corrected=29000,delta=None,cause='rate correction',evidence_sha256='a'*64)])
        r=m.accounting_corrections(d,pin);self.assertFalse(r['comparable_deltas'])
        d['corrections'][0]['delta']=1000
        with self.assertRaisesRegex(m.Hold,'figure/delta'):m.accounting_corrections(d,pin)

    def test_unknown_price_never_zero_and_original_pin_required(self):
        d,pin=self.fixture();d['corrected']=copy.deepcopy(d['frozen']);d['corrected']['observations']['pricing']=None
        d.update(mode='changed-context-restatement',context_changes=[dict(field='pricing',
            frozen_sha256=m.receipt_digest(d['frozen']['observations']['pricing']),corrected_sha256=m.receipt_digest(None),
            cause='unavailable policy',evidence_sha256='a'*64)],corrections=[dict(metric=['modeled_compute_micros'],
            frozen=28000,corrected=None,delta=None,cause='unavailable policy',evidence_sha256='a'*64)])
        self.assertIsNone(m.accounting_corrections(d,pin)['corrected_report']['modeled_compute_micros'])
        with self.assertRaisesRegex(m.Hold,'frozen report drift'):m.accounting_corrections(d,'0'*64)
