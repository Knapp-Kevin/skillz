"""Final-candidate static and schema tests; no agent behavior or native storage claim."""
import json,hashlib,pathlib,re,subprocess,tempfile,unittest,zipfile
from jsonschema import Draft202012Validator
P=pathlib.Path(__file__).resolve().parent
S='technical-competency-calibration';Z=P/f'{S}-v1.1.0.zip';R=json.loads((P/f'{S}-v1.1.0-receipt.json').read_text())
H=lambda b:hashlib.sha256(b).hexdigest();G=lambda b:hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def files(z):
 with zipfile.ZipFile(z) as a:
  assert a.testzip() is None;assert len(a.namelist())==len(set(a.namelist()));assert all(x.startswith(S+'/') and '..' not in pathlib.PurePosixPath(x).parts for x in a.namelist());return {n.split('/',1)[1]:a.read(n) for n in a.namelist()}
F=files(Z);schema=json.loads(F['preferences/schema.json']);example=json.loads(F['preferences/example.json']);Draft202012Validator.check_schema(schema);V=Draft202012Validator(schema)
valid=dict(example,base_package_tree_sha1=R['package_tree_sha1'])
def identity_ok(overlay,expected):
 # author-side contract model only: expected identity must come from a trusted host proof
 return expected is not None and V.is_valid(overlay) and overlay['base_package_tree_sha1']==expected
class Final(unittest.TestCase):
 def test_archive_and_members(self):
  self.assertEqual(H(Z.read_bytes()),R['archive_sha256']);self.assertEqual(G(Z.read_bytes()),R['archive_git_blob']);self.assertEqual({k:H(v) for k,v in F.items()},R['member_sha256']);self.assertEqual({k:G(v) for k,v in F.items()},R['member_git_blob']);self.assertEqual(len(F),11)
 def test_package_tree(self):
  with tempfile.TemporaryDirectory() as td:
   root=pathlib.Path(td);subprocess.run(['git','init','-q',td],check=True)
   for k,v in F.items():
    f=root/k;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(v)
   subprocess.run(['git','-C',td,'add','--','.'],check=True);self.assertEqual(subprocess.check_output(['git','-C',td,'write-tree'],text=True).strip(),R['package_tree_sha1'])
 def test_exact_delta(self):
  old=P/f'{S}-v1.0.0.zip';self.assertEqual(H(old.read_bytes()),R['baseline_archive_sha256']);a=files(old);self.assertEqual(set(F),set(a));self.assertEqual(sorted(k for k in F if F[k]!=a[k]),R['modified']);self.assertEqual(sorted(k for k in F if F[k]==a[k]),R['unchanged'])
 def test_inline_and_global_guard(self):
  for k in ['references/calibration.md','references/instruction-generation.md']:
   s=F[k].decode();row=next(l for l in s.splitlines() if l.startswith('| A ') and 'skip only' in l);self.assertIn('while explaining or verifying material unfamiliar implementation context and prerequisites',row)
  s=F['SKILL.md'].decode();c=F['references/instruction-generation.md'].decode();self.assertIn('explicitly pair that permission with a same-topic new-context guard',s)
  for needle in ['including equivalent wording','remove the skip-basics permission instead','repair or remove that permission before export','without repeating demonstrated fundamentals. Explain or verify unfamiliar provider guarantees, tool-specific behavior and environmental prerequisites']:
   self.assertIn(needle,c)
  self.assertIn('exclude one-time preferences and all competency-based clauses from the reusable fallback',s)
 def test_schema_rejects_legacy_missing_and_wrong_metadata(self):
  self.assertTrue(V.is_valid(valid));self.assertTrue(V.is_valid(example));self.assertFalse(V.is_valid({'version':1,'verbosity':'brief'}))
  for k in schema['required']:
   a=valid.copy();del a[k];self.assertFalse(V.is_valid(a),k)
  for k,v in [('version',1),('skill_id','other'),('base_skill_version','1.0.0'),('base_package_tree_sha1','0'*40),('base_package_tree_sha1','x'*40),('base_package_tree_sha1','1'*39)]:self.assertFalse(V.is_valid(dict(valid,**{k:v})),k)
 def test_schema_rejects_non_allowlisted_content(self):
  metadata=set(schema['required']);self.assertEqual(set(schema['properties'])-metadata,{'interview_mode','question_pacing','verbosity','terminology','examples','presentation','collaboration'})
  for k in ('competency','evidence','authority','instruction_block','owner_id','scope','secrets','extra'):self.assertFalse(V.is_valid(dict(valid,**{k:'arbitrary'})),k)
  for k in set(schema['properties'])-metadata:self.assertFalse(V.is_valid(dict(valid,**{k:'not-an-enum'})),k)
 def test_identity_binding_model(self):
  e=R['package_tree_sha1'];self.assertTrue(identity_ok(valid,e));self.assertFalse(identity_ok(example,e));self.assertFalse(identity_ok(valid,None));self.assertFalse(identity_ok(dict(valid,base_package_tree_sha1='a'*40),e));self.assertFalse(identity_ok(dict(valid,base_skill_version='1.0.0'),e))
 def test_lifecycle_guard_presence(self):
  s=F['preferences/README.md'].decode();e=F['SKILL.md'].decode()
  for n in ['Never trust the overlay or the fictional example','Schema validation checks field structure, not provenance','do not apply or persist the stored overlay','never fabricate a tree hash','never silently relabel an old overlay','atomic conditional write/create','stop applying the overlay immediately','same consent, scope and atomic mutation controls']:
   self.assertIn(n,s)
  self.assertIn('Do not load, apply or write an identity-unverified stored overlay',e)
 def test_metadata_cases_and_bounds(self):
  s=F['SKILL.md'].decode();self.assertIn('version: 1.1.0',s);self.assertLess(len(F['SKILL.md']),20000);self.assertLessEqual(len(re.search(r'^description: (.*)$',s,re.M)[1]),200)
  c=F['references/acceptance-cases.md'].decode();self.assertEqual(re.findall(r'\*\*(A10-\d+):',c),[f'A10-{i:02}' for i in range(1,7)]);self.assertEqual(re.findall(r'\*\*(A09-\d+):',c),[f'A09-{i:02}' for i in range(1,5)])
 def test_compression_contract(self):
  e=F['SKILL.md'].decode();c=F['references/instruction-generation.md'].decode()
  for n in ('10–30 words','30–60 words','below 80','Never pad','never be described as a standalone safety contract','No style-only shortcut for a task or competency rule','Do not substitute a preference for an explicitly requested competency assessment','Never rely on a host to supply an omitted topic-specific new-context guard','do not rerun assessment or append the summary to recurring context'):
   self.assertIn(n,c)
  self.assertNotIn('120–250 words',e+c)
  self.assertIn('Competency-bearing or standalone handoffs preserve the portable floor',e)
 def test_compact_examples_and_preserved_expanded_examples(self):
  c=F['references/instruction-generation.md'].decode();old=files(P/f'{S}-v1.0.0.zip')['references/instruction-generation.md'].decode()
  old_quotes=[l[2:] for l in old.splitlines() if l.startswith('> ')];quotes=[l[2:] for l in c.splitlines() if l.startswith('> ')]
  self.assertEqual(quotes[1::2],old_quotes);self.assertEqual(len(quotes),8)
  for i,(short,long) in enumerate(zip(quotes[::2],quotes[1::2])):
   self.assertLess(len(short.split()),len(long.split()));self.assertLessEqual(len(short.split()),80);self.assertEqual(len(short.split()),R['example_comparison'][i]['compact_words']);self.assertEqual(len(short.encode()),R['example_comparison'][i]['compact_bytes']);self.assertEqual(short,R['example_comparison'][i]['compact'])
  for q in quotes[::2][:3]:
   for term in ['facts','assumptions','unknowns','risks','prerequisites','checks','unverified outcomes','consequential ambiguity','required permission','consent']:
    self.assertIn(term,q)
  for term in ['providers','tools','versions','codebases','environments','prerequisites']:
   self.assertIn(term,quotes[0])
  self.assertNotIn('expert',quotes[6]);self.assertNotIn('permission',quotes[6]);self.assertLessEqual(len(quotes[6].split()),30)
 def test_legacy_v2_and_reuse_boundaries(self):
  old=json.loads(files(P/f'{S}-v1.0.0.zip')['preferences/example.json']);self.assertFalse(V.is_valid(old));self.assertFalse(identity_ok(dict(valid,base_package_tree_sha1=R['baseline_tree']),R['package_tree_sha1']))
  c=F['references/acceptance-cases.md'].decode();self.assertEqual(re.findall(r'\*\*(A11-\d+):',c),[f'A11-{i:02}' for i in range(1,13)])
  self.assertIn('never silently migrate',F['preferences/README.md'].decode())
if __name__=='__main__':unittest.main(verbosity=2)
