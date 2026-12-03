#!/usr/bin/env python3
"""Optional offline consistency check, not evidence authentication or approval."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

MAX_BYTES = 1_048_576
FULL_SHA = re.compile(r"(?:[a-f0-9]{40}|[a-f0-9]{64})")
DIGEST = re.compile(r"[a-f0-9]{64}")
IDENT = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}")
GATES = frozenset(("truth", "first_success", "navigation", "preservation",
                   "information_architecture", "authority"))
OUTCOMES = frozenset(("technical_delivery", "editorial", "rendered", "independent_reader"))
STATUSES = frozenset(("PASS", "FAIL", "NOT_RUN", "NOT_APPLICABLE"))
STATES = frozenset(("SOURCE_INSPECTED", "EXECUTED", "PUBLISHED",
                    "INDEPENDENTLY_OBSERVED", "PLANNED", "NOT_ESTABLISHED"))
KINDS = frozenset(("feature", "interface", "command", "platform", "release",
                   "deployment", "security", "cost", "performance", "license",
                   "support", "compliance", "other"))


class Invalid(ValueError):
    pass


def require(condition):
    if not condition:
        raise Invalid("invalid or inconsistent receipt structure")


def obj(value, keys):
    require(isinstance(value, dict) and set(value) == set(keys))
    return value


def string(value, limit=256):
    require(isinstance(value, str) and 0 < len(value.strip()) <= limit
            and len(value) <= limit and not any(ord(c) < 32 for c in value))
    return value


def choice(value, choices):
    require(isinstance(value, str) and value in choices)
    return value


def refs(value):
    require(isinstance(value, list) and len(value) <= 32)
    for ref in value:
        require(isinstance(ref, str) and IDENT.fullmatch(ref))
    require(len(set(value)) == len(value))
    return value


def pairs(items):
    out = {}
    for k, v in items:
        require(k not in out)
        out[k] = v
    return out


def reject_constant(_):
    raise Invalid("invalid numeric constant")


def root_path(path):
    root = Path(path).absolute()
    require(root.is_dir() and not any(p.is_symlink() for p in (root, *root.parents)))
    return root


def read_file(root, relative):
    string(relative, 512)
    require(not relative.startswith("/") and "\\" not in relative
            and not re.match(r"^[A-Za-z]:", relative)
            and all(part not in ("", ".", "..") for part in relative.split("/")))
    path = root
    for part in relative.split("/"):
        path = path / part
        require(not path.is_symlink())
    require(path.is_file() and path.stat().st_size <= MAX_BYTES)
    with path.open("rb") as stream:
        data = stream.read(MAX_BYTES + 1)
    require(len(data) <= MAX_BYTES)
    return data


def load(root, relative):
    return json.loads(read_file(root, relative).decode("utf-8"),
                      object_pairs_hook=pairs, parse_constant=reject_constant)


def assessment(value):
    row = obj(value, ("status", "evidence", "reason"))
    status = choice(row["status"], STATUSES)
    evidence = refs(row["evidence"])
    string(row["reason"], 512)
    require(status not in ("PASS", "NOT_APPLICABLE") or bool(evidence))
    return status


def validate(root, receipt, expected_repo, expected_head):
    data = obj(receipt, ("schema_version", "mode", "profile", "snapshot",
                         "claims", "first_use", "gates", "outcomes"))
    require(type(data["schema_version"]) is int and data["schema_version"] == 1)
    mode = choice(data["mode"], ("CREATE", "UPLIFT", "AUDIT", "VERIFY"))
    profile = choice(data["profile"], ("baseline", "gold", "platinum"))
    snapshot = obj(data["snapshot"], ("repository", "commit", "readme_path",
                                      "readme_sha256", "audience", "archetype"))
    string(snapshot["repository"])
    string(expected_repo)
    require(isinstance(snapshot["commit"], str) and FULL_SHA.fullmatch(snapshot["commit"]))
    require(isinstance(expected_head, str) and FULL_SHA.fullmatch(expected_head))
    require(isinstance(snapshot["readme_sha256"], str) and DIGEST.fullmatch(snapshot["readme_sha256"]))
    string(snapshot["audience"])
    string(snapshot["archetype"])
    content = read_file(root, snapshot["readme_path"])
    blockers = []
    if snapshot["repository"] != expected_repo or snapshot["commit"] != expected_head:
        blockers.append("SNAPSHOT_IDENTITY_MISMATCH")
    if hashlib.sha256(content).hexdigest() != snapshot["readme_sha256"]:
        blockers.append("README_DIGEST_MISMATCH")

    claims = data["claims"]
    require(isinstance(claims, list) and len(claims) <= 500)
    ids = set()
    for row in claims:
        row = obj(row, ("id", "kind", "state", "decision", "evidence", "scope"))
        require(isinstance(row["id"], str) and IDENT.fullmatch(row["id"]) and row["id"] not in ids)
        ids.add(row["id"])
        kind = choice(row["kind"], KINDS)
        state = choice(row["state"], STATES)
        decision = choice(row["decision"], ("PUBLISH", "QUALIFY", "OMIT"))
        evidence = refs(row["evidence"])
        string(row["scope"])
        if decision != "OMIT" and not evidence:
            blockers.append("CLAIM_EVIDENCE_MISSING")
        if decision == "PUBLISH" and state in ("PLANNED", "NOT_ESTABLISHED"):
            blockers.append("UNESTABLISHED_CLAIM_PUBLISHED")
        if decision == "PUBLISH" and kind in ("release", "deployment") and state not in ("PUBLISHED", "INDEPENDENTLY_OBSERVED"):
            blockers.append("PUBLICATION_CLAIM_UNBOUND")
        if decision == "PUBLISH" and kind == "performance" and state not in ("EXECUTED", "INDEPENDENTLY_OBSERVED"):
            blockers.append("PERFORMANCE_OBSERVATION_MISSING")

    first = obj(data["first_use"], ("mode", "status", "input_evidence",
                                   "expected_evidence", "observed_evidence", "reason"))
    journey = choice(first["mode"], ("execute", "read", "none"))
    first_status = choice(first["status"], STATUSES)
    input_refs = refs(first["input_evidence"])
    expected_refs = refs(first["expected_evidence"])
    observed_refs = refs(first["observed_evidence"])
    string(first["reason"], 512)
    if journey == "none":
        if profile != "baseline" or first_status != "NOT_APPLICABLE" or input_refs or expected_refs or observed_refs:
            blockers.append("NO_ACTION_INCONSISTENT")
    elif first_status == "NOT_APPLICABLE":
        blockers.append("READER_ACTION_NOT_ADJUDICATED")
    elif first_status == "PASS":
        if not input_refs or not expected_refs or not observed_refs or set(observed_refs) & (set(input_refs) | set(expected_refs)):
            blockers.append("FIRST_USE_OBSERVATION_MISSING_OR_REUSED")
    elif first_status == "NOT_RUN" and observed_refs:
        blockers.append("UNEXECUTED_JOURNEY_HAS_OBSERVATION")

    gates = obj(data["gates"], GATES)
    outcomes = obj(data["outcomes"], OUTCOMES)
    gate_states = {k: assessment(v) for k, v in gates.items()}
    outcome_states = {k: assessment(v) for k, v in outcomes.items()}
    for name, status in gate_states.items():
        allowed_na = ((name == "preservation" and mode == "CREATE")
                      or (name == "first_success" and journey == "none" and profile == "baseline"))
        if status == "NOT_APPLICABLE" and not allowed_na:
            blockers.append("PROTECTED_GATE_NOT_APPLICABLE")
    if gate_states["first_success"] != first_status:
        blockers.append("FIRST_USE_GATE_CONFLICT")
    if any(v == "FAIL" for v in (*gate_states.values(), *outcome_states.values())):
        blockers.append("RECORDED_FAILURE")
    if outcome_states["editorial"] == "PASS" and (
        any(v not in ("PASS", "NOT_APPLICABLE") for v in gate_states.values())
        or (profile in ("gold", "platinum") and outcome_states["rendered"] != "PASS")
        or (profile == "platinum" and outcome_states["independent_reader"] != "PASS")):
        blockers.append("EDITORIAL_PASS_CONTRADICTS_GATES")
    if profile in ("gold", "platinum") and outcome_states["rendered"] == "NOT_APPLICABLE":
        blockers.append("RENDERED_REVIEW_REQUIRED")
    if profile == "platinum" and outcome_states["independent_reader"] == "NOT_APPLICABLE":
        blockers.append("INDEPENDENT_READER_REQUIRED")
    return {"schema_version": 1, "claim_count": len(claims),
            "receipt_consistency": "BLOCKED" if blockers else "RECORDED_NOT_AUTHENTICATED",
            "blockers": sorted(set(blockers)), "source_claims_authenticated": False,
            "provider_head_authenticated": False, "reader_outcome_verified": False,
            "completion_permitted": False, "quality_status": "HOLD"}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", required=True)
    parser.add_argument("--receipt", required=True)
    parser.add_argument("--repository", required=True)
    parser.add_argument("--head", required=True)
    args = parser.parse_args(argv)
    try:
        root = root_path(args.root)
        report = validate(root, load(root, args.receipt), args.repository, args.head)
    except (ValueError, OSError, RecursionError, TypeError):
        # Do not echo untrusted values, source paths or receipt contents.
        print("INVALID_INPUT", file=sys.stderr)
        return 2
    print(json.dumps(report, sort_keys=True))
    return 1 if report["blockers"] else 0


if __name__ == "__main__":
    sys.exit(main())
