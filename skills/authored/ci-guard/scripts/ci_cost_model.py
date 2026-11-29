#!/usr/bin/env python3
"""Offline economic lens for complete normalized CI host attempt receipts.

Caller supplies the frozen inventory, page-derived counts, allocation evidence
and optional dated rate table. Consistency is not provider authentication.
No network, workload execution, writes or billing/qualification claims.
Optional disk sampling reads explicit local POSIX filesystem metadata only.
Python 3.9+.
"""
import argparse
from datetime import date, datetime, timezone
from fractions import Fraction
import hashlib
import json
import os
import time
from pathlib import Path
import re
import sys


class Hold(ValueError):
    pass


def require(ok, message):
    if not ok:
        raise Hold(message)


def fields(obj, names):
    require(isinstance(obj, dict) and set(obj) == set(names.split()), 'unexpected receipt schema')


def positive(value):
    return type(value) is int and 0 < value <= 2**53


def identifier(value):
    return isinstance(value, str) and 0 < len(value) <= 256 and value == value.strip()


def instant(value):
    require(isinstance(value, str), 'timestamp required')
    t = datetime.fromisoformat(value.replace('Z', '+00:00'))
    require(t.utcoffset() is not None, 'timestamp timezone required')
    return t.astimezone(timezone.utc)


def micros(delta):
    return (delta.days * 86400 + delta.seconds) * 1000000 + delta.microseconds


def rate_table(model):
    if model is None:
        return None
    fields(model, 'source retrieved_on currency rates_micros_per_minute')
    require(identifier(model['source']), 'rate source required')
    require(isinstance(model['retrieved_on'], str) and date.fromisoformat(model['retrieved_on']).isoformat() == model['retrieved_on'], 'rate date required')
    require(isinstance(model['currency'], str) and re.fullmatch('[A-Z]{3}', model['currency']), 'currency required')
    rates = model['rates_micros_per_minute']
    require(isinstance(rates, dict) and rates and all(identifier(k) and type(v) is int and 0 <= v <= 10**12 for k, v in rates.items()), 'invalid rate table')
    return rates


def lane_bindings(data, inventory):
    """Independent declared mapping of each attempt row to its stable lane."""
    fields(inventory,'schema_version provider repository run_inventory_sha256 origin rows')
    require(type(inventory['schema_version']) is int and inventory['schema_version']==1,
            'unsupported lane inventory schema')
    require(inventory['provider']==data['provider'] and inventory['repository']==data['repository']
            and inventory['run_inventory_sha256']==receipt_digest(data['inventory']),
            'lane inventory scope mismatch')
    require(identifier(inventory['origin']),'independent lane inventory origin required')
    require(isinstance(inventory['rows'],list) and len(inventory['rows'])<=100000,
            'invalid lane roster')
    result={}
    for x in inventory['rows']:
        fields(x,'run_id attempt job_id name lane')
        k=(x['run_id'],x['attempt'],x['job_id'])
        require(all(positive(v) for v in k) and k not in result and
                identifier(x['name']) and identifier(x['lane']),'invalid or duplicate lane binding')
        result[k]=(x['name'],x['lane'])
    return result


def evaluate(data, lane_inventory=None, execution_rows=None):
    fields(data, 'schema_version provider repository inventory attempts pricing')
    require(type(data['schema_version']) is int and data['schema_version'] == 1, 'unsupported schema')
    require(identifier(data['provider']) and identifier(data['repository']), 'provider/repository scope required')
    require(isinstance(data['inventory'], list) and 0 < len(data['inventory']) <= 500, 'bounded nonempty inventory required')
    expected = {}
    for r in data['inventory']:
        fields(r, 'run_id head attempt_count')
        require(positive(r['run_id']) and positive(r['attempt_count']) and r['attempt_count'] <= 20, 'invalid run or attempt count')
        require(isinstance(r['head'], str) and re.fullmatch('[0-9a-f]{40}|[0-9a-f]{64}', r['head']), 'exact source required')
        require(r['run_id'] not in expected, 'duplicate inventory run')
        expected[r['run_id']] = (r['head'], r['attempt_count'])
    require(isinstance(data['attempts'], list) and len(data['attempts']) <= 1000, 'bounded attempts required')
    envelopes = {}
    for a in data['attempts']:
        fields(a, 'run_id attempt head total_count per_page pages')
        rid, at = a['run_id'], a['attempt']
        require(positive(rid) and positive(at) and rid in expected and at <= expected[rid][1] and a['head'] == expected[rid][0], 'foreign attempt/source')
        require((rid, at) not in envelopes, 'duplicate attempt envelope')
        envelopes[rid, at] = a
    require(set(envelopes) == {(r, a) for r, (_, n) in expected.items() for a in range(1, n+1)}, 'missing attempt envelope (including empty attempts)')
    rates = rate_table(data['pricing'])
    bindings=lane_bindings(data,lane_inventory) if lane_inventory is not None else None
    seen_bindings=set()
    represented=set()
    unallocated_keys=set()
    totals = dict(rows=0, executions=0, carried=0, unallocated=0, unallocated_negative_intervals=0, unallocated_cancel_interval_micros=0, allocated_micros=0, rounded_minutes=0)
    by_sku, origins, row_ids, windows = {}, {}, {}, {}
    for (rid, at), a in sorted(envelopes.items()):
        count, per, pages = a['total_count'], a['per_page'], a['pages']
        require(type(count) is int and 0 <= count <= 2000 and isinstance(pages, list) and 0 < len(pages) <= 100, 'invalid page inventory')
        require(type(per) is int and 1 <= per <= 100 and len(pages) == max(1, (count+per-1)//per), 'incomplete page sequence')
        jobs = []
        for n, p in enumerate(pages, 1):
            fields(p, 'page total_count jobs')
            require(type(p['page']) is int and p['page'] == n and type(p['total_count']) is int and p['total_count'] == count and isinstance(p['jobs'], list) and len(p['jobs']) == min(per, count-(n-1)*per), 'invalid page sequence/count')
            require(p['jobs'] or (count == 0 and len(pages) == 1), 'unexpected empty page')
            jobs.extend(p['jobs'])
        require(len(jobs) == count, 'incomplete attempt jobs')
        ids = set()
        if jobs:represented.add((rid,at))
        for j in jobs:
            fields(j, 'id run_id head name labels runner_id sku started_at completed_at status conclusion')
            jid = j['id']
            require(positive(jid) and jid not in ids and type(j['run_id']) is int and j['run_id'] == rid and j['head'] == a['head'], 'duplicate job or foreign source')
            ids.add(jid)
            require(j['status'] == 'completed' and j['conclusion'] in ('success','failure','cancelled','skipped','timed_out'), 'nonterminal/unknown conclusion')
            require(identifier(j['name']) and isinstance(j['labels'], list) and all(identifier(x) for x in j['labels']) and len(set(j['labels'])) == len(j['labels']), 'invalid job identity/labels')
            lane=j['name']
            if bindings is not None:
                binding_key=(rid,at,jid)
                binding=bindings.get(binding_key)
                require(binding is not None and binding[0]==j['name'],'missing or mismatched lane binding')
                lane=binding[1]
                seen_bindings.add(binding_key)
            runner = j['runner_id']
            require(runner is None or (type(runner) is int and runner == 0) or positive(runner), 'invalid runner identity')
            totals['rows'] += 1
            if not runner:
                require(j['conclusion'] in ('skipped','cancelled') and j['sku'] is None, 'invalid unallocated job')
                require(jid not in row_ids, 'reused unallocated row identity')
                row_ids[jid] = (rid, at)
                totals['unallocated'] += 1
                start=instant(j['started_at']) if j['started_at'] is not None else None
                end=instant(j['completed_at']) if j['completed_at'] is not None else None
                if start is not None and end is not None:
                    unallocated_keys.add((rid,lane,start,end))
                    elapsed = micros(end-start)
                    if elapsed < 0:
                        totals['unallocated_negative_intervals'] += 1
                    elif j['conclusion'] == 'cancelled':
                        totals['unallocated_cancel_interval_micros'] += elapsed
                continue
            require(j['conclusion'] != 'skipped' and identifier(j['sku']), 'invalid allocated job/SKU')
            start, end = instant(j['started_at']), instant(j['completed_at'])
            elapsed = micros(end-start)
            require(elapsed >= 0, 'negative allocated duration')
            key = (rid, lane, start, end)
            signature = (runner, j['sku'], tuple(sorted(j['labels'])),j['name'])
            if jid in row_ids:
                require(row_ids[jid] == key and key in origins, 'conflicting job row identity')
            row_ids[jid] = key
            if key in origins:
                sig, outcome, seen = origins[key]
                require(sig == signature and outcome == j['conclusion'] == 'success' and at not in seen, 'ambiguous carried execution')
                seen.add(at)
                totals['carried'] += 1
                continue
            prior = windows.setdefault((rid, lane), [])
            require(all(end <= s or start >= e for s,e in prior), 'overlapping execution identity')
            prior.append((start,end))
            origins[key] = (signature, j['conclusion'], {at})
            if execution_rows is not None:
                execution_rows.append(dict(run_id=rid,attempt=at,job_id=jid,lane=lane,
                    head=j['head'],start=start,end=end,conclusion=j['conclusion']))
            rounded = (elapsed + 60000000 - 1)//60000000
            group = by_sku.setdefault(j['sku'], dict(executions=0, allocated_micros=0, rounded_minutes=0))
            for g in (totals, group):
                g['executions'] += 1
                g['allocated_micros'] += elapsed
                g['rounded_minutes'] += rounded
    require(not (set(origins)&unallocated_keys),'unallocated row conflicts with allocated execution')
    if bindings is not None:
        require(seen_bindings==set(bindings),'lane inventory contains foreign or missing rows')
    if rates is not None:
        require(set(by_sku) <= set(rates), 'unknown runner SKU: modeled pricing refused')
    cost = None if rates is None else sum(g['rounded_minutes'] * rates[k] for k,g in by_sku.items())
    return dict(status='ACCOUNTED_AS_SUPPLIED', provenance='NOT_PROVIDER_AUTHENTICATED', provider=data['provider'], repository=data['repository'], runs=len(expected), attempts=len(envelopes),
                attempts_with_job_rows=len(represented),
                runs_without_job_rows=len(set(expected)-{r for r,_ in represented}),
                lane_binding='INDEPENDENT_INVENTORY_AS_SUPPLIED' if bindings is not None else 'DISPLAY_NAME_CANDIDATE_ONLY',
                lane_inventory_sha256=receipt_digest(lane_inventory) if bindings is not None else None,
                totals=totals, by_sku=by_sku, pricing=data['pricing'], modeled_compute_micros=cost, modeled_rounding='CEILING_PER_EXECUTION_MINUTE', actual_billed_minutes=None, actual_invoice=None, infrastructure_tco=None, queue_time_verified=False, qualification_authorized=False)


def disk_capacity(data):
    """Conservative additional-demand envelope for one declared runner job.

    No filesystem inspection, deletion, billing, authorization or claim of
    peak observation. Independent topology and demand evidence are host duties.
    Summing all incremental upper bounds assumes no reclamation or reuse.
    """
    fields(data, 'schema_version source_revision run_id attempt job_id topology_complete domains expected_demands demands')
    require(type(data['schema_version']) is int and data['schema_version'] == 1,
            'unsupported disk capacity schema')
    require(isinstance(data['source_revision'], str) and re.fullmatch(
            '[0-9a-f]{40}|[0-9a-f]{64}', data['source_revision']), 'exact source required')
    require(all(positive(data[k]) for k in ('run_id','attempt','job_id')), 'invalid execution identity')
    require(type(data['topology_complete']) is bool, 'topology completeness must be boolean')
    issues = [] if data['topology_complete'] else ['DISK_TOPOLOGY_INCOMPLETE']

    def quantity(value):
        return type(value) is int and 0 <= value <= 2**63-1

    def rows(value, limit, label):
        require(isinstance(value, list) and 0 < len(value) <= limit, 'invalid '+label)
        return value

    domains, backing = {}, set()
    for d in rows(data['domains'], 128, 'disk domains'):
        fields(d, 'id backing_id effective_free_bytes reserve_bytes inode_state effective_free_inodes reserve_inodes quota_known')
        require(identifier(d['id']) and identifier(d['backing_id']) and d['id'] not in domains,
                'invalid or duplicate disk domain')
        if d['backing_id'] in backing:
            issues.append('SHARED_BACKING_UNRESOLVED')
        backing.add(d['backing_id'])
        require(type(d['quota_known']) is bool and d['inode_state'] in ('known','not_applicable','unknown'),
                'invalid quota/inode evidence')
        require(d['effective_free_bytes'] is None or quantity(d['effective_free_bytes']),
                'invalid free byte count')
        require(quantity(d['reserve_bytes']) and d['reserve_bytes'] > 0, 'positive byte reserve required')
        if d['effective_free_bytes'] is None or not d['quota_known']:
            issues.append('EFFECTIVE_DISK_CAPACITY_UNKNOWN:'+d['id'])
        if d['inode_state'] == 'known':
            require(quantity(d['effective_free_inodes']) and quantity(d['reserve_inodes'])
                    and d['reserve_inodes'] > 0, 'invalid inode capacity/reserve')
        else:
            require(d['effective_free_inodes'] is None and d['reserve_inodes'] is None,
                    'unknown or inapplicable inodes must be null')
            if d['inode_state'] == 'unknown':
                issues.append('INODE_CAPACITY_UNKNOWN:'+d['id'])
        domains[d['id']] = d
    expected = set()
    for x in rows(data['expected_demands'], 4096, 'independent demand roster'):
        fields(x, 'phase domain')
        require(identifier(x['phase']) and identifier(x['domain']), 'invalid demand identity')
        k = (x['phase'], x['domain'])
        require(k not in expected, 'duplicate expected demand')
        expected.add(k)
        if k[1] not in domains:
            issues.append('EXPECTED_DISK_DOMAIN_MISSING')
    actual, totals = set(), {k: [0,0] for k in domains}
    unknown = set()
    for x in rows(data['demands'], 4096, 'disk demands'):
        fields(x, 'phase domain additional_bytes additional_inodes evidence')
        require(identifier(x['phase']) and identifier(x['domain']), 'invalid demand identity')
        k = (x['phase'], x['domain'])
        require(k not in actual, 'duplicate disk demand')
        actual.add(k)
        require(x['evidence'] in ('bounded_estimate','observed_upper_bound','unknown'), 'invalid demand evidence')
        require(x['additional_bytes'] is None or quantity(x['additional_bytes']), 'invalid byte demand')
        require(x['additional_inodes'] is None or quantity(x['additional_inodes']), 'invalid inode demand')
        if k not in expected or k[1] not in domains:
            issues.append('FOREIGN_DISK_DEMAND')
            continue
        d = domains[k[1]]
        if (x['evidence'] == 'unknown' or x['additional_bytes'] is None or
                (d['inode_state'] == 'known' and x['additional_inodes'] is None)):
            unknown.add(k[1])
            issues.append('DISK_DEMAND_UNKNOWN:'+k[1])
        else:
            totals[k[1]][0] += x['additional_bytes']
            if d['inode_state'] == 'known':
                totals[k[1]][1] += x['additional_inodes']
        if d['inode_state'] == 'not_applicable':
            require(x['additional_inodes'] is None, 'inapplicable inode demand must be null')
    if expected - actual:
        issues.append('MISSING_DISK_DEMAND')
        unknown.update(k[1] for k in expected-actual)
    reports = []
    for key,d in sorted(domains.items()):
        b,i = totals[key]
        available = d['effective_free_bytes']
        byte_headroom = None if available is None or key in unknown or not d['quota_known'] else available-b-d['reserve_bytes']
        inode_headroom = None if d['inode_state'] != 'known' or key in unknown else d['effective_free_inodes']-i-d['reserve_inodes']
        if byte_headroom is not None and byte_headroom < 0:
            issues.append('DISK_BYTE_RESERVE_BREACH:'+key)
        if inode_headroom is not None and inode_headroom < 0:
            issues.append('DISK_INODE_RESERVE_BREACH:'+key)
        reports.append(dict(domain=key, additional_bytes_upper_bound=None if key in unknown else b,
                            byte_headroom_after_reserve=byte_headroom,
                            inode_headroom_after_reserve=inode_headroom))
    return dict(schema_version=1,status='HOLD' if issues else 'CAPACITY_ENVELOPE_FITS_AS_SUPPLIED',
                issues=sorted(set(issues)), source_revision=data['source_revision'],
                run_id=data['run_id'],attempt=data['attempt'],job_id=data['job_id'],
                domains=reports, model='SUM_INCREMENTAL_UPPER_BOUNDS_NO_RECLAIM_CREDIT',
                topology_authenticated=False, actual_peak_measured=False,
                actual_storage_billing=None, cleanup_authorized=False,
                qualification_authorized=False)


def disk_trace(data):
    """Reconcile supplied samples, never infer an unsampled peak or causation."""
    fields(data, 'schema_version capacity clock job_start_ms job_end_ms max_gap_ms phases samples')
    require(type(data['schema_version']) is int and data['schema_version']==1, 'unsupported trace schema')
    cap=data['capacity']
    pre=disk_capacity(cap)
    require(identifier(data['clock']), 'clock identity required')
    def q(x):
        return type(x) is int and 0<=x<=2**63-1
    start,end,gap=(data[k] for k in ('job_start_ms','job_end_ms','max_gap_ms'))
    require(all(q(x) for x in (start,end,gap)) and start<end and gap>0, 'invalid trace interval')
    require(isinstance(data['phases'],list) and 0<len(data['phases'])<=4096, 'invalid phase intervals')
    require(isinstance(data['samples'],list) and 0<len(data['samples'])<=32768, 'invalid samples')
    issues=[]
    domains={x['id']:x for x in cap['domains']}
    expected={(x['phase'],x['domain']) for x in cap['expected_demands']}
    phases={}
    for x in data['phases']:
        fields(x,'phase domain start_ms end_ms')
        require(identifier(x['phase']) and identifier(x['domain']), 'invalid phase identity')
        k=(x['phase'],x['domain'])
        require(k not in phases, 'duplicate trace phase')
        require(q(x['start_ms']) and q(x['end_ms']) and
                start<=x['start_ms']<x['end_ms']<=end, 'invalid phase interval')
        phases[k]=(x['start_ms'],x['end_ms'])
    if set(phases)!=expected:
        issues.append('TRACE_PHASE_COVERAGE_MISMATCH')
    groups={k:[] for k in domains}
    for x in data['samples']:
        fields(x,'source_revision run_id attempt job_id clock domain backing_id at_ms effective_free_bytes effective_free_inodes')
        require(all(positive(x[k]) for k in ('run_id','attempt','job_id')), 'invalid sample identity')
        require(identifier(x['domain']) and identifier(x['backing_id']) and identifier(x['clock']), 'invalid sample domain/clock')
        require(q(x['at_ms']) and start<=x['at_ms']<=end, 'sample outside execution interval')
        require(x['effective_free_bytes'] is None or q(x['effective_free_bytes']), 'invalid sampled bytes')
        require(x['effective_free_inodes'] is None or q(x['effective_free_inodes']), 'invalid sampled inodes')
        if any(x[k]!=cap[k] for k in ('source_revision','run_id','attempt','job_id')) or x['clock']!=data['clock']:
            issues.append('TRACE_SAMPLE_IDENTITY_MISMATCH')
            continue
        d=domains.get(x['domain'])
        if d is None or x['backing_id']!=d['backing_id']:
            issues.append('TRACE_BACKING_MISMATCH')
            continue
        if d['inode_state']=='not_applicable':
            require(x['effective_free_inodes'] is None, 'inapplicable sampled inodes must be null')
        groups[x['domain']].append(x)
    # Preserve sampled breaches even if later samples recover or coverage fails.
    reports=[]
    for k,d in sorted(domains.items()):
        rows=sorted(groups[k],key=lambda x:x['at_ms'])
        times=[x['at_ms'] for x in rows]
        require(len(times)==len(set(times)), 'duplicate domain sample instant')
        complete=bool(times) and times[0]==start and times[-1]==end and all(
            b-a<=gap for a,b in zip(times,times[1:]))
        if not complete:
            issues.append('TRACE_SAMPLE_GAP:'+k)
        if rows and times[0]==start and (rows[0]['effective_free_bytes']!=d['effective_free_bytes']
                or rows[0]['effective_free_inodes']!=d['effective_free_inodes']):
            issues.append('TRACE_BASELINE_DRIFT:'+k)
        bs=[x['effective_free_bytes'] for x in rows if x['effective_free_bytes'] is not None]
        ins=[x['effective_free_inodes'] for x in rows if x['effective_free_inodes'] is not None]
        if len(bs)!=len(rows) or not d['quota_known']:
            issues.append('TRACE_BYTE_CAPACITY_UNKNOWN:'+k)
        if d['inode_state']=='unknown' or (d['inode_state']=='known' and len(ins)!=len(rows)):
            issues.append('TRACE_INODE_CAPACITY_UNKNOWN:'+k)
        byte_min=min(bs) if bs else None
        inode_min=min(ins) if ins else None
        if byte_min is not None and byte_min<d['reserve_bytes']:
            issues.append('SAMPLED_BYTE_RESERVE_BREACH:'+k)
        if d['inode_state']=='known' and inode_min is not None and inode_min<d['reserve_inodes']:
            issues.append('SAMPLED_INODE_RESERVE_BREACH:'+k)
        phase_reports=[]
        for (phase,domain),(lo,hi) in sorted(phases.items()):
            if domain!=k:continue
            selected=[x for x in rows if lo<=x['at_ms']<=hi]
            if lo not in times or hi not in times:
                issues.append('TRACE_PHASE_BOUNDARY_MISSING:'+phase+':'+k)
            vals=[x['effective_free_bytes'] for x in selected if x['effective_free_bytes'] is not None]
            ivals=[x['effective_free_inodes'] for x in selected if x['effective_free_inodes'] is not None]
            phase_reports.append(dict(phase=phase,samples=len(selected),
                minimum_sampled_free_bytes=min(vals) if vals else None,
                minimum_sampled_free_inodes=min(ivals) if ivals else None))
        reports.append(dict(domain=k,samples=len(rows),sampling_coverage_complete_as_supplied=complete,
            minimum_sampled_free_bytes=byte_min,minimum_sampled_free_inodes=inode_min,
            phase_samples=phase_reports))
    # Do not convert a failing preflight into a pass using retrospective samples.
    if pre['status']=='HOLD':
        issues.append('DECLARED_CAPACITY_PREFLIGHT_HOLD')
    return dict(schema_version=1,status='HOLD' if issues else 'SAMPLED_TRACE_RECONCILED_AS_SUPPLIED',
                issues=sorted(set(issues)),source_revision=cap['source_revision'],
                run_id=cap['run_id'],attempt=cap['attempt'],job_id=cap['job_id'],
                preflight_status=pre['status'],domains=reports,
                evidence='CALLER_SUPPLIED_DISCRETE_SAMPLES_NOT_CONTINUOUS_PEAK',
                provider_authenticated=False,actual_peak_measured=False,
                failure_cause_verified=False,cleanup_authorized=False,
                qualification_authorized=False,actual_storage_billing=None)


def _open_sample_directory(value):
    """Open an explicitly scoped POSIX directory without following links."""
    require(isinstance(value,str) and 0<len(value)<=4096 and value.startswith('/')
            and not value.startswith('//') and '\\' not in value and '\x00' not in value,
            'absolute local POSIX directory required')
    parts=value.split('/')[1:]
    require(parts and all(x not in ('','.','..') for x in parts),
            'non-root normalized directory required')
    flags=os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW
    fd=os.open('/',flags)
    try:
        for part in parts:
            child=os.open(part,flags,dir_fd=fd)
            os.close(fd)
            fd=child
        return fd
    except BaseException:
        os.close(fd)
        raise


def disk_sample(data):
    """One bounded raw filesystem snapshot; no workload, quota or peak proof."""
    fields(data,'schema_version source_revision run_id attempt job_id clock domains')
    require(type(data['schema_version']) is int and data['schema_version']==1,
            'unsupported sample schema')
    require(isinstance(data['source_revision'],str) and re.fullmatch(
            '[0-9a-f]{40}|[0-9a-f]{64}',data['source_revision']),'exact source required')
    require(all(positive(data[k]) for k in ('run_id','attempt','job_id')),
            'invalid execution identity')
    require(identifier(data['clock']),'declared clock identity required')
    require(isinstance(data['domains'],list) and 0<len(data['domains'])<=32,
            'bounded nonempty sample domains required')
    def q(x):
        return type(x) is int and 0<=x<=2**63-1
    seen=set()
    for d in data['domains']:
        fields(d,'id backing_id path expected_device')
        require(identifier(d['id']) and identifier(d['backing_id']) and d['id'] not in seen,
                'invalid or duplicate domain')
        require(q(d['expected_device']),'independent expected device required')
        require(isinstance(d['path'],str) and 0<len(d['path'])<=4096,
                'bounded directory required')
        seen.add(d['id'])
    issues=[]
    output=[]
    supported=(os.name=='posix' and hasattr(os,'fstatvfs') and
               hasattr(os,'O_NOFOLLOW') and hasattr(os,'O_DIRECTORY') and
               os.open in os.supports_dir_fd)
    devices=set()
    backings=set()
    if not supported:
        issues.append('POSIX_FD_SAMPLE_UNSUPPORTED')
    else:
        for d in data['domains']:
            row=dict(domain=d['id'],backing_id=d['backing_id'],device=None,
                     sample_start_ns=time.monotonic_ns(),sample_end_ns=None,
                     filesystem_available_bytes=None,filesystem_available_inodes=None,
                     effective_free_bytes=None,effective_free_inodes=None)
            fd=None
            try:
                fd=_open_sample_directory(d['path'])
                before=os.fstat(fd)
                row['device']=before.st_dev
                if before.st_dev!=d['expected_device']:
                    issues.append('SAMPLE_DEVICE_MISMATCH:'+d['id'])
                elif before.st_dev in devices or d['backing_id'] in backings:
                    issues.append('SAMPLE_SHARED_BACKING_UNRESOLVED:'+d['id'])
                else:
                    v=os.fstatvfs(fd)
                    after=os.fstat(fd)
                    if (before.st_dev,before.st_ino)!=(after.st_dev,after.st_ino):
                        issues.append('SAMPLE_DIRECTORY_IDENTITY_DRIFT:'+d['id'])
                    else:
                        size=v.f_frsize or v.f_bsize
                        if q(v.f_bavail) and q(size) and size>0 and q(v.f_bavail*size):
                            row['filesystem_available_bytes']=v.f_bavail*size
                        else:
                            issues.append('SAMPLE_RAW_BYTES_UNKNOWN:'+d['id'])
                        # Zero inode totals or sentinel counters are not proof of
                        # exhaustion or of inode limits being inapplicable.
                        if q(v.f_files) and v.f_files>0 and q(v.f_favail) and v.f_favail<=v.f_files:
                            row['filesystem_available_inodes']=v.f_favail
                        else:
                            issues.append('SAMPLE_RAW_INODES_UNKNOWN:'+d['id'])
                devices.add(before.st_dev)
                backings.add(d['backing_id'])
            except (OSError,Hold):
                # Do not echo private paths or raw exception messages.
                issues.append('SAMPLE_DIRECTORY_UNAVAILABLE:'+d['id'])
            finally:
                if fd is not None:os.close(fd)
                row['sample_end_ns']=time.monotonic_ns()
            output.append(row)
    return dict(schema_version=1,status='HOLD' if issues else 'RAW_FILESYSTEM_SAMPLE_COLLECTED',
                issues=sorted(set(issues)),source_revision=data['source_revision'],
                run_id=data['run_id'],attempt=data['attempt'],job_id=data['job_id'],
                clock=data['clock'],samples=output,
                evidence='LOCAL_FD_FILESYSTEM_COUNTERS_NOT_EFFECTIVE_QUOTA',
                clock_identity_authenticated=False,provider_authenticated=False,
                effective_quota_verified=False,actual_peak_measured=False,
                workload_executed=False,cleanup_authorized=False,
                qualification_authorized=False,actual_storage_billing=None)


def receipt_digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,ensure_ascii=True,
        separators=(',',':'),allow_nan=False).encode('ascii')).hexdigest()


def disk_effective(data):
    """Reconcile raw read windows with independently declared quota bounds."""
    fields(data,'schema_version scope raw_sample quota_evidence')
    require(type(data['schema_version']) is int and data['schema_version']==1,
            'unsupported effective capacity schema')
    scope,raw,quota=(data[k] for k in ('scope','raw_sample','quota_evidence'))
    identity='source_revision run_id attempt job_id clock'
    fields(scope,identity+' topology_complete domains')
    fields(raw,'schema_version status issues '+identity+
           ' samples evidence clock_identity_authenticated provider_authenticated effective_quota_verified'
           ' actual_peak_measured workload_executed cleanup_authorized qualification_authorized actual_storage_billing')
    fields(quota,identity+' raw_sha256 domains')
    def q(x):
        return type(x) is int and 0<=x<=2**63-1
    for doc in (scope,raw,quota):
        require(isinstance(doc['source_revision'],str) and re.fullmatch(
            '[0-9a-f]{40}|[0-9a-f]{64}',doc['source_revision']),'exact source required')
        require(all(positive(doc[k]) for k in ('run_id','attempt','job_id')) and
                identifier(doc['clock']),'invalid execution identity')
    require(type(scope['topology_complete']) is bool,'invalid topology completeness')
    require(type(raw['schema_version']) is int and raw['schema_version']==1,
            'unsupported raw receipt schema')
    require(raw['status'] in ('HOLD','RAW_FILESYSTEM_SAMPLE_COLLECTED') and
            isinstance(raw['issues'],list) and len(raw['issues'])<=256 and
            all(identifier(x) for x in raw['issues']),'invalid raw status')
    require(isinstance(quota['raw_sha256'],str) and re.fullmatch('[0-9a-f]{64}',quota['raw_sha256']),
            'raw receipt digest required')
    issues=[]
    if not scope['topology_complete']:issues.append('EFFECTIVE_TOPOLOGY_INCOMPLETE')
    if any(doc[k]!=scope[k] for doc in (raw,quota) for k in identity.split()):
        issues.append('EFFECTIVE_EXECUTION_IDENTITY_MISMATCH')
    if quota['raw_sha256']!=receipt_digest(raw):
        issues.append('EFFECTIVE_RAW_DIGEST_MISMATCH')
    if raw['status']!='RAW_FILESYSTEM_SAMPLE_COLLECTED' or raw['issues']:
        issues.append('EFFECTIVE_RAW_SAMPLE_HOLD')
    if (raw['evidence']!='LOCAL_FD_FILESYSTEM_COUNTERS_NOT_EFFECTIVE_QUOTA' or
            any(raw[k] is not False for k in ('clock_identity_authenticated','provider_authenticated',
                'effective_quota_verified','actual_peak_measured','workload_executed',
                'cleanup_authorized','qualification_authorized')) or
            raw['actual_storage_billing'] is not None):
        issues.append('EFFECTIVE_RAW_AUTHORITY_DRIFT')
    def indexed(items,key,limit,label):
        require(isinstance(items,list) and len(items)<=limit,'invalid '+label)
        out={}
        for x in items:
            require(isinstance(x,dict) and identifier(x.get(key)) and x[key] not in out,
                    'invalid or duplicate '+label)
            out[x[key]]=x
        return out
    domains=indexed(scope['domains'],'domain',32,'scope domain')
    require(domains,'nonempty independent scope required')
    samples=indexed(raw['samples'],'domain',32,'raw domain')
    bounds=indexed(quota['domains'],'domain',32,'quota domain')
    if set(domains)!=set(samples) or set(domains)!=set(bounds):
        issues.append('EFFECTIVE_DOMAIN_COVERAGE_MISMATCH')
    devices,backings=set(),set()
    for k,d in domains.items():
        fields(d,'domain backing_id device expected_constraints')
        require(identifier(d['backing_id']) and q(d['device']),'invalid scope backing/device')
        require(isinstance(d['expected_constraints'],list) and len(d['expected_constraints'])<=64 and
                all(identifier(x) for x in d['expected_constraints']) and
                len(set(d['expected_constraints']))==len(d['expected_constraints']),
                'invalid independent quota roster')
        if d['device'] in devices or d['backing_id'] in backings:
            issues.append('EFFECTIVE_SHARED_BACKING_UNRESOLVED')
        devices.add(d['device']);backings.add(d['backing_id'])
    output=[]
    for k,d in sorted(domains.items()):
        s,b=samples.get(k),bounds.get(k)
        row=dict(domain=k,backing_id=d['backing_id'],device=d['device'],
                 sample_start_ns=None,sample_end_ns=None,effective_free_bytes=None,
                 effective_free_inodes=None)
        output.append(row)
        if s is None or b is None:continue
        fields(s,'domain backing_id device sample_start_ns sample_end_ns filesystem_available_bytes filesystem_available_inodes effective_free_bytes effective_free_inodes')
        fields(b,'domain backing_id device valid_from_ns valid_until_ns complete constraints')
        require(identifier(s['backing_id']) and identifier(b['backing_id']) and
                (s['device'] is None or q(s['device'])) and q(b['device']),
                'invalid quota/sample backing')
        require(type(b['complete']) is bool,'invalid quota completeness')
        require(q(s['sample_start_ns']) and q(s['sample_end_ns']) and
                s['sample_start_ns']<=s['sample_end_ns'],'invalid sample window')
        require(q(b['valid_from_ns']) and q(b['valid_until_ns']) and
                b['valid_from_ns']<=b['valid_until_ns'],'invalid quota window')
        row.update(sample_start_ns=s['sample_start_ns'],sample_end_ns=s['sample_end_ns'])
        for field in ('filesystem_available_bytes','filesystem_available_inodes'):
            require(s[field] is None or q(s[field]),'invalid raw filesystem counter')
        local=[]
        if any(x['device']!=d['device'] or x['backing_id']!=d['backing_id'] for x in (s,b)):
            local.append('EFFECTIVE_BACKING_MISMATCH')
        if s['effective_free_bytes'] is not None or s['effective_free_inodes'] is not None:
            local.append('EFFECTIVE_PREPOPULATED_CAPACITY')
        if not (b['valid_from_ns']<=s['sample_start_ns']<=s['sample_end_ns']<=b['valid_until_ns']):
            local.append('EFFECTIVE_QUOTA_WINDOW_MISMATCH')
        if not b['complete']:local.append('EFFECTIVE_QUOTA_INCOMPLETE')
        constraints=indexed(b['constraints'],'id',64,'quota constraint')
        if set(constraints)!=set(d['expected_constraints']):
            local.append('EFFECTIVE_QUOTA_ROSTER_MISMATCH')
        byte_bounds=[s['filesystem_available_bytes']]
        inode_bounds=[s['filesystem_available_inodes']]
        for c in constraints.values():
            fields(c,'id byte_state remaining_bytes_lower_bound inode_state remaining_inodes_lower_bound')
            for kind,values in (('byte',byte_bounds),('inode',inode_bounds)):
                key='remaining_'+('bytes' if kind=='byte' else 'inodes')+'_lower_bound'
                state=c[kind+'_state'];value=c[key]
                require(state in ('limited','unlimited','unknown'),'invalid quota state')
                require(q(value) if state=='limited' else value is None,'invalid quota bound')
                if state=='limited':values.append(value)
                if state=='unknown':values.append(None)
        if None in byte_bounds or None in inode_bounds:
            local.append('EFFECTIVE_CAPACITY_UNKNOWN')
        issues.extend(x+':'+k for x in local)
        if not local:
            row.update(effective_free_bytes=min(byte_bounds),effective_free_inodes=min(inode_bounds))
    if issues:
        for row in output:
            row.update(effective_free_bytes=None,effective_free_inodes=None)
    return dict(schema_version=1,status='HOLD' if issues else 'EFFECTIVE_CAPACITY_RECONCILED_AS_SUPPLIED',
                issues=sorted(set(issues)),**{k:scope[k] for k in identity.split()},
                raw_sha256=receipt_digest(raw),quota_evidence_sha256=receipt_digest(quota),
                domains=output,evidence='MIN_RAW_AND_DECLARED_QUOTA_LOWER_BOUNDS_OVER_READ_WINDOW',
                provider_authenticated=False,quota_authenticated=False,actual_peak_measured=False,
                trace_instant_verified=False,cleanup_authorized=False,
                qualification_authorized=False,actual_storage_billing=None)


def disk_window_trace(data):
    """Recompute effective receipts without inventing simultaneous instants."""
    fields(data,'schema_version capacity scope job_start_ns job_end_ns max_gap_ns boundary_slack_ns phases bundles')
    require(type(data['schema_version']) is int and data['schema_version']==1,
            'unsupported window trace schema')
    cap,scope=data['capacity'],data['scope']
    pre=disk_capacity(cap)
    identity='source_revision run_id attempt job_id'
    fields(scope,identity+' clock topology_complete domains')
    require(identifier(scope['clock']),'clock identity required')
    def q(x):
        return type(x) is int and 0<=x<=2**63-1
    start,end,gap,slack=(data[k] for k in ('job_start_ns','job_end_ns','max_gap_ns','boundary_slack_ns'))
    require(all(q(x) for x in (start,end,gap,slack)) and start<end and
            0<gap and 0<slack<=gap,'invalid window trace limits')
    require(isinstance(data['phases'],list) and 0<len(data['phases'])<=1024,
            'bounded phase roster required')
    require(isinstance(data['bundles'],list) and 0<len(data['bundles'])<=512,
            'bounded effective bundles required')
    issues=[]
    if pre['status']=='HOLD':issues.append('WINDOW_PREFLIGHT_HOLD')
    if any(type(scope[k]) is not type(cap[k]) or scope[k]!=cap[k] for k in identity.split()):
        issues.append('WINDOW_EXECUTION_IDENTITY_MISMATCH')
    domains={x['id']:x for x in cap['domains']}
    require(isinstance(scope['domains'],list) and 0<len(scope['domains'])<=32,
            'bounded independent scope required')
    scoped={}
    for d in scope['domains']:
        fields(d,'domain backing_id device expected_constraints')
        require(identifier(d['domain']) and d['domain'] not in scoped,'duplicate scope domain')
        scoped[d['domain']]=d
    if set(scoped)!=set(domains) or any(scoped[k]['backing_id']!=domains[k]['backing_id']
                                     for k in set(scoped)&set(domains)):
        issues.append('WINDOW_SCOPE_COVERAGE_MISMATCH')
    if any(d['inode_state']!='known' for d in domains.values()):
        issues.append('WINDOW_INODE_MODEL_UNSUPPORTED')
    expected={(x['phase'],x['domain']) for x in cap['expected_demands']}
    phases={}
    for x in data['phases']:
        fields(x,'phase domain start_ns end_ns')
        require(identifier(x['phase']) and identifier(x['domain']),'invalid phase identity')
        k=(x['phase'],x['domain'])
        require(k not in phases,'duplicate window phase')
        require(q(x['start_ns']) and q(x['end_ns']) and
                start<=x['start_ns']<x['end_ns']<=end,'invalid phase window')
        phases[k]=(x['start_ns'],x['end_ns'])
    if set(phases)!=expected:issues.append('WINDOW_PHASE_COVERAGE_MISMATCH')
    groups={k:[] for k in domains}
    scope_sha=receipt_digest(scope)
    digests=set()
    for bundle in data['bundles']:
        # Recompute from raw inputs; never accept a caller-supplied pass report.
        result=disk_effective(bundle)
        raw_sha=result['raw_sha256']
        require(raw_sha not in digests,'duplicate raw sample receipt')
        digests.add(raw_sha)
        if receipt_digest(bundle['scope'])!=scope_sha:
            issues.append('WINDOW_FROZEN_SCOPE_DRIFT')
            continue
        if result['status']=='HOLD':
            issues.append('WINDOW_EFFECTIVE_RECEIPT_HOLD')
            continue
        for row in result['domains']:
            k=row['domain']
            if k not in groups or row['backing_id']!=domains[k]['backing_id']:
                issues.append('WINDOW_BACKING_MISMATCH')
                continue
            lo,hi=row['sample_start_ns'],row['sample_end_ns']
            if lo<max(0,start-slack) or hi>end+slack or hi-lo>slack:
                issues.append('WINDOW_READ_OUTSIDE_BOUNDS:'+k)
                continue
            groups[k].append(dict(row,raw_sha256=raw_sha,
                                  quota_evidence_sha256=result['quota_evidence_sha256']))
    reports=[]
    for k,d in sorted(domains.items()):
        rows=sorted(groups[k],key=lambda x:(x['sample_start_ns'],x['sample_end_ns']))
        windows=[(x['sample_start_ns'],x['sample_end_ns']) for x in rows]
        if any(b[0]<=a[1] for a,b in zip(windows,windows[1:])):
            issues.append('WINDOW_OVERLAPPING_READS:'+k)
        # The unknown counter-read instant lies somewhere in each read
        # window. Worst-case spacing uses previous start and next end.
        if any(b[1]-a[0]>gap for a,b in zip(windows,windows[1:])):
            issues.append('WINDOW_MAX_GAP_EXCEEDED:'+k)
        baseline=[x for x in rows if x['sample_end_ns']<=start]
        final=[x for x in rows if x['sample_start_ns']>=end]
        if not baseline or not final:
            issues.append('WINDOW_JOB_BOUNDARY_MISSING:'+k)
        if baseline:
            b=baseline[-1]
            if (b['effective_free_bytes']!=d['effective_free_bytes'] or
                    b['effective_free_inodes']!=d['effective_free_inodes']):
                issues.append('WINDOW_BASELINE_DRIFT:'+k)
        byte_min=min((x['effective_free_bytes'] for x in rows),default=None)
        inode_min=min((x['effective_free_inodes'] for x in rows),default=None)
        # A low conservative bound is a risk signal, not proof of actual
        # exhaustion: the quota lower bound can be below actual capacity.
        if byte_min is not None and byte_min<d['reserve_bytes']:
            issues.append('WINDOW_BYTE_RESERVE_NOT_ESTABLISHED:'+k)
        if d['inode_state']=='known' and inode_min is not None and inode_min<d['reserve_inodes']:
            issues.append('WINDOW_INODE_RESERVE_NOT_ESTABLISHED:'+k)
        phase_reports=[]
        for (phase,domain),(lo,hi) in sorted(phases.items()):
            if domain!=k:continue
            inside=[x for x in rows if lo<=x['sample_start_ns']<=x['sample_end_ns']<=hi]
            near_start=any(x['sample_end_ns']-lo<=slack for x in inside)
            near_end=any(hi-x['sample_start_ns']<=slack for x in inside)
            if not (near_start and near_end):
                issues.append('WINDOW_PHASE_EDGE_COVERAGE_MISSING:'+phase+':'+k)
            phase_reports.append(dict(phase=phase,near_start=near_start,near_end=near_end,
                contained_reads=len(inside),minimum_sampled_capacity_bytes=min(
                    (x['effective_free_bytes'] for x in inside),default=None),
                minimum_sampled_capacity_inodes=min(
                    (x['effective_free_inodes'] for x in inside),default=None)))
        reports.append(dict(domain=k,read_windows=rows,minimum_sampled_capacity_bytes=byte_min,
                            minimum_sampled_capacity_inodes=inode_min,phase_samples=phase_reports))
    return dict(schema_version=1,status='HOLD' if issues else 'WINDOW_TRACE_RECONCILED_AS_SUPPLIED',
                issues=sorted(set(issues)),**{k:cap[k] for k in identity.split()},
                clock=scope['clock'],scope_sha256=scope_sha,preflight_status=pre['status'],
                domains=reports,evidence='DISCRETE_QUOTA_ADJUSTED_READ_WINDOWS_NOT_CONTINUOUS_PEAK',
                provider_authenticated=False,quota_authenticated=False,
                simultaneous_sample_verified=False,actual_peak_measured=False,
                actual_exhaustion_verified=False,cleanup_authorized=False,
                qualification_authorized=False,actual_storage_billing=None)


def disk_lifetimes(data):
    """Conditional upper-bound model, not observed release or dispatch permission."""
    fields(data,'schema_version capacity capacity_sha256 horizon_ms writers_complete phases expected_allocations allocations')
    require(type(data['schema_version']) is int and data['schema_version']==1,'unsupported lifetime schema')
    cap=data['capacity']
    pre=disk_capacity(cap)
    require(isinstance(data['capacity_sha256'],str) and re.fullmatch('[0-9a-f]{64}',data['capacity_sha256']),
            'capacity digest required')
    def q(x):
        return type(x) is int and 0<=x<=2**63-1
    horizon=data['horizon_ms']
    require(q(horizon) and horizon>0 and type(data['writers_complete']) is bool,'invalid horizon/writer coverage')
    issues=[]
    if receipt_digest(cap)!=data['capacity_sha256']:issues.append('LIFETIME_CAPACITY_DIGEST_MISMATCH')
    if not data['writers_complete']:issues.append('LIFETIME_WRITER_COVERAGE_INCOMPLETE')
    # Only numerical demand failures may be reconsidered by a smaller
    # conditional envelope. Never waive topology, quota or roster errors.
    for issue in pre['issues']:
        if not issue.startswith(('DISK_BYTE_RESERVE_BREACH:','DISK_INODE_RESERVE_BREACH:')):
            issues.append('LIFETIME_PREFLIGHT:'+issue)
    domains={d['id']:d for d in cap['domains']}
    expected={(x['phase'],x['domain']) for x in cap['expected_demands']}
    demands={(x['phase'],x['domain']):x for x in cap['demands']}
    def rows(items,limit,label):
        require(isinstance(items,list) and 0<len(items)<=limit,'invalid '+label)
        return items
    phases={}
    for x in rows(data['phases'],4096,'phase windows'):
        fields(x,'phase domain earliest_start_ms latest_end_ms')
        require(identifier(x['phase']) and identifier(x['domain']),'invalid phase identity')
        key=(x['phase'],x['domain'])
        require(key not in phases,'duplicate lifetime phase')
        require(q(x['earliest_start_ms']) and q(x['latest_end_ms']) and
                x['earliest_start_ms']<x['latest_end_ms']<=horizon,'invalid phase window')
        phases[key]=(x['earliest_start_ms'],x['latest_end_ms'])
    if set(phases)!=expected:issues.append('LIFETIME_PHASE_COVERAGE_MISMATCH')
    roster={}
    for x in rows(data['expected_allocations'],4096,'independent allocation roster'):
        fields(x,'id phase domain consumers retention')
        require(all(identifier(x[k]) for k in ('id','phase','domain')) and x['id'] not in roster,
                'invalid or duplicate allocation identity')
        require(isinstance(x['consumers'],list) and len(x['consumers'])<=4096 and
                all(identifier(k) for k in x['consumers']) and len(set(x['consumers']))==len(x['consumers']),
                'invalid consumer roster')
        require(x['retention'] in ('through_job','release_candidate'),'invalid retention')
        roster[x['id']]=x
        if (x['phase'],x['domain']) not in expected or any((c,x['domain']) not in expected for c in x['consumers']):
            issues.append('LIFETIME_UNKNOWN_PRODUCER_OR_CONSUMER')
    actual=set()
    totals={k:[0,0] for k in expected}
    events={k:{} for k in domains}
    retained=[]
    for x in rows(data['allocations'],4096,'allocation bounds'):
        fields(x,'id bytes_upper_bound inodes_upper_bound release_latest_ms release_evidence')
        require(identifier(x['id']) and x['id'] not in actual,'invalid or duplicate allocation bound')
        actual.add(x['id'])
        require(q(x['bytes_upper_bound']) and
                (x['inodes_upper_bound'] is None or q(x['inodes_upper_bound'])),'invalid allocation bounds')
        require(x['release_latest_ms'] is None or q(x['release_latest_ms']),'invalid release bound')
        require(x['release_evidence'] is None or identifier(x['release_evidence']),'invalid release evidence reference')
        require((x['release_latest_ms'] is None)==(x['release_evidence'] is None),'release bound/evidence must be paired')
        if x['id'] not in roster:
            issues.append('LIFETIME_FOREIGN_ALLOCATION')
            continue
        r=roster[x['id']];k=(r['phase'],r['domain']);d=domains.get(r['domain'])
        if k not in phases or k not in totals or d is None:continue
        b,i=x['bytes_upper_bound'],x['inodes_upper_bound']
        if d['inode_state']=='known' and i is None:
            issues.append('LIFETIME_INODE_BOUND_UNKNOWN:'+r['domain'])
        if d['inode_state']=='not_applicable':
            require(i is None,'inapplicable inode allocation must be null')
        totals[k][0]+=b
        totals[k][1]+=i or 0
        begin,producer_end=phases[k]
        consumers=[phases.get((c,r['domain'])) for c in r['consumers']]
        if any(c is None for c in consumers):
            issues.append('LIFETIME_CONSUMER_WINDOW_MISSING')
            release=horizon
        else:
            last_use=max([producer_end]+[c[1] for c in consumers])
            release=x['release_latest_ms']
            if release is None:
                release=horizon
            elif r['retention']=='through_job' or not last_use<=release<=horizon:
                issues.append('LIFETIME_UNSAFE_RELEASE:'+x['id'])
                release=horizon
        if release==horizon:retained.append(x['id'])
        ev=events[r['domain']]
        # Add before subtract at ties: simultaneous transitions are not
        # assumed to free capacity before the next allocation.
        for t,index in ((begin,0),(release,2)):
            e=ev.setdefault(t,[0,0,0,0])
            e[index]+=b;e[index+1]+=i or 0
    if set(roster)!=actual:issues.append('LIFETIME_ALLOCATION_COVERAGE_MISMATCH')
    for k in expected:
        d=demands.get(k)
        if d is None or d['additional_bytes']!=totals[k][0] or (
                domains.get(k[1],{}).get('inode_state')=='known' and d['additional_inodes']!=totals[k][1]):
            issues.append('LIFETIME_DEMAND_TOTAL_MISMATCH:'+k[0]+':'+k[1])
    reports=[]
    # Do not expose usable conditional headroom from incomplete evidence.
    complete=not issues
    for k,d in sorted(domains.items()):
        cur_b=cur_i=peak_b=peak_i=0
        peak_b_at=peak_i_at=0
        for t,(add_b,add_i,release_b,release_i) in sorted(events[k].items()):
            cur_b+=add_b;cur_i+=add_i
            if cur_b>peak_b:peak_b,peak_b_at=cur_b,t
            if cur_i>peak_i:peak_i,peak_i_at=cur_i,t
            cur_b-=release_b;cur_i-=release_i
        prior=next(x for x in pre['domains'] if x['domain']==k)
        bh=d['effective_free_bytes']-peak_b-d['reserve_bytes'] if complete else None
        ih=d['effective_free_inodes']-peak_i-d['reserve_inodes'] if complete and d['inode_state']=='known' else None
        if bh is not None and bh<0:issues.append('LIFETIME_BYTE_RESERVE_BREACH:'+k)
        if ih is not None and ih<0:issues.append('LIFETIME_INODE_RESERVE_BREACH:'+k)
        reports.append(dict(domain=k,conditional_peak_bytes=peak_b if complete else None,
            conditional_peak_inodes=peak_i if complete and d['inode_state']=='known' else None,
            byte_peak_at_ms=peak_b_at if complete else None,
            inode_peak_at_ms=peak_i_at if complete and d['inode_state']=='known' else None,
            byte_headroom_after_reserve=bh,inode_headroom_after_reserve=ih,
            conservative_byte_headroom=prior['byte_headroom_after_reserve'],
            conservative_inode_headroom=prior['inode_headroom_after_reserve']))
    return dict(schema_version=1,status='HOLD' if issues else 'CONDITIONAL_LIFETIME_ENVELOPE_FITS_AS_SUPPLIED',
                issues=sorted(set(issues)),source_revision=cap['source_revision'],run_id=cap['run_id'],
                attempt=cap['attempt'],job_id=cap['job_id'],capacity_sha256=receipt_digest(cap),
                conservative_status=pre['status'],conservative_issues=pre['issues'],domains=reports,
                retained_allocations=sorted(retained),model='EARLIEST_ALLOCATE_LATEST_RELEASE_ADDITIONS_FIRST',
                release_evidence_authenticated=False,actual_reclamation_verified=False,
                actual_peak_measured=False,cleanup_authorized=False,qualification_authorized=False,
                actual_storage_billing=None)


def storage_usage(data):
    """Retained storage exposure, separate from runner capacity and invoices."""
    fields(data,'schema_version provider basis window_start_s window_end_s repositories inventory objects pricing')
    require(type(data['schema_version']) is int and data['schema_version']==1,'unsupported storage schema')
    require(data['provider']=='github-actions','unsupported storage metering model')
    require(data['basis'] in ('historical_as_supplied','conditional_scenario'),'invalid evidence basis')
    def q(x):
        return type(x) is int and 0<=x<=2**63-1
    start,end=data['window_start_s'],data['window_end_s']
    require(q(start) and q(end) and start%3600==end%3600==0 and
            0<end-start<=744*3600,'whole UTC hours within 31-day horizon required')
    def rows(items,limit,label):
        require(isinstance(items,list) and len(items)<=limit,'invalid '+label)
        return items
    repos={}
    issues=[]
    for r in rows(data['repositories'],128,'repository roster'):
        fields(r,'repository history_complete cache_allowance_bytes')
        k=r['repository']
        require(identifier(k) and k not in repos,'duplicate or invalid repository')
        require(type(r['history_complete']) is bool,'invalid history coverage')
        require(r['cache_allowance_bytes'] is None or q(r['cache_allowance_bytes']),
                'invalid cache allowance')
        repos[k]=r
        if not r['history_complete']:issues.append('STORAGE_HISTORY_INCOMPLETE:'+k)
    require(repos,'nonempty repository roster required')
    expected=set()
    def key(x):
        require(identifier(x['repository']) and identifier(x['id']) and
                x['kind'] in ('artifact','cache'),'invalid storage object identity')
        return (x['repository'],x['kind'],x['id'])
    for x in rows(data['inventory'],8192,'independent object inventory'):
        fields(x,'repository kind id')
        k=key(x)
        require(k not in expected,'duplicate inventory object')
        expected.add(k)
        if k[0] not in repos:issues.append('STORAGE_FOREIGN_REPOSITORY')
    actual=set()
    # Integer second lifetimes; events are half-open [creation, removal).
    # Expiry predictions must be scenario inputs, not historical deletion proof.
    totals={k:dict(artifact_byte_seconds=0,artifact_live_at_end_bytes=0,
                   cache_live_at_end_bytes=0,cache_events={}) for k in repos}
    for x in rows(data['objects'],8192,'storage histories'):
        fields(x,'repository kind id stored_bytes created_s removed_s lifecycle_known')
        k=key(x)
        require(k not in actual,'duplicate storage object')
        actual.add(k)
        require(type(x['lifecycle_known']) is bool,'invalid lifecycle coverage')
        require(x['stored_bytes'] is None or q(x['stored_bytes']),'invalid stored bytes')
        require(x['created_s'] is None or q(x['created_s']),'invalid creation instant')
        require(x['removed_s'] is None or q(x['removed_s']),'invalid removal instant')
        if k not in expected or k[0] not in repos:
            issues.append('STORAGE_FOREIGN_OBJECT')
            continue
        if not x['lifecycle_known'] or x['stored_bytes'] is None or x['created_s'] is None:
            issues.append('STORAGE_LIFECYCLE_UNKNOWN:'+k[0])
            continue
        created,removed,size=x['created_s'],x['removed_s'],x['stored_bytes']
        require(removed is None or created<removed,'invalid object lifetime')
        lo,hi=max(start,created),min(end,removed if removed is not None else end)
        if lo>=hi:
            issues.append('STORAGE_OBJECT_OUTSIDE_WINDOW:'+k[0])
            continue
        t=totals[k[0]]
        if k[1]=='artifact':
            t['artifact_byte_seconds']+=size*(hi-lo)
        else:
            events=t['cache_events']
            events[lo]=events.get(lo,0)+size
            events[hi]=events.get(hi,0)-size
        if created<end and (removed is None or removed>end):
            t[k[1]+'_live_at_end_bytes']+=size
    if actual!=expected:issues.append('STORAGE_INVENTORY_MISMATCH')
    price=data['pricing']
    if price is not None:
        fields(price,'source retrieved_on currency bytes_per_gb artifact_micros_per_gb_hour cache_micros_per_gb_hour')
        require(identifier(price['source']) and isinstance(price['retrieved_on'],str) and
                date.fromisoformat(price['retrieved_on']).isoformat()==price['retrieved_on'],
                'dated rate source required')
        require(isinstance(price['currency'],str) and re.fullmatch('[A-Z]{3}',price['currency']),
                'currency required')
        require(type(price['bytes_per_gb']) is int and price['bytes_per_gb'] in (10**9,2**30),
                'explicit storage unit required')
        require(all(type(price[k]) is int and 0<=price[k]<=10**12 for k in
                    ('artifact_micros_per_gb_hour','cache_micros_per_gb_hour')),'invalid storage rates')
    def cost(numerator,denominator):
        # Exact rational microcurrency exposure, no provider invoice rounding.
        return dict(numerator=numerator,denominator=denominator)
    reports=[]
    for k,t in sorted(totals.items()):
        events=t.pop('cache_events')
        events.setdefault(start,0);events.setdefault(end,0)
        points=sorted(events)
        live=0
        peaks=[0]*((end-start)//3600)
        for lo,hi in zip(points,points[1:]):
            live+=events[lo]
            for hour in range((lo-start)//3600,(hi-1-start)//3600+1):
                peaks[hour]=max(peaks[hour],live)
        allowance=repos[k]['cache_allowance_bytes']
        gross=sum(peaks)
        excess=None if allowance is None else sum(max(0,p-allowance) for p in peaks)
        row=dict(repository=k,**t,cache_peak_byte_hours=gross,
                 cache_max_hourly_peak_bytes=max(peaks),cache_above_allowance_byte_hours=excess,
                 cache_allowance_bytes=allowance,artifact_gross_rate_sensitivity=None,
                 cache_above_allowance_rate_sensitivity=None)
        if price is not None:
            row['artifact_gross_rate_sensitivity']=cost(t['artifact_byte_seconds']*
                price['artifact_micros_per_gb_hour'],3600*price['bytes_per_gb'])
            if excess is not None:
                row['cache_above_allowance_rate_sensitivity']=cost(excess*
                    price['cache_micros_per_gb_hour'],price['bytes_per_gb'])
        reports.append(row)
    # A complete-looking subtotal from a partial roster is not a usable estimate.
    if issues:
        for row in reports:
            for k in tuple(row):
                if k not in ('repository','cache_allowance_bytes'):row[k]=None
    return dict(schema_version=1,status='HOLD' if issues else 'STORAGE_EXPOSURE_MODELED_AS_SUPPLIED',
                issues=sorted(set(issues)),provider=data['provider'],basis=data['basis'],
                window_start_s=start,window_end_s=end,repositories=reports,pricing=price,
                model='ARTIFACT_CONTINUOUS_BYTE_SECONDS_CACHE_PER_REPO_HOURLY_PEAK',
                provider_authenticated=False,actual_invoice=None,artifact_net_billable=None,
                cache_actual_billable=None,actual_savings=None,cleanup_authorized=False,
                qualification_authorized=False)


def cache_tradeoff(data):
    """Compare two matched conditional cache policies, not actual savings."""
    fields(data,'schema_version workload_sha256 scope_complete expected_jobs compute_pricing baseline candidate')
    require(type(data['schema_version']) is int and data['schema_version']==1,'unsupported cache comparison schema')
    require(isinstance(data['workload_sha256'],str) and re.fullmatch('[0-9a-f]{64}',data['workload_sha256']),
            'workload digest required')
    require(type(data['scope_complete']) is bool,'invalid scope completeness')
    def q(x):
        return type(x) is int and 0<=x<=2**63-1
    def ids(items,label):
        require(isinstance(items,list) and len(items)<=4096 and all(identifier(x) for x in items)
                and len(set(items))==len(items),'invalid '+label)
        return set(items)
    def rows(items,limit,label):
        require(isinstance(items,list) and 0<len(items)<=limit,'invalid '+label)
        return items
    rates=rate_table(data['compute_pricing'])
    require(rates is not None,'explicit compute rates required')
    issues=[] if data['scope_complete'] else ['CACHE_SCOPE_INCOMPLETE']
    expected={}
    for x in rows(data['expected_jobs'],4096,'independent job roster'):
        fields(x,'id repository sku fixed_work_seconds max_latency_seconds obligations eligible_cache_ids')
        require(all(identifier(x[k]) for k in ('id','repository','sku')) and x['id'] not in expected,
                'invalid or duplicate job identity')
        require(q(x['fixed_work_seconds']) and q(x['max_latency_seconds']) and
                0<x['max_latency_seconds'] and x['fixed_work_seconds']<=x['max_latency_seconds'],
                'invalid job time budget')
        require(ids(x['obligations'],'obligation roster'),'nonempty job obligations required')
        ids(x['eligible_cache_ids'],'eligible cache roster')
        if x['sku'] not in rates:issues.append('CACHE_COMPUTE_RATE_UNKNOWN')
        expected[x['id']]=x
    reports=[];storage_inputs=[]
    for label in ('baseline','candidate'):
        plan=data[label]
        fields(plan,'workload_sha256 storage jobs')
        if plan['workload_sha256']!=data['workload_sha256']:issues.append('CACHE_WORKLOAD_MISMATCH:'+label)
        st=plan['storage'];sr=storage_usage(st);storage_inputs.append(st)
        if sr['status']=='HOLD':issues.append('CACHE_STORAGE_HOLD:'+label)
        if st['basis']!='conditional_scenario':issues.append('CACHE_SCENARIO_BASIS_REQUIRED:'+label)
        sp=st['pricing']
        if sp is None or sp['currency']!=data['compute_pricing']['currency']:
            issues.append('CACHE_PRICING_BASIS_MISMATCH:'+label)
        scope={x['repository'] for x in st['repositories']}
        objects={(x['repository'],x['id']):x for x in st['objects'] if x['kind']=='cache'}
        seen=set();compute=transfer=allocated=0
        max_latency=0;hits=misses=bypasses=0
        job_reports=[]
        for j in rows(plan['jobs'],4096,'job scenario rows'):
            fields(j,'id start_s outcome cache_id restore_seconds rebuild_seconds save_seconds queue_seconds transfer_micros obligations')
            require(identifier(j['id']) and j['id'] not in seen,'invalid or duplicate job scenario')
            seen.add(j['id'])
            require(j['outcome'] in ('hit','miss','bypass'),'invalid cache outcome')
            require(j['cache_id'] is None or identifier(j['cache_id']),'invalid cache identity')
            require(all(q(j[k]) for k in ('start_s','restore_seconds','rebuild_seconds','save_seconds','queue_seconds')) and
                    (j['transfer_micros'] is None or q(j['transfer_micros'])),'invalid scenario quantities')
            obligations=ids(j['obligations'],'scenario obligations')
            e=expected.get(j['id'])
            if e is None:
                issues.append('CACHE_FOREIGN_JOB:'+label)
                continue
            if obligations!=set(e['obligations']):issues.append('CACHE_OBLIGATION_DRIFT:'+label+':'+j['id'])
            if e['repository'] not in scope:issues.append('CACHE_REPOSITORY_SCOPE_MISSING:'+label)
            duration=e['fixed_work_seconds']+j['restore_seconds']+j['rebuild_seconds']+j['save_seconds']
            latency=j['queue_seconds']+duration
            if not (st['window_start_s']<=j['start_s']-j['queue_seconds']<=j['start_s']<
                    j['start_s']+duration<=st['window_end_s']):
                issues.append('CACHE_JOB_OUTSIDE_WINDOW:'+label+':'+j['id'])
            if latency>e['max_latency_seconds']:issues.append('CACHE_LATENCY_BUDGET_EXCEEDED:'+label+':'+j['id'])
            if j['outcome']=='hit':
                hits+=1
                obj=objects.get((e['repository'],j['cache_id']))
                # Restore is the first runner segment. A cache must be
                # available throughout it, not created by a later job.
                if (j['cache_id'] not in e['eligible_cache_ids'] or obj is None or
                        obj['created_s'] is None or obj['created_s']>j['start_s'] or
                        (obj['removed_s'] is not None and (obj['removed_s']<=j['start_s'] or
                         obj['removed_s']<j['start_s']+j['restore_seconds']))):
                    issues.append('CACHE_HIT_NOT_SUPPORTED:'+label+':'+j['id'])
            else:
                if j['outcome']=='miss':misses+=1
                else:bypasses+=1
                require(j['cache_id'] is None,'non-hit cannot claim cache identity')
                if j['outcome']=='bypass':
                    require(j['restore_seconds']==j['save_seconds']==0,'bypass cannot restore or save')
            # A hit may still require incremental rebuild. Miss/bypass with
            # zero rebuild needs a separately justified workload; refuse it.
            if j['outcome']!='hit' and j['rebuild_seconds']==0:
                issues.append('CACHE_REBUILD_UNACCOUNTED:'+label+':'+j['id'])
            if j['transfer_micros'] is None:issues.append('CACHE_TRANSFER_COST_UNKNOWN:'+label+':'+j['id'])
            rounded=(duration+59)//60
            allocated+=duration
            compute+=rounded*rates.get(e['sku'],0)
            transfer+=j['transfer_micros'] or 0
            max_latency=max(max_latency,latency)
            job_reports.append(dict(id=j['id'],allocated_seconds=duration,rounded_minutes=rounded,
                                    latency_seconds=latency,outcome=j['outcome']))
        if seen!=set(expected):issues.append('CACHE_JOB_COVERAGE_MISMATCH:'+label)
        storage_cost=Fraction(0)
        storage_known=True
        for row in sr['repositories']:
            v=row['cache_above_allowance_rate_sensitivity']
            if v is None:storage_known=False
            else:storage_cost+=Fraction(v['numerator'],v['denominator'])
        if not storage_known:issues.append('CACHE_STORAGE_COST_UNKNOWN:'+label)
        def rational(x):
            return dict(numerator=x.numerator,denominator=x.denominator)
        reports.append(dict(policy=label,hits=hits,misses=misses,bypasses=bypasses,
            allocated_seconds=allocated,max_job_latency_seconds=max_latency,job_reports=job_reports,
            compute_micros=compute,transfer_micros=transfer,
            cache_rate_sensitivity=rational(storage_cost) if storage_known else None,
            combined_rate_sensitivity=rational(storage_cost+compute+transfer) if storage_known else None))
    a,b=storage_inputs
    if (a['window_start_s'],a['window_end_s'])!=(b['window_start_s'],b['window_end_s']):
        issues.append('CACHE_WINDOW_MISMATCH')
    if receipt_digest(a['pricing'])!=receipt_digest(b['pricing']):issues.append('CACHE_STORAGE_PRICING_DRIFT')
    def repo_basis(s):
        return sorted(s['repositories'],key=lambda x:x['repository'])
    if receipt_digest(repo_basis(a))!=receipt_digest(repo_basis(b)):
        issues.append('CACHE_REPOSITORY_OR_ALLOWANCE_DRIFT')
    def artifact_basis(s):
        return sorted((x for x in s['objects'] if x['kind']=='artifact'),
                      key=lambda x:(x['repository'],x['id']))
    # Do not let a cache policy benefit from shorter artifact retention.
    if receipt_digest(artifact_basis(a))!=receipt_digest(artifact_basis(b)):
        issues.append('CACHE_ARTIFACT_LIFECYCLE_DRIFT')
    delta=None;preference=None
    if not issues:
        aa,bb=(Fraction(r['combined_rate_sensitivity']['numerator'],
                        r['combined_rate_sensitivity']['denominator']) for r in reports)
        delta=rational(aa-bb)
        preference='candidate' if bb<aa else 'baseline' if aa<bb else 'equal'
    else:
        for r in reports:
            for k in ('compute_micros','transfer_micros','cache_rate_sensitivity','combined_rate_sensitivity'):
                r[k]=None
    return dict(schema_version=1,status='HOLD' if issues else 'CACHE_TRADEOFF_MODELED_AS_SUPPLIED',
                issues=sorted(set(issues)),workload_sha256=data['workload_sha256'],
                currency=data['compute_pricing']['currency'],policies=reports,
                baseline_minus_candidate_micros=delta,lower_modeled_rate_sensitivity=preference,
                model='CONDITIONAL_CACHE_EXCESS_PLUS_PER_JOB_ROUNDED_COMPUTE_PLUS_TRANSFER',
                provider_authenticated=False,cache_compatibility_verified=False,
                obligations_verified=False,workflow_latency_verified=False,actual_savings=None,
                actual_invoice=None,cleanup_authorized=False,qualification_authorized=False)


def read_bound_json(path, digest):
    require(isinstance(digest,str) and re.fullmatch('[0-9a-f]{64}',digest),
            'binding: exact SHA-256 required')
    p=Path(path).absolute()
    require(not any(x.is_symlink() for x in (p,*p.parents)) and p.is_file(),
            'binding: unsafe input')
    with p.open('rb') as f:
        raw=f.read(16*1024*1024+1)
    require(len(raw)<=16*1024*1024,'binding: oversized input')
    require(hashlib.sha256(raw).hexdigest()==digest,'binding: input digest mismatch')
    return json.loads(raw.decode('utf-8'),object_pairs_hook=unique,
                      parse_constant=lambda _: (_ for _ in ()).throw(Hold('nonfinite JSON')))


def replay(observations_path, lanes_path, expect_path, expect_sha256):
    """Reproduce an externally pinned fixed corpus; no acquisition/provenance claim."""
    expect=read_bound_json(expect_path,expect_sha256)
    fields(expect,'schema_version observations_sha256 lanes_sha256 expected_report_sha256')
    require(type(expect['schema_version']) is int and expect['schema_version']==1,
            'binding: invalid replay contract')
    data=read_bound_json(observations_path,expect['observations_sha256'])
    lanes=read_bound_json(lanes_path,expect['lanes_sha256'])
    require(data['pricing'] is not None,'binding: explicit dated SKU pricing required')
    report=evaluate(data,lanes)
    require(receipt_digest(report)==expect['expected_report_sha256'],
            'binding: fixed expected report mismatch')
    return dict(report,replay_status='FIXED_CORPUS_REPRODUCED_AS_SUPPLIED',
                observations_sha256=expect['observations_sha256'],
                lane_inventory_file_sha256=expect['lanes_sha256'],
                expected_report_sha256=expect['expected_report_sha256'],
                expectation_file_sha256=expect_sha256,
                evidence_acquisition_authenticated=False)


SCOPES=('exact-final-head','strictly-premerge','obligation-complete','full-lifecycle')


def temporal_scopes(doc):
    """Attribute validated distinct executions; integer microseconds, no re-rounding."""
    fields(doc,'schema_version observations lanes accounting_sha256 attribution')
    require(type(doc['schema_version']) is int and doc['schema_version']==1,'scope: invalid schema')
    data=doc['observations'];lanes=doc['lanes'];executions=[]
    require(data['pricing'] is not None,'scope: priced replay required')
    report=evaluate(data,lanes,execution_rows=executions)
    require(receipt_digest(report)==doc['accounting_sha256'],'scope: frozen accounting mismatch')
    attr=doc['attribution']
    fields(attr,'complete cohort_origin prs runs executions')
    require(attr['complete'] is True and identifier(attr['cohort_origin']),'scope: incomplete attribution')
    def roster(rows,limit):
        require(isinstance(rows,list) and len(rows)<=limit,'scope: invalid roster')
        return rows
    def ids(values):
        require(isinstance(values,list) and len(values)<=4096 and all(identifier(v) for v in values)
                and len(set(values))==len(values),'scope: invalid obligation roster')
        return set(values)
    prs={}
    for pr in roster(attr['prs'],500):
        fields(pr,'pr_id match_id workload_sha256 final_head merged_at expected_obligations')
        k=pr['pr_id']
        require(positive(k) and k not in prs and identifier(pr['match_id']) and
                isinstance(pr['workload_sha256'],str) and re.fullmatch('[0-9a-f]{64}',pr['workload_sha256']) and
                isinstance(pr['final_head'],str) and re.fullmatch('[0-9a-f]{40}|[0-9a-f]{64}',pr['final_head']),
                'scope: invalid PR identity')
        required=ids(pr['expected_obligations'])
        require(required,'scope: nonempty independent obligation roster required')
        prs[k]=dict(pr,merge=instant(pr['merged_at']),required=required,covered=set(),
                    scopes={s:0 for s in SCOPES},post=0,head_pre=0,head_post=0,runs=[])
    require(prs and len({p['match_id'] for p in prs.values()})==len(prs),'scope: missing or duplicate matched unit')
    runs={}
    heads={r['run_id']:r['head'] for r in data['inventory']}
    for row in roster(attr['runs'],500):
        fields(row,'run_id pr_id head event')
        r=row['run_id'];p=row['pr_id']
        require(positive(r) and positive(p) and r not in runs and r in heads and p in prs and
                row['head']==heads[r] and identifier(row['event']),'scope: foreign or invalid run attribution')
        runs[r]=row
        prs[p]['runs'].append(r)
    require(set(runs)==set(heads) and all(p['runs'] for p in prs.values()),'scope: run coverage mismatch')
    require(all(any(heads[r]==p['final_head'] for r in p['runs']) for p in prs.values()),
            'scope: final head absent from inventory')
    mappings={}
    for row in roster(attr['executions'],100000):
        fields(row,'run_id attempt job_id obligations')
        k=tuple(row[n] for n in ('run_id','attempt','job_id'))
        require(all(positive(v) for v in k) and k not in mappings,'scope: invalid execution attribution')
        mappings[k]=ids(row['obligations'])
    expected={(x['run_id'],x['attempt'],x['job_id']) for x in executions}
    require(set(mappings)==expected,'scope: execution attribution coverage mismatch')
    split=[]
    for x in executions:
        k=(x['run_id'],x['attempt'],x['job_id'])
        run=runs[x['run_id']];p=prs[run['pr_id']]
        obligations=mappings[k]
        require(obligations<=p['required'],'scope: foreign obligation')
        lo,hi,merge=x['start'],x['end'],p['merge']
        duration=micros(hi-lo)
        pre=max(0,micros(min(hi,merge)-lo))
        post=max(0,micros(hi-max(lo,merge)))
        require(pre+post==duration,'scope: execution conservation failure')
        p['scopes']['full-lifecycle']+=duration
        p['scopes']['strictly-premerge']+=pre
        p['post']+=post
        exact=x['head']==p['final_head']
        if exact:
            p['scopes']['exact-final-head']+=duration
            p['head_pre']+=pre;p['head_post']+=post
        if obligations:
            p['scopes']['obligation-complete']+=duration
            if x['conclusion']=='success':p['covered'].update(obligations)
        split.append(dict(run_id=k[0],attempt=k[1],job_id=k[2],pr_id=run['pr_id'],
                          event=run['event'],head=x['head'],obligations=sorted(obligations),
                          allocated_micros=duration,premerge_micros=pre,postmerge_micros=post,
                          exact_final_head=exact))
    rows=[]
    for k,p in sorted(prs.items()):
        s=p['scopes']
        require(p['covered']==p['required'],'scope: obligation success coverage incomplete')
        require(s['strictly-premerge']+p['post']==s['full-lifecycle'] and
                p['head_pre']+p['head_post']==s['exact-final-head'],'scope: PR conservation failure')
        rows.append(dict(pr_id=k,match_id=p['match_id'],workload_sha256=p['workload_sha256'],
                         expected_obligations=sorted(p['required']),scopes_allocated_micros=s,
                         postmerge_micros=p['post'],exact_final_head_premerge_micros=p['head_pre'],
                         exact_final_head_postmerge_micros=p['head_post']))
    totals={s:sum(p['scopes_allocated_micros'][s] for p in rows) for s in SCOPES}
    require(totals['full-lifecycle']==report['totals']['allocated_micros'],
            'scope: frozen total conservation failure')
    return dict(status='TEMPORAL_SCOPES_RECONCILED_AS_SUPPLIED',provider=data['provider'],
                repository=data['repository'],accounting_sha256=doc['accounting_sha256'],
                attribution_sha256=receipt_digest(attr),scope_totals_allocated_micros=totals,
                prs=rows,executions=split,run_ids=sorted(runs),conservation_verified=True,
                scope_definition='PREMERGE_CLIPS_FULL_LIFECYCLE;OBLIGATIONS_EXPLICIT_EXECUTION_MAPPING',
                provider_authenticated=False,obligation_mapping_authenticated=False,
                actual_billed_minutes=None,qualification_authorized=False)


def compare_temporal_scopes(doc):
    fields(doc,'schema_version baseline_scope candidate_scope comparable_workload baseline candidate')
    require(type(doc['schema_version']) is int and doc['schema_version']==1,'scope: invalid comparison schema')
    scope=doc['baseline_scope']
    require(scope in SCOPES and scope==doc['candidate_scope'],'scope: cross-scope comparison refused')
    require(doc['comparable_workload'] is True,'scope: workload comparability unresolved')
    a,b=(temporal_scopes(doc[k]) for k in ('baseline','candidate'))
    require((a['provider'],a['repository'])==(b['provider'],b['repository']),
            'scope: provider/repository mismatch')
    require(not set(a['run_ids'])&set(b['run_ids']),'scope: reused provider run')
    before={p['match_id']:p for p in a['prs']};after={p['match_id']:p for p in b['prs']}
    require(set(before)==set(after),'scope: matched cohort mismatch')
    for k,p in before.items():
        require(p['workload_sha256']==after[k]['workload_sha256'] and
                p['expected_obligations']==after[k]['expected_obligations'],
                'scope: workload or obligation mismatch')
    old=a['scope_totals_allocated_micros'][scope];new=b['scope_totals_allocated_micros'][scope]
    return dict(status='MATCHED_SCOPE_DELTA_AS_SUPPLIED',scope=scope,
                baseline_allocated_micros=old,candidate_allocated_micros=new,
                baseline_minus_candidate_micros=old-new,
                baseline_report_sha256=receipt_digest(a),candidate_report_sha256=receipt_digest(b),
                causal_savings_verified=False,provider_authenticated=False,
                actual_billed_minutes=None,qualification_authorized=False)


def correction_ledger(doc, expected_frozen_sha256):
    """Preserve a frozen report and recompute a same-scope correction beside it."""
    fields(doc,'schema_version frozen corrected scope corrections')
    require(type(doc['schema_version']) is int and doc['schema_version']==1,
            'correction: invalid schema')
    require(isinstance(expected_frozen_sha256,str) and re.fullmatch('[0-9a-f]{64}',expected_frozen_sha256),
            'correction: independently pinned frozen report required')
    scope=doc['scope']
    require(scope in SCOPES,'correction: unsupported scope')
    before,after=(temporal_scopes(doc[k]) for k in ('frozen','corrected'))
    require(receipt_digest(before)==expected_frozen_sha256,'correction: frozen report drift')
    require((before['provider'],before['repository'])==(after['provider'],after['repository']),
            'correction: provider/repository drift')
    # A correction is not a new workload or an optimization experiment.
    # Hold scope, PR identity, merge boundary and run inventory fixed.
    def context(bundle):
        attr=bundle['attribution']
        return dict(prs=sorted((dict(x,merged_at=instant(x['merged_at']).isoformat())
                    for x in attr['prs']),key=lambda x:x['pr_id']),
                    runs=sorted(attr['runs'],key=lambda x:x['run_id']),
                    inventory=sorted(bundle['observations']['inventory'],key=lambda x:x['run_id']),
                    pricing=bundle['observations']['pricing'])
    require(receipt_digest(context(doc['frozen']))==receipt_digest(context(doc['corrected'])),
            'correction: frozen measurement context drift')
    old={p['pr_id']:p for p in before['prs']};new={p['pr_id']:p for p in after['prs']}
    # All four scopes and both temporal sides are material figures.
    def figures(row):
        return dict(row['scopes_allocated_micros'],postmerge=row['postmerge_micros'],
                    exact_head_premerge=row['exact_final_head_premerge_micros'],
                    exact_head_postmerge=row['exact_final_head_postmerge_micros'])
    changes={}
    for k,p in old.items():
        aa,bb=figures(p),figures(new[k])
        for metric,value in aa.items():
            if value!=bb[metric]:changes[k,metric]=(value,bb[metric])
    require(isinstance(doc['corrections'],list) and len(doc['corrections'])<=3500,
            'correction: invalid ledger')
    seen=set();rows=[]
    for x in doc['corrections']:
        fields(x,'pr_id metric frozen_micros corrected_micros delta_micros cause evidence_sha256')
        k=(x['pr_id'],x['metric'])
        require(positive(k[0]) and k in changes and k not in seen,
                'correction: duplicate, foreign or unchanged figure')
        aa,bb=changes[k]
        require(all(type(x[n]) is int for n in ('frozen_micros','corrected_micros','delta_micros'))
                and (x['frozen_micros'],x['corrected_micros'],x['delta_micros'])==(aa,bb,bb-aa),
                'correction: declared arithmetic mismatch')
        require(identifier(x['cause']) and isinstance(x['evidence_sha256'],str) and
                re.fullmatch('[0-9a-f]{64}',x['evidence_sha256']),
                'correction: cause and evidence digest required')
        seen.add(k);rows.append(x)
    require(seen==set(changes),'correction: missing changed figure')
    require(changes,'correction: no changed allocation figures')
    totals=[r['scope_totals_allocated_micros'] for r in (before,after)]
    return dict(status='CORRECTION_RECONCILED_AS_SUPPLIED',scope=scope,
                frozen_report_sha256=expected_frozen_sha256,
                corrected_report_sha256=receipt_digest(after),
                frozen_scope_totals_allocated_micros=totals[0],
                corrected_scope_totals_allocated_micros=totals[1],
                corrected_minus_frozen_micros={s:totals[1][s]-totals[0][s] for s in SCOPES},
                corrections=sorted(rows,key=lambda x:(x['pr_id'],x['metric'])),
                cause_evidence_authenticated=False,actual_savings=None,
                overwrite_authorized=False,qualification_authorized=False)


def economic_scenarios(doc):
    """Four dated equal-duration pricing sensitivities; not invoice estimates."""
    fields(doc,'schema_version observations lanes accounting_sha256 models')
    require(type(doc['schema_version']) is int and doc['schema_version']==1,'economics: invalid schema')
    executions=[]
    report=evaluate(doc['observations'],doc['lanes'],execution_rows=executions)
    require(receipt_digest(report)==doc['accounting_sha256'],'economics: frozen accounting mismatch')
    require(executions,'economics: nonempty allocated corpus required')
    observed_from=min(x['start'].date() for x in executions)
    observed_to=max(x['end'].date() for x in executions)
    expected={'public-standard','private-standard','nominal-larger','self-hosted'}
    require(isinstance(doc['models'],list) and len(doc['models'])==4,'economics: four distinct models required')
    seen=set();results=[];currencies=set()
    def day(v):
        require(isinstance(v,str) and date.fromisoformat(v).isoformat()==v,'economics: ISO date required')
        return date.fromisoformat(v)
    for model in doc['models']:
        fields(model,'kind pricing effective_from effective_through mapping eligibility_evidence infrastructure_tco')
        kind=model['kind']
        require(kind in expected and kind not in seen,'economics: duplicate or unknown model')
        seen.add(kind)
        require(identifier(model['eligibility_evidence']),'economics: policy eligibility evidence required')
        rates=rate_table(model['pricing'])
        require(rates is not None,'economics: explicit dated rate table required')
        currency=model['pricing']['currency'];currencies.add(currency)
        lo,hi=day(model['effective_from']),day(model['effective_through'])
        require(lo<=hi,'economics: invalid policy period')
        require(isinstance(model['mapping'],list) and len(model['mapping'])<=512,'economics: invalid SKU mapping')
        mapping={}
        for row in model['mapping']:
            fields(row,'observed_sku modeled_sku')
            k,v=row['observed_sku'],row['modeled_sku']
            require(identifier(k) and identifier(v) and k not in mapping and v in rates,
                    'economics: invalid SKU mapping or unknown rate')
            mapping[k]=v
        require(set(mapping)==set(report['by_sku']),'economics: incomplete or foreign observed SKU mapping')
        by_sku={}
        for sku,g in sorted(report['by_sku'].items()):
            target=mapping[sku];rate=rates[target]
            require(kind!='public-standard' or rate==0,'economics: free standard policy requires explicit zero rate')
            by_sku[sku]=dict(modeled_sku=target,allocated_micros=g['allocated_micros'],
                             modeled_billable_equivalent_minutes=g['rounded_minutes'],
                             policy_derived_compute_equivalent_micros=g['rounded_minutes']*rate)
        platform=sum(x['policy_derived_compute_equivalent_micros'] for x in by_sku.values())
        tco=model['infrastructure_tco']
        require(kind=='self-hosted' or tco is None,'economics: infrastructure TCO only in self-hosted model')
        if tco is not None:
            fields(tco,'amount_micros currency accounting_sha256 evidence_sha256 basis')
            require(type(tco['amount_micros']) is int and 0<=tco['amount_micros']<=10**18 and
                    tco['currency']==currency and tco['accounting_sha256']==doc['accounting_sha256'] and
                    isinstance(tco['evidence_sha256'],str) and re.fullmatch('[0-9a-f]{64}',tco['evidence_sha256']) and
                    tco['basis']=='measured-as-supplied','economics: TCO scope or evidence mismatch')
        results.append(dict(kind=kind,currency=currency,pricing=model['pricing'],
                            effective_from=model['effective_from'],effective_through=model['effective_through'],
                            cross_period_rate_sensitivity=observed_from<lo or observed_to>hi,
                            rate_retrieved_outside_observation_period=not observed_from<=day(model['pricing']['retrieved_on'])<=observed_to,
                            by_observed_sku=by_sku,
                            provider_platform_compute_equivalent_micros=platform,
                            infrastructure_tco_micros=tco['amount_micros'] if tco is not None else None,
                            platform_plus_infrastructure_micros=(platform+tco['amount_micros'] if tco is not None else None),
                            nominal_hardware_mapping=kind=='nominal-larger',
                            hardware_performance_equivalence_verified=False,
                            actual_billed_usage='UNAVAILABLE',actual_invoice=None))
    require(seen==expected and len(currencies)==1,'economics: incomplete model set or currency mismatch')
    return dict(status='DATED_EQUAL_DURATION_ECONOMICS_AS_SUPPLIED',
                accounting_sha256=doc['accounting_sha256'],observed_from=observed_from.isoformat(),
                observed_through=observed_to.isoformat(),allocated_micros=report['totals']['allocated_micros'],
                modeled_billable_equivalent_minutes=report['totals']['rounded_minutes'],
                models=results,actual_billed_usage='UNAVAILABLE',actual_invoice=None,
                rate_policy_authenticated=False,security_review_required_for_self_hosting=True,
                actual_savings=None,qualification_authorized=False)


def accounting_corrections(doc, expected_frozen_sha256):
    """Restate complete replay metrics with an independently pinned original."""
    fields(doc,'schema_version frozen corrected mode context_changes corrections')
    require(type(doc['schema_version']) is int and doc['schema_version']==1,'restatement: invalid schema')
    require(isinstance(expected_frozen_sha256,str) and re.fullmatch('[0-9a-f]{64}',expected_frozen_sha256),
            'restatement: frozen report pin required')
    require(doc['mode'] in ('same-context','changed-context-restatement'),'restatement: invalid mode')
    reports=[]
    for name in ('frozen','corrected'):
        b=doc[name];fields(b,'observations lanes')
        reports.append(evaluate(b['observations'],b['lanes']))
    old,new=reports
    require(receipt_digest(old)==expected_frozen_sha256,'restatement: frozen report drift')
    require((old['provider'],old['repository'])==(new['provider'],new['repository']),
            'restatement: provider/repository drift')
    def context(bundle):
        return dict(inventory=receipt_digest(sorted(bundle['observations']['inventory'],key=lambda x:x['run_id'])),
                    pricing=receipt_digest(bundle['observations']['pricing']))
    aa,bb=(context(doc[k]) for k in ('frozen','corrected'))
    changed_context={k:(aa[k],bb[k]) for k in aa if aa[k]!=bb[k]}
    require(bool(changed_context)==(doc['mode']=='changed-context-restatement'),'restatement: context change/mode mismatch')
    def evidence(x):
        require(identifier(x['cause']) and isinstance(x['evidence_sha256'],str) and
                re.fullmatch('[0-9a-f]{64}',x['evidence_sha256']),'restatement: cause and evidence required')
    seen=set()
    require(isinstance(doc['context_changes'],list) and len(doc['context_changes'])<=2,'restatement: context ledger invalid')
    for x in doc['context_changes']:
        fields(x,'field frozen_sha256 corrected_sha256 cause evidence_sha256')
        k=x['field']
        require(k in changed_context and k not in seen and
                (x['frozen_sha256'],x['corrected_sha256'])==changed_context[k],
                'restatement: context ledger mismatch')
        evidence(x);seen.add(k)
    require(seen==set(changed_context),'restatement: missing context change')
    def figures(report):
        result={('counts',k):report[k] for k in ('runs','attempts','attempts_with_job_rows','runs_without_job_rows')}
        result.update({('totals',k):v for k,v in report['totals'].items()})
        result.update({('sku',sku,k):v for sku,g in report['by_sku'].items() for k,v in g.items()})
        result[('modeled_compute_micros',)]=report['modeled_compute_micros']
        return result
    a,b=figures(old),figures(new)
    changes={}
    for k in set(a)|set(b):
        # Absence of a SKU in a complete accounting is zero for its counts;
        # null modeled price remains unknown, not zero.
        av,bv=a.get(k,0),b.get(k,0)
        if av!=bv:
            delta=(bv-av if av is not None and bv is not None and not changed_context else None)
            changes[k]=(av,bv,delta)
    require(isinstance(doc['corrections'],list) and len(doc['corrections'])<=8192,'restatement: invalid correction ledger')
    seen=set()
    for x in doc['corrections']:
        fields(x,'metric frozen corrected delta cause evidence_sha256')
        require(isinstance(x['metric'],list) and 1<=len(x['metric'])<=3 and
                all(identifier(v) for v in x['metric']),'restatement: invalid metric key')
        k=tuple(x['metric'])
        require(k in changes and k not in seen,'restatement: duplicate or foreign figure')
        require(all(x[n] is None or type(x[n]) is int for n in ('frozen','corrected','delta')) and
                (x['frozen'],x['corrected'],x['delta'])==changes[k],'restatement: figure/delta mismatch')
        evidence(x);seen.add(k)
    require(seen==set(changes),'restatement: missing changed figure')
    require(changes or changed_context,'restatement: no changed figures or context')
    return dict(status='ACCOUNTING_RESTATEMENT_AS_SUPPLIED',mode=doc['mode'],
                frozen_report_sha256=expected_frozen_sha256,corrected_report_sha256=receipt_digest(new),
                frozen_report=old,corrected_report=new,context_changes=doc['context_changes'],
                corrections=doc['corrections'],comparable_deltas=not bool(changed_context),
                cause_evidence_authenticated=False,actual_savings=None,overwrite_authorized=False,
                qualification_authorized=False)


def unique(pairs):
    result = {}
    for k,v in pairs:
        require(k not in result, 'duplicate JSON key')
        result[k] = v
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument('--observations', type=Path)
    modes.add_argument('--replay', type=Path, help='fixed corpus observation input')
    modes.add_argument('--temporal-scopes', type=Path)
    modes.add_argument('--scope-compare', type=Path)
    modes.add_argument('--correction-ledger', type=Path)
    modes.add_argument('--accounting-corrections', type=Path)
    modes.add_argument('--economic-scenarios', type=Path)
    parser.add_argument('--frozen-sha256')
    parser.add_argument('--lanes', type=Path)
    parser.add_argument('--expect', type=Path)
    parser.add_argument('--expect-sha256')
    modes.add_argument('--disk-capacity', type=Path)
    modes.add_argument('--disk-trace', type=Path)
    modes.add_argument('--disk-sample', type=Path)
    modes.add_argument('--disk-effective', type=Path)
    modes.add_argument('--disk-window-trace', type=Path)
    modes.add_argument('--disk-lifetimes', type=Path)
    modes.add_argument('--storage-usage', type=Path)
    modes.add_argument('--cache-tradeoff', type=Path)
    args = parser.parse_args()
    if args.correction_ledger or args.accounting_corrections:
        require(args.expect_sha256 and args.frozen_sha256 and not (args.lanes or args.expect),
                'correction: pinned envelope and frozen report required')
        doc=read_bound_json(args.correction_ledger or args.accounting_corrections,args.expect_sha256)
        report=(correction_ledger(doc,args.frozen_sha256) if args.correction_ledger else
                accounting_corrections(doc,args.frozen_sha256))
        print(json.dumps(dict(report,input_sha256=args.expect_sha256),sort_keys=True,allow_nan=False))
        return
    require(not args.frozen_sha256,'frozen pin requires a correction mode')
    if args.replay:
        require(args.lanes and args.expect and args.expect_sha256,'binding: lanes and pinned expectation required')
        report=replay(args.replay,args.lanes,args.expect,args.expect_sha256)
        print(json.dumps(report,sort_keys=True,allow_nan=False))
        return
    if args.economic_scenarios:
        require(args.expect_sha256 and not (args.lanes or args.expect),'economics: pinned input required')
        report=economic_scenarios(read_bound_json(args.economic_scenarios,args.expect_sha256))
        print(json.dumps(dict(report,input_sha256=args.expect_sha256),sort_keys=True,allow_nan=False))
        return
    if args.temporal_scopes or args.scope_compare:
        require(args.expect_sha256 and not (args.lanes or args.expect),'scope: pinned input required')
        doc=read_bound_json(args.temporal_scopes or args.scope_compare,args.expect_sha256)
        report=temporal_scopes(doc) if args.temporal_scopes else compare_temporal_scopes(doc)
        print(json.dumps(dict(report,input_sha256=args.expect_sha256),sort_keys=True,allow_nan=False))
        return
    require(not (args.lanes or args.expect or args.expect_sha256),'replay binding options require a pinned mode')
    p = (args.observations or args.disk_capacity or args.disk_trace or args.disk_sample or
         args.disk_effective or args.disk_window_trace or args.disk_lifetimes or args.storage_usage or args.cache_tradeoff).absolute()
    require(not any(x.is_symlink() for x in (p,*p.parents)) and p.is_file() and p.stat().st_size <= 16*1024*1024, 'unsafe or oversized input')
    with p.open(encoding='utf-8') as f:
        data = json.load(f, object_pairs_hook=unique, parse_constant=lambda _: (_ for _ in ()).throw(Hold('nonfinite JSON')))
    report = (cache_tradeoff(data) if args.cache_tradeoff else
              storage_usage(data) if args.storage_usage else
              disk_lifetimes(data) if args.disk_lifetimes else
              disk_window_trace(data) if args.disk_window_trace else
              disk_effective(data) if args.disk_effective else
              disk_sample(data) if args.disk_sample else
              disk_trace(data) if args.disk_trace else
              disk_capacity(data) if args.disk_capacity else evaluate(data))
    print(json.dumps(report,sort_keys=True,allow_nan=False))
    if not args.observations and report['status'] == 'HOLD':
        sys.exit(3)


if __name__ == '__main__':
    try:
        main()
    except (ValueError, TypeError, KeyError, OSError, OverflowError) as exc:
        print('CI_COST_HOLD: '+str(exc),file=sys.stderr)
        sys.exit(2)
