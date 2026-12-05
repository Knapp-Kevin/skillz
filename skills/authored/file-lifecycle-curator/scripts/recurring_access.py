"""Pure first-run schedule and retrieval evidence decisions; no host operations."""
import json
import reconcile

CONFIG = {"scope", "cadence", "timezone", "store_id", "delivery_id",
          "exclusions", "max_files", "max_seconds", "max_cost_units",
          "expires_at", "report_no_change", "derived_writes", "grant_id"}
CANDIDATE = {"record_id", "source_revision", "locator_token", "coverage",
             "summary", "citation_locator", "disclosure_check"}
CHOICES = {"undecided", "one-time", "accept", "declined"}


def _status(status, **data):
    return {"status": status, "scheduler_created": False,
            "source_operations_executed": False, "checkpoint_written": False,
            "evidence": "CALLER_ASSERTED_NOT_HOST_AUTHENTICATED", **data}


def _config(config, scope, now):
    reconcile.check(type(config) is dict and set(config) == CONFIG)
    reconcile.check(config["scope"] == scope)
    reconcile.check(config["cadence"] in ("hourly", "daily", "weekly"))
    for key in ("timezone", "store_id", "delivery_id", "grant_id"):
        reconcile.check(type(config[key]) is str and 0 < len(config[key]) <= 128)
    reconcile.check(type(config["exclusions"]) is list and len(config["exclusions"]) <= 100)
    for value in config["exclusions"]:
        reconcile.token(value)
    for key, ceiling in (("max_files", 500), ("max_seconds", 86400),
                         ("max_cost_units", 1000000)):
        reconcile.check(type(config[key]) is int and 0 <= config[key] <= ceiling)
    reconcile.check(config["max_files"] > 0 and config["max_seconds"] > 0)
    for key in ("report_no_change", "derived_writes"):
        reconcile.check(type(config[key]) is bool)
    return reconcile.timestamp(config["expires_at"]) > now


def _same_config(left, right):
    # Python considers True == 1 and False == 0; exact approval must not.
    try:
        return json.dumps(left, sort_keys=True, allow_nan=False) == json.dumps(
            right, sort_keys=True, allow_nan=False)
    except (TypeError, ValueError, RecursionError):
        return False


def setup_decision(scope, now, *, usable_baseline, choice, scheduler_available,
                   current_authority, config=None, approved_config=None,
                   lookup="unknown", receipt=None):
    """Evaluate a host's reported evidence, not approval or actual job creation."""
    reconcile.check(type(scope) is dict and set(scope) == reconcile.SCOPE)
    for value in scope.values():
        reconcile.token(value)
    now = reconcile.timestamp(now)
    for value in (usable_baseline, scheduler_available, current_authority):
        reconcile.check(type(value) is bool)
    reconcile.check(choice in CHOICES and lookup in ("unknown", "none", "existing"))
    if not current_authority:
        return _status("ACCESS_HOLD")
    if choice in ("one-time", "declined"):
        return _status("ON_DEMAND_ONLY")
    if not usable_baseline:
        return _status("BASELINE_HOLD")
    if choice == "undecided":
        return _status("OFFER_ONE_TIME_OR_RECURRING" if scheduler_available
                       else "ON_DEMAND_SCHEDULER_UNAVAILABLE")
    if not scheduler_available:
        return _status("ON_DEMAND_SCHEDULER_UNAVAILABLE")
    if config is None or not _same_config(approved_config, config):
        return _status("NOT_CONFIGURED_APPROVAL_REQUIRED")
    if not _config(config, scope, now):
        return _status("EXPIRED_GRANT_HOLD")
    if lookup == "unknown":
        return _status("SCHEDULER_LOOKUP_HOLD")
    if lookup == "none":
        if receipt is not None:
            return _status("SCHEDULER_READBACK_HOLD")
        return _status("APPROVED_PROPOSAL_NOT_CONFIGURED")
    # An existing task is never replaced just because readback disagrees.
    if (type(receipt) is not dict or
            set(receipt) != {"scheduler_id", "config", "enabled", "readback_verified"}
            or not _same_config(receipt["config"], config) or receipt["enabled"] is not True
            or receipt["readback_verified"] is not True):
        return _status("SCHEDULER_READBACK_HOLD")
    reconcile.token(receipt["scheduler_id"])
    return _status("MATCHING_SCHEDULER_READBACK_CALLER_ASSERTED",
                   scheduler_id=receipt["scheduler_id"])


def retrieve(current, *, query_id, observed_snapshot_id, index_scope,
             candidate_query_id, current_observation_verified, candidates,
             limit=10):
    """Filter already-ranked candidates by current authorized evidence."""
    scope, _, records = reconcile.validate(current)
    reconcile.token(query_id)
    reconcile.token(candidate_query_id)
    reconcile.check(type(limit) is int and 1 <= limit <= 50)
    reconcile.check(type(current_observation_verified) is bool)
    if (current["viewer_check"] != "current-authorized"
            or index_scope != scope or not current_observation_verified
            or observed_snapshot_id != current["snapshot_id"]
            or candidate_query_id != query_id):
        return _status("RETRIEVAL_ACCESS_OR_BINDING_HOLD", results=[])
    if candidates is None:
        return _status("NOT_AVAILABLE", results=[])
    reconcile.check(type(candidates) is list and len(candidates) <= reconcile.MAX_RECORDS)
    results, seen = [], set()
    for candidate in candidates:
        reconcile.check(type(candidate) is dict and set(candidate) == CANDIDATE)
        rid = reconcile.token(candidate["record_id"])
        reconcile.check(rid not in seen)
        seen.add(rid)
        row = records.get(rid)
        # Filter before inspecting or returning source-derived private fields.
        if (row is None or row["viewer_check"] != "current-authorized"
                or candidate["disclosure_check"] != "current-authorized"
                or row["source_revision"] is None
                or candidate["source_revision"] != row["source_revision"]
                or candidate["locator_token"] != row["locator_token"]):
            continue
        coverage = candidate["coverage"]
        reconcile.check(coverage in reconcile.EXTRACTIONS)
        if coverage == "none":
            continue
        summary, citation = candidate["summary"], candidate["citation_locator"]
        if coverage == "metadata":
            reconcile.check(summary is None and citation is None)
        else:
            reconcile.check(type(summary) is str and 0 < len(summary) <= 2000)
            reconcile.check(type(citation) is str and 0 < len(citation) <= 256)
        if len(results) < limit:
            results.append({"record_id": rid, "source_revision": row["source_revision"],
                            "locator_token": row["locator_token"], "coverage": coverage,
                            "summary": summary, "citation_locator": citation,
                            "freshness": "MATCHED_CURRENT_CALLER_OBSERVATION",
                            "confidence": "NOT_INDEPENDENTLY_ASSESSED"})
    return _status("MATCHES_CALLER_ASSERTED" if results else "NO_CURRENTLY_DISCLOSABLE_RESULT",
                   results=results, search_coverage="BOUNDED_CANDIDATES_NOT_EXHAUSTIVE")
