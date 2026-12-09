"""Bounded initial inventory pages in the existing private lifecycle store.

A page is caller-asserted evidence, not an authenticated provider listing.
This module does not scan, disclose cached rows, index text, or mutate sources.
"""
import json
import sqlite3
import lifecycle
import reconcile
import state
import lifecycle_store

TABLES = {"curator_inventory", "curator_inventory_pages", "curator_inventory_rows"}
SCHEMA = (
    "CREATE TABLE curator_inventory (singleton INTEGER PRIMARY KEY CHECK(singleton=1), "
    "scan_id TEXT NOT NULL, next_page INTEGER NOT NULL, sealed INTEGER NOT NULL, "
    "last_time TEXT, seal_receipt TEXT, continuation_mode TEXT NOT NULL "
    "CHECK(continuation_mode IN ('manual','host-bound')))",
    "CREATE TABLE curator_inventory_pages (ordinal INTEGER PRIMARY KEY, "
    "snapshot_id TEXT NOT NULL UNIQUE, digest TEXT NOT NULL, record_count INTEGER NOT NULL, "
    "observed_at TEXT NOT NULL, next_ref TEXT UNIQUE)",
    "CREATE TABLE curator_inventory_rows (record_id TEXT PRIMARY KEY, "
    "ordinal INTEGER NOT NULL, payload TEXT NOT NULL, digest TEXT NOT NULL)",
    "CREATE INDEX curator_inventory_rows_ordinal ON curator_inventory_rows(ordinal)",
)
MAX_ROWS = 100000
MAX_PAGES = 10000

def unit_key(ordinal):
    return "inventory-page-%06d" % ordinal


def audit(conn, ledger, *, ordinal, sealed, seal_receipt):
    """Internal consistency only, never provider completeness or authenticity."""
    pages = conn.execute("SELECT p.ordinal,p.record_count,COUNT(r.record_id) "
                         "FROM curator_inventory_pages p LEFT JOIN curator_inventory_rows r "
                         "ON r.ordinal=p.ordinal GROUP BY p.ordinal ORDER BY p.ordinal")
    expected = set()
    for number, declared, actual in pages:
        state.refuse(declared == actual, "INVENTORY_INTEGRITY_HOLD")
        if actual:
            expected.add(unit_key(number))
    state.refuse(expected == {k for k in ledger["units"] if k.startswith("inventory-page-")},
                 "INVENTORY_LIFECYCLE_HOLD")
    state.refuse(bool(sealed) == ledger["sealed"] and
                 seal_receipt == ledger["gates"]["inventory"], "INVENTORY_LIFECYCLE_HOLD")
    state.refuse(not conn.execute(
        "SELECT 1 FROM curator_inventory_rows r LEFT JOIN curator_inventory_pages p "
        "ON r.ordinal=p.ordinal WHERE p.ordinal IS NULL LIMIT 1").fetchone(),
        "INVENTORY_INTEGRITY_HOLD")


def process(store, *, scope, setup_id, scan_id, current_authority,
            ack_private_store=False, commit=False, initialize=False,
            expected_page=None, snapshot=None, final=False, seal_receipt=None,
            resume_authorized=False, continuation_mode=None, provider_ref=None,
            next_ref=None, recovery_receipt=None, continuation_verified=False):
    for flag in (current_authority, ack_private_store, commit, initialize, final,
                 resume_authorized, continuation_verified):
        state.refuse(type(flag) is bool)
    if not current_authority:
        return {"status":"ACCESS_HOLD","written":False}
    state.refuse(ack_private_store, "PRIVATE_STORAGE_APPROVAL_REQUIRED")
    for value in (setup_id, scan_id):
        reconcile.token(value)
    state.refuse(type(scope) is dict and set(scope) == reconcile.SCOPE)
    for value in scope.values():
        reconcile.token(value)
    state.refuse(not initialize or (commit and snapshot is None and not final))
    state.refuse(snapshot is None or commit)
    state.refuse(not final or snapshot is not None)
    state.refuse(continuation_mode is None or (initialize and continuation_mode in ("manual","host-bound")),
                 "CONTINUATION_MODE_HOLD")
    for value in (provider_ref,next_ref,recovery_receipt):
        if value is not None:
            reconcile.token(value)
    state.refuse(snapshot is not None or all(v is None for v in (provider_ref,next_ref,recovery_receipt)),
                 "CONTINUATION_BINDING_HOLD")
    if final:
        reconcile.token(seal_receipt)
    else:
        state.refuse(seal_receipt is None)
    if snapshot is not None:
        observed_scope, stamp, records = reconcile.validate(snapshot)
        state.refuse(observed_scope == scope, "CROSS_SCOPE_HOLD")
        state.refuse(snapshot["coverage"] == "partial", "PAGE_NOT_COLLECTION")
        if snapshot["viewer_check"] != "current-authorized" or any(
            row["viewer_check"] != "current-authorized" for row in records.values()
        ):
            return {"status":"ACCESS_HOLD","written":False}
        state.refuse(len(state.canonical(snapshot).encode("utf-8")) <= reconcile.MAX_BYTES,
                     "PAGE_SIZE_HOLD")
        state.refuse(type(expected_page) is int and expected_page >= 0)
        # A nonfinal empty page cannot demonstrate progress.
        state.refuse(records or final, "EMPTY_PAGE_HOLD")
    path = state.private_file_path(store)
    state.refuse(path.exists(), "LIFECYCLE_REQUIRED")
    conn = None
    try:
        conn = state.connect(path, read_only=not commit)
        conn.execute("BEGIN IMMEDIATE" if commit else "BEGIN")
        ledger = lifecycle_store.read(conn)
        state.refuse(ledger["scope"] == scope and ledger["setup_id"] == setup_id,
                     "CROSS_SCOPE_HOLD")
        state.refuse(all(ledger["gates"][k] for k in ("installation","recovery")),
                     "BOOTSTRAP_REQUIRED")
        names = {r[0] for r in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table'")}
        present = names & TABLES
        state.refuse(not present or present == TABLES,"INVENTORY_SCHEMA_HOLD")
        if not present:
            state.refuse(initialize,"INVENTORY_NOT_INITIALIZED")
            state.refuse(not ledger["sealed"] and not any(
                k.startswith("inventory-page-") for k in ledger["units"]), "INVENTORY_LIFECYCLE_HOLD")
            for sql in SCHEMA:
                conn.execute(sql)
            conn.execute("INSERT INTO curator_inventory VALUES(1,?,0,0,NULL,NULL,?)",
                         (scan_id,continuation_mode or "manual"))
            conn.commit()
            return {"status":"INVENTORY_INITIALIZED","written":True}
        row = conn.execute("SELECT scan_id,next_page,sealed,last_time,seal_receipt,continuation_mode "
                           "FROM curator_inventory WHERE singleton=1").fetchone()
        state.refuse(row is not None,"INVENTORY_INTEGRITY_HOLD")
        saved_id, ordinal, sealed, last_time, saved_receipt, mode = row
        state.refuse(mode in ("manual","host-bound") and
                     (continuation_mode is None or continuation_mode == mode),"CONTINUATION_MODE_HOLD")
        state.refuse(saved_id == scan_id,"SCAN_ID_CONFLICT")
        state.refuse(type(ordinal) is int and 0 <= ordinal <= MAX_PAGES
                     and sealed in (0,1) and bool(saved_receipt) == bool(sealed),
                     "INVENTORY_INTEGRITY_HOLD")
        pages, first, last, total = conn.execute(
            "SELECT COUNT(*),MIN(ordinal),MAX(ordinal),COALESCE(SUM(record_count),0) "
            "FROM curator_inventory_pages").fetchone()
        count = conn.execute("SELECT COUNT(*) FROM curator_inventory_rows").fetchone()[0]
        state.refuse(pages == ordinal and total == count and
                     (pages == 0 or (first == 0 and last == pages-1)),
                     "INVENTORY_INTEGRITY_HOLD")
        audit(conn, ledger, ordinal=ordinal, sealed=sealed, seal_receipt=saved_receipt)
        if initialize:
            return {"status":"ALREADY_INITIALIZED","written":False}
        previous_ref = None
        if mode == "host-bound" and ordinal:
            last_page = conn.execute("SELECT next_ref FROM curator_inventory_pages WHERE ordinal=?",
                                     (ordinal-1,)).fetchone()
            state.refuse(last_page is not None and (last_page[0] is None) == bool(sealed),
                         "CONTINUATION_INTEGRITY_HOLD")
            previous_ref = last_page[0]
            if previous_ref is not None:
                reconcile.token(previous_ref)
        if snapshot is None:
            # References are opaque, non-secret host-owned handles, never raw
            # provider cursor strings. Only a trusted private resume may see them.
            out = {"status":"SEALED_CALLER_ASSERTED" if sealed else "RESUME_REQUIRED",
                   "written":False, **({"next_page":ordinal} if resume_authorized else {})}
            if mode == "host-bound" and resume_authorized and continuation_verified and not sealed:
                out["continuation_ref"] = previous_ref
            return out
        if mode == "manual":
            state.refuse(all(v is None for v in (provider_ref,next_ref,recovery_receipt)),
                         "CONTINUATION_MODE_HOLD")
        else:
            state.refuse(continuation_verified,"CONTINUATION_EVIDENCE_HOLD")
            state.refuse((next_ref is None) == final,"CONTINUATION_BINDING_HOLD")
            state.refuse(next_ref is None or next_ref != provider_ref,"CONTINUATION_PROGRESS_HOLD")
        digest = state.digest([scan_id,expected_page,snapshot,final,seal_receipt,
                               mode,provider_ref,next_ref,recovery_receipt])
        prior = conn.execute("SELECT ordinal,digest FROM curator_inventory_pages "
                             "WHERE snapshot_id=?",(snapshot["snapshot_id"],)).fetchone()
        if prior is not None:
            state.refuse(prior == (expected_page,digest),"PAGE_REPLAY_CONFLICT")
            return {"status":"ALREADY_APPLIED","written":False}
        state.refuse(not sealed,"INVENTORY_SEALED")
        state.refuse(expected_page == ordinal,"PAGE_GENERATION_CONFLICT")
        if mode == "host-bound":
            if provider_ref != previous_ref:
                # A host may recover an expired handle ONLY with independent
                # evidence that a replacement covers the exact remaining suffix.
                state.refuse(ordinal > 0 and provider_ref is not None and recovery_receipt is not None,
                             "CONTINUATION_RECOVERY_HOLD")
            else:
                state.refuse(recovery_receipt is None,"CONTINUATION_BINDING_HOLD")
            if next_ref is not None:
                state.refuse(conn.execute("SELECT 1 FROM curator_inventory_pages WHERE next_ref=?",
                                         (next_ref,)).fetchone() is None,"CONTINUATION_PROGRESS_HOLD")
        state.refuse(ordinal < MAX_PAGES and count + len(records) <= MAX_ROWS,
                     "INVENTORY_LIMIT_HOLD")
        if last_time is not None:
            state.refuse(stamp > reconcile.timestamp(last_time),"PAGE_TIME_CONFLICT")
        generation = ledger["generation"]
        def advance(event, key=None, receipt=None):
            nonlocal ledger
            result = lifecycle.advance(ledger, scope=scope, setup_id=setup_id,
                expected_generation=ledger["generation"], current_authority=True,
                event=event, key=key, receipt=receipt)
            ledger = result["ledger"]
        if records:
            advance("add", key=unit_key(ordinal))
        if final:
            advance("seal", receipt=seal_receipt)
        if records:
            placeholders = ",".join("?" for _ in records)
            state.refuse(conn.execute("SELECT 1 FROM curator_inventory_rows WHERE record_id IN (" +
                                      placeholders + ") LIMIT 1",tuple(records)).fetchone() is None,
                         "DUPLICATE_RECORD_HOLD")
            conn.executemany("INSERT INTO curator_inventory_rows VALUES(?,?,?,?)",
                             ((rid,ordinal,state.canonical(item),state.digest(item))
                              for rid,item in records.items()))
        conn.execute("INSERT INTO curator_inventory_pages VALUES(?,?,?,?,?,?)",
                     (ordinal,snapshot["snapshot_id"],digest,len(records),snapshot["observed_at"],next_ref))
        cur = conn.execute("UPDATE curator_inventory SET next_page=?,sealed=?,last_time=?,"
                           "seal_receipt=? WHERE singleton=1 AND next_page=?",
                           (ordinal+1,int(final),snapshot["observed_at"],seal_receipt,ordinal))
        state.refuse(cur.rowcount == 1,"PAGE_GENERATION_CONFLICT")
        state.refuse(conn.execute("SELECT next_page,sealed FROM curator_inventory "
                                  "WHERE singleton=1").fetchone() == (ordinal+1,int(final)),
                     "INVENTORY_READBACK_HOLD")
        if ledger["generation"] != generation:
            lifecycle_store.save_candidate(conn, ledger, generation)
        state.refuse(conn.execute("SELECT COUNT(*) FROM curator_inventory_rows WHERE ordinal=?",
                                  (ordinal,)).fetchone()[0] == len(records),"INVENTORY_READBACK_HOLD")
        state.refuse(conn.execute("SELECT digest,next_ref FROM curator_inventory_pages WHERE ordinal=?",
                                  (ordinal,)).fetchone() == (digest,next_ref),"INVENTORY_READBACK_HOLD")
        if final:
            audit(conn, ledger, ordinal=ordinal+1, sealed=final, seal_receipt=seal_receipt)
            # Verify row checksums at the sealing boundary, streaming not loading the corpus.
            for rid, raw, checksum in conn.execute(
                    "SELECT record_id,payload,digest FROM curator_inventory_rows"):
                try:
                    item = json.loads(raw, object_pairs_hook=reconcile.unique_pairs)
                    state.refuse(item["record_id"] == rid and state.digest(item) == checksum,
                                 "INVENTORY_INTEGRITY_HOLD")
                except (ValueError, TypeError, KeyError, reconcile.Invalid) as exc:
                    raise state.Refused("INVENTORY_INTEGRITY_HOLD") from exc
        conn.commit()
        return {"status":"PAGE_COMMITTED","written":True,
                "coverage":"CALLER_ASSERTED_SEALED" if final else "PARTIAL"}
    except sqlite3.DatabaseError as exc:
        raise state.Refused("INVENTORY_IO_OR_INTEGRITY_HOLD") from exc
    finally:
        if conn is not None:
            if conn.in_transaction:
                conn.rollback()
            conn.close()
