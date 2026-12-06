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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--commit", help="exact source commit (default: current HEAD, not working tree)")
    parser.add_argument("--check", action="store_true", help="exit 3 if reconciliation is required; unassessed quality alone is not drift")
    args = parser.parse_args()
    try:
        commit = args.commit or git(args.root, "rev-parse", "HEAD").decode().strip()
        report = audit(args.root, commit)
    except (ValueError, KeyError, TypeError, OSError, subprocess.CalledProcessError) as exc:
        print("index freshness audit failed: " + str(exc), file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2))
    return 3 if args.check and report["reconciliation_required"] else 0


if __name__ == "__main__":
    sys.exit(main())
