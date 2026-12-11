import json
import random
import subprocess
import sys
import unittest
from fractions import Fraction
from pathlib import Path
from coverage_check import count, unique_pairs


def data(eligible, observed, fresh, resolved=None, fresh_resolved=None):
    return dict(population_id='claims-1', eligible_ids=eligible, observed_ids=observed,
                fresh_ids=fresh, resolved_ids=[] if resolved is None else resolved,
                fresh_resolved_ids=[] if fresh_resolved is None else fresh_resolved)


class CoverageCases(unittest.TestCase):
    def test_outside_and_stale(self):
        r = count(data(['a','b','c'], ['a','b','x'], ['a','x']))
        self.assertEqual(r['coverage_ratio'], '2/3')
        self.assertEqual(r['fresh_coverage_ratio'], '1/3')
        self.assertEqual(r['outside_population_count'], 1)
        self.assertEqual(r['unobserved_count'], 1)
        self.assertFalse(r['baseline_accepted'])
        self.assertFalse(r['evidence_authenticated'])

    def test_fresh_disputed_and_resolved_stale(self):
        r = count(data(['a','b','c'], ['a','b','x'], ['a','x'], ['b','x'], ['x']))
        self.assertEqual(r['coverage_ratio'], '2/3')
        self.assertEqual(r['fresh_coverage_ratio'], '1/3')
        self.assertEqual(r['resolved_coverage_ratio'], '1/3')
        self.assertEqual(r['fresh_resolved_coverage_ratio'], '0')
        self.assertEqual(r['fresh_resolved_observed_count'], 1)
        self.assertEqual(r['eligible_fresh_resolved_count'], 0)

    def test_empty_unknown(self):
        for eligible, denominator in ((None, None), ([], 0)):
            r = count(data(eligible, ['a'], ['a']))
            self.assertIsNone(r['coverage_ratio'])
            self.assertIsNone(r['fresh_resolved_coverage_ratio'])
            self.assertEqual(r['denominator'], denominator)

    def test_invalid_sets(self):
        for d in (data(['a','a'], [], []), data(['a'], ['a','a'], []),
                  data(['a'], [], ['a']), data(['a'], ['a'], ['a','a']),
                  data(['a'], [], [], ['a']), data(['a'], ['a'], [], ['a','a']),
                  data(['a b'], [], []), data([True], [], []),
                  data(['a'], None, []), data(['a'], [], None),
                  data(['x'+str(i) for i in range(4097)], [], [])):
            with self.subTest(d=str(d)[:80]), self.assertRaises(ValueError):
                count(d)
        with self.assertRaises(ValueError):
            unique_pairs([('a', 1), ('a', 2)])

    def test_properties(self):
        rng = random.Random(1068)
        universe = ['x'+str(i) for i in range(30)]
        for _ in range(100):
            e, o = (set(rng.sample(universe, rng.randrange(31))) for _ in range(2))
            f = set(rng.sample(sorted(o), rng.randrange(len(o)+1)))
            q = set(rng.sample(sorted(o), rng.randrange(len(o)+1)))
            r = count(data(sorted(e), sorted(o), sorted(f), sorted(q), sorted(f & q)))
            self.assertEqual(r['eligible_observed_count'] + r['unobserved_count'], len(e))
            self.assertEqual(r['eligible_observed_count'] + r['outside_population_count'], len(o))
            self.assertLessEqual(r['eligible_fresh_count'], r['eligible_observed_count'])
            self.assertEqual(r['eligible_resolved_count'], len(q & e))
            self.assertEqual(r['eligible_fresh_resolved_count'], len(f & q & e))
            if e:
                self.assertEqual(Fraction(r['coverage_ratio']), Fraction(len(o & e), len(e)))
                self.assertEqual(Fraction(r['fresh_coverage_ratio']), Fraction(len(f & e), len(e)))
                self.assertEqual(Fraction(r['resolved_coverage_ratio']), Fraction(len(q & e), len(e)))
                self.assertEqual(Fraction(r['fresh_resolved_coverage_ratio']), Fraction(len(f & q & e), len(e)))
            else:
                self.assertIsNone(r['coverage_ratio'])

    def test_cli(self):
        cmd = [sys.executable, '-B', str(Path(__file__).with_name('coverage_check.py'))]
        for payload in (b'{"secret":"DO-NOT-ECHO","secret":1}', b' '*262145,
                        b'['*1200+b']'*1200, b'\xff'):
            r = subprocess.run(cmd, input=payload, capture_output=True, timeout=5)
            self.assertEqual(r.returncode, 2)
            self.assertEqual(r.stdout, b'')
            self.assertNotIn(b'DO-NOT-ECHO', r.stderr)
        d = data(['a','b'], ['a'], ['a'])
        r = subprocess.run(cmd, input=json.dumps(d).encode(), capture_output=True, timeout=5)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(json.loads(r.stdout), count(d))


    def test_fresh_unrelated_evidence_does_not_qualify_resolved_value(self):
        r = count(data(['a'], ['a'], ['a'], ['a'], []))
        self.assertEqual(r['fresh_coverage_ratio'], '1')
        self.assertEqual(r['fresh_resolved_coverage_ratio'], '0')
        with self.assertRaises(ValueError):
            count(data(['a'], ['a'], ['a'], [], ['a']))

    def test_denominator_unverified_and_case_variant_advisory(self):
        r = count(data(['host-1'], ['host-1'], ['host-1']))
        self.assertEqual(r['coverage_ratio'], '1')
        self.assertEqual(r['denominator_verification'], 'UNVERIFIED_BY_HELPER')
        self.assertFalse(r['case_variant_collision_advisory'])
        r = count(data(['host-1', 'HOST-1'], ['host-1'], ['host-1']))
        self.assertTrue(r['case_variant_collision_advisory'])
        self.assertEqual(r['denominator'], 2)


if __name__ == '__main__':
    unittest.main()
