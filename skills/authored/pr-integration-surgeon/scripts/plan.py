#!/usr/bin/env python3
"""Read-only PR integration triage from normalized caller-provided snapshots.

No GitHub access, mutation, credentials, merge, issue closure, or remote execution.
Python 3.9+ standard library; all status claims are source-stage only.
"""
from __future__ import annotations

import argparse
from datetime import datetime
import json
from pathlib import Path
import re
import sys

MAX_BYTES = 1_048_576
MAX_PRS = 256
MAX_JSON_DEPTH = 64
MAX_OVERLAP_PEERS = 16
MAX_OVERLAP_PATHS = 8
MAX_NUMBER = 1_000_000_000
MAX_FRESHNESS_SECONDS = 86_400
SHA = re.compile(r"^[0-9a-f]{40}$")
LABEL = re.compile(r"^[A-Za-z0-9_.:/-]{1,128}$")
PATH = re.compile(r"^[A-Za-z0-9_.@+ -][A-Za-z0-9_.@+ /-]{0,255}$")
MERGEABILITY = {"clean", "conflicting", "blocked", "unknown"}
REVIEW = {"approved", "pending", "changes_requested", "unknown"}
CHECK = {"success", "failure", "pending", "cancelled", "skipped", "neutral", "unknown"}
QUEUE = {"required", "none", "unknown"}


class Hold(ValueError):
    pass


def need(predicate, reason):
    if not predicate:
        raise Hold(reason)


def fields(value, required, optional=(), label="record"):
    need(isinstance(value, dict), label + ": object required")
    need(set(required).issubset(value), label + ": missing required fields")
    need(not (set(value) - set(required) - set(optional)), label + ": unexpected fields")


def safe_label(value, what):
    need(isinstance(value, str) and LABEL.fullmatch(value) is not None,
         what + ": invalid label")
    return value


def check_name(value):
    # Provider check display names are not identifier slugs. Preserve exact
    # spelling and interior spaces; never strip or normalize a check identity.
    # Refuse control/format characters, ambiguous edge whitespace and oversize
    # input rather than silently converting an unsafe or unknown name.
    need(isinstance(value, str) and 1 <= len(value) <= 128 and
         value.isprintable() and value == value.strip(),
         "check name: invalid display name")
    return value


def sha(value, what):
    need(isinstance(value, str) and SHA.fullmatch(value) is not None,
         what + ": exact 40-char lowercase SHA required")
    need(value != "0" * 40, what + ": zero SHA is not an identity")
    return value


def timestamp(value):
    need(isinstance(value, str) and len(value) <= 40, "invalid observed_at")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise Hold("invalid observed_at") from exc
    need(parsed.tzinfo is not None and parsed.utcoffset() is not None,
         "observed_at requires timezone")
    return parsed


def unique(seq, limit, label, item_type):
    need(isinstance(seq, list) and len(seq) <= limit, label + ": invalid/oversize list")
    need(all(type(item) is item_type for item in seq), label + ": invalid item type")
    need(len(seq) == len(set(seq)), label + ": duplicate entries")


def normalized_path(path):
    need(isinstance(path, str) and PATH.fullmatch(path) is not None and
         not path.startswith("/") and not path.endswith("/") and
         not path.startswith("./") and "\\" not in path and
         all(part not in ("", ".", "..") for part in path.split("/")),
         "unsafe or ambiguous touched path")
    return path


def check_json_depth(text):
    # Lexical container bound, independent of interpreter decoder recursion.
    depth = 0
    quoted = False
    escaped = False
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
            need(depth <= MAX_JSON_DEPTH, "JSON nesting exceeds limit")
        elif char in "]}":
            depth -= 1
            need(depth >= 0, "invalid JSON nesting")
    need(depth == 0 and not quoted, "invalid JSON nesting")


def read_json(path):
    p = Path(path).absolute()
    need(p.is_file() and not any(x.is_symlink() for x in (p, *p.parents)),
         "input missing or symlinked")
    need(p.stat().st_size <= MAX_BYTES, "input exceeds one MiB")
    with p.open("rb") as f:
        raw = f.read(MAX_BYTES + 1)
        need(len(raw) <= MAX_BYTES, "input exceeds one MiB")
        text = raw.decode("utf-8")
        check_json_depth(text)
        try:
            return json.loads(text, object_pairs_hook=unique_keys,
                              parse_constant=lambda _: (_ for _ in ()).throw(Hold("nonfinite JSON")))
        except RecursionError as exc:
            raise Hold("JSON decoder recursion limit") from exc


def unique_keys(pairs):
    out = {}
    for k, v in pairs:
        need(k not in out, "duplicate JSON key")
        out[k] = v
    return out


def required_check_keys(checks):
    need(isinstance(checks, list) and len(checks) <= 64, "invalid required checks")
    required = set()
    for item in checks:
        fields(item, ("name", "app"), label="required check")
        pair = (check_name(item["name"]), safe_label(item["app"], "check app"))
        need(pair not in required, "duplicate required check identity")
        required.add(pair)
    return required


def policy_requirements(policy, observed=False, fresh=False):
    fields(policy, ("merge_queue", "review_required", "required_checks") +
           (("observed_complete",) if observed else ()) +
           (("revision_id",) if fresh else ()) +
           (("captured_at",) if fresh and observed else ()), label="policy")
    if fresh:
        safe_label(policy["revision_id"], "policy revision")
        if observed:
            timestamp(policy["captured_at"])
    if observed:
        need(type(policy["observed_complete"]) is bool, "nonboolean policy completeness")
    need(isinstance(policy["merge_queue"], str) and policy["merge_queue"] in QUEUE,
         "invalid merge queue mode")
    need(type(policy["review_required"]) is bool, "nonboolean review requirement")
    return required_check_keys(policy["required_checks"])


def expected_scope(contract, fresh=False):
    fields(contract, ("schema_version", "repository", "base_branch", "base_sha",
                      "policy", "prs") +
           (("as_of", "max_age_seconds") if fresh else ()), label="expected scope")
    need(type(contract["schema_version"]) is int and contract["schema_version"] == (2 if fresh else 1),
         "unsupported expected scope schema")
    if fresh:
        timestamp(contract["as_of"])
        need(type(contract["max_age_seconds"]) is int and
             0 < contract["max_age_seconds"] <= MAX_FRESHNESS_SECONDS,
             "invalid freshness window")
    safe_label(contract["repository"], "expected repository")
    safe_label(contract["base_branch"], "expected base branch")
    sha(contract["base_sha"], "expected base SHA")
    required = policy_requirements(contract["policy"], fresh=fresh)
    need(contract["policy"]["merge_queue"] != "unknown", "expected queue policy unknown")
    prs = contract["prs"]
    need(isinstance(prs, list) and len(prs) <= MAX_PRS, "invalid expected PR inventory")
    by_num = {}
    for pr in prs:
        fields(pr, ("number", "head_sha", "depends_on", "issue_refs"), label="expected PR")
        n = pr["number"]
        need(type(n) is int and 0 < n <= MAX_NUMBER, "invalid expected PR number")
        need(n not in by_num, "duplicate expected PR number")
        sha(pr["head_sha"], "expected PR HEAD")
        unique(pr["depends_on"], MAX_PRS, "expected dependencies", int)
        need(all(0 < dep <= MAX_NUMBER and dep != n for dep in pr["depends_on"]),
             "invalid/self expected PR dependency")
        unique(pr["issue_refs"], 128, "expected issue references", int)
        need(all(0 < issue <= MAX_NUMBER for issue in pr["issue_refs"]),
             "invalid expected issue reference")
        by_num[n] = pr
    return required, by_num


def parse(data):
    fields(data, ("schema_version", "repository", "observed_at", "base_branch",
                  "base_sha", "policy", "prs"), label="snapshot")
    need(type(data["schema_version"]) is int and data["schema_version"] in (1, 2, 3),
         "unsupported snapshot schema")
    v2 = data["schema_version"] >= 2
    fresh = data["schema_version"] == 3
    safe_label(data["repository"], "repository")
    safe_label(data["base_branch"], "base branch")
    timestamp(data["observed_at"])
    sha(data["base_sha"], "base SHA")
    policy = data["policy"]
    required = policy_requirements(policy, observed=True, fresh=fresh)
    prs = data["prs"]
    need(isinstance(prs, list) and len(prs) <= MAX_PRS, "too many PRs")
    by_num = {}
    for pr in prs:
        fields(pr, ("number", "head_sha", "base_sha", "draft", "mergeability",
                    "review", "checks", "depends_on", "touched_paths",
                    "paths_complete", "issue_refs") +
               (("base_repository", "base_branch") if v2 else ()) +
               (("captured_at",) if fresh else ()), label="PR")
        if fresh:
            timestamp(pr["captured_at"])
        n = pr["number"]
        need(type(n) is int and n > 0 and n <= MAX_NUMBER, "invalid PR number")
        need(n not in by_num, "duplicate PR number")
        sha(pr["head_sha"], "PR HEAD")
        sha(pr["base_sha"], "PR base SHA")
        if v2:
            safe_label(pr["base_repository"], "PR base repository")
            safe_label(pr["base_branch"], "PR base branch")
        need(type(pr["draft"]) is bool, "nonboolean draft")
        need(isinstance(pr["mergeability"], str) and pr["mergeability"] in MERGEABILITY, "invalid mergeability")
        review = pr["review"]
        fields(review, ("state", "head_sha") + (("captured_at",) if fresh else ()),
               label="review")
        if fresh:
            timestamp(review["captured_at"])
        need(isinstance(review["state"], str) and review["state"] in REVIEW, "invalid review state")
        need(review["head_sha"] is None or isinstance(review["head_sha"], str),
             "invalid review SHA")
        if review["head_sha"] is not None:
            sha(review["head_sha"], "review HEAD")
        need(isinstance(pr["checks"], list) and len(pr["checks"]) <= 128,
             "unbounded/invalid check list")
        seen = set()
        for check in pr["checks"]:
            fields(check, ("name", "app", "state", "head_sha") +
                   (("captured_at",) if fresh else ()), label="check")
            if fresh:
                timestamp(check["captured_at"])
            pair = (check_name(check["name"]),
                    safe_label(check["app"], "check app"))
            need(pair not in seen, "duplicate check identity in PR " + str(n))
            seen.add(pair)
            need(isinstance(check["state"], str) and check["state"] in CHECK, "invalid check state")
            sha(check["head_sha"], "check HEAD")
        unique(pr["depends_on"], MAX_PRS, "dependencies", int)
        for dep in pr["depends_on"]:
            need(type(dep) is int and 0 < dep <= MAX_NUMBER and dep != n,
                 "invalid/self PR dependency")
        unique(pr["touched_paths"], 256, "touched paths", str)
        for path in pr["touched_paths"]:
            normalized_path(path)
        need(type(pr["paths_complete"]) is bool, "nonboolean path completeness")
        unique(pr["issue_refs"], 128, "issue references", int)
        for i in pr["issue_refs"]:
            need(type(i) is int and 0 < i <= MAX_NUMBER, "invalid issue reference")
        by_num[n] = pr
    return policy, required, by_num


def topological(by_num):
    order = []
    visiting = set()
    visited = set()

    def visit(n):
        if n in visited:
            return
        need(n not in visiting, "DEPENDENCY_CYCLE:" + str(n))
        visiting.add(n)
        for parent in sorted(d for d in by_num[n]["depends_on"] if d in by_num):
            visit(parent)
        visiting.remove(n)
        visited.add(n)
        order.append(n)

    for n in sorted(by_num):
        visit(n)
    return order


def freshness_holds(data, contract, by_num):
    """Evaluate asserted capture times, not event creation times or live clock."""
    as_of = timestamp(contract["as_of"])
    observed = timestamp(data["observed_at"])
    limit = contract["max_age_seconds"]
    holds = []

    def check(value, label, latest):
        captured = timestamp(value)
        if captured > as_of or captured > latest:
            holds.append("EVIDENCE_CAPTURE_AFTER_BOUNDARY:" + label)
        elif (as_of - captured).total_seconds() > limit:
            holds.append("EVIDENCE_CAPTURE_EXPIRED:" + label)

    check(data["observed_at"], "snapshot", as_of)
    check(data["policy"]["captured_at"], "policy", observed)
    for n, pr in sorted(by_num.items()):
        prefix = "PR#" + str(n)
        check(pr["captured_at"], prefix, observed)
        latest = min(observed, timestamp(pr["captured_at"]))
        check(pr["review"]["captured_at"], prefix + ":review", latest)
        for item in pr["checks"]:
            check(item["captured_at"], prefix + ":check:" + item["name"] + "@" + item["app"], latest)
    return sorted(set(holds))


def plan(data, contract=None):
    policy, required, by_num = parse(data)
    v2 = data["schema_version"] >= 2
    fresh = data["schema_version"] == 3
    need(v2 or contract is None, "legacy snapshot cannot bind expected scope")
    scope_holds = []
    scope_blockers = []
    capture_holds = []
    expected_by_num = {}
    review_required = policy["review_required"]
    if v2 and contract is None:
        scope_holds.append("EXPECTED_SCOPE_MISSING")
    if contract is not None:
        expected_required, expected_by_num = expected_scope(contract, fresh=fresh)
        if fresh:
            capture_holds = freshness_holds(data, contract, by_num)
            if policy["revision_id"] != contract["policy"]["revision_id"]:
                scope_blockers.append("POLICY_REVISION_DIFFERS_FROM_EXPECTED_SCOPE")
        for name in ("repository", "base_branch", "base_sha"):
            if data[name] != contract[name]:
                scope_blockers.append("EXPECTED_SCOPE_DIFFERS:" + name)
        if required != expected_required:
            scope_blockers.append("REQUIRED_CHECKS_DIFFER_FROM_EXPECTED_SCOPE")
        required |= expected_required
        for name in ("merge_queue", "review_required"):
            if policy[name] != contract["policy"][name]:
                scope_blockers.append("POLICY_DIFFERS_FROM_EXPECTED_SCOPE:" + name)
        review_required = review_required or contract["policy"]["review_required"]
        if set(by_num) != set(expected_by_num):
            scope_blockers.append("PR_INVENTORY_DIFFERS_FROM_EXPECTED_SCOPE")
        for n in sorted(set(by_num) & set(expected_by_num)):
            pr, expected = by_num[n], expected_by_num[n]
            if pr["head_sha"] != expected["head_sha"]:
                scope_blockers.append("PR_HEAD_DIFFERS_FROM_EXPECTED_SCOPE:#" + str(n))
            for name in ("depends_on", "issue_refs"):
                if set(pr[name]) != set(expected[name]):
                    scope_blockers.append("PR_OBLIGATIONS_DIFFER_FROM_EXPECTED_SCOPE:#" + str(n) + ":" + name)
    if v2:
        if not policy["observed_complete"]:
            scope_holds.append("BRANCH_POLICY_NOT_COMPLETELY_OBSERVED")
        if policy["merge_queue"] == "unknown":
            scope_holds.append("MERGE_QUEUE_POLICY_UNKNOWN")
        for n, pr in sorted(by_num.items()):
            if (pr["base_repository"] != data["repository"] or
                    pr["base_branch"] != data["base_branch"] or
                    pr["base_sha"] != data["base_sha"]):
                scope_blockers.append("PR_BASE_TARGET_DIFFERS:#" + str(n))
    # A contradictory or incomplete scope invalidates the whole candidate
    # ordering; retain individual diagnostics, but do not rank a subset.
    scope_bound = bool(v2 and contract is not None and not scope_blockers and not scope_holds)
    fresh_bound = bool(fresh and scope_bound and not capture_holds)
    order = topological(by_num)
    rows = []
    candidate_numbers = []
    # Precompute immutable path sets; at most MAX_PRS squared intersections.
    path_sets = {n: set(pr["touched_paths"]) for n, pr in by_num.items()
                 if pr["paths_complete"]}
    complete_numbers = sorted(path_sets)
    for n in order:
        pr = by_num[n]
        reasons = []
        holds = []
        if scope_blockers:
            holds.append("EXPECTED_SCOPE_CONTRADICTORY")
        if scope_holds:
            holds.append("EXPECTED_SCOPE_INCOMPLETE")
        if capture_holds:
            holds.append("CAPTURE_WINDOW_NOT_SATISFIED")
        if not policy["observed_complete"]:
            holds.append("BRANCH_POLICY_NOT_COMPLETELY_OBSERVED")
        if policy["merge_queue"] == "unknown":
            holds.append("MERGE_QUEUE_POLICY_UNKNOWN")
        if pr["base_sha"] != data["base_sha"]:
            holds.append("BASE_REVISION_MISMATCH")
        if pr["draft"]:
            reasons.append("DRAFT_PR")
        if pr["mergeability"] == "conflicting":
            reasons.append("OBSERVED_CONFLICT_NEEDS_REPAIR")
        elif pr["mergeability"] == "blocked":
            reasons.append("PROVIDER_REPORTED_BLOCKED")
        elif pr["mergeability"] == "unknown":
            holds.append("MERGEABILITY_NOT_ESTABLISHED")
        review = pr["review"]
        # A reported negative review must not disappear merely because the
        # supplied policy does not require an approval. Live policy recheck
        # may resolve it; this offline planner never dismisses reviews.
        if review["state"] == "changes_requested":
            reasons.append("REVIEW_CHANGES_REQUESTED")
        elif review_required and review["state"] != "approved":
            holds.append("REQUIRED_REVIEW_NOT_APPROVED")
        if (review_required or review["state"] == "changes_requested") and (
                review["head_sha"] != pr["head_sha"]):
            holds.append("REVIEW_NOT_BOUND_TO_CURRENT_HEAD")
        observed = {(c["name"], c["app"]): c for c in pr["checks"]}
        for name, app in sorted(required):
            check = observed.get((name, app))
            label = name + "@" + app
            if check is None:
                holds.append("REQUIRED_CHECK_NOT_OBSERVED:" + label)
            elif check["head_sha"] != pr["head_sha"]:
                holds.append("STALE_CHECK_HEAD:" + label)
            elif check["state"] == "failure":
                reasons.append("REQUIRED_CHECK_FAILED:" + label)
            elif check["state"] != "success":
                holds.append("REQUIRED_CHECK_NOT_CONFIRMED_SUCCESS:" + label)
        if pr["depends_on"]:
            for dep in sorted(pr["depends_on"]):
                if dep not in by_num:
                    holds.append("DEPENDENCY_NOT_IN_OPEN_SNAPSHOT_OR_PROVEN_MERGED:#" + str(dep))
                else:
                    holds.append("WAIT_FOR_PARENT_INTEGRATION_AND_REFRESH:#" + str(dep))
        if not pr["paths_complete"]:
            holds.append("CHANGED_PATH_INVENTORY_INCOMPLETE")
        overlapping = []
        overlap_peer_count = 0
        overlap_path_count = 0
        overlap_truncated = False
        if n in path_sets:
            for other_n in complete_numbers:
                if other_n == n:
                    continue
                common = path_sets[n] & path_sets[other_n]
                if not common:
                    continue
                overlap_peer_count += 1
                overlap_path_count += len(common)
                if len(overlapping) < MAX_OVERLAP_PEERS:
                    overlapping.append({"with_pr": other_n,
                                        "paths": sorted(common)[:MAX_OVERLAP_PATHS]})
                if overlap_peer_count > MAX_OVERLAP_PEERS or len(common) > MAX_OVERLAP_PATHS:
                    overlap_truncated = True
        if reasons:
            state = "BLOCKED"
        elif holds:
            state = "HOLD_RECHECK"
        else:
            state = "LIVE_RECHECK_CANDIDATE"
            candidate_numbers.append(n)
        rows.append({"number": n, "claimed_head_sha": pr["head_sha"],
                     "state": state, "blocking_reasons": sorted(set(reasons)),
                     "unverified_requirements": sorted(set(holds)),
                     "overlapping_paths_advisory": overlapping,
                     "overlap_peer_count": overlap_peer_count,
                     "overlap_path_occurrence_count": overlap_path_count,
                     "overlap_advisory_truncated": overlap_truncated,
                     "overlap_inventory_complete": len(path_sets) == len(by_num),
                     "declared_issue_refs_not_closed": sorted(pr["issue_refs"]),
                     "next_required_action": (
                         "FIX_BLOCKERS_AND_RECAPTURE" if reasons else
                         "GATHER_MISSING_OR_UPDATED_EVIDENCE" if holds else
                         "FETCH_LIVE_PR_HEAD_RULESETS_CHECKS_REVIEWS_AND_MERGE_QUEUE")})
    return {"schema_version": data["schema_version"], "status": "STATIC_INTEGRATION_PLAN_ONLY",
            "expected_scope_bound": scope_bound,
            "expected_scope_authenticated": False,
            "capture_window_bound": fresh_bound,
            "capture_times_authenticated": False,
            "capture_window_holds": capture_holds,
            "claimed_as_of": contract["as_of"] if fresh and contract is not None else None,
            "claimed_max_age_seconds": contract["max_age_seconds"] if fresh and contract is not None else None,
            "parent_integration_independently_verified": False,
            "scope_blockers": sorted(scope_blockers),
            "scope_holds": sorted(scope_holds),
            "missing_expected_prs": sorted(set(expected_by_num) - set(by_num)),
            "unexpected_prs": sorted(set(by_num) - set(expected_by_num)) if contract is not None else [],
            "claimed_repository": data["repository"],
            "claimed_base_sha": data["base_sha"],
            "claimed_base_branch": data["base_branch"],
            "overlap_peer_sample_limit": MAX_OVERLAP_PEERS,
            "overlap_path_sample_limit": MAX_OVERLAP_PATHS,
            "claimed_observed_at": data["observed_at"],
            "declared_merge_queue_mode": policy["merge_queue"],
            "plan_order": order, "first_recheck_candidate": (
                candidate_numbers[0] if candidate_numbers else None),
            "prs": rows, "live_provider_verified": False,
            "actual_merge_eligibility_verified": False,
            "review_and_security_rules_independently_verified": False,
            "merge_queue_group_ci_verified": False,
            "merge_performed": False, "postmerge_delivery_verified": False,
            "issues_closed": False,
            "mandatory_follow_up": "After any merge or change of HEAD/base, re-fetch and re-evaluate all dependent PRs at their new exact HEAD. Independently verify merge, release/product outcome, and every issue before closure."}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True)
    parser.add_argument("--require-candidate", action="store_true")
    parser.add_argument("--expected-scope", help="Separate expected scope JSON")
    parser.add_argument("--require-bound-scope", action="store_true")
    parser.add_argument("--require-fresh-scope", action="store_true")
    args = parser.parse_args()
    try:
        contract = read_json(args.expected_scope) if args.expected_scope else None
        if args.expected_scope and contract is None:
            raise Hold("invalid expected scope")
        output = plan(read_json(args.input), contract)
        print(json.dumps(output, sort_keys=True, indent=2))
        if args.require_fresh_scope and not output["capture_window_bound"]:
            return 3
        if args.require_bound_scope and not output["expected_scope_bound"]:
            return 3
        return (3 if args.require_candidate and output["first_recheck_candidate"] is None else 0)
    except Hold as err:
        print("INTEGRATION_HOLD: " + str(err), file=sys.stderr)
        return 2
    except (ValueError, KeyError, TypeError, OSError, UnicodeError, RecursionError):
        print("INTEGRATION_HOLD: malformed or unreadable input", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
