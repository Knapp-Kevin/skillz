#!/usr/bin/env python3
"""Offline, read-only, source-bound GitHub PR pulse triage. No API calls."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import sys
import stat

MAX_SIZE = 1024 * 1024
MAX_DEPTH = 64
REPO = re.compile(r"^[A-Za-z0-9_.-]{1,80}/[A-Za-z0-9_.-]{1,100}$")
SHA = re.compile(r"^[0-9a-fA-F]{40}$")
IDENT = re.compile(r"^[A-Za-z0-9_.\[\]-]{1,100}$")
CHECK_NAME = re.compile(r"^[^\x00-\x1f\x7f]{1,120}$")
STATUSES = {"success", "failure", "timed_out", "action_required", "cancelled", "skipped", "neutral", "pending", "queued", "in_progress", "unknown"}
FAILING = {"failure", "timed_out", "action_required"}
WAITING = {"pending", "queued", "in_progress"}


class InvalidInput(ValueError):
    pass


def require(cond, msg):
    if not cond:
        raise InvalidInput(msg)


def object_fields(v, allowed, at):
    require(isinstance(v, dict), f"{at}: object expected")
    require(not (set(v) - set(allowed)), f"{at}: unsupported keys")


def text_id(v, pattern, label):
    require(isinstance(v, str) and bool(pattern.fullmatch(v)), f"{label}: invalid")
    return v


def timestamp(value, at):
    if value is None:
        return None
    require(isinstance(value, str) and len(value) <= 40, f"{at}: UTC timestamp required")
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise InvalidInput(f"{at}: invalid timestamp") from exc
    require(dt.tzinfo is not None and dt.utcoffset().total_seconds() == 0, f"{at}: explicit UTC offset required")
    return dt.astimezone(timezone.utc)


def no_duplicates(values, at):
    require(len(values) == len(set(values)), f"{at}: duplicate entries")


def app_id(value, at):
    require(value is None or (type(value) is int and 0 < value <= 2**63-1), f"{at}: positive app ID or null required")
    return value


def check_pr(pr, operator, schema=1):
    fields = {"required_check_publishers"} if schema == 2 else set()
    object_fields(pr, fields | {"number", "state", "head_sha", "draft", "author", "review_requests", "checks", "checks_complete", "required_checks", "required_checks_verified"}, "pr")
    n = pr.get("number")
    require(type(n) is int and n > 0, "pr.number: positive integer required")
    require(pr.get("state") == "OPEN", f"pr #{n}: only open PRs belong to a current pulse")
    sha = text_id(pr.get("head_sha"), SHA, "pr.head_sha").lower()
    require(type(pr.get("draft")) is bool, "pr.draft: boolean required")
    author = text_id(pr.get("author"), IDENT, "pr.author")
    requests = pr.get("review_requests")
    require(isinstance(requests, list) and len(requests) <= 50, "pr.review_requests: bounded list required")
    reviewers = [text_id(q, IDENT, "requested reviewer") for q in requests]
    no_duplicates([x.casefold() for x in reviewers], "requested reviewers")
    require(type(pr.get("checks_complete")) is bool, "pr.checks_complete: explicit boolean required")
    require(type(pr.get("required_checks_verified")) is bool, "pr.required_checks_verified: explicit boolean required")
    names = pr.get("required_checks")
    require(isinstance(names, list) and len(names) <= 100, "required_checks: bounded list required")
    required = [text_id(x, CHECK_NAME, "required check name") for x in names]
    no_duplicates(required, "required checks")
    publishers = {}
    if schema == 2:
        supplied = pr.get("required_check_publishers")
        require(isinstance(supplied, dict) and set(supplied) == set(required),
                "required_check_publishers: exact required-name map required")
        publishers = {name: app_id(value, "required publisher") for name, value in supplied.items()}
    checks = pr.get("checks")
    require(isinstance(checks, list) and len(checks) <= 300, "pr.checks: bounded list required")
    by_name = {}
    for x in checks:
        object_fields(x, {"name", "head_sha", "conclusion"} | ({"app_id"} if schema == 2 else set()), "check")
        if schema == 2:
            require("app_id" in x, "check.app_id: explicit value required")
        publisher = app_id(x.get("app_id"), "check.app_id")
        name = text_id(x.get("name"), CHECK_NAME, "check.name")
        ref = text_id(x.get("head_sha"), SHA, "check.head_sha").lower()
        conclusion = x.get("conclusion")
        require(isinstance(conclusion, str) and conclusion in STATUSES, "check.conclusion: invalid")
        by_name.setdefault(name, []).append({"head_sha":ref, "conclusion": conclusion, "app_id":publisher})
    results = {}
    for name in sorted(set(required) | set(by_name)):
        versions = by_name.get(name, [])
        at_head = [v for v in versions if v["head_sha"] == sha]
        old = len(versions) - len(at_head)
        # Distinct attempts with same name are not silently treated as a successful protected gate.
        if len(at_head) > 1:
            status = "AMBIGUOUS_AT_HEAD"
        elif len(at_head) == 1:
            status = at_head[0]["conclusion"].upper()
        else:
            status = "STALE_ONLY" if old else "MISSING"
        binding = "NOT_REQUIRED"
        expected = publishers.get(name)
        if name in required:
            if schema == 1:
                binding = "LEGACY_UNBOUND"
            elif expected is None:
                binding = "UNCONSTRAINED_AS_SUPPLIED"
            elif len(at_head) != 1 or at_head[0]["app_id"] is None:
                binding = "UNVERIFIED"
            elif at_head[0]["app_id"] != expected:
                binding = "MISMATCH"
            else:
                binding = "MATCHED_AS_SUPPLIED"
        results[name] = {"at_head":status, "older_revision_count":old, "required_as_supplied":name in required,
                         "publisher_binding":binding, "expected_app_id":expected,
                         "observed_app_id_at_head":at_head[0]["app_id"] if len(at_head) == 1 else None}
    known_failing = sorted(n for n, s in results.items() if s["at_head"].lower() in FAILING)
    known_pending = sorted(n for n, s in results.items() if s["at_head"].lower() in WAITING)
    required_findings = {}
    for name in required:
        row = results[name]
        binding = row["publisher_binding"]
        if binding in {"LEGACY_UNBOUND", "UNVERIFIED", "MISMATCH"}:
            finding = "PUBLISHER_UNVERIFIED"
        elif row["at_head"].lower() in FAILING:
            finding = "FAILED_AS_SUPPLIED"
        elif row["at_head"].lower() in WAITING:
            finding = "PENDING_AS_SUPPLIED"
        elif row["at_head"] == "SUCCESS":
            finding = "SUCCESS_AS_SUPPLIED"
        else:
            finding = "CHECK_UNVERIFIED"
        required_findings[name] = finding
    if not pr["required_checks_verified"]:
        gate = "REQUIRED_SET_NOT_VERIFIED"
    elif not pr["checks_complete"]:
        gate = "CHECK_INVENTORY_INCOMPLETE"
    elif not required:
        gate = "NO_REQUIRED_CHECKS_DEFINED"
    elif schema == 2 and "FAILED_AS_SUPPLIED" in required_findings.values():
        gate = "REQUIRED_CHECK_FAILED"
    elif schema == 2 and any(results[n]["publisher_binding"] in {"UNVERIFIED", "MISMATCH"} for n in required):
        gate = "REQUIRED_CHECK_PUBLISHER_UNVERIFIED"
    elif any(results[n]["at_head"] in {"FAILURE", "TIMED_OUT", "ACTION_REQUIRED"} for n in required):
        gate = "REQUIRED_CHECK_FAILED"
    elif any(results[n]["at_head"] in {"PENDING", "QUEUED", "IN_PROGRESS"} for n in required):
        gate = "REQUIRED_CHECK_PENDING"
    elif any(results[n]["at_head"] != "SUCCESS" for n in required):
        gate = "REQUIRED_CHECK_UNVERIFIED"
    elif schema == 1:
        gate = "REQUIRED_CHECK_PUBLISHER_UNVERIFIED"
    else:
        gate = "REQUIRED_CHECKS_PASS_AT_HEAD_ONLY"
    return {
        "number":n, "head_sha":sha, "draft":pr["draft"], "author_is_operator":author.casefold() == operator.casefold(),
        "requested_operator_review":operator.casefold() in {q.casefold() for q in reviewers} and not pr["draft"],
        "check_evidence":results, "required_check_gate":gate,
        "required_findings_as_supplied":required_findings,
        "known_failing_checks":known_failing, "known_pending_checks":known_pending,
        "not_checked": (["CHECK_INVENTORY_INCOMPLETE"] if not pr["checks_complete"] else []) +
                       (["REQUIRED_CHECK_SET_NOT_VERIFIED"] if not pr["required_checks_verified"] else []) +
                       (["REQUIRED_CHECK_PUBLISHER_UNVERIFIED"] if "PUBLISHER_UNVERIFIED" in required_findings.values() else []),
        "publisher_authenticated":False,
        "release_or_user_outcome_verified":False,
    }


def triage(doc):
    object_fields(doc, {"schema_version", "operator", "as_of_utc", "quiet_days", "authorized_repositories", "repositories"}, "root")
    schema = doc.get("schema_version")
    require(type(schema) is int and schema in (1, 2), "schema_version: expected 1 or 2")
    operator = text_id(doc.get("operator"), IDENT, "operator")
    as_of = timestamp(doc.get("as_of_utc"), "as_of_utc")
    require(as_of is not None, "as_of_utc: required")
    days = doc.get("quiet_days")
    require(type(days) is int and 1 <= days <= 365, "quiet_days: 1..365 required")
    permitted = doc.get("authorized_repositories")
    require(isinstance(permitted, list) and 1 <= len(permitted) <= 100, "authorized_repositories: 1..100 required")
    allowed = [text_id(x, REPO, "authorized repository") for x in permitted]
    no_duplicates(allowed, "authorized_repositories")
    repositories = doc.get("repositories")
    require(isinstance(repositories, list) and len(repositories) <= len(allowed), "repositories: bounded list required")
    output, seen = [], set()
    for item in repositories:
        object_fields(item, {"name", "source_revision", "last_push_utc", "prs", "prs_complete"}, "repository")
        name = text_id(item.get("name"), REPO, "repository.name")
        require(name in allowed, "repository is not in authorized allowlist")
        require(name not in seen, "duplicate repository")
        seen.add(name)
        text_id(item.get("source_revision"), SHA, "repository.source_revision")
        require(type(item.get("prs_complete")) is bool, "prs_complete must be explicit boolean")
        last = timestamp(item.get("last_push_utc"), f"{name}.last_push_utc")
        if last is None:
            activity = "UNKNOWN"
        elif last > as_of:
            activity = "FUTURE_TIMESTAMP_UNTRUSTED"
        else:
            activity = "QUIET" if (as_of-last).total_seconds() > days*86400 else "ACTIVE"
        prs = item.get("prs")
        require(isinstance(prs, list) and len(prs) <= 200, "prs: bounded list required")
        checked = [check_pr(p, operator, schema) for p in prs]
        no_duplicates([x["number"] for x in checked], f"{name}.prs")
        needs_you = [f"PR #{p['number']}: explicitly requested review" for p in checked if p["requested_operator_review"]]
        blocked_checks = [f"PR #{p['number']}: {p['required_check_gate']}" for p in checked if p["required_check_gate"] in {"REQUIRED_CHECK_FAILED", "REQUIRED_CHECK_PENDING", "REQUIRED_CHECK_UNVERIFIED", "REQUIRED_CHECK_PUBLISHER_UNVERIFIED", "CHECK_INVENTORY_INCOMPLETE"}]
        notes = ([] if item["prs_complete"] else ["OPEN_PR_ENUMERATION_INCOMPLETE"])
        notes += [f"PR #{p['number']}: {s}" for p in checked for s in p["not_checked"]]
        output.append({"repository":name,"source_revision":item["source_revision"].lower(), "activity":activity,
                       "last_push_utc":item.get("last_push_utc"), "needs_you":needs_you, "delivery_blockers":blocked_checks,
                       "open_prs":checked,"not_checked":notes+["LOCAL_WORKTREE_NOT_ASSESSED", "DEPLOYMENT_AND_USER_OUTCOME_NOT_ASSESSED"]})
    missing = sorted(set(allowed)-seen)
    return {"schema_version":schema, "as_of_utc":doc["as_of_utc"], "authorized_repositories":allowed,
            "not_enumerated":missing, "results":output, "needs_you": [{"repository":r["repository"],"item":x} for r in output for x in r["needs_you"]],
            "quiet_repositories":[r["repository"] for r in output if r["activity"] == "QUIET"],
            "scope_limits":"No network reads, private data retrieval, local working tree verification, branch deletion, CI mutation, deployment or user outcome verification. Check-requiredness must be separately authenticated by the host."}


def pairs(pairs):
    out={}
    for k,v in pairs:
        if k in out:
            raise InvalidInput("duplicate JSON key")
        out[k]=v
    return out


def bounded_json_depth(text):
    """Count structural delimiters outside JSON strings before parsing."""
    depth = 0
    quoted = escaped = False
    for char in text:
        if quoted:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                quoted = False
        elif char == '"':
            quoted = True
        elif char in "[{":
            depth += 1
            require(depth <= MAX_DEPTH, "JSON nesting exceeds limit")
        elif char in "]}":
            depth -= 1
            require(depth >= 0, "unbalanced JSON delimiters")
    # json.loads validates grammar, matching delimiters, and unterminated strings.


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        # Lexical scope preflight; not a concurrency-safe filesystem sandbox.
        source = args.input.absolute()
        if any(part.is_symlink() for part in (source, *source.parents)):
            raise InvalidInput("symlinked input path or ancestor")
        info = source.stat()
        require(stat.S_ISREG(info.st_mode), "input must be a regular file")
        require(info.st_size <= MAX_SIZE, "input exceeds 1MiB")
        with source.open("rb") as f:
            raw = f.read(MAX_SIZE + 1)
        require(len(raw) <= MAX_SIZE, "input exceeds 1MiB")
        text = raw.decode("utf-8")
        bounded_json_depth(text)
        doc = json.loads(text,object_pairs_hook=pairs,parse_constant=lambda _: (_ for _ in ()).throw(InvalidInput("invalid numeric constant")))
        result = triage(doc)
    except (InvalidInput, OSError, ValueError, UnicodeError, RecursionError) as exc:
        print("INVALID_INPUT: " + str(exc),file=sys.stderr)
        return 2
    print(json.dumps(result,indent=2,ensure_ascii=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
