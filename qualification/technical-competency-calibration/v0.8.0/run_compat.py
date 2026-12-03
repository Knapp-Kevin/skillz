#!/usr/bin/env python3
"""Execute the exact upstream checker against an isolated, exact v0.8.0 package."""
import argparse, hashlib, json, pathlib, subprocess, sys, tempfile, zipfile
P=pathlib.Path(__file__).resolve().parent
SLUG='technical-competency-calibration'
BLOB='2c18d682c6f3b8c31fcef9daeb28b191bde6e69d'
EXPECTED_HOSTS={'github-copilot','claude-code','openai-codex','gemini-cli','hermes-agent','claude-apps','gemini-apps','m365-copilot-chat','m365-agent-builder','m365-agents-toolkit'}
def sha(b):return hashlib.sha256(b).hexdigest()
def blob(b):return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def main():
 a=argparse.ArgumentParser(description=__doc__);a.add_argument('--checker',required=True,type=pathlib.Path);a.add_argument('--out',required=True,type=pathlib.Path);a=a.parse_args()
 r=json.loads((P/'candidate-receipt.json').read_text()); z=P/'candidate.zip'; source=a.checker.read_bytes()
 if blob(source)!=BLOB:raise SystemExit('HOLD: upstream checker blob does not match pinned reviewed source')
 if sha(z.read_bytes())!=r['archive_sha256']:raise SystemExit('HOLD: candidate archive mismatch')
 with tempfile.TemporaryDirectory(prefix='calibration-gate-') as t:
  root=pathlib.Path(t); checker=root/'engine/builder/host_compat.py';checker.parent.mkdir(parents=True);checker.write_bytes(source)
  folder=root/'skills/authored'/SLUG;folder.mkdir(parents=True)
  with zipfile.ZipFile(z) as f:
   expected={SLUG+'/'+k:v for k,v in r['member_sha256'].items()}
   if len(f.namelist())!=len(expected) or set(f.namelist())!=set(expected) or f.testzip() is not None:raise SystemExit('HOLD: archive member mismatch')
   for n,digest in expected.items():
    data=f.read(n)
    if sha(data)!=digest:raise SystemExit('HOLD: member hash mismatch '+n)
    dst=folder/n.split('/',1)[1];dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(data)
  cmd=[sys.executable,'-I','-B',str(checker),'--skill',SLUG,'--require-authored-ready']
  p=subprocess.run(cmd,cwd=root,capture_output=True,text=True,timeout=120)
  try:report=json.loads(p.stdout)
  except ValueError:report=None
  unchanged=(blob(checker.read_bytes())==BLOB and {f.relative_to(folder).as_posix():sha(f.read_bytes()) for f in folder.rglob('*') if f.is_file()}==r['member_sha256'])
  rows=report.get('results',[]) if isinstance(report,dict) else []
  passed=(p.returncode==0 and unchanged and len(rows)==10 and {x.get('host') for x in rows}==EXPECTED_HOSTS and all(x.get('skill')==SLUG and x.get('format_valid') and x.get('package_ready') and not x.get('blockers') for x in rows) and report.get('authored_admission',{}).get('status')=='STATIC_ADMISSION_READY')
  receipt={'claim':'EXACT_UPSTREAM_STATIC_CHECKER_EXECUTION_ONLY','candidate_sha256':r['archive_sha256'],'checker_git_blob_sha':BLOB,'python':sys.version,'command':'python3 engine/builder/host_compat.py --skill '+SLUG+' --require-authored-ready','exit_code':p.returncode,'unchanged_inputs':unchanged,'state':'PASS' if passed else 'HOLD','report':report,'stdout':p.stdout,'stderr':p.stderr,'native_behavior':'NOT_RUN'}
  with a.out.open('x') as f:json.dump(receipt,f,indent=2)
  print(receipt['state']);return 0 if passed else 2
if __name__=='__main__':sys.exit(main())
