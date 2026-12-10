#!/usr/bin/env python3
"""Bounded, host-invoked maintenance for File Lifecycle Curator.

No crawler, background service, source mutation, network call, or scheduler.
Python 3.9+ stdlib. All source/access facts are caller assertions.
"""
import argparse
import json
from pathlib import Path
import sqlite3
import sys

import reconcile
import state

ACTIONS = {
    "hourly": ("RECONCILE_CHANGED", "RETRY_HELD"),
    "daily": ("RECONCILE_CHANGED", "REVIEW_STALE_INDEX", "REVIEW_OPEN_HOLDS"),
    "weekly": ("RECONCILE_CHANGED", "AUDIT_UNCHANGED_SAMPLE",
               "CHECK_RECOVERY_READINESS", "REVIEW_RETENTION_AND_ACL"),
}
MAX_ACTIONS = 10


def journal_health(conn, checkpoint, deep=False):
    """Fail closed on broken generation continuity or forged last-run pointer.

    This verifies internal consistency, NOT authenticity against a hostile
    writer who can replace both the database and its checksums.
    """
    generation = checkpoint["generation"]
    # Primary-key uniqueness plus count/min/max proves a contiguous sequence
    # without loading up to 100k receipts on every hourly invocation.
    count, first, last = conn.execute(
        "SELECT COUNT(*), MIN(generation), MAX(generation) FROM accepted_runs"
    ).fetchone()
    if count != generation or first != 1 or last != generation:
        raise state.Refused("HISTORY_INTEGRITY_HOLD")
    row = conn.execute(
        "SELECT run_id, cadence, snapshot_id, payload_digest, report_json "
        "FROM accepted_runs WHERE generation=?", (generation,)).fetchone()
    if row is None or row[0] != checkpoint["last_run_id"] or (
        row[2] != checkpoint["scan"]["snapshot_id"]
    ) or row[1] not in state.CADENCES or not isinstance(row[3], str) or len(row[3]) != 64:
        raise state.Refused("HISTORY_INTEGRITY_HOLD")
    try:
        report = json.loads(row[4], object_pairs_hook=reconcile.unique_pairs)
        if not isinstance(report, dict):
            raise ValueError("invalid report")
    except (ValueError, reconcile.Invalid, TypeError):
        raise state.Refused("HISTORY_INTEGRITY_HOLD")
    if deep:
        # Weekly read-only structural audit, streaming rows without
        # accumulating a second full copy of the accepted run journal.
        # Schema 1 has no authenticated chain; this detects malformed
        # history, not a malicious rewrite with valid replacement checksums.
        for n, run, cadence, snapshot, payload, report_json in conn.execute(
            "SELECT generation, run_id, cadence, snapshot_id, "
            "payload_digest, report_json FROM accepted_runs ORDER BY generation"
        ):
            if cadence not in state.CADENCES or not isinstance(payload, str) or (
                len(payload) != 64 or
                any(ch not in "0123456789abcdef" for ch in payload)
            ):
                raise state.Refused("HISTORY_INTEGRITY_HOLD")
            try:
                reconcile.token(run)
                reconcile.token(snapshot)
                parsed = json.loads(
                    report_json, object_pairs_hook=reconcile.unique_pairs)
                if not isinstance(parsed, dict):
                    raise ValueError("not a report")
            except (reconcile.Invalid, TypeError, ValueError):
                raise state.Refused("HISTORY_INTEGRITY_HOLD")
    return {"generation": generation, "accepted_runs": count,
            "last_run_id": row[0],
            "audit_depth": "full-structural" if deep else "latest-and-continuity"}


def inspect_checkpoint(store, deep=False):
    """Read-only checkpoint inspection, never initializes or repairs a DB."""
    path = state.private_file_path(store)
    if not path.exists():
        return None
    try:
        with state.connect(path, read_only=True) as conn:
            checkpoint = state.read_state(conn)
            if checkpoint is None:
                # A lifecycle-first store may precede the first source scan.
                if conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' "
                                "AND name='curator_lifecycle'").fetchone():
                    import lifecycle_store
                    lifecycle_store.read(conn)
                    return None
                raise state.Refused("STATE_SCHEMA_HOLD")
            receipt = journal_health(conn, checkpoint, deep=deep)
            return checkpoint, receipt
    except sqlite3.DatabaseError as exc:
        raise state.Refused("STATE_IO_OR_INTEGRITY_HOLD") from exc


def maintenance(store, current, run_id, cadence, commit=False,
                expected_generation=None, initialize=False,
                ack_private_store=False):
    if cadence not in ACTIONS:
        raise state.Refused("INVALID_CADENCE")
    reconcile.validate(current)
    # Authorization before even inspecting cached information.
    if current["viewer_check"] != "current-authorized" or any(
        row["viewer_check"] != "current-authorized" for row in current["records"]
    ):
        return {"status": "ACCESS_HOLD", "checkpoint_written": False}
    found = inspect_checkpoint(store, deep=(cadence == 'weekly'))
    previous_generation = found[0]["generation"] if found else 0
    if found is not None and found[0]["scan"]["scope"] != current["scope"]:
        raise state.Refused("CROSS_SCOPE_HOLD")
    if commit and expected_generation != previous_generation:
        raise state.Refused("GENERATION_CONFLICT")
    # state.process provides the existing transactional, revision-aware CAS.
    outcome = state.process(
        store, current, None, run_id, cadence, commit=commit,
        expected_generation=expected_generation,
        initialize=initialize, ack_private_store=ack_private_store)
    status = outcome["status"]
    if status in {"ACCESS_HOLD", "ABSENT_IDENTITY_ACCESS_HOLD"}:
        return {"status": status, "checkpoint_written": False}
    if status in {"ALREADY_APPLIED", "SAME_SNAPSHOT_NO_WORK"}:
        # Daily/weekly audits are useful even when source revision is stable.
        # No duplicate source extraction, checkpoint write, or side effects.
        suggestions = (["NO_DUPLICATE_PROCESSING"] if cadence == "hourly"
                       else list(ACTIONS[cadence]))
        return {"status": status, "checkpoint_written": False,
                "generation": outcome["generation"], "maintenance": suggestions,
                "maintenance_executed": False,
                "source_operations_executed": False,
                "journal_audit_depth": found[1]["audit_depth"] if found else "cold-start"}
    categories = list(ACTIONS[cadence])
    delta = outcome.get("counts", {})
    if delta.get("UNCHANGED_NO_REWORK", 0) and cadence == "weekly":
        categories.append("SAMPLE_PRIOR_EVIDENCE_NOT_SOURCE_VERIFIED")
    if outcome.get("plan_freshness") == "HISTORICAL_NOT_REVALIDATED":
        categories.append("REVALIDATE_HISTORICAL_PLAN")
    return {**outcome,
            "maintenance": categories[:MAX_ACTIONS],
            "maintenance_executed": False,
            "source_operations_executed": False,
            "continuity_verified_before_run": bool(found),
            "prior_generation": previous_generation,
            "journal_audit_depth": found[1]["audit_depth"] if found else "cold-start",
            "maintenance_note": "Recommendations only; no source or index work executed."}


def main(argv=None):
    parser = argparse.ArgumentParser(description="Host-invoked file curation maintenance")
    parser.add_argument("--store", required=True)
    parser.add_argument("--current", required=True)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--cadence", choices=sorted(ACTIONS), required=True)
    parser.add_argument("--commit", action="store_true")
    parser.add_argument("--initialize", action="store_true")
    parser.add_argument("--ack-private-store", action="store_true")
    parser.add_argument("--expected-generation", type=int)
    args = parser.parse_args(argv)
    try:
        current = reconcile.read_snapshot(args.current)
        report = maintenance(
            args.store, current, args.run_id, args.cadence,
            commit=args.commit, expected_generation=args.expected_generation,
            initialize=args.initialize, ack_private_store=args.ack_private_store)
    except (state.Refused, reconcile.Invalid, OSError, ValueError, KeyError, TypeError) as exc:
        report = {"status": getattr(exc, "code", "INVALID_SNAPSHOT"),
                  "checkpoint_written": False}
    print(json.dumps(report, sort_keys=True))
    return 0 if report["status"] not in {
        "ACCESS_HOLD", "ABSENT_IDENTITY_ACCESS_HOLD",
        "GENERATION_CONFLICT", "CROSS_SCOPE_HOLD", "HISTORY_INTEGRITY_HOLD",
        "STATE_INTEGRITY_HOLD", "STATE_SCHEMA_HOLD",
        "STATE_IO_OR_INTEGRITY_HOLD"} and not report["status"].endswith("_HOLD") else 2


if __name__ == "__main__":
    sys.exit(main())
