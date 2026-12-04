import json
import random
import subprocess
import sys
import unittest
from datetime import date, timedelta
from pathlib import Path
from period_coverage import coverage


def data(rows, required=None, cutoff='2026-07-01'):
    return dict(required=required or ['2026-01-01', '2026-07-01'],
                as_of_exclusive=cutoff, eligible_intervals=rows)


class PeriodCases(unittest.TestCase):
    def test_overlap_and_gap(self):
        r = coverage(data([['2025-12-01','2026-03-01'], ['2026-02-01','2026-05-01']]))
        self.assertEqual((r['required_days'], r['covered_days'], r['uncovered_days']), (181,120,61))
        self.assertEqual(r['uncovered_intervals'], [['2026-05-01','2026-07-01']])
        self.assertFalse(r['assurance_determined'])
        self.assertFalse(r['evidence_authenticated'])

    def test_empty_and_adjacent(self):
        self.assertEqual(coverage(data([]))['coverage_ratio'], '0')
        r = coverage(data([['2026-01-01','2026-03-01'], ['2026-03-01','2026-07-01']]))
        self.assertEqual(r['coverage_ratio'], '1')
        self.assertEqual(r['uncovered_intervals'], [])

    def test_leap_day(self):
        r = coverage(data([['2024-02-29','2024-03-01']], ['2024-02-28','2024-03-01'], '2024-03-01'))
        self.assertEqual((r['required_days'], r['covered_days']), (2,1))

    def test_invalid(self):
        for d in (data([['2026-01-01','2026-01-01']]), data([['2026-02-30','2026-04-01']]),
                  data([['2026-01-01','2026-07-02']]), data([], cutoff='2026-06-30'),
                  data([['20260101','2026-02-01']]), data([['2026-03-01','2026-02-01']]),
                  data(None), data([['2026-01-01','2026-02-01']]*513)):
            with self.subTest(value=str(d)[:80]), self.assertRaises(ValueError):
                coverage(d)

    def test_properties(self):
        rng = random.Random(1076)
        base = date(2026,1,1)
        def iso(i):
            return (base + timedelta(days=i)).isoformat()
        for _ in range(100):
            spans = [sorted(rng.sample(range(41),2)) for _ in range(rng.randrange(20))]
            r = coverage(data([[iso(a),iso(b)] for a,b in spans], [iso(5),iso(30)], iso(40)))
            oracle = {i for a,b in spans for i in range(a,b) if 5 <= i < 30}
            self.assertEqual(r['covered_days'], len(oracle))
            self.assertEqual(r['uncovered_days'], 25-len(oracle))
            self.assertEqual(r['covered_days'] + r['uncovered_days'], r['required_days'])
            self.assertFalse(r['assurance_determined'])

    def test_cli(self):
        cmd = [sys.executable, '-B', str(Path(__file__).with_name('period_coverage.py'))]
        for payload in (b'{"secret":"DO-NOT-ECHO","secret":1}', b' '*65537,
                        b'['*1200+b']'*1200, b'\xff'):
            r = subprocess.run(cmd, input=payload, capture_output=True, timeout=5)
            self.assertEqual(r.returncode, 2)
            self.assertEqual(r.stdout, b'')
            self.assertNotIn(b'DO-NOT-ECHO', r.stderr)
        d = data([['2026-01-01','2026-02-01']])
        r = subprocess.run(cmd, input=json.dumps(d).encode(), capture_output=True, timeout=5)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(json.loads(r.stdout), coverage(d))


if __name__ == '__main__':
    unittest.main()
