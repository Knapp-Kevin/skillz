"""Optional normalized-session to existing design gate; never imports raw logs.

All evidence and approvals are caller claims. No extraction, inference,
semantic redaction, network, session discovery or automatic destination writes.
"""
import argparse
import hashlib
import json
import re
import sys

import design
import host_acceptance as acceptance

FORMATS = {"manual-minimized-v1", "fictional-claude-normalized-v1",
           "fictional-codex-normalized-v1"}
MAX_ROWS = 128
# Opaque locally assigned IDs, not raw host identifiers, names or paths.
TOKEN = re.compile(r"[a-z][a-z0-9-]{0,63}")
STATUSES = {"PASS_CLAIMED", "FAIL_CLAIMED", "NOT_RUN", "UNKNOWN"}


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def keys(row, fields):
    return type(row) is dict and set(row) == set(fields.split())


def ident(value):
    return type(value) is str and TOKEN.fullmatch(value) is not None and value not in {
        "unknown", "none", "unset", "placeholder", "not-run", "na", "n-a"}


def sha(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
                                    ensure_ascii=False, allow_nan=False).encode("utf-8")).hexdigest()


def intake(session, dossier, authorization):
    # The declaration binds exactly these already minimized inputs. It is
    # not proof that consent, privacy review, rights or discovery occurred.
    need(keys(authorization, "schema_version scope session_sha256 dossier_sha256 custody review") and
         type(authorization["schema_version"]) is int and authorization["schema_version"] == 1 and
         authorization["scope"] == "REVIEWED_MINIMIZED_DESIGN_PREFLIGHT_ONLY" and
         authorization["custody"] in ("PRIVATE_LOCAL", "CLEARED_SYNTHETIC") and
         authorization["review"] == "CALLER_ASSERTS_MINIMIZATION_AND_ORIGINAL_CONTENT_REVIEW",
         "MINIMIZED_SCOPE_DECLARATION_REQUIRED")
    need(authorization["session_sha256"] == sha(session) and
         authorization["dossier_sha256"] == sha(dossier), "REVIEW_INPUT_DIGEST_MISMATCH")
    need(type(session) is dict and type(session.get("schema_version")) is int and
         session["schema_version"] in (1, 2, 3), "UNSUPPORTED_OR_INCOMPLETE_NORMALIZED_SESSION")
    version = session["schema_version"]
    need(keys(session, "schema_version format complete session_id environment_id discovery requirements observations excluded" +
              (" recoveries" if version == 3 else "")) and
         type(session["format"]) is str and session["format"] in FORMATS and
         session["complete"] is True and ident(session["session_id"]) and ident(session["environment_id"]),
         "UNSUPPORTED_OR_INCOMPLETE_NORMALIZED_SESSION")
    need(not session["format"].startswith("fictional-") or authorization["custody"] == "CLEARED_SYNTHETIC",
         "FICTIONAL_FORMAT_REQUIRES_SYNTHETIC_CUSTODY")
    discovery = session["discovery"]
    need(keys(discovery, "decision coverage review_id") and ident(discovery["review_id"]) and
         discovery["coverage"] == "CALLER_REVIEWED" and
         discovery["decision"] in ("CREATE_ORIGINAL", "COMPOSE_ORIGINAL"),
         "BOOTSTRAP_ORIGINAL_ROUTE_NOT_ESTABLISHED")
    # Validate the existing authoring contract, not another blueprint format.
    gate = design.validate(dossier)
    need(dossier["decision"] == discovery["decision"], "BOOTSTRAP_DECISION_MISMATCH")
    # Version 1 keyed history by broad target, which is unambiguous only
    # when each target has one obligation. Version 2 binds each requirement
    # to the exact existing obligation ID, allowing independent evidence.
    by_id = version >= 2
    binding = "obligation_id" if by_id else "target"
    dossier_key = "id" if by_id else "target"
    targets = {row[dossier_key] for row in dossier["obligations"]}
    need(len(targets) == len(dossier["obligations"]), "AMBIGUOUS_LEGACY_TARGET")
    excluded = session["excluded"]
    need(type(excluded) is list and len(excluded) <= MAX_ROWS and
         all(type(x) is str and x in {"raw-transcript", "private-preference", "task-answer",
                                     "host-setup", "secret", "third-party-content"} for x in excluded) and
         len(excluded) == len(set(excluded)) and "raw-transcript" in excluded,
         "EXCLUSION_REVIEW_REQUIRED")
    # Chronological requirement IDs, with a single current revision per
    # target. A correction must replace the current revision, not a stale one.
    reqs = session["requirements"]
    need(type(reqs) is list and 0 < len(reqs) <= MAX_ROWS, "INVALID_REQUIREMENT_INVENTORY")
    active, known = {}, {}
    for row in reqs:
        need(keys(row, f"id {binding} supersedes") and ident(row["id"]) and
             row["id"] not in known and type(row[binding]) is str and row[binding] in targets,
             "INVALID_OR_FOREIGN_REQUIREMENT")
        target = row[binding]
        need(row["supersedes"] == active.get(target), "CORRECTION_CHAIN_MISMATCH")
        known[row["id"]] = target
        active[target] = row["id"]
    need(set(active) == targets, "MISSING_CURRENT_REQUIREMENT")
    # Evidence claims are bound to the exact requirement revision. A failed
    # current claim remains a hold even if another observation says PASS.
    observations = session["observations"]
    need(type(observations) is list and 0 < len(observations) <= MAX_ROWS,
         "INVALID_OBSERVATION_INVENTORY")
    observed, oracles = {}, set()
    for row in observations:
        need(keys(row, "id requirement_id oracle_id status") and ident(row["id"]) and
             row["id"] not in known and row["id"] not in observed and
             type(row["requirement_id"]) is str and row["requirement_id"] in known and
             type(row["status"]) is str and row["status"] in STATUSES,
             "INVALID_OR_FOREIGN_OBSERVATION")
        if row["status"] in ("PASS_CLAIMED", "FAIL_CLAIMED"):
            need(ident(row["oracle_id"]) and row["oracle_id"] not in oracles,
                 "MISSING_OR_REUSED_ORACLE")
            oracles.add(row["oracle_id"])
        else:
            need(row["oracle_id"] is None, "UNOBSERVED_ORACLE_CLAIM")
        observed[row["id"]] = row
    need(not oracles & (set(known) | set(observed)), "EVIDENCE_IDENTITY_COLLISION")
    # Version 3 records an explicit repair decision and later passing claim
    # for the SAME requirement revision, without rewriting failed observations.
    recoveries, recovered, verification_ids = {}, set(), set()
    if version == 3:
        rows = session["recoveries"]
        need(type(rows) is list and len(rows) <= MAX_ROWS, "INVALID_RECOVERY_INVENTORY")
        order = {oid: i for i, oid in enumerate(observed)}
        for row in rows:
            need(keys(row, "id requirement_id failure_ids verification_id decision") and
                 ident(row["id"]) and row["id"] not in (set(known) | set(observed) | oracles | set(recoveries)) and
                 type(row["requirement_id"]) is str and row["requirement_id"] in known and
                 row["decision"] == "REPAIR_AND_REVERIFY" and
                 type(row["verification_id"]) is str and row["verification_id"] in observed and
                 row["verification_id"] not in verification_ids,
                 "INVALID_RECOVERY_DECISION")
            req, verify, failures = row["requirement_id"], row["verification_id"], row["failure_ids"]
            need(observed[verify]["requirement_id"] == req and
                 observed[verify]["status"] == "PASS_CLAIMED", "INVALID_RECOVERY_VERIFICATION")
            need(type(failures) is list and 0 < len(failures) <= MAX_ROWS and
                 all(type(oid) is str and oid in observed and oid not in recovered and
                     observed[oid]["requirement_id"] == req and
                     observed[oid]["status"] == "FAIL_CLAIMED" and order[oid] < order[verify]
                     for oid in failures) and len(set(failures)) == len(failures),
                 "INVALID_RECOVERY_FAILURE_MAPPING")
            recoveries[row["id"]] = req
            verification_ids.add(verify)
            recovered.update(failures)
    context_ids = {session["session_id"], session["environment_id"], discovery["review_id"]}
    need(len(context_ids) == 3 and not (context_ids & (set(known) | set(observed) | oracles | set(recoveries))),
         "CONTEXT_IDENTITY_COLLISION")
    current = set(active.values())
    for req in current:
        statuses = {row["status"] for oid, row in observed.items()
                    if row["requirement_id"] == req and oid not in recovered}
        need(statuses == {"PASS_CLAIMED"}, "CURRENT_REQUIREMENT_NOT_SUPPORTED")
    evidence_ids = {e["id"] for e in dossier["evidence"]}
    # Every accepted evidence reference must come from this minimized ledger.
    # Source prose is independently authored, never copied from session rows.
    need(evidence_ids <= set(known) | set(observed) | set(recoveries), "UNBOUND_DESIGN_EVIDENCE")
    evidence_targets = {**known, **{oid: known[row["requirement_id"]]
                                   for oid, row in observed.items()},
                        **{rid: known[req] for rid, req in recoveries.items()}}
    for obligation in dossier["obligations"]:
        refs = set(obligation["evidence_ids"])
        req = active[obligation[dossier_key]]
        need(req in refs, "CURRENT_CORRECTION_NOT_MAPPED")
        need(any(ident in refs and row["requirement_id"] == req and row["status"] == "PASS_CLAIMED"
                 for ident, row in observed.items()), "CURRENT_OBSERVATION_NOT_MAPPED")
        need(not any(evidence_targets[ref] != obligation[dossier_key] for ref in refs),
             "CROSS_TARGET_EVIDENCE_MAPPING")
    need((set(known) | set(observed) | set(recoveries)) <= evidence_ids and
         not gate["unlinked_evidence_ids"], "OMITTED_SESSION_HISTORY")
    return {"status": "NORMALIZED_EVIDENCE_LINKED_REVIEW_REQUIRED",
            "session_schema_version": session["schema_version"],
            "requirement_binding": "OBLIGATION_ID" if by_id else "UNIQUE_TARGET",
            "requirements": len(reqs), "current_requirements": len(current),
            "corrections": len(reqs) - len(current), "observations": len(observed),
            "historical_failures": sum(row["status"] == "FAIL_CLAIMED" for row in observed.values()),
            "recovery_decisions": len(recoveries), "recovered_failure_claims": len(recovered),
            "recovery_verified": False,
            "authorization_verified": False, "semantic_sanitization_verified": False,
            "source_rights_verified": False, "oracle_independence_verified": False,
            "session_success_verified": False, "discovery_verified": False}


def prepare(session, dossier, authorization):
    review = intake(session, dossier, authorization)
    result = design.design_build(dossier)
    result["session_intake"] = review
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("session", "dossier", "authorization"):
        parser.add_argument("--" + name, required=True)
    args = parser.parse_args(argv)
    try:
        inputs = [acceptance.read_json(getattr(args, key))[0]
                  for key in ("session", "dossier", "authorization")]
        result = prepare(*inputs)
    except (OSError, ValueError, TypeError, KeyError, UnicodeError, RecursionError,
            design.builder.BuildHold, design.builder.check_pack.PackHold):
        # Do not echo private inputs, paths, source IDs or exception messages.
        print(json.dumps({"status": "HOLD_SESSION_DESIGN_INTAKE",
                          "session_success_verified": False}), file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
