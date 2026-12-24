#!/usr/bin/env python3
"""Check that an outside skill is byte for byte the package that was reviewed.

A review of an outside skill counts only for the exact package it covered. Anything
else voids it: different content, a missing hash, or a hash that cannot be checked.
Policy: docs/canonical-skill-index.md, "Outside reviews are void unless the content matches".

    check ID --package DIR              the copy about to be used, before it is enabled
    check ID --git REPO --commit SHA    the same check on fetched Git data
    audit                               state of every outside review marked verified or validated
    view                                the short list kept in registry/review-freshness/
    bind ID [ID ...] --sources DIR --candidate FILE   maintenance: record hashes for proven reviews

Files are only read, never run, imported or fetched. Exit codes: 0 match, 3 void, 2 bad usage.
A match proves that the content is unchanged since the review. It does not prove that the
review was right, and it is not a scan result or permission to install.
"""
import argparse
import csv
import hashlib
import json
import os
import re
import stat
import subprocess
import sys
from pathlib import Path

from index_freshness import (CapturedLines, HEX40, HEX64, git, manifest_digest,
                             package_digest, serialize_row)

INDEX = "registry/skills.csv"
VIEW = "registry/review-freshness/outside-reviewed-packages.json"
POSITIVE = {"verified", "validated"}
RECORD_ID = re.compile(r"[A-Za-z0-9][\w.-]*/[A-Za-z0-9][\w.-]*\Z")


class Void(Exception):
    """The review does not apply. The message is the reason code."""


def directory_digest(package):
    """The package_sha256 of a folder on disk. Every file in it counts."""
    if os.name == "nt":
        raise Void("cannot-check-file-modes")
    root = Path(package)
    if root.is_symlink() or not root.is_dir():
        raise Void("package-unreachable")
    manifest = []

    def fail(error):
        raise error

    for folder, folders, files in os.walk(root, onerror=fail):
        for name in folders + files:
            path = Path(folder) / name
            mode = path.lstat().st_mode
            if stat.S_ISDIR(mode):
                if not any(path.iterdir()):
                    raise Void("cannot-check-package-member")
                continue
            if not stat.S_ISREG(mode):  # links, devices, sockets
                raise Void("cannot-check-package-member")
            manifest.append(["100755" if mode & stat.S_IXUSR else "100644",
                             path.relative_to(root).as_posix(),
                             hashlib.sha256(path.read_bytes()).hexdigest()])
    manifest.sort(key=lambda entry: os.fsencode(entry[1]))  # Git tree order
    return manifest_digest(manifest)


def package_path(entrypoint):
    """Folder that holds the skill, with '' for a skill at the repository root."""
    parts = entrypoint.split("/")
    if any(part in {"", ".", ".."} for part in parts):
        raise Void("source-path-invalid")
    return "/".join(parts[:-1] if parts[-1] == "SKILL.md" else parts)


def git_tree(repository, commit, folder):
    if not HEX40.fullmatch(commit):
        raise Void("source-not-an-exact-commit")  # a branch or tag can move
    try:
        found = git(repository, "rev-parse", "--verify", "--quiet", commit + "^{commit}").decode().strip()
        if found != commit:
            raise Void("source-not-an-exact-commit")
        return git(repository, "rev-parse", "--verify", "--quiet",
                   commit + (":" + folder if folder else "^{tree}")).decode().strip()
    except subprocess.CalledProcessError:
        raise Void("package-unreachable")


def commit_digest(repository, commit, folder):
    tree = git_tree(repository, commit, folder)
    if any(entry.startswith(b"120000 ") for entry in git(repository, "ls-tree", "-r", "-z", tree).split(b"\0")):
        raise Void("cannot-check-package-member")
    return package_digest(repository, tree)


def companion(root, ident):
    """Top-level scalar fields of a review record. No YAML dependency at the point of use."""
    if not RECORD_ID.fullmatch(ident):
        raise Void("no-review-record")
    path = Path(root) / "registry/verification" / (ident + ".yaml")
    if not path.is_file():
        raise Void("no-review-record")
    fields = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        match = re.match(r"([a-z_]+):[ \t]+(.+?)[ \t]*\Z", line)
        if match:
            if match.group(1) in fields:
                raise Void("review-record-ambiguous")
            fields[match.group(1)] = match.group(2).strip("'\"")
    return fields


def index_rows(root):
    csv.field_size_limit(16 * 1024 * 1024)
    rows = {}
    with (Path(root) / INDEX).open(encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream, strict=True):
            if row["origin"] == "external" and row["record_role"] == "candidate" and row["record_id"]:
                rows.setdefault(row["record_id"], []).append(row)
    return rows


def reviewed_digest(review, rows):
    """The hash a review is bound to, or Void. Checks the records only, not the content on offer."""
    if review.get("verification_status") not in POSITIVE:
        raise Void("not-verified")
    if len(rows) != 1:
        raise Void("index-row-missing-or-ambiguous")
    row = rows[0]
    if row["usage_eligibility"] in {"rejected", "retired", "historical-only"}:
        raise Void("excluded-in-index")
    if row["revision"] != review.get("source_snapshot_revision"):
        raise Void("index-and-review-disagree")
    if not row["evaluated_package_sha256"]:
        raise Void("no-reviewed-hash")
    if not HEX64.fullmatch(row["evaluated_package_sha256"]):
        raise Void("reviewed-hash-invalid")
    if row["package_sha256"] != row["evaluated_package_sha256"]:
        raise Void("content-changed")
    return row["evaluated_package_sha256"]


def check(root, ident, package=None, repository=None, commit=None):
    """State of one review for the exact content on offer. Any doubt voids it."""
    result = {"record_id": ident, "state": "void", "reason": "", "reviewed_package_sha256": "",
              "offered_package_sha256": ""}
    try:
        rows = index_rows(root).get(ident, [])
        reviewed = result["reviewed_package_sha256"] = reviewed_digest(companion(root, ident), rows)
        offered = (directory_digest(package) if package is not None
                   else commit_digest(repository, commit, package_path(rows[0]["path"])))
        result["offered_package_sha256"] = offered
        if offered != reviewed:
            raise Void("content-changed")
        result.update(state="matches-review", reason="exact-content",
                      reviewed_revision=rows[0]["revision"])
    except Void as reason:
        result["reason"] = str(reason)
    except (OSError, ValueError, KeyError, csv.Error, subprocess.CalledProcessError):
        result["reason"] = "could-not-check"
    return result


def audit(root):
    """Which outside reviews are bound to a hash, from the repository's own records."""
    rows = index_rows(root)
    bound, void = [], {}
    folder = Path(root) / "registry/verification"
    for path in sorted(folder.glob("*/*.yaml")):
        ident = path.relative_to(folder).as_posix()[:-5]
        if ident.startswith("local-skills/"):
            continue  # first-party packages: index_freshness.py
        try:
            digest = reviewed_digest(companion(root, ident), rows.get(ident, []))
        except Void as reason:
            if str(reason) != "not-verified":
                void.setdefault(str(reason), []).append(ident)
            continue
        row = rows[ident][0]
        bound.append({"id": ident, "repository": row["repository"], "path": package_path(row["path"]),
                      "revision": row["revision"], "package_sha256": digest})
    return {"bound": bound, "void": void}


def view(root):
    state = audit(root)
    lines = ",\n".join("    " + json.dumps(record) for record in state["bound"])
    return ('{\n  "schema_version": 1,\n'
            '  "purpose": "Outside reviews bound to exact content. Generated from registry/skills.csv by '
            'engine/reviewed_package.py view; the index decides if they differ. A listed skill still has to match '
            'package_sha256 at the moment of use, and pass every other gate. An outside skill not listed under bound '
            'has no review in force.",\n'
            '  "bound": [\n' + lines + '\n  ],\n  "void": '
            + json.dumps(state["void"], indent=4).replace("\n}", "\n  }") + "\n}\n")


def proven_digest(repository, review, row):
    """Hash the reviewed package only if the review record itself identifies all of it."""
    commit, folder = review.get("source_snapshot_revision", ""), package_path(row["path"])
    if row["revision"] != commit:
        raise Void("index-and-review-disagree")
    tree = git_tree(repository, commit, folder)
    names = [e.split(b"\t", 1)[1] for e in git(repository, "ls-tree", "-r", "-z", tree).split(b"\0") if e]
    entry = git(repository, "rev-parse", "--verify", "--quiet", tree + ":SKILL.md").decode().strip()
    whole = review.get("fingerprint_algorithm") == "git-tree-sha1"
    if review.get("content_blob_sha") != (tree if whole else entry):
        raise Void("review-fingerprint-differs")
    recorded = tree if whole else review.get("package_tree_sha", "")
    if recorded and recorded != tree:
        raise Void("review-fingerprint-differs")
    if not recorded and names != [b"SKILL.md"]:
        raise Void("review-names-entry-file-only")
    return commit_digest(repository, commit, folder)


def bind(root, idents, sources):
    """Candidate index with hashes for the reviews that prove their content. Other bytes are untouched."""
    wanted, report, found = set(idents), {}, set()
    stream = CapturedLines((Path(root) / INDEX).read_bytes().decode("utf-8"))
    reader = csv.DictReader(stream, strict=True)
    output = [stream.take()] if reader.fieldnames else []
    for row in reader:
        text = stream.take()
        ident = row["record_id"]
        if ident in wanted and row["origin"] == "external" and row["record_role"] == "candidate":
            if ident in found or serialize_row(reader.fieldnames, row) != text:
                raise ValueError("ambiguous or unexpected index row: " + ident)
            found.add(ident)
            digest = ""
            try:
                review = companion(root, ident)
                if review.get("verification_status") not in POSITIVE:
                    raise Void("not-verified")
                digest = proven_digest(Path(sources) / (row["repository"].replace("/", "__") + ".git"), review, row)
                report[ident] = "bound"
            except Void as reason:
                report[ident] = str(reason)
            except subprocess.CalledProcessError:
                report[ident] = "package-unreachable"
            row["package_sha256"] = row["evaluated_package_sha256"] = digest
            text = serialize_row(reader.fieldnames, row)
        output.append(text)
    output.append(stream.take())
    if wanted - found:
        raise ValueError("not in the index: " + ", ".join(sorted(wanted - found)))
    return "".join(output).encode("utf-8"), report


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1], help="skillz checkout")
    commands = parser.add_subparsers(dest="command", required=True)
    one = commands.add_parser("check")
    one.add_argument("id", help="review record, as source/skill")
    one.add_argument("--package", type=Path)
    one.add_argument("--git", type=Path)
    one.add_argument("--commit")
    commands.add_parser("audit")
    commands.add_parser("view")
    many = commands.add_parser("bind")
    many.add_argument("ids", nargs="+")
    many.add_argument("--sources", type=Path, required=True, help="folder of fetched repositories, owner__name.git")
    many.add_argument("--candidate", type=Path, required=True, help="new file; never overwrites")
    args = parser.parse_args()
    if args.command == "check":
        if (args.package is None) == (args.git is None) or (args.git is None) != (args.commit is None):
            parser.error("check needs --package, or --git with --commit")
        result = check(args.root, args.id, args.package, args.git, args.commit)
        print(json.dumps(result, indent=2))
        return 0 if result["state"] == "matches-review" else 3
    if args.command == "view":
        sys.stdout.write(view(args.root))
        return 0
    if args.command == "audit":
        state = audit(args.root)
        print(json.dumps({"bound": len(state["bound"]), "void": {k: len(v) for k, v in state["void"].items()},
                          "void_records": state["void"]}, indent=2))
        return 0
    try:
        candidate, report = bind(args.root, args.ids, args.sources)
        with args.candidate.open("xb") as stream:
            stream.write(candidate)
    except (OSError, ValueError) as error:
        print("bind failed: " + str(error), file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
