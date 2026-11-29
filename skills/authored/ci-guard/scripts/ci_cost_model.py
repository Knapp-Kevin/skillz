#!/usr/bin/env python3
"""Offline economic lens for complete normalized CI host attempt receipts.

Caller supplies the frozen inventory, page-derived counts, allocation evidence
and optional dated rate table. Consistency is not provider authentication.
No network, execution, writes or billing/qualification claims. Python 3.9+.
"""
import argparse
from datetime import date, datetime, timezone
import json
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


def evaluate(data):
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
        for j in jobs:
            fields(j, 'id run_id head name labels runner_id sku started_at completed_at status conclusion')
            jid = j['id']
            require(positive(jid) and jid not in ids and type(j['run_id']) is int and j['run_id'] == rid and j['head'] == a['head'], 'duplicate job or foreign source')
            ids.add(jid)
            require(j['status'] == 'completed' and j['conclusion'] in ('success','failure','cancelled','skipped','timed_out'), 'nonterminal/unknown conclusion')
            require(identifier(j['name']) and isinstance(j['labels'], list) and all(identifier(x) for x in j['labels']) and len(set(j['labels'])) == len(j['labels']), 'invalid job identity/labels')
            runner = j['runner_id']
            require(runner is None or (type(runner) is int and runner == 0) or positive(runner), 'invalid runner identity')
            totals['rows'] += 1
            if not runner:
                require(j['conclusion'] in ('skipped','cancelled') and j['sku'] is None, 'invalid unallocated job')
                require(jid not in row_ids, 'reused unallocated row identity')
                row_ids[jid] = (rid, at)
                totals['unallocated'] += 1
                if j['started_at'] is not None and j['completed_at'] is not None:
                    elapsed = micros(instant(j['completed_at']) - instant(j['started_at']))
                    if elapsed < 0:
                        totals['unallocated_negative_intervals'] += 1
                    elif j['conclusion'] == 'cancelled':
                        totals['unallocated_cancel_interval_micros'] += elapsed
                continue
            require(j['conclusion'] != 'skipped' and identifier(j['sku']), 'invalid allocated job/SKU')
            start, end = instant(j['started_at']), instant(j['completed_at'])
            elapsed = micros(end-start)
            require(elapsed >= 0, 'negative allocated duration')
            key = (rid, j['name'], start, end)
            signature = (runner, j['sku'], tuple(sorted(j['labels'])))
            if jid in row_ids:
                require(row_ids[jid] == key and key in origins, 'conflicting job row identity')
            row_ids[jid] = key
            if key in origins:
                sig, outcome, seen = origins[key]
                require(sig == signature and outcome == j['conclusion'] == 'success' and at not in seen, 'ambiguous carried execution')
                seen.add(at)
                totals['carried'] += 1
                continue
            prior = windows.setdefault((rid, j['name']), [])
            require(all(end <= s or start >= e for s,e in prior), 'overlapping execution identity')
            prior.append((start,end))
            origins[key] = (signature, j['conclusion'], {at})
            rounded = (elapsed + 60000000 - 1)//60000000
            group = by_sku.setdefault(j['sku'], dict(executions=0, allocated_micros=0, rounded_minutes=0))
            for g in (totals, group):
                g['executions'] += 1
                g['allocated_micros'] += elapsed
                g['rounded_minutes'] += rounded
    if rates is not None:
        require(set(by_sku) <= set(rates), 'unknown runner SKU: modeled pricing refused')
    cost = None if rates is None else sum(g['rounded_minutes'] * rates[k] for k,g in by_sku.items())
    return dict(status='ACCOUNTED_AS_SUPPLIED', provenance='NOT_PROVIDER_AUTHENTICATED', provider=data['provider'], repository=data['repository'], runs=len(expected), attempts=len(envelopes), totals=totals, by_sku=by_sku, pricing=data['pricing'], modeled_compute_micros=cost, modeled_rounding='CEILING_PER_EXECUTION_MINUTE', actual_billed_minutes=None, actual_invoice=None, infrastructure_tco=None, queue_time_verified=False, qualification_authorized=False)


def unique(pairs):
    result = {}
    for k,v in pairs:
        require(k not in result, 'duplicate JSON key')
        result[k] = v
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--observations', required=True, type=Path)
    args = parser.parse_args()
    p = args.observations.absolute()
    require(not any(x.is_symlink() for x in (p,*p.parents)) and p.is_file() and p.stat().st_size <= 16*1024*1024, 'unsafe or oversized input')
    with p.open(encoding='utf-8') as f:
        data = json.load(f, object_pairs_hook=unique, parse_constant=lambda _: (_ for _ in ()).throw(Hold('nonfinite JSON')))
    print(json.dumps(evaluate(data),sort_keys=True,allow_nan=False))


if __name__ == '__main__':
    try:
        main()
    except (ValueError, TypeError, KeyError, OSError, OverflowError) as exc:
        print('CI_COST_HOLD: '+str(exc),file=sys.stderr)
        sys.exit(2)
