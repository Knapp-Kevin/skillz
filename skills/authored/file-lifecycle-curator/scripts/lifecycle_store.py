"""Opt-in lifecycle persistence using the existing private SQLite boundary.

No source reads, job creation, or authentication. Host must verify current
authority, approved store, receipts, and enforce reservation for side effects.
Independent lifecycle generation is not the source snapshot generation.
"""
import json
import sqlite3
import reconcile
import state
import lifecycle

SCHEMA = ("CREATE TABLE curator_lifecycle (singleton INTEGER PRIMARY KEY "
          "CHECK(singleton=1), generation INTEGER NOT NULL, payload TEXT NOT NULL, "
          "digest TEXT NOT NULL)")
MAX_BYTES = 4 * 1024 * 1024

def read(conn):
    row = conn.execute("SELECT generation,payload,digest FROM curator_lifecycle "
                       "WHERE singleton=1").fetchone()
    state.refuse(row is not None, "LIFECYCLE_SCHEMA_HOLD")
    generation, raw, checksum = row
    try:
        state.refuse(type(raw) is str and len(raw.encode("utf-8")) <= MAX_BYTES)
        ledger = json.loads(raw, object_pairs_hook=reconcile.unique_pairs)
        lifecycle.validate(ledger)
        state.refuse(ledger["generation"] == generation and
                     state.digest(ledger) == checksum)
    except (ValueError, TypeError, KeyError, RecursionError, UnicodeError,
            reconcile.Invalid, state.Refused) as exc:
        raise state.Refused("LIFECYCLE_INTEGRITY_HOLD") from exc
    return ledger

def save_candidate(conn, ledger, expected_generation):
    """Internal transaction helper; caller owns the transaction and authority."""
    lifecycle.validate(ledger)
    state.refuse(ledger["generation"] > expected_generation, "GENERATION_CONFLICT")
    raw = state.canonical(ledger)
    state.refuse(len(raw.encode("utf-8")) <= MAX_BYTES, "LIFECYCLE_SIZE_HOLD")
    cur = conn.execute("UPDATE curator_lifecycle SET generation=?,payload=?,digest=? "
                       "WHERE singleton=1 AND generation=?",
                       (ledger["generation"],raw,state.digest(ledger),expected_generation))
    state.refuse(cur.rowcount == 1, "GENERATION_CONFLICT")
    state.refuse(read(conn) == ledger, "LIFECYCLE_READBACK_HOLD")


def reported_phase(conn,ledger,names):
    phase = lifecycle.phase(ledger)
    if phase == "MAINTAINING" and "curator_search" in names and conn.execute(
            "SELECT 1 FROM curator_search WHERE status!='current' LIMIT 1").fetchone():
        return "MAINTAINING_PARTIAL"
    return phase


def process(store, *, scope, setup_id, current_authority, ack_private_store=False,
            commit=False, initialize=False, expected_generation=None,
            event=None, key=None, receipt=None, trusted_host=False):
    for flag in (current_authority, ack_private_store, commit, initialize, trusted_host):
        state.refuse(type(flag) is bool)
    if not current_authority:
        return {"status":"ACCESS_HOLD", "written":False}
    state.refuse(ack_private_store, "PRIVATE_STORAGE_APPROVAL_REQUIRED")
    state.refuse(type(scope) is dict and set(scope) == reconcile.SCOPE)
    for value in scope.values():
        reconcile.token(value)
    reconcile.token(setup_id)
    if commit:
        state.refuse(type(expected_generation) is int and expected_generation >= 0,
                     "EXPECTED_GENERATION_REQUIRED")
    state.refuse(not initialize or (commit and expected_generation == 0 and event is None))
    state.refuse(event is None or commit, "COMMIT_REQUIRED")
    path = state.private_file_path(store)
    if not path.exists():
        if not initialize:
            return {"status":"COLD_START", "written":False}
        path = state.private_file_path(store, create=True)
    conn = None
    try:
        conn = state.connect(path, read_only=not commit)
        if commit:
            conn.execute("BEGIN IMMEDIATE")
        else:
            conn.execute("BEGIN")
        names = {r[0] for r in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table'")}
        # Never attach lifecycle data to an unrelated or half-created database.
        from inventory_pages import TABLES as INVENTORY_TABLES
        from search_catalog import TABLE as SEARCH_TABLE
        from recurring_access import BINDING_TABLE
        state.refuse(names <= {"curator_state","accepted_runs","curator_lifecycle",SEARCH_TABLE,BINDING_TABLE} | INVENTORY_TABLES,
                     "LIFECYCLE_SCHEMA_HOLD")
        state.refuse(BINDING_TABLE not in names or "curator_lifecycle" in names,
                     "BINDING_SCHEMA_HOLD")
        present = names & INVENTORY_TABLES
        state.refuse(not present or present == INVENTORY_TABLES, "INVENTORY_SCHEMA_HOLD")
        state.refuse(not present or "curator_lifecycle" in names, "INVENTORY_SCHEMA_HOLD")
        state.refuse(SEARCH_TABLE not in names or present == INVENTORY_TABLES,
                     "INDEX_SCHEMA_HOLD")
        source_tables = {"curator_state","accepted_runs"}
        state.refuse(not names.intersection(source_tables) or source_tables <= names,
                     "LIFECYCLE_SCHEMA_HOLD")
        if source_tables <= names:
            checkpoint = state.read_state(conn)
            if checkpoint is not None:
                state.refuse(checkpoint["scan"]["scope"] == scope, "CROSS_SCOPE_HOLD")
        if "curator_lifecycle" not in names:
            state.refuse(initialize, "LIFECYCLE_SCHEMA_HOLD")
            # A lifecycle-first database also supports the existing state schema.
            for command in state.SQL_SCHEMA:
                conn.execute(command)
            conn.execute(SCHEMA)
            ledger = {"setup_id":setup_id,"scope":scope,"generation":0,
                      "gates":dict.fromkeys(lifecycle.GATES),"units":{},"sealed":False}
            lifecycle.validate(ledger)
            conn.execute("INSERT INTO curator_lifecycle VALUES(1,?,?,?)",
                         (0,state.canonical(ledger),state.digest(ledger)))
        else:
            ledger = read(conn)
            state.refuse(ledger["scope"] == scope and ledger["setup_id"] == setup_id,
                         "CROSS_SCOPE_HOLD")
            if initialize:
                return {"status":"ALREADY_INITIALIZED","written":False}
            if not commit:
                # The phase and ledger can disclose historical work membership.
                # Only a separately authorized private execution boundary can
                # receive them. A Boolean is not a sandbox or provider ACL.
                if not trusted_host:
                    return {"status":"STATE_AVAILABLE","written":False}
                return {"status":"RECOVERED_CALLER_ASSERTED","written":False,
                        "phase":reported_phase(conn,ledger,names),"phase_evidence":"HISTORICAL_CHECKPOINT",
                        "operational_status":"CURRENT_SOURCE_REVALIDATION_REQUIRED","ledger":ledger}
            state.refuse(event is not None, "EVENT_REQUIRED")
            if event == "add" and isinstance(key, str):
                state.refuse(not key.startswith("inventory-page-"), "RESERVED_WORK_UNIT")
            if present and event == "seal":
                raise state.Refused("INVENTORY_SEAL_REQUIRED")
            if SEARCH_TABLE in names:
                if event == "accept" and isinstance(key, str) and key.startswith("inventory-page-"):
                    raise state.Refused("INDEX_PAGE_COMMIT_REQUIRED")
                if event == "gate" and key == "index":
                    from search_catalog import verify_coverage
                    verify_coverage(conn)
                if event == "gate" and key in ("retrieval","cold_walk"):
                    if conn.execute("SELECT 1 FROM curator_inventory_rows LIMIT 1").fetchone():
                        state.refuse(conn.execute(
                            "SELECT 1 FROM curator_search WHERE status='current' LIMIT 1").fetchone(),
                            "NO_SEARCHABLE_COVERAGE_HOLD")
            result = lifecycle.advance(ledger,scope=scope,setup_id=setup_id,
                      expected_generation=expected_generation,current_authority=True,
                      event=event,key=key,receipt=receipt)
            if "ledger" not in result:
                return result
            ledger = result["ledger"]
            save_candidate(conn, ledger, expected_generation)
        state.refuse(read(conn) == ledger, "LIFECYCLE_READBACK_HOLD")
        conn.commit()
        return {"status":"LIFECYCLE_COMMITTED","written":True,
                "generation":ledger["generation"],"phase":reported_phase(conn,ledger,names),
                "operational_status":"CURRENT_SOURCE_REVALIDATION_REQUIRED"}
    except sqlite3.DatabaseError as exc:
        raise state.Refused("LIFECYCLE_IO_OR_INTEGRITY_HOLD") from exc
    finally:
        if conn is not None:
            if conn.in_transaction:
                conn.rollback()
            conn.close()
