#!/usr/bin/env python3
"""Compute coverage of pre-adjudicated date intervals; never assess assurance."""
import json
import re
import sys
from datetime import date
from fractions import Fraction

MAX_BYTES = 65536
MAX_INTERVALS = 512
DAY = re.compile(r'[0-9]{4}-[0-9]{2}-[0-9]{2}\Z')


def unique_pairs(items):
    result = {}
    for key, value in items:
        if key in result:
            raise ValueError('duplicate field')
        result[key] = value
    return result


def day(value):
    if type(value) is not str or not DAY.fullmatch(value):
        raise ValueError('invalid date')
    return date.fromisoformat(value)


def interval(value):
    if type(value) is not list or len(value) != 2:
        raise ValueError('invalid interval')
    start, end = map(day, value)
    if start >= end:
        raise ValueError('nonpositive interval')
    return start, end


def coverage(data):
    if type(data) is not dict or set(data) != {'required', 'as_of_exclusive', 'eligible_intervals'}:
        raise ValueError('invalid fields')
    start, end = interval(data['required'])
    cutoff = day(data['as_of_exclusive'])
    if end > cutoff:
        raise ValueError('required period extends beyond cutoff')
    rows = data['eligible_intervals']
    if type(rows) is not list or len(rows) > MAX_INTERVALS:
        raise ValueError('invalid interval list')
    clipped = []
    for row in rows:
        a, b = interval(row)
        if b > cutoff:
            raise ValueError('evidence extends beyond cutoff')
        a, b = max(start, a), min(end, b)
        if a < b:
            clipped.append((a, b))
    merged = []
    for a, b in sorted(clipped):
        if merged and a <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(b, merged[-1][1]))
        else:
            merged.append((a, b))
    gaps = []
    cursor = start
    for a, b in merged:
        if cursor < a:
            gaps.append((cursor, a))
        cursor = b
    if cursor < end:
        gaps.append((cursor, end))
    total = (end - start).days
    covered = sum((b-a).days for a, b in merged)
    def serialize(items):
        return [[a.isoformat(), b.isoformat()] for a, b in items]
    return {'status': 'SUPPLIED_INTERVAL_ARITHMETIC_ONLY',
            'semantics': 'calendar_days_half_open', 'required_days': total,
            'covered_days': covered, 'uncovered_days': total-covered,
            'coverage_ratio': str(Fraction(covered, total)),
            'covered_intervals': serialize(merged), 'uncovered_intervals': serialize(gaps),
            'evidence_authenticated': False, 'assurance_determined': False}


def main():
    try:
        raw = sys.stdin.buffer.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES:
            raise ValueError('oversize')
        print(json.dumps(coverage(json.loads(raw.decode('utf-8'), object_pairs_hook=unique_pairs)), sort_keys=True))
        return 0
    except (ValueError, UnicodeError, RecursionError):
        print('PERIOD_HOLD: invalid or unsupported input', file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
