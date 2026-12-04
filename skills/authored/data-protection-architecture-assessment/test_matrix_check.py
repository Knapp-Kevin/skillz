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

    def test_preference_version_binding(self):
        package = Path(__file__).parent
        frontmatter = (package / 'SKILL.md').read_text(encoding='utf-8').split('---', 2)[1]
        versions = re.findall(r'^  version: (\S+)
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
, frontmatter, re.MULTILINE)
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
