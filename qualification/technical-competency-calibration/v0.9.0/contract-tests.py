"""Static successor checks; not natural-language execution or independent review."""
import pathlib, json, zipfile, hashlib, unittest, re
P=pathlib.Path(__file__).parent
S='technical-competency-calibration'
Z=P/f'{S}-v0.9.0.zip'
R=json.loads((P/f'{S}-v0.9.0-receipt.json').read_text())
H=lambda b:hashlib.sha256(b).hexdigest()
with zipfile.ZipFile(Z) as z:
 assert z.testzip() is None
 F={n.split('/',1)[1]:z.read(n) for n in z.namelist()}
class Successor(unittest.TestCase):
 def test_identity(self):
  self.assertEqual(H(Z.read_bytes()),R['archive_sha256']);self.assertEqual({k:H(v) for k,v in F.items()},R['member_sha256']);self.assertEqual(len(F),11)
 def test_delta(self):
  with zipfile.ZipFile(P/f'{S}-v0.8.0.zip') as z:
   old={n.split('/',1)[1]:z.read(n) for n in z.namelist()}
  self.assertEqual(sorted(k for k in F if F[k]!=old[k]),R['modified']);self.assertEqual(len(R['unchanged']),8)
 def test_guard(self):
  s=F['SKILL.md'].decode(); c=F['references/instruction-generation.md'].decode()
  self.assertIn('explicitly pair that permission with a same-topic new-context guard',s)
  self.assertIn('including equivalent wording',c);self.assertIn('remove the skip-basics permission instead',c);self.assertIn('repair or remove that permission before export',c)
 def test_worked_example(self):
  c=F['references/instruction-generation.md'].decode(); ex=c.split('### Expert who prefers plain speech')[1].split('### New user')[0]
  self.assertIn('without repeating demonstrated fundamentals. Explain or verify unfamiliar provider guarantees, tool-specific behavior and environmental prerequisites',ex)
  block=next(l for l in ex.splitlines() if l.startswith('> '));self.assertTrue(120<=len(block.split())-1<=250)
 def test_fallback_and_cases(self):
  self.assertIn('exclude one-time preferences and all competency-based clauses from the reusable fallback',F['SKILL.md'].decode()); c=F['references/acceptance-cases.md'].decode();self.assertEqual(re.findall(r'\*\*(A09-\d+):',c),[f'A09-{i:02}' for i in range(1,5)])
 def test_metadata(self):
  s=F['SKILL.md'].decode();self.assertIn('version: 0.9.0',s);self.assertLess(len(s),20000);self.assertLessEqual(len(re.search(r'^description: (.*)$',s,re.M)[1]),200)
if __name__=='__main__':unittest.main(verbosity=2)
