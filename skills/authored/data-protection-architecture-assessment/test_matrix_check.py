import json
import random
import re
import subprocess
import sys
import unittest
from pathlib import Path
from matrix_check import check


def row(p, app='APPLICABLE', finding='UNKNOWN'):
    return dict(pair=p, applicability=app, finding=finding)


def data(expected, findings):
    return dict(population_id='matrix-1', expected_pairs=expected, findings=findings)


class MatrixCases(unittest.TestCase):
    def test_missing_unexpected(self):
        a, b, c = ['R1', 'A'], ['R1', 'B'], ['R2', 'C']
        r = check(data([a,b], [row(a, finding='GAP_SUPPORTED'), row(c)]))
        self.assertEqual((r['missing_count'], r['unexpected_count']), (1,1))
        self.assertEqual(r['counts']['GAP_SUPPORTED'], 1)
        self.assertEqual(r['counts']['UNKNOWN'], 0)
        self.assertFalse(r['pair_coverage_complete'])

    def test_complete_is_not_adequacy(self):
        a = ['R1','A']
        r = check(data([a], [row(a)]))
        self.assertTrue(r['pair_coverage_complete'])
        self.assertEqual(r['counts']['UNKNOWN'], 1)
        self.assertFalse(r['protection_adequacy_determined'])
        self.assertFalse(r['evidence_authenticated'])

    def test_unknown_and_empty(self):
        self.assertIsNone(check(data(None, []))['pair_coverage_complete'])
        self.assertEqual(check(data([], []))['expected_count'], 0)

    def test_invalid(self):
        a = ['R1','A']
        for d in (data([a,a], []), data([a], [row(a),row(a)]),
                  data([a], [row(a,'UNKNOWN','SUPPORTED_FOR_SCOPE')]),
                  data([a], [row(a,'NOT_APPLICABLE','UNKNOWN')]),
                  data([a], [row(a,'APPLICABLE','NOT_APPLICABLE')]),
                  data([['R1','bad id']], []), data([a], [row(a,[],{})]),
                  data([['R',str(i)] for i in range(4097)], [])):
            with self.subTest(value=str(d)[:80]), self.assertRaises(ValueError):
                check(d)

    def test_properties(self):
        rng = random.Random(1069)
        universe = [('R'+str(i//5), 'O'+str(i%5)) for i in range(30)]
        for _ in range(100):
            e, f = (set(rng.sample(universe, rng.randrange(31))) for _ in range(2))
            r = check(data([list(x) for x in sorted(e)], [row(list(x)) for x in sorted(f)]))
            self.assertEqual(r['missing_count'], len(e-f))
            self.assertEqual(r['unexpected_count'], len(f-e))
            self.assertEqual(r['counted_row_count'], len(e&f))
            self.assertEqual(sum(r['counts'].values()), len(e&f))
            self.assertEqual(r['pair_coverage_complete'], e==f)

    def test_applicability_counts_are_not_finding_counts(self):
        a, b, c, d, e = (['K1', x] for x in 'ABCDE')
        findings = [row(a), row(b, 'UNKNOWN'), row(c, 'NOT_APPLICABLE', 'NOT_APPLICABLE'),
                    row(d, finding='SUPPORTED_FOR_SCOPE')]
        r = check(data([a,b,c,e], findings))
        self.assertEqual(r['count_scope'], 'MATCHED_EXPECTED_PAIRS')
        self.assertEqual(r['applicability_counts'], {'APPLICABLE': 1, 'UNKNOWN': 1, 'NOT_APPLICABLE': 1})
        self.assertEqual(r['counts'], {'UNKNOWN': 2, 'NOT_APPLICABLE': 1,
                                       'GAP_SUPPORTED': 0, 'SUPPORTED_FOR_SCOPE': 0})
        self.assertEqual((r['missing_count'], r['unexpected_count']), (1,1))
        self.assertEqual(sum(r['applicability_counts'].values()), r['counted_row_count'])
        self.assertFalse(r['protection_adequacy_determined'])
        unbound = check(data(None, findings))
        self.assertEqual(unbound['count_scope'], 'ALL_SUPPLIED_ROWS_UNBOUND')
        self.assertEqual(unbound['applicability_counts']['APPLICABLE'], 2)
        self.assertEqual(unbound['counts']['SUPPORTED_FOR_SCOPE'], 1)
        self.assertIsNone(unbound['pair_coverage_complete'])
        self.assertIsNone(unbound['missing_count'])
        empty = check(data([], findings))
        self.assertEqual(empty['count_scope'], 'MATCHED_EXPECTED_PAIRS')
        self.assertEqual(sum(empty['applicability_counts'].values()), 0)
        self.assertEqual(empty['unexpected_count'], 4)

    def test_all_declared_state_combinations(self):
        allowed = {('APPLICABLE', 'SUPPORTED_FOR_SCOPE'), ('APPLICABLE', 'GAP_SUPPORTED'),
                   ('APPLICABLE', 'UNKNOWN'), ('UNKNOWN', 'UNKNOWN'),
                   ('NOT_APPLICABLE', 'NOT_APPLICABLE')}
        a = ['K1', 'A']
        for app in ('APPLICABLE', 'UNKNOWN', 'NOT_APPLICABLE'):
            for finding in ('SUPPORTED_FOR_SCOPE', 'GAP_SUPPORTED', 'UNKNOWN', 'NOT_APPLICABLE'):
                with self.subTest(app=app, finding=finding):
                    if (app, finding) not in allowed:
                        with self.assertRaises(ValueError):
                            check(data([a], [row(a, app, finding)]))
                    else:
                        r = check(data([a], [row(a, app, finding)]))
                        self.assertEqual(r['applicability_counts'][app], 1)
                        self.assertEqual(r['counts'][finding], 1)
                        self.assertEqual(sum(r['applicability_counts'].values()), 1)
                        self.assertEqual(sum(r['counts'].values()), 1)
                        self.assertTrue(r['pair_coverage_complete'])
                        self.assertFalse(r['protection_adequacy_determined'])

    def test_mixed_state_oracle_and_order_invariance(self):
        rng = random.Random(106904)
        universe = [['K' + str(i // 4), 'O' + str(i % 4)] for i in range(20)]
        states = [('APPLICABLE', 'SUPPORTED_FOR_SCOPE'), ('APPLICABLE', 'GAP_SUPPORTED'),
                  ('APPLICABLE', 'UNKNOWN'), ('UNKNOWN', 'UNKNOWN'),
                  ('NOT_APPLICABLE', 'NOT_APPLICABLE')]
        for i in range(240):
            expected = None if i % 5 == 0 else rng.sample(universe, rng.randrange(21))
            findings = [row(p, *rng.choice(states))
                        for p in rng.sample(universe, rng.randrange(21))]
            result = check(data(expected, findings))
            selected = [f for f in findings if expected is None or f['pair'] in expected]
            for key, field in [('counts', 'finding'), ('applicability_counts', 'applicability')]:
                for label, count in result[key].items():
                    self.assertEqual(count, len([f for f in selected if f[field] == label]))
            self.assertEqual(result['counted_row_count'], len(selected))
            self.assertFalse(result['evidence_authenticated'])
            self.assertFalse(result['protection_adequacy_determined'])
            if expected is None:
                self.assertIsNone(result['pair_coverage_complete'])
                self.assertIsNone(result['missing_count'])
                self.assertIsNone(result['unexpected_count'])
            else:
                self.assertEqual(result['missing_count'],
                                 len([p for p in expected if not any(f['pair'] == p for f in findings)]))
                self.assertEqual(result['unexpected_count'],
                                 len([f for f in findings if f['pair'] not in expected]))
                self.assertEqual(result['pair_coverage_complete'],
                                 result['missing_count'] == result['unexpected_count'] == 0)
                rng.shuffle(expected)
            rng.shuffle(findings)
            self.assertEqual(result, check(data(expected, findings)))

    def test_row_and_identifier_limits(self):
        pairs = [['K', 'O' + str(i)] for i in range(4096)]
        result = check(data(pairs, [row(p) for p in pairs]))
        self.assertEqual(result['expected_count'], 4096)
        self.assertEqual(result['counted_row_count'], 4096)
        self.assertTrue(result['pair_coverage_complete'])
        self.assertFalse(result['protection_adequacy_determined'])
        with self.assertRaises(ValueError):
            check(data(None, [row(p) for p in pairs + [['K','extra']]]))
        self.assertTrue(check(data([['A' * 80,'x']], [row(['A' * 80,'x'])]))['pair_coverage_complete'])
        for invalid in ('A' * 81, '', 'A B', 'é', 'A\n', '-A'):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                check(data([[invalid,'x']], []))

    def test_cli_exact_size_and_nested_duplicate(self):
        cmd = [sys.executable, '-B', str(Path(__file__).with_name('matrix_check.py'))]
        payload = json.dumps(data([], [])).encode()
        padded = payload + b' ' * (262144 - len(payload))
        good = subprocess.run(cmd, input=padded, capture_output=True, timeout=5)
        self.assertEqual(good.returncode, 0)
        self.assertEqual(json.loads(good.stdout), check(data([], [])))
        for invalid in (padded + b' ', b'{"population_id":"p","expected_pairs":null,"findings":[{"pair":["K","O"],"applicability":"APPLICABLE","finding":"UNKNOWN","finding":"GAP_SUPPORTED"}]}'):
            bad = subprocess.run(cmd, input=invalid, capture_output=True, timeout=5)
            self.assertEqual(bad.returncode, 2)
            self.assertEqual(bad.stdout, b'')
            self.assertEqual(bad.stderr.strip(), b'MATRIX_HOLD: invalid or unsupported input')

    def test_worked_example_structure(self):
        source = Path(__file__).with_name('worked-example.md').read_text(encoding='utf-8')
        blocks = re.findall(r'```json\n(.*?)\n```', source, re.DOTALL)
        self.assertEqual(len(blocks), 1)
        fixture = json.loads(blocks[0])
        result = check(fixture)
        self.assertEqual(result['population_id'], 'example-v1')
        self.assertEqual(result['expected_count'], 6)
        self.assertEqual(result['counted_row_count'], 6)
        self.assertEqual((result['missing_count'], result['unexpected_count']), (0, 0))
        self.assertEqual(result['counts'], {'SUPPORTED_FOR_SCOPE': 2, 'GAP_SUPPORTED': 1,
                                            'UNKNOWN': 3, 'NOT_APPLICABLE': 0})
        self.assertEqual(result['applicability_counts'], {'APPLICABLE': 6, 'UNKNOWN': 0,
                                                          'NOT_APPLICABLE': 0})
        self.assertTrue(result['pair_coverage_complete'])
        self.assertFalse(result['evidence_authenticated'])
        self.assertFalse(result['protection_adequacy_determined'])

    def test_preference_version_binding(self):
        package = Path(__file__).parent
        frontmatter = (package / 'SKILL.md').read_text(encoding='utf-8').split('---', 2)[1]
        versions = re.findall(r'^  version: (\S+)$', frontmatter, re.MULTILINE)
        self.assertEqual(len(versions), 1)
        schema = json.loads((package / 'preferences/schema.json').read_text(encoding='utf-8'))
        example = json.loads((package / 'preferences/example.json').read_text(encoding='utf-8'))
        self.assertEqual(schema['properties']['base_skill_version']['const'], versions[0])
        self.assertEqual(example['base_skill_version'], versions[0])
        self.assertEqual(schema['properties']['skill_id']['const'], example['skill_id'])
        self.assertEqual(example['base_package_tree_sha1'], '0' * 40)

    def test_cli(self):
        cmd = [sys.executable, '-B', str(Path(__file__).with_name('matrix_check.py'))]
        for payload in (b'{"secret":"DO-NOT-ECHO","secret":1}', b' '*262145,
                        b'['*1200+b']'*1200, b'\xff'):
            r = subprocess.run(cmd, input=payload, capture_output=True, timeout=5)
            self.assertEqual(r.returncode, 2)
            self.assertEqual(r.stdout, b'')
            self.assertNotIn(b'DO-NOT-ECHO', r.stderr)
        d = data([['R','A']], [row(['R','A'])])
        r = subprocess.run(cmd, input=json.dumps(d).encode(), capture_output=True, timeout=5)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(json.loads(r.stdout), check(d))


if __name__ == '__main__':
    unittest.main()
