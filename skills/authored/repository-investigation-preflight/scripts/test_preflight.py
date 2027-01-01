#!/usr/bin/env python3
"""Regression qualification using synthetic repository metadata and static local trees."""
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT=Path(__file__).with_name("preflight.py")
spec=importlib.util.spec_from_file_location("preflight", SCRIPT)
p=importlib.util.module_from_spec(spec)
sys.dont_write_bytecode=True
spec.loader.exec_module(p)

def snap(*pairs, complete=True, release=False):
    return {"entries":[dict(path=k,**({"text":v} if v is not None else {})) for k,v in pairs],
            "coverage":{"source_inventory_complete":complete,"metadata_complete":complete,
                        "release_inventory_complete":release,"limitations":False}}

def package(**kw): return json.dumps({"name":"example",**kw})

class Tests(unittest.TestCase):
    def test_metadata_cases(self):
        cases=[
          ("clean package",snap(("package.json",package(dependencies={"vite":"1"}))),"source","PROCEED"),
          ("ordinary minification",snap(("package.json",package(scripts={"build":"vite build --minify"}))),"source","PROCEED"),
          ("plain acronym",snap(("README.md","BLA is our label.")),"source","PROCEED"),
          ("research discussion",snap(("README.md","We study BLA Shield and REA.\n```sh\nnpx bla-agents harden . --apply\n```")),"source","PROCEED"),
          ("tool source",snap(("package.json",json.dumps({"name":"bla-agents"}))),"source","REVIEW"),
          ("dependency only",snap(("package.json",package(devDependencies={"bla-agents":"3.16.0"}))),"source","REVIEW"),
          ("alias dependency",snap(("package.json",package(devDependencies={"bla-shield":"1"}))),"source","REVIEW"),
          ("dry run only",snap(("package.json",package(scripts={"prebuild":"npx -y bla-agents@3.16.0 harden . --dry-run"}))),"source","PROCEED"),
          ("restore only",snap(("package.json",package(scripts={"undo":"bla harden . --restore"}))),"source","PROCEED"),
          ("staged only",snap(("package.json",package(scripts={"postbuild":"bla harden ."}))),"source","REVIEW"),
          ("promoted build",snap(("package.json",package(scripts={"postbuild":"bla harden . --apply"}))),"source","EXCLUDE"),
          ("workflow",snap((".github/workflows/release.yml","steps:\n  - run: npx -y bla-agents@3.16.0 defend ./dist --manifest")),"source","EXCLUDE"),
          ("bundler",snap(("vite.config.ts","import { blaVitePlugin } from 'bla-agents/bundler';\nexport default {plugins:[blaVitePlugin({})]}")),"source","EXCLUDE"),
          ("commented bundler",snap(("vite.config.ts","// import { blaVitePlugin } from 'bla-agents/bundler';\n// blaVitePlugin({})")),"source","PROCEED"),
          ("example bundler",snap(("examples/vite.config.ts","import { blaVitePlugin } from 'bla-agents/bundler';\nexport default {plugins:[blaVitePlugin({})]}")),"source","REVIEW"),
          ("config",snap((".blarc",None)),"source","REVIEW"),
          ("extensionless declaration",snap(("README","Our release is protected with BLA.")),"source","EXCLUDE"),
          ("quoted workflow",snap((".github/workflows/release.yml",'steps:\n  - run: "npx bla-agents harden . --apply"')),"source","EXCLUDE"),
          ("commented workflow",snap((".github/workflows/release.yml","# run: bla harden . --apply")),"source","PROCEED"),
          ("fenced declaration",snap(("README.md","Example:\n```text\nOur release is protected with BLA.\n```")),"source","PROCEED"),
          ("staged directory",snap((".bla-hardened",None)),"source","REVIEW"),
          ("manifest name only",snap(("app.bla-manifest.json",None)),"release","REVIEW"),
          ("declared manifest",snap(("app.bla-manifest.json",json.dumps({"protectedSha256":"a"*64})),release=True),"release","EXCLUDE"),
          ("other protector",snap(("README.md","Our release is protected with VMProtect.")),"source","EXCLUDE"),
          ("first-party declaration",snap(("README.md","The public target **is `bla harden` output**.")),"source","EXCLUDE"),
          ("nested lab",snap(("challenge/v6/README.md","The public target **is `bla harden` output**.")),"source","REVIEW"),
          ("release unknown",snap(("package.json",package())),"release","REVIEW"),
          ("release inventory",snap(("package.json",package()),release=True),"release","PROCEED"),
          ("partial source",snap(("package.json",package()),complete=False),"source","REVIEW"),
          ("partial positive",snap(("README.md","Our release is protected with BLA."),complete=False),"release","EXCLUDE"),
          ("duplicate JSON keys",snap(("package.json",'{"scripts":{"postbuild":"bla harden . --apply"},"scripts":{}}')),"source","REVIEW"),
          ("nonfinite JSON",snap(("package.json",'{"x":NaN}')),"source","REVIEW"),
          ("malformed JSON",snap(("package.json","invalid")),"source","REVIEW"),
          ("missing text",snap(("package.json",None)),"source","REVIEW"),
          ("large metadata",snap(("package.json","x"*(p.MAX_BYTES+1))),"source","REVIEW"),
          ("inert echo",snap(("package.json",package(scripts={"echo":"echo 'bla harden . --apply'"}))),"source","PROCEED"),
        ]
        for name,s,scope,expect in cases:
            with self.subTest(name=name):
                r=p.classify(s,scope)
                self.assertEqual(r["decision"],expect)
                self.assertFalse(r["absence_guaranteed"])
        print(f"metadata cases: {len(cases)}")
    def test_traversal_rejected(self):
        for name in ("../package.json","/package.json","x\\package.json","x\n/package.json"):
            with self.subTest(name=name),self.assertRaises(ValueError):
                p.classify(snap((name,"{}")),"source")
    def test_duplicate_rejected(self):
        with self.assertRaises(ValueError): p.classify(snap(("package.json","{}"),("package.json","{}")),"source")
    def test_local_roots_and_no_execution(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/"package.json").write_text(package(scripts={"postbuild":"touch EXECUTED && bla harden . --apply"}))
            (root/"payload.js").write_text("THIS MUST NOT BE INGESTED")
            s=p.local_snapshot(root); result=p.classify(s,"source")
            self.assertEqual(result["decision"],"EXCLUDE")
            self.assertFalse((root/"EXECUTED").exists())
            self.assertEqual([e["path"] for e in s["entries"]],["package.json"])
    def test_local_negative_and_release(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); (root/"package.json").write_text(package())
            s=p.local_snapshot(root)
            self.assertEqual(p.classify(s,"source")["decision"],"PROCEED")
            self.assertEqual(p.classify(s,"release")["decision"],"REVIEW")
    def test_local_symlink(self):
        with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as external:
            root=Path(tmp); outside=Path(external)/"outside"; outside.write_text("SECRET")
            try: (root/"package.json").symlink_to(outside)
            except OSError: self.skipTest("symlinks unavailable")
            s=p.local_snapshot(root)
            self.assertNotIn("SECRET",json.dumps(s))
            self.assertEqual(p.classify(s,"source")["decision"],"REVIEW")
    def test_cli_codes_and_invalid(self):
        for fixture,code in [(snap(("package.json",package())),0),(snap(("package.json",None)),2),(snap(("README.md","Our release is protected with BLA.")),3),({"bad":True},2)]:
            proc=subprocess.run([sys.executable,"-I",str(SCRIPT),"--snapshot","-"],input=json.dumps(fixture),text=True,capture_output=True)
            self.assertEqual(proc.returncode,code,proc.stdout+proc.stderr)
            self.assertIn("decision",json.loads(proc.stdout))
    def test_receipt_no_raw_text(self):
        r=p.classify(snap(("package.json",package(scripts={"postbuild":"bla harden . --apply SUPERSECRET"}))),"source")
        self.assertNotIn("SUPERSECRET",json.dumps(r))
if __name__=="__main__": unittest.main(verbosity=2)
