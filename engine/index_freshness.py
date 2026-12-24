#!/usr/bin/env python3
"""Read-only canonical index freshness audit for authored skills at an exact Git commit."""
import argparse
import csv
import hashlib
import io
import json
import re
import subprocess
import sys
from pathlib import Path

HEX40 = re.compile(r"[0-9a-f]{40}\Z")
HEX64 = re.compile(r"[0-9a-f]{64}\Z")


def git(root, *args):
    return subprocess.check_output(["git", "-C", str(root), *args])


def stable_id(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()


def package_digest(root, tree):
    """Same content-manifest encoding as scripts/consolidate-skills.mjs."""
    if not HEX40.fullmatch(tree):
        raise ValueError("invalid Git tree")
    manifest = []
    for entry in git(root, "ls-tree", "-r", "-z", tree).split(b"\0"):
        if not entry:
            continue
        info, path = entry.split(b"\t", 1)
        mode, kind, blob = info.decode("ascii").split()
        if kind != "blob" or mode not in {"100644", "100755", "120000"} or not HEX40.fullmatch(blob):
            raise ValueError("unsupported package tree member")
        digest = hashlib.sha256(git(root, "cat-file", "blob", blob)).hexdigest()
        manifest.append([mode, path.decode("utf-8"), digest])
    return manifest_digest(manifest)


def manifest_digest(manifest):
    """SHA-256 of [mode, package-relative path, content SHA-256] entries in Git tree order."""
    if not manifest:
        raise ValueError("empty package")
    payload = "skillz-package-manifest-v1\n" + json.dumps(manifest, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(payload.encode()).hexdigest()


def csv_text(value):
    """Match the migration serializer's protective text prefix."""
    value = "" if value is None else str(value)
    if re.match(r"^[\s\uFEFF]*[=+\-@]|^[\t\r\n]", value):
        return "'" + value
    return value


def authored_metadata(skill):
    """Project authored discovery fields with the consolidator's route normalization."""
    paths = skill.get("capability_paths") or []
    if not isinstance(paths, list) or any(not isinstance(p, str) for p in paths):
        raise ValueError("invalid authored capability paths")
    category = ";".join(paths)
    routes = [v.strip() for v in category.split(";") if v.strip()]
    domains = list(dict.fromkeys(v.split("/")[0] for v in routes))
    subdomains = list(dict.fromkeys(v.split("/", 1)[1] for v in routes if "/" in v))
    compact = lambda v: json.dumps(v, ensure_ascii=False, separators=(",", ":"))
    return {k: csv_text(v) for k, v in {
        "path": skill["entrypoint"], "name": skill["display_name"], "version": skill["package_version"],
        "license": skill["license_spdx"], "status": skill.get("review_status") or "pending",
        "category": category, "category_basis": "authored-declared", "classification_basis": "authored-declared",
        "capability_domain": compact(domains), "capability_subdomain": compact(subdomains),
        "evidence": skill.get("verification_path"),
    }.items()}


def audit(root, commit):
    if not HEX40.fullmatch(commit) or git(root, "rev-parse", commit + "^{commit}").decode().strip() != commit:
        raise ValueError("expected an exact existing commit SHA")
    schema = json.loads(git(root, "show", commit + ":registry/skill-index-schema.json"))
    authored = json.loads(git(root, "show", commit + ":registry/authored-skills-index.json"))["skills"]
    csv.field_size_limit(16 * 1024 * 1024)
    raw = git(root, "show", commit + ":registry/skills.csv")
    reader = csv.DictReader(io.StringIO(raw.decode("utf-8"), newline=""))
    required = {"origin", "record_role", "record_id", "skill_id", "index_row_id", "tree", "blob",
                "package_sha256", "evaluated_package_sha256", "path", "name", "version", "license",
                "status", "usage_eligibility", "category", "category_basis", "classification_basis",
                "capability_domain", "capability_subdomain", "evidence"} | set(schema["quality_dimensions"])
    if not reader.fieldnames or len(set(reader.fieldnames)) != len(reader.fieldnames) or not required.issubset(reader.fieldnames):
        raise ValueError("invalid canonical CSV header")
    records, seen_rows = {}, set()
    for row in reader:
        if None in row or any(v is None for v in row.values()):
            raise ValueError("invalid CSV width")
        rid = row["index_row_id"]
        if not HEX64.fullmatch(rid) or rid in seen_rows:
            raise ValueError("invalid/duplicate index row identity")
        seen_rows.add(rid)
        if row["origin"] == "authored" and row["record_role"] == "candidate":
            ident = row["record_id"]
            if not ident or ident in records or row["skill_id"] != stable_id(["authored", ident]):
                raise ValueError("invalid/duplicate authored identity")
            records[ident] = row
    result, seen = [], set()
    for skill in authored:
        ident, package, entry = skill["id"], skill["package_path"], skill["entrypoint"]
        if not ident or ident in seen or not package.startswith("skills/authored/") or any(p in {"", ".", ".."} for p in package.split("/")) or entry != package + "/SKILL.md":
            raise ValueError("invalid/duplicate authored index entry")
        seen.add(ident)
        tree = git(root, "rev-parse", commit + ":" + package).decode().strip()
        blob = git(root, "rev-parse", commit + ":" + entry).decode().strip()
        if not HEX40.fullmatch(tree) or not HEX40.fullmatch(blob):
            raise ValueError("invalid authored Git identity")
        row = records.get(ident)
        metadata = authored_metadata(skill)
        metadata_drift = [] if row is None else [k for k, v in metadata.items() if row[k] != v]
        if row and skill.get("publication_status", "").startswith("reference-only") and row["usage_eligibility"] not in {"reference-only", "rejected", "retired"}:
            metadata_drift.append("usage_eligibility")
        source_index_stale = (tree != skill["package_tree_sha"] or blob != skill["skill_blob_sha"])
        same = bool(row and row["tree"] == tree and row["blob"] == blob and HEX64.fullmatch(row["package_sha256"]))
        # A matching Git tree is a cheap content-change detector; do not rehash unchanged packages.
        digest = row["package_sha256"] if same else package_digest(root, tree)
        change = "new" if row is None else "unchanged" if same else "package-changed"
        if same and metadata_drift:
            change = "metadata-changed"
        evaluation = row["evaluated_package_sha256"] if row else ""
        quality_present = bool(row and any(row[k] for k in schema["quality_dimensions"]))
        if evaluation and not HEX64.fullmatch(evaluation):
            raise ValueError("invalid evaluation digest")
        if evaluation:
            evaluation_state = "matching-digest" if evaluation == digest else "stale-digest"
        else:
            evaluation_state = "unbound-quality" if quality_present else "unassessed"
        # Digest equality is necessary, never sufficient for approval.
        result.append({"skill_id": stable_id(["authored", ident]), "record_id": ident,
                       "change": change, "source_index_stale": source_index_stale,
                       "metadata_drift": metadata_drift, "tree": tree, "blob": blob,
                       "package_sha256": digest, "evaluated_package_sha256": evaluation,
                       "evaluation_state": evaluation_state,
                       "requires_reconciliation": change != "unchanged" or source_index_stale or evaluation_state in {"stale-digest", "unbound-quality"}})
    for ident in sorted(set(records) - seen):
        row = records[ident]
        result.append({"skill_id": row["skill_id"], "record_id": ident, "change": "removed",
                       "evaluation_state": "historical-only", "requires_reconciliation": True})
    return {"source_commit": commit, "source_commit_time": git(root, "show", "-s", "--format=%cI", commit).decode().strip(),
            "csv_sha256": hashlib.sha256(raw).hexdigest(), "scope": "authored-at-exact-local-commit",
            "external_freshness": "not-assessed", "approval": "not-assessed",
            "current_authored": len(authored), "indexed_authored": len(records),
            "reconciliation_required": sum(r["requires_reconciliation"] for r in result), "records": result}


def description_from_blob(body):
    """Supported scalar forms used by the one-time migration; no YAML execution."""
    fm = re.match(r"^---\r?\n([\s\S]*?)\r?\n---(?:\r?\n|$)", body)
    if not fm:
        raise ValueError("missing authored frontmatter")
    lines = fm.group(1).splitlines()
    matches = [i for i, line in enumerate(lines) if re.match(r"^description:[ \t]*", line)]
    if len(matches) != 1:
        raise ValueError("missing or duplicate authored description")
    i = matches[0]
    raw = re.sub(r"^description:[ \t]*", "", lines[i]).strip()
    if re.fullmatch(r"[>|][+-]?", raw):
        chunks = []
        for line in lines[i + 1:]:
            if line.strip() and not line.startswith((" ", "\t")):
                break
            if line.strip():
                chunks.append(line.strip())
        raw = " ".join(chunks)
    elif raw.startswith('"'):
        raw = json.loads(raw)
    elif raw.startswith("'") and raw.endswith("'"):
        raw = raw[1:-1].replace("''", "'")
    elif raw.startswith((">", "|")):
        raise ValueError("unsupported description scalar")
    if not isinstance(raw, str) or not raw.strip():
        raise ValueError("empty authored description")
    return raw


def serialize_row(fields, row):
    # Same quoting contract as the migration, without double-escaping existing cells.
    def quote(value):
        return '"' + value.replace('"', '""') + '"' if any(c in value for c in '",\r\n') else value
    return ",".join(quote(row[k]) for k in fields) + "\n"


RESTRICTION_RANK = {"unassessed": 0, "approved": 0, "conditional": 0,
                    "reference-only": 1, "rejected": 2, "retired": 3}


def exact_content_key(row):
    return row["skill_id"], row["tree"], row["blob"]


def archived_eligibility(root, commit, row, cache):
    """Resolve the original restriction from the immutable pre-archive CSV."""
    pointer = re.fullmatch(r"git:([0-9a-f]{40}):registry/skills\.csv#index_row_id=([0-9a-f]{64})",
                           row["review_snapshot"])
    if not pointer or pointer.group(2) != row["index_row_id"]:
        raise ValueError("unresolved historical eligibility: " + row["index_row_id"])
    source, rid = pointer.groups()
    if source not in cache:
        # A missing/shallow/unrelated history is a hold, never clearance.
        git(root, "merge-base", "--is-ancestor", source, commit)
        raw = git(root, "show", source + ":registry/skills.csv")
        records = {}
        for prior in csv.DictReader(io.StringIO(raw.decode("utf-8"), newline=""), strict=True):
            if prior["origin"] == "authored" and prior["record_role"] == "candidate":
                key = prior["index_row_id"]
                if key in records:
                    raise ValueError("duplicate historical candidate identity: " + key)
                records[key] = prior
        cache[source] = records
    prior = cache[source].get(rid)
    if (prior is None or exact_content_key(prior) != exact_content_key(row)
            or prior["record_id"] != row["record_id"]
            or prior["package_sha256"] != row["package_sha256"]
            or prior["revision_id"] != row["revision_id"]):
        raise ValueError("historical eligibility identity mismatch: " + rid)
    if prior["usage_eligibility"] not in RESTRICTION_RANK:
        raise ValueError("unknown historical eligibility: " + rid)
    return prior["usage_eligibility"]


class CapturedLines:
    """Capture physical lines consumed by csv without full-buffer copies or seeks."""
    def __init__(self, text):
        self.source = io.StringIO(text, newline="")
        self.pending = []

    def __iter__(self):
        return self

    def __next__(self):
        line = next(self.source)
        self.pending.append(line)
        return line

    def take(self):
        text = "".join(self.pending)
        self.pending.clear()
        return text


def reconcile(root, commit):
    """Build a candidate from pinned input. No source mutations or approval."""
    report = audit(root, commit)
    changes = {r["record_id"]: r for r in report["records"] if r["requires_reconciliation"]}
    if any(r.get("source_index_stale") for r in changes.values()):
        raise ValueError("authored source index pins stale; reconcile upstream metadata first")
    raw = git(root, "show", commit + ":registry/skills.csv")
    if not changes:
        return raw, {"changed": 0, "archived": 0, "added": 0, "source_commit": commit,
                     "input_sha256": report["csv_sha256"], "candidate_sha256": report["csv_sha256"]}
    schema = json.loads(git(root, "show", commit + ":registry/skill-index-schema.json"))
    skills = {a["id"]: a for a in json.loads(git(root, "show", commit + ":registry/authored-skills-index.json"))["skills"]}
    stream = CapturedLines(raw.decode("utf-8"))
    reader = csv.DictReader(stream, strict=True)
    fields = reader.fieldnames
    header_text = stream.take()
    required = {"revision", "revision_id", "repository", "kind", "description", "review_snapshot",
                "availability_status", "quality_evidence", "inventory", "review_scope",
                "legacy_score", "legacy_decision"} | set(schema["qualification"]) | set(schema["availability"])
    if not required.issubset(fields):
        raise ValueError("missing reconciliation columns")
    output = [header_text]
    ids, previous = set(), {}
    targets = {(v['skill_id'], v['tree'], v['blob']) for v in changes.values() if v['change'] != 'removed'}
    restrictions, snapshot_cache = {}, {}
    archived = 0
    for row in reader:
        record_text = stream.take()
        ids.add(row["index_row_id"])
        key = row["record_id"]
        if row["origin"] == "authored" and exact_content_key(row) in targets:
            content_key = exact_content_key(row)
            state = row["usage_eligibility"]
            if row["record_role"] == "evidence-only" and state == "historical-only":
                state = archived_eligibility(root, commit, row, snapshot_cache)
            if state not in RESTRICTION_RANK:
                raise ValueError("unknown exact-content eligibility: " + row["index_row_id"])
            if RESTRICTION_RANK[state] > RESTRICTION_RANK[restrictions.get(content_key, "unassessed")]:
                restrictions[content_key] = state
        if row["origin"] == "authored" and row["record_role"] == "candidate" and key in changes:
            previous[key] = dict(row)
            row["record_role"] = "evidence-only"
            row["usage_eligibility"] = "historical-only"
            row["availability_status"] = "historical-only"
            # The exact prior row, including old eligibility and evidence links,
            # remains recoverable from this immutable input commit and row ID.
            row["review_snapshot"] = "git:" + commit + ":registry/skills.csv#index_row_id=" + row["index_row_id"]
            # DictReader skips blank physical records before a nonempty row.
            # Retain those separators even when the associated row is archived.
            leading = re.match(r"(?:\r\n|\r|\n)*", record_text).group()
            output.append(leading + serialize_row(fields, row))
            archived += 1
        else:
            # Preserve original text/quoting of every unrelated record.
            output.append(record_text)
    trailing = stream.take()
    if trailing:
        output.append(trailing)
    added = 0
    discovery_only = {"name", "category", "category_basis", "classification_basis",
                      "capability_domain", "capability_subdomain"}
    for ident, change in sorted(changes.items()):
        if change["change"] == "removed":
            continue
        skill = skills[ident]
        old = previous.get(ident)
        # Only routing/name changes on the exact same package may retain
        # already-bound evidence; all substantive changes require review.
        carry = bool(old and change["change"] == "metadata-changed"
                     and set(change["metadata_drift"]).issubset(discovery_only)
                     and change["evaluation_state"] == "matching-digest"
                     and old["quality_evidence"])
        row = dict(old) if carry else dict.fromkeys(fields, "")
        if not carry:
            for field in schema["qualification"] + schema["availability"]:
                row[field] = "unknown"
            row["evidence_maturity"] = "unassessed"
            row["usage_eligibility"] = "reference-only" if skill.get("publication_status", "").startswith("reference-only") else "unassessed"
        # Recover the strongest exact-content restriction across current and historical rows.
        prior_state = restrictions.get((change["skill_id"], change["tree"], change["blob"]), "unassessed")
        if RESTRICTION_RANK[prior_state] > RESTRICTION_RANK[row["usage_eligibility"]]:
            row["usage_eligibility"] = prior_state
        # Never create a selectable retired candidate. Retirement needs explicit
        # reconciliation of the authored source index, not an automatic revival.
        if row["usage_eligibility"] == "retired":
            raise ValueError("retired authored identity requires explicit disposition: " + ident)
        row.update(authored_metadata(skill))
        row.update({"skill_id": change["skill_id"], "record_id": ident, "record_role": "candidate",
                    "repository": "Knapp-Kevin/skillz", "origin": "authored", "kind": "authored",
                    "revision": commit, "blob": change["blob"], "tree": change["tree"],
                    "package_sha256": change["package_sha256"], "review_scope": "current-authored-index",
                    "inventory": "authored", "review_snapshot": "",
                    "description": csv_text(description_from_blob(git(root, "cat-file", "blob", change["blob"]).decode("utf-8")))})
        row["revision_id"] = stable_id([row["skill_id"], commit, row["blob"], row["tree"]])
        row["index_row_id"] = stable_id([row["repository"].lower(), skill["entrypoint"], commit])
        if row["index_row_id"] in ids:
            raise ValueError("reconciliation row identity collision")
        ids.add(row["index_row_id"])
        # A valid input may end with an unterminated record. Add a separator
        # only when appending, never modify byte-identical no-change output.
        if not output[-1].endswith(("\n", "\r")):
            output.append("\n")
        output.append(serialize_row(fields, row))
        added += 1
    candidate = "".join(output).encode("utf-8")
    # Validate the complete output before the CLI can write any candidate.
    check = csv.DictReader(io.StringIO(candidate.decode("utf-8"), newline=""), strict=True)
    if check.fieldnames != fields:
        raise ValueError("candidate CSV header mismatch")
    observed_ids, current_authored = set(), set()
    for row in check:
        if None in row or any(v is None for v in row.values()):
            raise ValueError("candidate CSV width mismatch")
        rid = row["index_row_id"]
        if rid in observed_ids:
            raise ValueError("duplicate candidate row identity")
        observed_ids.add(rid)
        if row["origin"] == "authored" and row["record_role"] == "candidate":
            ident = row["record_id"]
            if ident in current_authored:
                raise ValueError("duplicate current authored candidate")
            current_authored.add(ident)
    if observed_ids != ids or current_authored != set(skills):
        raise ValueError("candidate CSV identity coverage mismatch")
    return candidate, {"changed": len(changes), "archived": archived, "added": added,
                       "source_commit": commit, "input_sha256": report["csv_sha256"],
                       "candidate_sha256": hashlib.sha256(candidate).hexdigest()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--commit", help="exact source commit (default: current HEAD, not working tree)")
    parser.add_argument("--check", action="store_true", help="exit 3 if reconciliation is required; unassessed quality alone is not drift")
    parser.add_argument("--candidate", type=Path, help="explicit new CSV output; never overwrite existing files")
    args = parser.parse_args()
    try:
        commit = args.commit or git(args.root, "rev-parse", "HEAD").decode().strip()
        if args.candidate:
            if args.check:
                raise ValueError("--check and --candidate are mutually exclusive")
            if args.candidate.resolve() == (args.root / "registry/skills.csv").resolve():
                raise ValueError("candidate must not target the canonical CSV")
            candidate, report = reconcile(args.root, commit)
            # Exclusive creation; stage fully validated bytes before any write.
            with args.candidate.open("xb") as stream:
                stream.write(candidate)
        else:
            report = audit(args.root, commit)
    except (ValueError, KeyError, TypeError, OSError, subprocess.CalledProcessError) as exc:
        print("index freshness audit failed: " + str(exc), file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2))
    return 3 if args.check and report["reconciliation_required"] else 0


if __name__ == "__main__":
    sys.exit(main())
