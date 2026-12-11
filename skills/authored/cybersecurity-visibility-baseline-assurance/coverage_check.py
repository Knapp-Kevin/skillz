#!/usr/bin/env python3
"""Count coverage of caller-bound canonical claims; never authenticate evidence."""
import json
import re
import sys
from fractions import Fraction

MAX_BYTES = 262144
MAX_IDS = 4096
TOKEN = re.compile(r'[A-Za-z0-9][A-Za-z0-9_.:-]{0,79}\Z')


def unique_pairs(pairs):
    result = {}
    for k, v in pairs:
        if k in result:
            raise ValueError('duplicate field')
        result[k] = v
    return result


def id_set(value):
    if type(value) is not list or len(value) > MAX_IDS:
        raise ValueError('invalid list')
    result = set()
    for item in value:
        if type(item) is not str or not TOKEN.fullmatch(item) or item in result:
            raise ValueError('invalid or duplicate ID')
        result.add(item)
    return result


def count(data):
    if type(data) is not dict or set(data) != {'population_id', 'eligible_ids', 'observed_ids', 'fresh_ids', 'resolved_ids', 'fresh_resolved_ids'}:
        raise ValueError('invalid fields')
    population = data['population_id']
    if type(population) is not str or not TOKEN.fullmatch(population):
        raise ValueError('invalid population ID')
    observed = id_set(data['observed_ids'])
    fresh = id_set(data['fresh_ids'])
    resolved = id_set(data['resolved_ids'])
    if not fresh <= observed or not resolved <= observed:
        raise ValueError('fresh and resolved IDs must be observed')
    fresh_resolved = id_set(data['fresh_resolved_ids'])
    if not fresh_resolved <= (fresh & resolved):
        raise ValueError('fresh resolved IDs must be fresh and resolved')
    eligible = None if data['eligible_ids'] is None else id_set(data['eligible_ids'])
    identities = observed | (eligible or set())
    collision = len({item.lower() for item in identities}) != len(identities)
    result = {'denominator_verification': 'UNVERIFIED_BY_HELPER',
              'case_variant_collision_advisory': collision,
              'status': 'SUPPLIED_SET_ARITHMETIC_ONLY', 'population_id': population,
              'evidence_authenticated': False, 'baseline_accepted': False,
              'observed_count': len(observed), 'fresh_observed_count': len(fresh),
              'resolved_observed_count': len(resolved),
              'fresh_resolved_observed_count': len(fresh_resolved)}
    if eligible is None:
        return dict(result, denominator=None, coverage_ratio=None, fresh_coverage_ratio=None,
                    eligible_observed_count=None, eligible_fresh_count=None,
                    eligible_resolved_count=None, eligible_fresh_resolved_count=None,
                    resolved_coverage_ratio=None, fresh_resolved_coverage_ratio=None,
                    unobserved_count=None, outside_population_count=None)
    n = len(eligible)
    seen = len(observed & eligible)
    current = len(fresh & eligible)
    settled = len(resolved & eligible)
    current_settled = len(fresh_resolved & eligible)
    return dict(result, denominator=n, eligible_observed_count=seen,
                eligible_fresh_count=current, eligible_resolved_count=settled,
                eligible_fresh_resolved_count=current_settled, unobserved_count=n-seen,
                outside_population_count=len(observed-eligible),
                coverage_ratio=str(Fraction(seen, n)) if n else None,
                fresh_coverage_ratio=str(Fraction(current, n)) if n else None,
                resolved_coverage_ratio=str(Fraction(settled, n)) if n else None,
                fresh_resolved_coverage_ratio=str(Fraction(current_settled, n)) if n else None)


def main():
    try:
        raw = sys.stdin.buffer.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES:
            raise ValueError('oversize')
        data = json.loads(raw.decode('utf-8'), object_pairs_hook=unique_pairs)
        print(json.dumps(count(data), sort_keys=True))
        return 0
    except (ValueError, UnicodeError, RecursionError):
        print('COVERAGE_HOLD: invalid or unsupported input', file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
