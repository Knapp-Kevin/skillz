#!/usr/bin/env python3
"""Matched finite-trace cost sensitivity, not a provider scheduler or qualification.

All durations, outcomes, admission and extra work are analyst supplied. No
random draws, network, writes or authority. Python 3.9+ standard library.
"""
import argparse
import json
from pathlib import Path
import re
import sys


class Hold(ValueError):
    pass


def require(ok, message):
    if not ok:
        raise Hold(message)


def fields(obj, keys):
    require(isinstance(obj, dict) and set(obj) == set(keys.split()), 'unexpected schema')


def ident(value):
    require(isinstance(value, str) and 0 < len(value) <= 120 and value == value.strip(), 'invalid identity')
    return value


def seconds(value):
    require(type(value) is int and 0 <= value <= 10**9, 'invalid seconds')
    return value


def bounded(rows, low, high):
    require(isinstance(rows, list) and low <= len(rows) <= high, 'invalid list size')
    return rows


def index(rows, key):
    result = {}
    for row in rows:
        k = ident(row[key])
        require(k not in result, 'duplicate identity')
        result[k] = row
    return result


def member_cost(m):
    return m['gate_seconds'] + m['extra_seconds'] + (m['repair_gate_seconds'] if m['failed'] else 0)


def evaluate(doc):
    fields(doc, 'schema_version revision scenarios strategies')
    require(type(doc['schema_version']) is int and doc['schema_version'] == 1, 'unsupported schema')
    require(isinstance(doc['revision'], str) and re.fullmatch('[0-9a-f]{40}|[0-9a-f]{64}', doc['revision']), 'exact revision required')
    scenarios = index(bounded(doc['scenarios'], 1, 100), 'id')
    inputs = {}
    for sid, scenario in scenarios.items():
        fields(scenario, 'id members')
        members = index(bounded(scenario['members'], 1, 100), 'id')
        for m in members.values():
            fields(m, 'id gate_seconds extra_seconds repair_gate_seconds post_seconds failed urgent')
            for key in ('gate_seconds', 'extra_seconds', 'repair_gate_seconds', 'post_seconds'):
                seconds(m[key])
            require(m['gate_seconds'] > 0 and type(m['failed']) is bool and type(m['urgent']) is bool, 'invalid member outcome')
            require(m['repair_gate_seconds'] > 0 if m['failed'] else m['repair_gate_seconds'] == 0, 'invalid repair cost')
        base = sum(member_cost(m) + m['post_seconds'] for m in members.values())
        inputs[sid] = (members, base)
    results = []
    for strategy in index(bounded(doc['strategies'], 1, 20), 'id').values():
        fields(strategy, 'id kind traces')
        kind = strategy['kind']
        require(kind in ('direct', 'batch', 'speculative'), 'unsupported strategy')
        traces = index(bounded(strategy['traces'], 1, 100), 'scenario')
        require(set(traces) == set(inputs), 'incomplete matched scenario set')
        rows = []
        all_waits = []
        for sid, (members, base) in inputs.items():
            trace = traces[sid]
            fields(trace, 'scenario groups')
            seen = set()
            # Postmerge obligations are deliberately charged once PER MEMBER.
            cost = sum(m['post_seconds'] for m in members.values())
            waits = []
            for group in bounded(trace['groups'], 1, 100):
                fields(group, 'members admitted composite_seconds extra_seconds waits_seconds')
                mids = bounded(group['members'], 1, 100)
                require(all(isinstance(x, str) and x in members and x not in seen for x in mids) and len(set(mids)) == len(mids), 'duplicate or foreign member')
                seen.update(mids)
                require(type(group['admitted']) is bool and group['admitted'], 'group admission unproven')
                extra = seconds(group['extra_seconds'])
                w = group['waits_seconds']
                require(isinstance(w, dict) and set(w) == set(mids), 'incomplete member waits')
                waits.extend(seconds(w[x]) for x in mids)
                require(all(not members[x]['urgent'] or (len(mids) == 1 and w[x] == 0 and extra == 0) for x in mids), 'urgent bypass violated')
                if len(mids) == 1:
                    require(group['composite_seconds'] is None, 'singleton must use direct gate')
                    require(kind != 'direct' or (extra == 0 and w[mids[0]] == 0), 'direct identity mismatch')
                    require(kind != 'batch' or extra == 0, 'singleton batch extra unsupported')
                    cost += member_cost(members[mids[0]]) + extra
                else:
                    require(kind == 'batch', 'only batch may combine members')
                    composite = seconds(group['composite_seconds'])
                    require(composite > 0, 'complete composite gate cost required')
                    cost += composite + extra
                    if any(members[x]['failed'] for x in mids):
                        # Failed composite is split; every member owes a full gate.
                        cost += sum(member_cost(members[x]) for x in mids)
            require(seen == set(members), 'missing matched member')
            all_waits.extend(waits)
            rows.append(dict(scenario=sid, baseline_seconds=base, modeled_seconds=cost, delta_seconds=cost-base, member_wait_seconds=waits))
        base_total = sum(r['baseline_seconds'] for r in rows)
        total = sum(r['modeled_seconds'] for r in rows)
        results.append(dict(id=strategy['id'], kind=kind, traces=rows, baseline_seconds=base_total, modeled_seconds=total, delta_seconds=total-base_total, fraction_traces_lower_compute=sum(r['delta_seconds'] < 0 for r in rows)/len(rows), mean_member_wait_seconds=sum(all_waits)/len(all_waits), maximum_member_wait_seconds=max(all_waits)))
    return dict(status='MODELED_MATCHED_TRACES', revision=doc['revision'], strategies=results, observed_savings=None, provider_semantics_verified=False, qualification_authorized=False, assumptions=['equal trace weight; cost totals weight by work', 'fixed exogenous member outcomes', 'composite costs and extra work are supplied estimates', 'all postmerge obligations per member', 'no capacity, causal failure, temporal overlap or throughput model'])


def unique(pairs):
    result = {}
    for k,v in pairs:
        require(k not in result, 'duplicate JSON key')
        result[k] = v
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--input', required=True, type=Path)
    args = p.parse_args()
    path = args.input.absolute()
    require(path.is_file() and path.stat().st_size <= 4*1024*1024 and not any(x.is_symlink() for x in (path,*path.parents)), 'unsafe or oversized input')
    with path.open(encoding='utf-8') as f:
        doc = json.load(f, object_pairs_hook=unique, parse_constant=lambda _: (_ for _ in ()).throw(Hold('nonfinite JSON')))
    print(json.dumps(evaluate(doc), sort_keys=True, allow_nan=False))


if __name__ == '__main__':
    try:
        main()
    except (ValueError, TypeError, KeyError, OSError, OverflowError) as err:
        print('CI_MATCHED_STRATEGY_HOLD: '+str(err), file=sys.stderr)
        sys.exit(2)
