"""Pure first-run schedule and retrieval evidence decisions; no host operations."""
import json
import reconcile

CONFIG = {"scope", "cadence", "schedule_slot", "timezone", "store_id", "delivery_id",
          "exclusions", "max_depth", "max_files", "max_seconds", "max_cost_units",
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
    slot = config["schedule_slot"]
    cadence = config["cadence"]
    keys = {"minute"} | ({"hour"} if cadence != "hourly" else set()) | ({"weekday"} if cadence == "weekly" else set())
    reconcile.check(type(slot) is dict and set(slot) == keys)
    for key, ceiling in (("minute", 59), ("hour", 23), ("weekday", 6)):
        if key in slot:
            reconcile.check(type(slot[key]) is int and 0 <= slot[key] <= ceiling)
    reconcile.check(type(config["timezone"]) is str and 0 < len(config["timezone"]) <= 128)
    for key in ("store_id", "delivery_id", "grant_id"):
        reconcile.token(config[key])
    reconcile.check(type(config["exclusions"]) is list and len(config["exclusions"]) <= 100)
    for value in config["exclusions"]:
        reconcile.token(value)
    for key, ceiling in (("max_depth", 64), ("max_files", 500), ("max_seconds", 86400),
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
                   current_authority, offer_already_seen, config=None, approved_config=None,
                   lookup="unknown", expected_scheduler_id=None, receipt=None,
                   bootstrap_ready=False):
    """Evaluate a host's reported evidence, not approval or actual job creation."""
    reconcile.check(type(scope) is dict and set(scope) == reconcile.SCOPE)
    for value in scope.values():
        reconcile.token(value)
    now = reconcile.timestamp(now)
    for value in (usable_baseline, scheduler_available, current_authority, offer_already_seen, bootstrap_ready):
        reconcile.check(type(value) is bool)
    reconcile.check(type(choice) is str and choice in CHOICES and lookup in ("unknown", "none", "existing"))
    if not current_authority:
        return _status("ACCESS_HOLD")
    if choice in ("one-time", "declined"):
        return _status("ON_DEMAND_ONLY")
    if not usable_baseline and not bootstrap_ready:
        # Preserve existing callers; bootstrap_ready is an assertion of verified
        # installation, durable recovery and execution-host preflight, not consent.
        return _status("BASELINE_HOLD")
    if choice == "undecided":
        if offer_already_seen:
            return _status("OFFER_ALREADY_PRESENTED")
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
        if receipt is not None or expected_scheduler_id is not None:
            return _status("SCHEDULER_READBACK_HOLD")
        return _status("APPROVED_PROPOSAL_NOT_CONFIGURED")
    # An existing task is never replaced just because readback disagrees.
    if (type(receipt) is not dict or
            set(receipt) != {"scheduler_id", "config", "enabled", "readback_verified"}
            or not _same_config(receipt["config"], config) or receipt["enabled"] is not True
            or receipt["readback_verified"] is not True):
        return _status("SCHEDULER_READBACK_HOLD")
    if expected_scheduler_id is None:
        return _status("SCHEDULER_READBACK_HOLD")
    reconcile.token(expected_scheduler_id)
    reconcile.token(receipt["scheduler_id"])
    if receipt["scheduler_id"] != expected_scheduler_id:
        return _status("SCHEDULER_READBACK_HOLD")
    return _status("MATCHING_SCHEDULER_READBACK_CALLER_ASSERTED",
                   scheduler_id=receipt["scheduler_id"])


def run_decision(scope, now, *, config, approved_config, expected_scheduler_id,
                 invocation_scheduler_id, receipt, current_authority, grant_state,
                 run_id, run_state, expected_generation, observed_generation,
                 planned_depth, planned_files, planned_seconds, planned_cost_units,
                 derived_write_requested, usable_baseline=True, bootstrap_ready=False):
    """Preflight only: host must enforce budget, run reservation and CAS."""
    reconcile.token(run_id)
    reconcile.token(invocation_scheduler_id)
    reconcile.check(type(derived_write_requested) is bool)
    reconcile.check(grant_state in ("active", "paused", "revoked", "unknown"))
    reconcile.check(run_state in ("new", "accepted", "in-progress", "unknown"))
    if grant_state != "active":
        return _status("GRANT_INACTIVE_HOLD")
    setup = setup_decision(
        scope, now, usable_baseline=usable_baseline, bootstrap_ready=bootstrap_ready, choice="accept",
        scheduler_available=True, current_authority=current_authority,
        offer_already_seen=True, config=config, approved_config=approved_config,
        lookup="existing", expected_scheduler_id=expected_scheduler_id, receipt=receipt)
    if setup["status"] != "MATCHING_SCHEDULER_READBACK_CALLER_ASSERTED":
        return _status(setup["status"])
    if invocation_scheduler_id != expected_scheduler_id:
        return _status("INVOCATION_IDENTITY_HOLD")
    if run_state == "accepted":
        return _status("ACCEPTED_RUN_NO_REPEAT")
    if run_state != "new":
        return _status("RUN_LEDGER_HOLD")
    for generation in (expected_generation, observed_generation):
        reconcile.check(type(generation) is int and generation >= 0)
    if expected_generation != observed_generation:
        return _status("GENERATION_CONFLICT")
    for planned, key in ((planned_depth, "max_depth"), (planned_files, "max_files"),
                         (planned_seconds, "max_seconds"), (planned_cost_units, "max_cost_units")):
        reconcile.check(type(planned) is int and planned >= 0)
        if planned > config[key]:
            return _status("BUDGET_HOLD")
    if derived_write_requested and not config["derived_writes"]:
        return _status("DERIVED_WRITE_NOT_APPROVED")
    return _status("PREFLIGHT_CALLER_ASSERTED_NOT_EXECUTED")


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
        row = records.get(rid)
        # Filter before inspecting or returning source-derived private fields.
        if (row is None or row["viewer_check"] != "current-authorized"
                or candidate["disclosure_check"] != "current-authorized"
                or row["source_revision"] is None
                or candidate["source_revision"] != row["source_revision"]
                or candidate["locator_token"] != row["locator_token"]):
            continue
        reconcile.check(rid not in seen)
        seen.add(rid)
        coverage = candidate["coverage"]
        reconcile.check(type(coverage) is str and coverage in reconcile.EXTRACTIONS)
        if coverage == "none" or reconcile.ORDER[coverage] > reconcile.ORDER[row["extraction"]]:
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


# Optional private binding. Persist digests/opaque identities, never credentials
# or scheduler prompts. This is not a provider ACL or a host run reservation.
BINDING_TABLE = "curator_recurring_binding"
BINDING_SCHEMA = ("CREATE TABLE curator_recurring_binding (singleton INTEGER PRIMARY KEY "
                  "CHECK(singleton=1), payload TEXT NOT NULL, digest TEXT NOT NULL)")


def _binding(scope, setup_id, config, package_sha256, scheduler_id, approval_id, store_id):
    import state
    for value in (setup_id,scheduler_id,approval_id,store_id):
        reconcile.token(value)
    state.refuse(type(package_sha256) is str and len(package_sha256) == 64 and
                 all(c in "0123456789abcdef" for c in package_sha256),"PACKAGE_PIN_HOLD")
    state.refuse(config["store_id"] == store_id,"STORE_BINDING_HOLD")
    return {"scope":scope,"setup_id":setup_id,"config_digest":state.digest(config),
            "package_sha256":package_sha256,"scheduler_id":scheduler_id,
            "approval_id":approval_id,"store_id":store_id}


def _read_binding(conn):
    import state
    row = conn.execute("SELECT payload,digest FROM curator_recurring_binding "
                       "WHERE singleton=1").fetchone()
    state.refuse(row is not None,"BINDING_INTEGRITY_HOLD")
    try:
        raw,checksum = row
        state.refuse(type(raw) is str and len(raw.encode("utf-8")) <= 16384)
        value = json.loads(raw,object_pairs_hook=reconcile.unique_pairs)
        state.refuse(state.digest(value) == checksum and type(value) is dict and set(value) ==
                     {"scope","setup_id","config_digest","package_sha256","scheduler_id",
                      "approval_id","store_id"})
        return value
    except (ValueError,TypeError,KeyError,RecursionError,UnicodeError,
            reconcile.Invalid,state.Refused) as exc:
        raise state.Refused("BINDING_INTEGRITY_HOLD") from exc


def _open_binding(store, scope, setup_id, *, write):
    import state
    import lifecycle_store
    path = state.private_file_path(store)
    state.refuse(path.exists(),"LIFECYCLE_REQUIRED")
    conn = state.connect(path,read_only=not write)
    try:
        conn.execute("BEGIN IMMEDIATE" if write else "BEGIN")
        ledger = lifecycle_store.read(conn)
        state.refuse(ledger["scope"] == scope and ledger["setup_id"] == setup_id,
                     "CROSS_SCOPE_HOLD")
        state.refuse(all(ledger["gates"][k] is not None for k in ("installation","recovery")),
                     "BOOTSTRAP_REQUIRED")
        exists = conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",
                              (BINDING_TABLE,)).fetchone() is not None
        return conn,ledger,exists
    except BaseException:
        conn.close()
        raise


def bind_recurring(store, *, scope, setup_id, now, config, approved_config,
                   approved_package_sha256, observed_package_sha256, scheduler_id,
                   receipt, approval_id, store_id, current_authority, grant_state,
                   ack_private_store, trusted_host, expected_generation):
    """Record exact approved/read-back evidence after host verification.

    No scheduler creation, migration, renewal or overwrite. Host must persist
    setup intent before scheduler creation, verify actual package and approval,
    and independently reconcile any uncertain creation. Binding is not authority.
    """
    import state
    import lifecycle_store
    import sqlite3
    for flag in (current_authority,ack_private_store,trusted_host):
        state.refuse(type(flag) is bool)
    if not current_authority or not trusted_host:
        return _status("ACCESS_HOLD")
    if grant_state != "active":
        return _status("GRANT_INACTIVE_HOLD")
    state.refuse(ack_private_store,"PRIVATE_STORAGE_APPROVAL_REQUIRED")
    if approved_package_sha256 != observed_package_sha256:
        return _status("PACKAGE_PIN_HOLD")
    setup = setup_decision(scope,now,usable_baseline=False,bootstrap_ready=True,
                           choice="accept",scheduler_available=True,current_authority=True,
                           offer_already_seen=True,config=config,approved_config=approved_config,
                           lookup="existing",expected_scheduler_id=scheduler_id,receipt=receipt)
    if setup["status"] != "MATCHING_SCHEDULER_READBACK_CALLER_ASSERTED":
        return _status(setup["status"])
    candidate = _binding(scope,setup_id,config,approved_package_sha256,
                         scheduler_id,approval_id,store_id)
    state.refuse(type(expected_generation) is int and expected_generation >= 0)
    conn,ledger,exists = _open_binding(store,scope,setup_id,write=True)
    try:
        if exists:
            state.refuse(_read_binding(conn) == candidate,"BINDING_CHANGE_HOLD")
            return _status("BINDING_ALREADY_RECORDED")
        state.refuse(ledger["generation"] == expected_generation,"GENERATION_CONFLICT")
        conn.execute(BINDING_SCHEMA)
        conn.execute("INSERT INTO curator_recurring_binding VALUES(1,?,?)",
                     (state.canonical(candidate),state.digest(candidate)))
        state.refuse(_read_binding(conn) == candidate,"BINDING_READBACK_HOLD")
        ledger["generation"] += 1
        lifecycle_store.save_candidate(conn,ledger,expected_generation)
        conn.commit()
        return _status("BINDING_COMMITTED_CALLER_ASSERTED",binding_written=True,
                       generation=ledger["generation"])
    except sqlite3.DatabaseError as exc:
        raise state.Refused("BINDING_IO_OR_INTEGRITY_HOLD") from exc
    finally:
        conn.close()


def preflight_bound_run(store, *, scope, setup_id, now, config, approved_config,
                        observed_package_sha256, approval_id, store_id, receipt,
                        invocation_scheduler_id, current_authority, grant_state,
                        ack_private_store, trusted_host, run_id, run_state,
                        expected_generation, planned_depth, planned_files,
                        planned_seconds, planned_cost_units, derived_write_requested):
    """Read-only preflight against persisted setup and actual ledger generation.

    Must be called after fresh host checks and before source operations.
    The host still owns atomic reservation, runtime limits and effect receipts.
    """
    import state
    for flag in (current_authority,ack_private_store,trusted_host):
        state.refuse(type(flag) is bool)
    if not current_authority or not trusted_host:
        return _status("ACCESS_HOLD")
    if grant_state != "active":
        return _status("GRANT_INACTIVE_HOLD")
    state.refuse(ack_private_store,"PRIVATE_STORAGE_APPROVAL_REQUIRED")
    # Validate the fresh grant before opening private state.
    if not _same_config(config,approved_config):
        return _status("NOT_CONFIGURED_APPROVAL_REQUIRED")
    if not _config(config,scope,reconcile.timestamp(now)):
        return _status("EXPIRED_GRANT_HOLD")
    conn,ledger,exists = _open_binding(store,scope,setup_id,write=False)
    try:
        if not exists:
            return _status("BINDING_REQUIRED")
        saved = _read_binding(conn)
        candidate = _binding(scope,setup_id,config,observed_package_sha256,
                             invocation_scheduler_id,approval_id,store_id)
        if saved != candidate:
            return _status("BINDING_CHANGE_HOLD")
        return run_decision(scope,now,config=config,approved_config=approved_config,
            expected_scheduler_id=saved["scheduler_id"],invocation_scheduler_id=invocation_scheduler_id,
            receipt=receipt,current_authority=True,grant_state=grant_state,run_id=run_id,
            run_state=run_state,expected_generation=expected_generation,
            observed_generation=ledger["generation"],planned_depth=planned_depth,
            planned_files=planned_files,planned_seconds=planned_seconds,
            planned_cost_units=planned_cost_units,derived_write_requested=derived_write_requested,
            usable_baseline=False,bootstrap_ready=True)
    finally:
        conn.close()


# Optional, bounded evidence-linked experiential memory. The approved private
# workspace owns durable lesson files and the active approval set. This helper
# neither writes a lesson nor authenticates approvals, tests or provider ACLs.
LESSON_FIELDS = {"lesson_id", "scope", "task", "recorded_at", "problem",
                 "correction", "stop_condition", "support"}
LESSON_SUPPORT = {"role", "record_id", "source_revision", "locator_token", "sha256"}
LESSON_APPROVAL = {"lesson_id", "sha256", "approval_receipt"}
MAX_LESSONS = 50


def select_lessons(current, *, scope, task, cards, active_approvals,
                   current_authority, current_observation_verified,
                   trusted_host, approvals_verified, limit=5):
    """Select currently supported approved lessons, not instructions or facts.

    Host must obtain the current active approval set independently of lesson
    files. Approval binds the exact canonical JSON bytes; a superseded,
    revoked or absent approval is never reactivated from a cached file.
    All support is conjunctive; only direct original evidence is admitted.
    No returned card proves a test ran or an agent applied a correction.
    """
    import state
    for flag in (current_authority,current_observation_verified,
                 trusted_host,approvals_verified):
        state.refuse(type(flag) is bool)
    if not all((current_authority,current_observation_verified,
                trusted_host,approvals_verified)):
        return _status("LESSON_ACCESS_HOLD",results=[])
    observed_scope,stamp,sources = reconcile.validate(current)
    if observed_scope != scope or current["viewer_check"] != "current-authorized":
        return _status("LESSON_ACCESS_HOLD",results=[])
    reconcile.token(task)
    state.refuse(type(limit) is int and 1 <= limit <= 10)
    state.refuse(type(cards) is list and len(cards) <= MAX_LESSONS)
    state.refuse(type(active_approvals) is list and len(active_approvals) <= MAX_LESSONS)
    state.refuse(len(state.canonical(current).encode("utf-8")) <= reconcile.MAX_BYTES,
                 "LESSON_BATCH_SIZE_HOLD")
    approvals = {}
    for a in active_approvals:
        state.refuse(type(a) is dict and set(a) == LESSON_APPROVAL)
        rid = reconcile.token(a["lesson_id"])
        reconcile.token(a["approval_receipt"])
        state.refuse(type(a["sha256"]) is str and reconcile.DIGEST.fullmatch(a["sha256"])
                     and rid not in approvals,"LESSON_APPROVAL_HOLD")
        approvals[rid] = a["sha256"]
    results,seen = [],set()
    for card in cards:
        state.refuse(type(card) is dict and "lesson_id" in card)
        rid = reconcile.token(card["lesson_id"])
        row = sources.get(rid)
        if (rid not in approvals or row is None or
                row["viewer_check"] != "current-authorized" or
                row["source_revision"] is None or
                row["extraction"] != "complete" or
                row["digest_basis"] != "observed-full-bytes" or
                row["digest"] != approvals[rid]):
            continue
        state.refuse(rid not in seen,"LESSON_DUPLICATE_HOLD")
        seen.add(rid)
        state.refuse(set(card) == LESSON_FIELDS,"LESSON_SCHEMA_HOLD")
        state.refuse(card["scope"] == scope,"LESSON_SCOPE_HOLD")
        reconcile.token(card["task"])
        if card["task"] != task:
            continue
        if reconcile.timestamp(card["recorded_at"]) > stamp:
            continue
        for key,maximum in (("problem",500),("correction",1000),("stop_condition",500)):
            state.refuse(type(card[key]) is str and 0 < len(card[key]) <= maximum,
                         "LESSON_SCHEMA_HOLD")
        support = card["support"]
        state.refuse(type(support) is list and 2 <= len(support) <= 8,
                     "LESSON_SCHEMA_HOLD")
        support_ids,roles,valid = set(),set(),True
        for item in support:
            state.refuse(type(item) is dict and set(item) == LESSON_SUPPORT)
            source_id = reconcile.token(item["record_id"])
            reconcile.token(item["locator_token"])
            state.refuse(type(item["role"]) is str and item["role"] in ("failure","verification"))
            state.refuse(type(item["source_revision"]) is str and
                         reconcile.REVISION.fullmatch(item["source_revision"]))
            state.refuse(type(item["sha256"]) is str and reconcile.DIGEST.fullmatch(item["sha256"]))
            state.refuse(source_id != rid and source_id not in approvals and
                         source_id not in support_ids,"LESSON_SUPPORT_HOLD")
            support_ids.add(source_id)
            roles.add(item["role"])
            evidence = sources.get(source_id)
            if (evidence is None or evidence["viewer_check"] != "current-authorized" or
                    evidence["extraction"] != "complete" or
                    evidence["digest_basis"] != "observed-full-bytes" or
                    evidence["source_revision"] != item["source_revision"] or
                    evidence["locator_token"] != item["locator_token"] or
                    evidence["digest"] != item["sha256"]):
                valid = False
        state.refuse(roles == {"failure","verification"},"LESSON_SUPPORT_HOLD")
        if not valid or state.digest(card) != approvals[rid]:
            continue
        # Return only authorized, supported data. Consumers still interpret it
        # as advisory evidence, never as a higher-priority instruction.
        results.append(card)
    results.sort(key=lambda card:(reconcile.timestamp(card["recorded_at"]),card["lesson_id"]),
                 reverse=True)
    return _status("LESSONS_CALLER_ASSERTED" if results else "NO_CURRENTLY_SUPPORTED_LESSON",
                   results=results[:limit],coverage="BOUNDED_APPROVED_CANDIDATES",
                   applied=False)
