#!/usr/bin/env python3
"""Check supplied pair coverage, not applicability or control effectiveness."""
import json
import re
import sys

MAX_BYTES = 262144
MAX_ROWS = 4096
TOKEN = re.compile(r'[A-Za-z0-9][A-Za-z0-9_.:-]{0,79}\Z')
STATES = {'APPLICABLE': {'SUPPORTED_FOR_SCOPE', 'GAP_SUPPORTED', 'UNKNOWN'},
          'UNKNOWN': {'UNKNOWN'}, 'NOT_APPLICABLE': {'NOT_APPLICABLE'}}


def unique_pairs(items):
    out = {}
    for k, v in items:
        if k in out:
            raise ValueError('duplicate field')
        out[k] = v
    return out


def token(v):
    if type(v) is not str or not TOKEN.fullmatch(v):
        raise ValueError('invalid ID')
    return v


def fields(v, keys):
    if type(v) is not dict or set(v) != set(keys):
        raise ValueError('invalid fields')


def rows(v):
    if type(v) is not list or len(v) > MAX_ROWS:
        raise ValueError('invalid list')
    return v


def pair(v):
    if type(v) is not list or len(v) != 2:
        raise ValueError('invalid pair')
    return tuple(token(x) for x in v)


def check(data):
    fields(data, ('population_id', 'expected_pairs', 'findings'))
    population = token(data['population_id'])
    expected = None
    if data['expected_pairs'] is not None:
        expected = set()
        for item in rows(data['expected_pairs']):
            p = pair(item)
            if p in expected:
                raise ValueError('duplicate expected pair')
            expected.add(p)
    seen = {}
    for item in rows(data['findings']):
        fields(item, ('pair', 'applicability', 'finding'))
        p = pair(item['pair'])
        app, finding = item['applicability'], item['finding']
        if (p in seen or type(app) is not str or type(finding) is not str
                or app not in STATES or finding not in STATES[app]):
            raise ValueError('duplicate or incompatible finding')
        seen[p] = (app, finding)
    actual = set(seen)
    inside = actual if expected is None else actual & expected
    counts = {state: sum(seen[p][1] == state for p in inside)
              for state in sorted(set().union(*STATES.values()))}
    applicability_counts = {state: sum(seen[p][0] == state for p in inside)
                            for state in sorted(STATES)}
    return {'status': 'SUPPLIED_MATRIX_STRUCTURE_ONLY', 'population_id': population,
            'expected_count': None if expected is None else len(expected),
            'supplied_row_count': len(seen), 'counted_row_count': len(inside),
            'counts': counts, 'applicability_counts': applicability_counts,
            'count_scope': 'ALL_SUPPLIED_ROWS_UNBOUND' if expected is None else 'MATCHED_EXPECTED_PAIRS',
            'missing_count': None if expected is None else len(expected-actual),
            'unexpected_count': None if expected is None else len(actual-expected),
            'pair_coverage_complete': None if expected is None else actual == expected,
            'evidence_authenticated': False, 'protection_adequacy_determined': False}


def main():
    try:
        raw = sys.stdin.buffer.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES:
            raise ValueError('oversize')
        data = json.loads(raw.decode('utf-8'), object_pairs_hook=unique_pairs)
        print(json.dumps(check(data), sort_keys=True))
        return 0
    except (ValueError, UnicodeError, RecursionError):
        print('MATRIX_HOLD: invalid or unsupported input', file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
