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

def snap(*pairs, complete=True, release=False, release_provenance=False, empty=False):
    return {"entries":[dict(path=k,**({"text":v} if v is not None else {})) for k,v in pairs],
            "coverage":{"source_inventory_complete":complete,"metadata_complete":complete,
                        "release_inventory_complete":release,"limitations":False,
                        "release_provenance_complete":release_provenance,"empty_repository_verified":empty}}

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
          ("commented workflow",snap((".github/workflows/release.yml","# run: bla harden . --apply")),"source","REVIEW"),
          ("fenced declaration",snap(("README.md","Example:\n```text\nOur release is protected with BLA.\n```")),"source","PROCEED"),
          ("staged directory",snap((".bla-hardened",None)),"source","REVIEW"),
          ("manifest name only",snap(("app.bla-manifest.json",None)),"release","REVIEW"),
          ("declared manifest",snap(("app.bla-manifest.json",json.dumps({"protectedSha256":"a"*64})),release=True),"release","EXCLUDE"),
          ("other protector",snap(("README.md","Our release is protected with VMProtect.")),"source","EXCLUDE"),
          ("first-party declaration",snap(("README.md","The public target **is `bla harden` output**.")),"source","EXCLUDE"),
          ("nested lab",snap(("challenge/v6/README.md","The public target **is `bla harden` output**.")),"source","REVIEW"),
          ("release unknown",snap(("package.json",package())),"release","REVIEW"),
          ("release inventory and release provenance",snap(("package.json",package()),("release-notes.md","Version 1.0 source-built and identified."),release=True,release_provenance=True),"release","PROCEED"),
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
    def test_qualified_declarations_and_release_manifests(self):
        # Fixed expectation contrasts from independent metadata-only challenge.
        cases = [
            ("own production release", "README.md", "Our production release is protected with BLA Shield.", "source", "EXCLUDE"),
            ("definite production release", "README.md", "The production release is hardened with BLA Shield.", "source", "EXCLUDE"),
            ("root production release", "README.md", "Production release is protected with BLA Shield.", "source", "EXCLUDE"),
            ("own release artifacts", "README.md", "Our release artifacts are protected with BLA Shield.", "source", "EXCLUDE"),
            ("neighbor official build", "README.md", "Our official public build is shielded with BLA.", "source", "EXCLUDE"),
            ("qualified generic protector", "README.md", "Our production release is protected with VMProtect.", "source", "EXCLUDE"),
            ("unrecognized qualifier", "README.md", "Our platform-specific release is protected with BLA Shield.", "source", "REVIEW"),
            ("example path", "examples/demo/README.md", "Our production release is protected with BLA Shield.", "source", "REVIEW"),
            ("blockquote", "README.md", "> Our production release is protected with BLA Shield.", "source", "PROCEED"),
            ("fenced example", "README.md", "~~~text\nOur production release is protected with BLA Shield.\n~~~", "source", "PROCEED"),
            ("inline quotation", "README.md", "For example, the phrase is 'Our production release is protected with BLA Shield.'", "source", "PROCEED"),
            ("negative declaration", "README.md", "Our production release is not protected with BLA Shield.", "source", "PROCEED"),
            ("generic words", "README.md", "Production releases use ordinary TLS and minification.", "source", "PROCEED"),
        ]
        for label, path, text, scope, expect in cases:
            with self.subTest(label=label):
                self.assertEqual(p.classify(snap((path,text)),scope)["decision"],expect)
        positive = "This release is protected with BLA Shield."
        negative = "This release is not protected with BLA Shield."
        manifests = [
            ("enabled", {"protection":{"tool":"BLA Shield","enabled":True}}, "EXCLUDE"),
            ("disabled", {"protection":{"tool":"BLA Shield","enabled":False}}, "REVIEW"),
            ("missing flag", {"protection":{"tool":"BLA Shield"}}, "REVIEW"),
            ("string flag", {"protection":{"tool":"BLA Shield","enabled":"true"}}, "REVIEW"),
            ("disabled plus positive", {"protection":{"tool":"BLA Shield","enabled":False},"statement":positive}, "REVIEW"),
            ("enabled plus negative", {"protection":{"tool":"BLA Shield","enabled":True},"statement":negative}, "REVIEW"),
            ("statement only", {"statement":"Our production release is protected with BLA Shield."}, "EXCLUDE"),
            ("concordant declaration", {"protection":{"tool":"BLA Shield","enabled":True},"statement":positive}, "EXCLUDE"),
            ("generic TLS", {"protection":{"tool":"TLS","enabled":True}}, "PROCEED"),
            ("illustrative statement", {"statement":"For example, a fictional phrase is 'Our production release is protected with BLA Shield.'"}, "PROCEED"),
            ("generic tool declaration", {"protection":{"tool":"VMProtect","enabled":True}}, "EXCLUDE"),
        ]
        for label, value, expect in manifests:
            with self.subTest(label=label):
                result=p.classify(snap(("release-manifest.json",json.dumps({"artifact":"fixture.zip",**value})),release=True,release_provenance=True),"release")
                self.assertEqual(result["decision"],expect)
                self.assertFalse(result["absence_guaranteed"])
        fixture=snap(("examples/demo/release-manifest.json",json.dumps({"protection":{"tool":"BLA Shield","enabled":True}})),
                     ("release-notes.md","Version 1.0 uses ordinary compilation."),release=True,release_provenance=True)
        self.assertEqual(p.classify(fixture,"release")["decision"],"REVIEW")
        partial=snap(("README.md","Our production release is protected with BLA Shield."),complete=False)
        self.assertEqual(p.classify(partial,"source")["decision"],"EXCLUDE")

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
    def test_independent_false_clearance_controls(self):
        base = snap(("package.json", "{}"))
        cases=[
            ("empty package",snap(("package.json","")),"source","REVIEW"),
            ("invalid structured fields",snap(("package.json",'{"scripts":[],"dependencies":[]}')),"source","REVIEW"),
            ("binary-only release",snap(("release/app.bin",None),release=True),"release","REVIEW"),
            ("release source alone",snap(("package.json",package()),release=True),"release","REVIEW"),
            ("empty unattested inventory",snap(),"source","REVIEW"),
            ("explicitly verified empty inventory",snap(empty=True),"source","PROCEED"),
            ("example release manifest",snap(("examples/release-manifest.json",'{"version":"example"}'),("release/sample.bin",None),release=True,release_provenance=True),"release","REVIEW"),
            ("contradictory empty inventory",snap(("package.json","{}"),empty=True),"source","REVIEW"),
            ("empty relevant README",snap(("README.md","")),"source","REVIEW"),
            ("release flag alone",snap(("release/app.bin",None),release=True,release_provenance=True),"release","REVIEW"),
            ("release provenance missing",snap(("release-notes.md","Version 1.0"),release=True),"release","REVIEW"),
            ("HTML-commented illustrative declaration",snap(("README.md","<!--\nOur release is protected with BLA.\n-->")),"source","PROCEED"),
            ("tilde-fenced illustrative declaration",snap(("README.md","~~~text\nOur release is protected with BLA.\n~~~")),"source","PROCEED"),
            ("snapshot metadata cap",snap(*[(f"pkg{i}/package.json","{}") for i in range(p.MAX_METADATA+1)]),"source","REVIEW"),
        ]
        wrong={**base,"coverage":{**base["coverage"],"limitations":0}}
        cases.append(("invalid coverage boolean",wrong,"source","REVIEW"))
        for label,s,scope,expected in cases:
            with self.subTest(label=label):
                self.assertEqual(p.classify(s,scope)["decision"],expected)

    def test_formal_g4_boundaries(self):
        cases=[
            ("bold declaration",snap(("README.md","**Our release is protected with BLA.**")),"EXCLUDE"),
            ("inline bold declaration",snap(("README.md","Our release is **protected** with BLA.")),"EXCLUDE"),
            ("heading declaration",snap(("README.md","## Our release is protected with BLA.")),"EXCLUDE"),
            ("normal formatted readme",snap(("README.md","## Our release uses Vite.")),"PROCEED"),
            ("quoted separator",snap(("package.json",package(scripts={"echo":"echo 'Note; bla harden . --apply'"}))),"PROCEED"),
            ("real separator",snap(("package.json",package(scripts={"build":"echo note; bla harden . --apply"}))),"EXCLUDE"),
            ("malformed workflow",snap((".github/workflows/release.yml","steps: [")),"REVIEW"),
            ("unattested workflow",snap((".github/workflows/ci.yml","steps:\n  - run: npm test")),"REVIEW"),
        ]
        validated=snap((".github/workflows/ci.yml","steps:\n  - run: npm test"))
        validated["entries"][0]["syntax_validated"]=True
        cases.append(("independently syntax-validated workflow",validated,"PROCEED"))
        for label,s,expected in cases:
            with self.subTest(label=label):
                self.assertEqual(p.classify(s,"source")["decision"],expected)

    def test_unselected_symlink_and_root_ancestry(self):
        with tempfile.TemporaryDirectory() as tmp:
            parent=Path(tmp)
            root=parent/"repo"; root.mkdir()
            (root/"package.json").write_text("{}")
            benign=parent/"benign.txt"; benign.write_text("not scanned")
            try:
                (root/"ordinary.txt").symlink_to(benign)
                (parent/"alias").symlink_to(parent,target_is_directory=True)
            except OSError: self.skipTest("symlinks unavailable")
            self.assertEqual(p.classify(p.local_snapshot(root),"source")["decision"],"REVIEW")
            with self.assertRaises(ValueError): p.local_snapshot(parent/"alias"/"repo")

    def test_snapshot_symlink_and_local_aggregate_budget(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t)
            original=root/"snapshot.json"; original.write_text(json.dumps(snap(("package.json","{}"))))
            try: (root/"alias.json").symlink_to(original)
            except OSError: self.skipTest("symlinks unavailable")
            proc=subprocess.run([sys.executable,"-I",str(SCRIPT),"--snapshot",str(root/"alias.json")],text=True,capture_output=True)
            self.assertEqual(proc.returncode,2)
            self.assertEqual(json.loads(proc.stdout)["decision"],"REVIEW")
            checkout=root/"checkout"; checkout.mkdir()
            for i in range(4):
                sub=checkout/str(i); sub.mkdir(); (sub/"README.md").write_text("a"*28)
            old_input,old_bytes=p.MAX_INPUT,p.MAX_BYTES
            try:
                p.MAX_INPUT,p.MAX_BYTES=64,32
                result=p.classify(p.local_snapshot(checkout),"source")
                self.assertEqual(result["decision"],"REVIEW")
                self.assertFalse(result["coverage_complete"])
            finally: p.MAX_INPUT,p.MAX_BYTES=old_input,old_bytes

    def test_receipt_no_raw_text(self):
        r=p.classify(snap(("package.json",package(scripts={"postbuild":"bla harden . --apply SUPERSECRET"}))),"source")
        self.assertNotIn("SUPERSECRET",json.dumps(r))
if __name__=="__main__": unittest.main(verbosity=2)
