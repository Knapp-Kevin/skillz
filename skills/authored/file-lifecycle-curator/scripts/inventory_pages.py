"""Bounded initial inventory pages in the existing private lifecycle store.

A page is caller-asserted evidence, not an authenticated provider listing.
This module does not scan, disclose cached rows, index text, or mutate sources.
"""
import sqlite3
import reconcile
import state
import lifecycle_store

TABLES = {"curator_inventory", "curator_inventory_pages", "curator_inventory_rows"}
SCHEMA = (
    "CREATE TABLE curator_inventory (singleton INTEGER PRIMARY KEY CHECK(singleton=1), "
    "scan_id TEXT NOT NULL, next_page INTEGER NOT NULL, sealed INTEGER NOT NULL, "
    "last_time TEXT, seal_receipt TEXT)",
    "CREATE TABLE curator_inventory_pages (ordinal INTEGER PRIMARY KEY, "
    "snapshot_id TEXT NOT NULL UNIQUE, digest TEXT NOT NULL, record_count INTEGER NOT NULL)",
    "CREATE TABLE curator_inventory_rows (record_id TEXT PRIMARY KEY, "
    "ordinal INTEGER NOT NULL, payload TEXT NOT NULL, digest TEXT NOT NULL)",
)
MAX_ROWS = 100000
MAX_PAGES = 10000

def process(store, *, scope, setup_id, scan_id, current_authority,
            ack_private_store=False, commit=False, initialize=False,
            expected_page=None, snapshot=None, final=False, seal_receipt=None):
    for flag in (current_authority, ack_private_store, commit, initialize, final):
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
            for sql in SCHEMA:
                conn.execute(sql)
            conn.execute("INSERT INTO curator_inventory VALUES(1,?,0,0,NULL,NULL)",(scan_id,))
            conn.commit()
            return {"status":"INVENTORY_INITIALIZED","written":True}
        row = conn.execute("SELECT scan_id,next_page,sealed,last_time,seal_receipt "
                           "FROM curator_inventory WHERE singleton=1").fetchone()
        state.refuse(row is not None,"INVENTORY_INTEGRITY_HOLD")
        saved_id, ordinal, sealed, last_time, saved_receipt = row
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
        if initialize:
            return {"status":"ALREADY_INITIALIZED","written":False}
        if snapshot is None:
            # Do not disclose historical IDs or counts on mere collection access.
            return {"status":"SEALED_CALLER_ASSERTED" if sealed else "RESUME_REQUIRED",
                    "written":False}
        digest = state.digest([scan_id,expected_page,snapshot,final,seal_receipt])
        prior = conn.execute("SELECT ordinal,digest FROM curator_inventory_pages "
                             "WHERE snapshot_id=?",(snapshot["snapshot_id"],)).fetchone()
        if prior is not None:
            state.refuse(prior == (expected_page,digest),"PAGE_REPLAY_CONFLICT")
            return {"status":"ALREADY_APPLIED","written":False}
        state.refuse(not sealed,"INVENTORY_SEALED")
        state.refuse(expected_page == ordinal,"PAGE_GENERATION_CONFLICT")
        state.refuse(ordinal < MAX_PAGES and count + len(records) <= MAX_ROWS,
                     "INVENTORY_LIMIT_HOLD")
        if last_time is not None:
            state.refuse(stamp > reconcile.timestamp(last_time),"PAGE_TIME_CONFLICT")
        for rid, item in records.items():
            state.refuse(conn.execute("SELECT 1 FROM curator_inventory_rows WHERE record_id=?",
                                     (rid,)).fetchone() is None,"DUPLICATE_RECORD_HOLD")
            conn.execute("INSERT INTO curator_inventory_rows VALUES(?,?,?,?)",
                         (rid,ordinal,state.canonical(item),state.digest(item)))
        conn.execute("INSERT INTO curator_inventory_pages VALUES(?,?,?,?)",
                     (ordinal,snapshot["snapshot_id"],digest,len(records)))
        cur = conn.execute("UPDATE curator_inventory SET next_page=?,sealed=?,last_time=?,"
                           "seal_receipt=? WHERE singleton=1 AND next_page=?",
                           (ordinal+1,int(final),snapshot["observed_at"],seal_receipt,ordinal))
        state.refuse(cur.rowcount == 1,"PAGE_GENERATION_CONFLICT")
        state.refuse(conn.execute("SELECT next_page,sealed FROM curator_inventory "
                                  "WHERE singleton=1").fetchone() == (ordinal+1,int(final)),
                     "INVENTORY_READBACK_HOLD")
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
