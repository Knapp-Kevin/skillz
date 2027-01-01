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
# Bounded direct-declaration grammar. Recognized qualifiers are explicit,
# not a wildcard that would convert fictional/diagnostic examples into adoption.
TARGET_QUAL = r"(?:(?:production|public|published|distributed|shipping|official|stable|current|latest)[ \t]+){0,2}"
TARGET_NOUN = r"(?:apps?|applications?|software|build(?:s| outputs?)?|artifacts?|release(?:s| artifacts?)?|projects?)"
TARGET_SUBJECT = (r"(?im)^\s*(?:[-*]\s+)?(?:the\s+)?(?:public target|"
                  r"(?:this|our)[ \t]+"+TARGET_QUAL+TARGET_NOUN+r"|"
                  +TARGET_QUAL+r"(?:release(?:s| artifacts?)?|build outputs?))")
PREDICATE = r"\s+(?:is|are|was|were)\s+(?:\*\*|`)*\s*(?:protected|hardened|shielded|packed)\s+(?:with|by|using)\s+"
BLA_NAME = r"(?:BLA(?: Shield)?|bla-agents|bla-shield)\b"
OTHER_NAME = r"(?:VMProtect|Themida|WinLicense)\b"
DECLARATION = re.compile(TARGET_SUBJECT+PREDICATE+BLA_NAME+
                         r"|^\s*The public target \*\*is `bla harden` output\*\*", re.I)
GENERIC = re.compile(TARGET_SUBJECT+PREDICATE+OTHER_NAME,re.I)
# An otherwise direct, affirmative target declaration with an unrecognized
# bounded qualifier is ambiguous, not clearance or proof of active adoption.
UNCERTAIN_DECLARATION = re.compile(
    r"(?im)^\s*(?:[-*]\s+)?(?:this|our|the)[ \t]+(?:[\w-]+[ \t]+){1,4}"
    +TARGET_NOUN+PREDICATE+r"(?:"+BLA_NAME+"|"+OTHER_NAME+")", re.I)
NEGATED_DECLARATION = re.compile(TARGET_SUBJECT+
    r"\s+(?:is|are|was|were)\s+(?:not(?:[ \t]+currently)?|no[ \t]+longer)\s+"
    r"(?:protected|hardened|shielded|packed)\s+(?:with|by|using)\s+"
    r"(?:"+BLA_NAME+"|"+OTHER_NAME+")", re.I)
KNOWN_PROTECTORS = {"bla", "bla shield", "bla-agents", "bla-shield", "vmprotect", "themida", "winlicense"}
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

RELEASE_METADATA = {"release-notes.md", "release-manifest.json", "artifact-manifest.json"}
COVERAGE_REQUIRED = {"source_inventory_complete", "metadata_complete", "release_inventory_complete", "limitations"}
COVERAGE_OPTIONAL = {"release_provenance_complete", "empty_repository_verified"}

def prose_only(text):
    """Conservatively ignore comments and both Markdown fence types."""
    text = re.sub(r"<!--.*?(?:-->|\Z)", "", text, flags=re.S)
    out, fence = [], None
    for line in text.splitlines():
        marker = re.match(r"^ {0,3}(`{3,}|~{3,})(.*)$", line)
        if fence:
            if marker and marker.group(1)[0] == fence[0] and len(marker.group(1)) >= fence[1] and not marker.group(2).strip():
                fence = None
            continue
        if marker:
            fence = (marker.group(1)[0], len(marker.group(1)))
            continue
        out.append(line)
    return "\n".join(out)

def declaration_prose(text):
    # Recognize common rendered headings and paired emphasis, not fenced,
    # commented or blockquoted examples. Do not turn substrings into claims.
    text = re.sub(r"(?m)^ {0,3}#{1,6}\s+", "", text)
    for marker in ("**", "__", "*", "_"):
        escaped = re.escape(marker)
        text = re.sub(escaped + r"([^\n]+?)" + escaped, r"\1", text)
    return text

def manifest_protection(info):
    """Interpret only explicit bounded declaration fields, not an assumed schema."""
    protection=info.get("protection")
    tool=protection.get("tool") if isinstance(protection,dict) else protection
    known=isinstance(tool,str) and tool.strip().casefold() in KNOWN_PROTECTORS
    enabled=protection.get("enabled") if isinstance(protection,dict) else None
    flag_present=isinstance(protection,dict) and "enabled" in protection
    statement=info.get("statement")
    # A target statement must be a direct single-line declaration, not a
    # quoted example, arbitrary nested string, or multi-line instructional text.
    prose=declaration_prose(statement.strip()) if isinstance(statement,str) and not any(x in statement for x in ("\n","\r")) else ""
    affirmative=bool(DECLARATION.search(prose) or GENERIC.search(prose))
    uncertain=bool(UNCERTAIN_DECLARATION.search(prose))
    negative=bool(NEGATED_DECLARATION.search(prose))
    if known and ((enabled is True and negative) or (enabled is False and affirmative)
                  or (flag_present and type(enabled) is not bool and affirmative)):
        return "review","contradictory or ambiguous declared protection in release metadata"
    if (known and enabled is True) or affirmative:
        return "exclude","explicit target protection declaration in release metadata"
    if known or uncertain:
        return "review","known protector or ambiguous declaration in release metadata"
    return None

def mask_inert_boundaries(text):
    # A literal separator inside shell quotes is not a command separator.
    # This bounded lexer is deliberately not a shell interpreter.
    out, quote, escaped = [], None, False
    for c in text:
        if escaped:
            out.append("_" if c in ";&|:\n" else c)
            escaped = False
        elif c == "\\" and quote != "'":
            out.append(c); escaped = True
        elif quote:
            if c == quote:
                quote = None; out.append(c)
            else:
                out.append("_" if c in ";&|:\n" else c)
        elif c in ("'", '"'):
            quote = c; out.append(c)
        else:
            out.append(c)
    return "".join(out), bool(quote or escaped)

def wanted(p):
    n = p.name.lower()
    return (n in CONFIGS or n in RELEASE_METADATA or n == "package.json" or n == "readme" or n.startswith("readme.") or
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
    if (not COVERAGE_REQUIRED.issubset(coverage) or set(coverage)-COVERAGE_REQUIRED-COVERAGE_OPTIONAL
            or any(type(value) is not bool for value in coverage.values())):
        quality.append("invalid or incomplete coverage flags")
    if not entries and coverage.get("empty_repository_verified") is not True:
        quality.append("empty repository inventory not independently attested")
    if entries and coverage.get("empty_repository_verified") is True:
        quality.append("empty inventory attestation contradicts supplied entries")
    metadata_count, metadata_bytes = 0, 0
    release_metadata_observed = False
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
        if wanted(p) and n not in CONFIGS:
            metadata_count += 1
        if text is not None and (not isinstance(text,str) or len(text.encode("utf-8")) > MAX_BYTES):
            quality.append("metadata unavailable or over limit: "+str(p)); text=None
        if isinstance(text, str):
            metadata_bytes += len(text.encode("utf-8"))
        if metadata_count > MAX_METADATA or metadata_bytes > MAX_INPUT:
            quality.append("snapshot metadata count or aggregate byte limit")
            text=None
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
        if not wanted(p) or text is None: continue
        if n not in CONFIGS and not text.strip():
            quality.append("empty relevant metadata: "+str(p))
            continue
        if n in {"release-manifest.json", "artifact-manifest.json"}:
            try:
                info=strict_loads(text)
                if not isinstance(info,dict) or not info:
                    raise ValueError("not a populated manifest")
            except (ValueError,TypeError):
                quality.append("invalid release metadata: "+str(p))
            else:
                release_metadata_observed = release_metadata_observed or not contextual
                declared=manifest_protection(info)
                if declared: ev("RELEASE_PROTECTION_DECLARED",*declared)
            continue
        if n == "readme" or n.startswith("readme.") or n=="release-notes.md":
            # Ignore standalone commented and fenced examples.
            prose=prose_only(text)
            if n=="release-notes.md" or (set(parts[:-1]) & {"release","releases"}):
                if prose.strip() and not contextual: release_metadata_observed = True
            if DECLARATION.search(prose) or DECLARATION.search(declaration_prose(prose)): ev("BLA_DECLARED","exclude","explicit target protection declaration")
            normalized_prose=declaration_prose(prose)
            if GENERIC.search(normalized_prose): ev("OTHER_DECLARED","exclude","explicit third-party anti-analysis protection declaration")
            if (not DECLARATION.search(normalized_prose) and not GENERIC.search(normalized_prose)
                    and UNCERTAIN_DECLARATION.search(normalized_prose)):
                ev("QUALIFIED_DECLARATION_REVIEW","review","possible target declaration with unrecognized qualifier")
            continue
        if n == "package.json":
            try: pkg=strict_loads(text)
            except (ValueError,TypeError): quality.append("invalid package JSON: "+str(p)); continue
            if not isinstance(pkg,dict): quality.append("invalid package JSON: "+str(p)); continue
            if "name" in pkg and not isinstance(pkg["name"],str):
                quality.append("invalid package name: "+str(p))
            elif pkg.get("name") in PACKAGES:
                ev("BLA_TOOL","review","BLA tool package itself, not proof of protected release")
            for group in ("dependencies","devDependencies","optionalDependencies","peerDependencies"):
                deps=pkg.get(group,{})
                if not isinstance(deps,dict) or any(not isinstance(v,str) for v in deps.values()):
                    quality.append("invalid dependency map: "+str(p))
                if isinstance(deps,dict) and PACKAGES.intersection(deps):
                    ev("BLA_DEPENDENCY","review","BLA package dependency")
            scripts=pkg.get("scripts",{})
            if not isinstance(scripts,dict) or any(not isinstance(v,str) for v in scripts.values()):
                quality.append("invalid scripts map: "+str(p))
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
        else:
            clean=re.sub(r"(?m)^\s*(?:#|//).*$", "", text)
            if n.endswith((".yaml", ".yml")):
                # A collector can attest syntax using a trusted non-executing
                # parser; the standard-library local collector cannot.
                if entry.get("syntax_validated") is not True:
                    quality.append("YAML syntax not independently validated: "+str(p))
                # Unwrap a simple single-line YAML run scalar before masking
                # nested literal shell separators. Other YAML remains heuristic.
                clean=re.sub(r"""(?m)^(\s*(?:-\s+)?run:\s*)(["'])([^\n]*?)\2[ \t]*$""",
                             r"\1\3", clean)
            commands=[clean]
        for command in commands:
            # Exclude diagnostic-only and restore commands; stage-only harden is review.
            command, uncertain = mask_inert_boundaries(command)
            if uncertain:
                quality.append("unresolved command quoting: "+str(p))
            for m in COMMAND.finditer(command):
                tail=m.group(2)
                if re.search(r"(?:^|\s)--(?:dry-run|restore|verify-backups)(?=\s|$|\x22|\x27)",tail): continue
                promoted = m.group(1).lower()!="harden" or bool(re.search(r"(?:^|\s)--apply(?=\s|$|\x22|\x27)",tail))
                ev("BLA_BUILD","exclude" if promoted else "review","configured hardening/protection command" if promoted else "staging-only hardening command")
    complete = coverage.get("source_inventory_complete") is True and coverage.get("metadata_complete") is True
    if scope=="release":
        complete=complete and coverage.get("release_inventory_complete") is True and coverage.get("release_provenance_complete") is True and release_metadata_observed
        if not release_metadata_observed: quality.append("release-specific text/provenance metadata unavailable")
        if coverage.get("release_provenance_complete") is not True: quality.append("release provenance completeness not established")
    if not complete: quality.append("requested scope not fully inventoried")
    if coverage.get("limitations"):
        quality.append("collector reported coverage limitations")
    decision = "EXCLUDE" if any(e["strength"]=="exclude" for e in evidence) else ("REVIEW" if evidence or quality else "PROCEED")
    return {"schema":"repository-investigation-preflight/v1","scope":scope,"decision":decision,
            "coverage_complete":complete and not quality,"metadata_entries":len(entries),
            "evidence":sorted(evidence,key=lambda e:(e["path"],e["rule"],e["strength"])),
            "limitations":sorted(set(quality)),"absence_guaranteed":False}

def checked_path(path):
    p=Path(path).absolute()
    if ".." in p.parts: raise ValueError("parent traversal in local path")
    for item in (*reversed(p.parents),p):
        if item.is_symlink(): raise ValueError("symlink path or ancestor")
    return p

def read_regular(path, maximum):
    if not stat.S_ISREG(path.lstat().st_mode): raise OSError("not regular")
    flags=os.O_RDONLY | getattr(os,"O_NOFOLLOW",0) | getattr(os,"O_NONBLOCK",0)
    with os.fdopen(os.open(path,flags),"rb") as handle:
        if not stat.S_ISREG(os.fstat(handle.fileno()).st_mode): raise OSError("not regular")
        data=handle.read(maximum+1)
    if len(data)>maximum: raise ValueError("size")
    return data

def local_snapshot(root):
    root=checked_path(root)
    if not root.is_dir(): raise ValueError("local root must be a directory")
    entries=[]; problems=[]; count=0; metadata=0; bytes_read=0; stopped=False
    # A stable authorized checkout is required. Walk lazily, never materialize
    # or sort a giant directory to enforce an entry cap; do not follow links.
    pending=[root]
    while pending and not stopped:
        base=pending.pop()
        try:
            with os.scandir(base) as iterator:
                for e in iterator:
                    count+=1
                    if count>MAX_FILES:
                        stopped=True; break
                    file=Path(e.path); rel=file.relative_to(root).as_posix()
                    if e.is_symlink():
                        problems.append("symlink skipped"); continue
                    if e.is_dir(follow_symlinks=False):
                        if e.name in SKIP: continue
                        if e.name.lower() in {".bla-hardened","blind-llm-agents"}:
                            entries.append({"path":rel}); continue
                        pending.append(file); continue
                    p=PurePosixPath(rel)
                    if not e.is_file(follow_symlinks=False):
                        problems.append("non-regular filesystem entry skipped"); continue
                    if not wanted(p): continue
                    item={"path":rel}; entries.append(item)
                    if p.name.lower() in CONFIGS: continue
                    if metadata>=MAX_METADATA:
                        problems.append("metadata count limit"); continue
                    metadata+=1
                    if bytes_read>=MAX_INPUT-1:
                        problems.append("aggregate byte limit"); continue
                    try:
                        # Reserve maximum possible read, including one overflow sentinel byte,
                        # even if malformed/oversized data is rejected.
                        allowance=min(MAX_BYTES,MAX_INPUT-bytes_read-1)
                        bytes_read+=allowance+1
                        data=read_regular(file,allowance)
                        bytes_read-=allowance+1-len(data)
                        item["text"]=data.decode("utf-8")
                    except (OSError,ValueError,UnicodeError):
                        problems.append("unreadable/oversized metadata or aggregate byte limit")
        except OSError:
            problems.append("directory access failed")
    if stopped: problems.append("file count limit")
    # Inventory is of the relevant metadata; count records skipped ordinary files
    # so a genuinely empty directory is distinct from source with no named metadata.
    return {"entries":entries,"coverage":{"source_inventory_complete":not stopped and not problems,
         "metadata_complete":not problems,"release_inventory_complete":False,"limitations":bool(problems),
         "empty_repository_verified":count==0 and not stopped and not problems}}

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
                raw=read_regular(checked_path(args.snapshot), MAX_INPUT)
            if len(raw)>MAX_INPUT: raise ValueError("snapshot size limit")
            snapshot=strict_loads(raw)
        result=classify(snapshot,args.scope)
    except (OSError,ValueError,UnicodeError,TypeError,RecursionError):
        result={"schema":"repository-investigation-preflight/v1","scope":args.scope,"decision":"REVIEW","coverage_complete":False,"evidence":[],"limitations":["invalid, unavailable or unsafe input"],"absence_guaranteed":False}
    print(json.dumps(result,indent=2,ensure_ascii=True))
    return {"PROCEED":0,"REVIEW":2,"EXCLUDE":3}[result["decision"]]

if __name__=="__main__": sys.exit(main())
