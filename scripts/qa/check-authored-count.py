#!/usr/bin/env python3
"""Offline check that every current authored-skill count agrees with one source.

Source of truth: the `skills` list in registry/authored-skills-index.json.
The check fails when any of these disagree with it:

* the package directories under skills/authored/ that contain a SKILL.md;
* the distinct current (non-historical) authored rows in registry/skills.csv;
* the "N current authored" figure in registry/governed-review-name-index.json;
* every Markdown count wrapped in an authored-count marker, for example
  `<!-- authored-count -->**55**<!-- /authored-count -->`.

Dated historical snapshots (release assets, review ledgers) are separate
populations and are deliberately not marked. Standard library only; reads
files, writes nothing, makes no network calls.
"""
import argparse
import csv
import json
import re
import sys
from pathlib import Path

MARKER = re.compile(r"<!--\s*authored-count\s*-->(.*?)<!--\s*/authored-count\s*-->", re.S)
NAME_INDEX_COUNT = re.compile(r"(\d+)\s+current authored")
MARKED_FILES = ("README.md", "ROADMAP.md")
csv.field_size_limit(sys.maxsize)


def check(root: Path) -> tuple:
    problems = []
    index = json.loads((root / "registry/authored-skills-index.json").read_text(encoding="utf-8"))
    collection = index.get("collection_root", "skills/authored")
    indexed = {Path(s["package_path"]).name for s in index["skills"]}
    if len(indexed) != len(index["skills"]):
        problems.append("authored-skills-index.json lists a package more than once")
    expected = len(indexed)

    on_disk = {p.parent.name for p in (root / collection).glob("*/SKILL.md")}
    if on_disk != indexed:
        missing = sorted(on_disk - indexed)
        extra = sorted(indexed - on_disk)
        problems.append(f"{collection} has {len(on_disk)} packages but the index has {expected}"
                        f" (not indexed: {missing or 'none'}; indexed but absent: {extra or 'none'})")

    with (root / "registry/skills.csv").open(newline="", encoding="utf-8") as handle:
        current = {row["path"] for row in csv.DictReader(handle)
                   if row["origin"] == "authored" and row["usage_eligibility"] != "historical-only"}
    current_names = {Path(p).parent.name if p.endswith("SKILL.md") else Path(p).name for p in current}
    if current_names != indexed:
        problems.append(f"registry/skills.csv has {len(current_names)} current authored packages, expected {expected}"
                        f" (csv only: {sorted(current_names - indexed) or 'none'}; index only: {sorted(indexed - current_names) or 'none'})")

    name_index = json.loads((root / "registry/governed-review-name-index.json").read_text(encoding="utf-8"))
    found = NAME_INDEX_COUNT.search(name_index.get("purpose", ""))
    if not found:
        problems.append("governed-review-name-index.json purpose no longer states 'N current authored'")
    elif int(found.group(1)) != expected:
        problems.append(f"governed-review-name-index.json says {found.group(1)} current authored, expected {expected}")

    for name in MARKED_FILES:
        text = (root / name).read_text(encoding="utf-8")
        marks = MARKER.findall(text)
        if not marks:
            problems.append(f"{name} has no authored-count marker")
        for value in marks:
            digits = re.sub(r"[^0-9]", "", value)
            if digits != str(expected):
                problems.append(f"{name} states {value.strip()!r} authored skills, expected {expected}")
    return problems, expected


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[2])
    args = parser.parse_args(argv)
    problems, expected = check(args.root.resolve())
    if problems:
        print("AUTHORED_COUNT_DRIFT")
        for line in problems:
            print(" - " + line)
        return 1
    print(f"AUTHORED_COUNT_ALIGNED {expected}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
