#!/usr/bin/env python3
"""Bounded metadata-only anti-analysis preflight; never executes target content."""
import argparse
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import sys

MAX_FILES = 20000
MAX_METADATA = 300
MAX_BYTES = 256 * 1024
MAX_INPUT = 16 * 1024 * 1024
PACKAGES = {"bla-agents", "bla-shield"}
CONFIGS = {"bla.config.json", ".blarc", ".blarc.json"}
SKIP = {".git", "node_modules", ".venv", "venv", "__pycache__", ".cache"}
CONTEXT = {"docs", "doc", "examples", "example", "tests", "test", "fixtures",
           "fixture", "benchmarks", "benchmark", "challenge", "challenges"}
BUILD = re.compile(r"^(?:vite|rollup|webpack|esbuild)\.config(?:\.[\w-]+)?\.(?:js|ts|mjs|cjs|mts|cts)$", re.I)
PACKAGE = r"(?:bla-agents|bla-shield)(?:@[\w.\-]+)?"
COMMAND = re.compile(r"(?:^|[;&|]\s*|\brun:\s*[\x22\x27]?|\n\s*)\s*(?:(?:npx(?:\s+(?:-y|--yes|--offline))*|pnpm\s+exec|bunx|npm\s+exec\s+--|yarn\s+exec)\s+)?(?:bla|"+PACKAGE+r")\s+(harden|defend|protect)\b([^\n;&|]*)", re.I)
PLUGIN = re.compile(r"\b(?:blaVitePlugin|blaRollupPlugin|blaWebpackPlugin|blaEsbuildPlugin)\s*\(")
PACKAGE_IMPORT = re.compile(r"""['"](?:bla-agents|bla-shield)/bundler['"]""")
DECLARATION = re.compile(r"(?im)^\s*(?:[-*]\s+)?(?:the\s+)?(?:public target|release(?:s| artifacts?)?|(?:this|our)\s+(?:app|software|build|artifact|release|project)|build outputs?)\s+(?:is|are|was|were)\s+(?:\*\*|`)*\s*(?:protected|hardened|shielded)\s+(?:with|by|using)\s+(?:BLA(?: Shield)?|bla-agents|bla-shield)\b|^\s*The public target \*\*is `bla harden` output\*\*", re.I)
GENERIC = re.compile(r"(?im)^\s*(?:[-*]\s+)?(?:the\s+)?(?:release(?:s| artifacts?)?|(?:this|our)\s+(?:app|software|build|artifact|release|project))\s+(?:is|are|was|were)\s+(?:protected|packed|hardened|shielded)\s+(?:with|by|using)\s+(?:VMProtect|Themida|WinLicense)\b")
HEX = re.compile(r"^[0-9a-f]{64}$", re.I)

def strict_loads(text):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("duplicate JSON key")
            result[key] = value
        return result
    def reject_constant(_):
        raise ValueError("non-finite JSON value")
    return json.loads(text, object_pairs_hook=unique, parse_constant=reject_constant)

def normalized(path):
    if not isinstance(path, str) or len(path) > 1024 or any(ord(c)<32 for c in path) or "\\" in path:
        raise ValueError("invalid metadata path")
    p = PurePosixPath(path)
    if p.is_absolute() or ".." in p.parts or not p.parts:
        raise ValueError("unsafe metadata path")
    return p

def wanted(p):
    n = p.name.lower()
    return (n in CONFIGS or n == "package.json" or n == "readme" or n.startswith("readme.") or
            n.endswith(".bla-manifest.json") or n == "bla-harden-summary.json" or
            bool(BUILD.fullmatch(n)) or
            (".github" in p.parts and "workflows" in p.parts and n.endswith((".yaml", ".yml"))) or
            n in {"makefile", "justfile", "dockerfile", ".gitlab-ci.yml", "azure-pipelines.yml", "jenkinsfile"} or
            (("scripts" in p.parts or "ci" in p.parts) and n.endswith((".sh", ".ps1", ".cmd", ".bat", ".yml", ".yaml", ".mjs", ".js"))))

def classify(snapshot, scope):
    if not isinstance(snapshot, dict) or not isinstance(snapshot.get("entries"), list):
        raise ValueError("snapshot requires entries array")
    entries = snapshot["entries"]
    if len(entries) > MAX_FILES: raise ValueError("too many entries")
    evidence, quality = [], []
    observed = set()
    seen = set()
    coverage = snapshot.get("coverage", {})
    if not isinstance(coverage, dict): raise ValueError("invalid coverage")
    def add(rule, strength, p, detail):
        key=(rule,str(p),strength)
        if key not in seen:
            seen.add(key)
            evidence.append({"rule":rule,"strength":strength,"path":str(p),"detail":detail})
    for entry in entries:
        if not isinstance(entry,dict): raise ValueError("invalid entry")
        p = normalized(entry.get("path"))
        if str(p) in observed: raise ValueError("duplicate path")
        observed.add(str(p))
        parts = [x.lower() for x in p.parts]
        contextual = bool(set(parts[:-1]) & CONTEXT)
        n = p.name.lower()
        text = entry.get("text")
        if text is not None and (not isinstance(text,str) or len(text.encode("utf-8")) > MAX_BYTES):
            quality.append("metadata unavailable or over limit: "+str(p)); text=None
        if wanted(p) and n not in CONFIGS and text is None:
            quality.append("metadata not read: "+str(p))
        def ev(rule,strength,detail):
            add(rule, "review" if contextual else strength,p, detail+(" (example/test/documentation context)" if contextual else ""))
        if n in CONFIGS: ev("BLA_CONFIG","review","BLA project configuration filename")
        if ".bla-hardened" in parts: ev("BLA_STAGED","review","staged hardening output name")
        if "blind-llm-agents" in parts: ev("BLA_SKILL","review","BLA agent skill path")
        if n.endswith(".bla-manifest.json") or n=="bla-harden-summary.json":
            try: meta=strict_loads(text or "")
            except (ValueError,TypeError): meta={}
            validated = isinstance(meta,dict) and (bool(HEX.fullmatch(str(meta.get("protectedSha256","")))) or
                (str(meta.get("schema","")).startswith("bla-harden-summary/") and meta.get("overallSuccess") is True))
            ev("BLA_PROVENANCE","exclude" if validated else "review","declared BLA output provenance" if validated else "unverified BLA provenance filename")
        if not wanted(p) or not text: continue
        if n == "readme" or n.startswith("readme."):
            # Ignore standalone commented and fenced examples.
            prose=re.sub(r"(?ms)^`{3,}[^\n]*\n.*?^`{3,}[^\n]*", "", text)
            if DECLARATION.search(prose): ev("BLA_DECLARED","exclude","explicit target protection declaration")
            if GENERIC.search(prose): ev("OTHER_DECLARED","exclude","explicit third-party anti-analysis protection declaration")
            continue
        if n == "package.json":
            try: pkg=strict_loads(text)
            except (ValueError,TypeError): quality.append("invalid package JSON: "+str(p)); continue
            if not isinstance(pkg,dict): quality.append("invalid package JSON: "+str(p)); continue
            if pkg.get("name") in PACKAGES: ev("BLA_TOOL","review","BLA tool package itself, not proof of protected release")
            for group in ("dependencies","devDependencies","optionalDependencies","peerDependencies"):
                deps=pkg.get(group,{})
                if isinstance(deps,dict) and PACKAGES.intersection(deps): ev("BLA_DEPENDENCY","review","BLA package dependency")
            scripts=pkg.get("scripts",{})
            commands=[v for v in scripts.values() if isinstance(v,str)] if isinstance(scripts,dict) else []
        elif BUILD.fullmatch(n):
            # Ignore simple comments. Import plus invocation is stronger than a textual mention.
            clean=re.sub(r"/\*.*?\*/|(?m:^\s*//.*$)", "", text, flags=re.S)
            if PACKAGE_IMPORT.search(clean) and PLUGIN.search(clean):
                ev("BLA_BUNDLER","exclude","BLA bundler imported and invoked")
            elif PACKAGE_IMPORT.search(clean) or PLUGIN.search(clean):
                ev("BLA_BUNDLER","review","possible BLA bundler configuration")
            commands=[]
        elif n in CONFIGS or n.endswith(".bla-manifest.json") or n=="bla-harden-summary.json":
            commands=[]
        else: commands=[re.sub(r"(?m)^\s*(?:#|//).*$", "", text)]
        for command in commands:
            # Exclude diagnostic-only and restore commands; stage-only harden is review.
            for m in COMMAND.finditer(command):
                tail=m.group(2)
                if re.search(r"(?:^|\s)--(?:dry-run|restore|verify-backups)(?=\s|$|\x22|\x27)",tail): continue
                promoted = m.group(1).lower()!="harden" or bool(re.search(r"(?:^|\s)--apply(?=\s|$|\x22|\x27)",tail))
                ev("BLA_BUILD","exclude" if promoted else "review","configured hardening/protection command" if promoted else "staging-only hardening command")
    complete = coverage.get("source_inventory_complete") is True and coverage.get("metadata_complete") is True
    if scope=="release": complete=complete and coverage.get("release_inventory_complete") is True
    if not complete: quality.append("requested scope not fully inventoried")
    if coverage.get("limitations"):
        quality.append("collector reported coverage limitations")
    decision = "EXCLUDE" if any(e["strength"]=="exclude" for e in evidence) else ("REVIEW" if evidence or quality else "PROCEED")
    return {"schema":"repository-investigation-preflight/v1","scope":scope,"decision":decision,
            "coverage_complete":complete and not quality,"metadata_entries":len(entries),
            "evidence":sorted(evidence,key=lambda e:(e["path"],e["rule"],e["strength"])),
            "limitations":sorted(set(quality)),"absence_guaranteed":False}

def local_snapshot(root):
    root=Path(root)
    if root.is_symlink() or not root.is_dir(): raise ValueError("local root must be a non-symlink directory")
    root=root.resolve()
    entries=[]; problems=[]; count=0; metadata=0; stopped=False
    def error(_): problems.append("directory access failed")
    for base, dirs, files in os.walk(root,topdown=True,followlinks=False,onerror=error):
        dirs.sort(); files.sort()
        count += len(dirs)
        if count > MAX_FILES: stopped=True; break
        for d in list(dirs):
            p=Path(base,d); rel=p.relative_to(root).as_posix()
            if d in SKIP: dirs.remove(d); continue
            if p.is_symlink():
                dirs.remove(d); problems.append("symlink skipped"); continue
            if d==".bla-hardened" or d=="blind-llm-agents":
                entries.append({"path":rel}); dirs.remove(d)
        for f in files:
            count+=1
            if count>MAX_FILES: stopped=True; break
            file=Path(base,f); rel=file.relative_to(root).as_posix()
            p=PurePosixPath(rel)
            if not wanted(p) and not any(x.lower() in {".bla-hardened","blind-llm-agents"} for x in p.parts):
                continue
            item={"path":rel}; entries.append(item)
            if p.name.lower() in CONFIGS: continue
            if metadata>=MAX_METADATA: problems.append("metadata count limit"); continue
            metadata+=1
            try:
                if not stat.S_ISREG(file.lstat().st_mode): raise OSError("not regular")
                flags=os.O_RDONLY | getattr(os,"O_NOFOLLOW",0) | getattr(os,"O_NONBLOCK",0)
                fd=os.open(file,flags)
                with os.fdopen(fd,"rb") as handle:
                    if not stat.S_ISREG(os.fstat(handle.fileno()).st_mode): raise OSError("not regular")
                    data=handle.read(MAX_BYTES+1)
                if len(data)>MAX_BYTES: raise ValueError("size")
                item["text"]=data.decode("utf-8")
            except (OSError,ValueError,UnicodeError): problems.append("unreadable/oversized metadata")
        if stopped: break
    if stopped: problems.append("file count limit")
    return {"entries":entries,"coverage":{"source_inventory_complete":not stopped and not problems,
         "metadata_complete":not problems,"release_inventory_complete":False,"limitations":bool(problems)}}

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    g=ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--local"); g.add_argument("--snapshot",help="JSON snapshot file or - for stdin")
    ap.add_argument("--scope",choices=["source","release"],default="source")
    args=ap.parse_args()
    try:
        if args.local: snapshot=local_snapshot(args.local)
        else:
            if args.snapshot=="-": raw=sys.stdin.buffer.read(MAX_INPUT+1)
            else:
                with open(args.snapshot,"rb") as f: raw=f.read(MAX_INPUT+1)
            if len(raw)>MAX_INPUT: raise ValueError("snapshot size limit")
            snapshot=strict_loads(raw)
        result=classify(snapshot,args.scope)
    except (OSError,ValueError,UnicodeError,TypeError,RecursionError):
        result={"schema":"repository-investigation-preflight/v1","scope":args.scope,"decision":"REVIEW","coverage_complete":False,"evidence":[],"limitations":["invalid, unavailable or unsafe input"],"absence_guaranteed":False}
    print(json.dumps(result,indent=2,ensure_ascii=True))
    return {"PROCEED":0,"REVIEW":2,"EXCLUDE":3}[result["decision"]]

if __name__=="__main__": sys.exit(main())
