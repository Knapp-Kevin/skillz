"""Private bounded lexical catalog over current authorized source evidence.

No source crawler, embedding service, provider ACL authentication or scheduler.
Host supplies fresh observations and grounded derived cards; original files
remain authoritative. Query only the currently authorized candidate set.
"""
import json
import re
import sqlite3
import unicodedata
import reconcile
import state
import lifecycle
import lifecycle_store
import inventory_pages

TABLE = "curator_search"
SCHEMA = ("CREATE TABLE curator_search (record_id TEXT PRIMARY KEY, "
          "ordinal INTEGER NOT NULL, payload TEXT NOT NULL, digest TEXT NOT NULL, "
          "source_payload TEXT NOT NULL, source_digest TEXT NOT NULL, "
          "observed_at TEXT NOT NULL, status TEXT NOT NULL CHECK(status IN ('current','held','excepted')))")
FIELDS = {"record_id", "source_revision", "locator_token", "coverage",
          "title", "keywords", "summary", "citation_locator"}
MAX_PAGE_BYTES = 2 * 1024 * 1024
# Initial inventory page ordinals are nonnegative. Derived post-seal membership
# never changes the historical inventory or its accepted page receipts.
POST_BASELINE_ORDINAL = -1
EXCEPTION_REASONS = {"unsupported-format", "encrypted", "extraction-unavailable"}
EXCEPTION_FIELDS = {"reason", "approval_receipt"}

def validate_card(card, source):
    state.refuse(type(card) is dict and set(card) == FIELDS, "INVALID_CARD")
    for key in ("record_id", "source_revision", "locator_token"):
        state.refuse(card[key] == source[key], "INDEX_SOURCE_DRIFT_HOLD")
    state.refuse(source["source_revision"] is not None, "INDEX_REVISION_HOLD")
    coverage = card["coverage"]
    state.refuse(type(coverage) is str and coverage in ("metadata", "excerpt", "complete"))
    state.refuse(reconcile.ORDER[coverage] <= reconcile.ORDER[source["extraction"]],
                 "INDEX_COVERAGE_HOLD")
    state.refuse(type(card["title"]) is str and 0 < len(card["title"]) <= 512)
    keywords = card["keywords"]
    state.refuse(type(keywords) is list and len(keywords) <= 32)
    state.refuse(all(type(k) is str and 0 < len(k) <= 80 for k in keywords))
    if coverage == "metadata":
        state.refuse(card["summary"] is None and card["citation_locator"] is None)
    else:
        state.refuse(type(card["summary"]) is str and 0 < len(card["summary"]) <= 2000)
        state.refuse(type(card["citation_locator"]) is str and
                     0 < len(card["citation_locator"]) <= 256)
    return card

def decode(raw, checksum):
    try:
        state.refuse(type(raw) is str and len(raw.encode("utf-8")) <= 65536)
        value = json.loads(raw, object_pairs_hook=reconcile.unique_pairs)
        state.refuse(state.digest(value) == checksum)
        return value
    except (ValueError, TypeError, KeyError, UnicodeError, RecursionError,
            reconcile.Invalid, state.Refused) as exc:
        raise state.Refused("INDEX_INTEGRITY_HOLD") from exc

def same_source(old, current):
    return (all(old[k] == current[k] for k in
                ("record_id","source_revision","locator_token")) and
            not (old["digest_basis"] == current["digest_basis"] == "observed-full-bytes"
                 and old["digest"] != current["digest"]))


def verify_initial_binding(old, source, inventory_time, observation_time, *, exception=False):
    """Accept newer evidence for the same stable ID, not a new denominator."""
    stamp = reconcile.timestamp(observation_time)
    previous = reconcile.timestamp(inventory_time)
    state.refuse(old["record_id"] == source["record_id"] and
                 source["viewer_check"] == "current-authorized",
                 "INDEX_MEMBERSHIP_HOLD")
    state.refuse(stamp >= previous,"STALE_OBSERVATION_HOLD")
    state.refuse(exception or reconcile.ORDER[source["extraction"]] >= reconcile.ORDER[old["extraction"]],
                 "INDEX_COVERAGE_HOLD")
    conflict = (old["source_revision"] == source["source_revision"] and
                old["digest_basis"] == source["digest_basis"] == "observed-full-bytes" and
                old["digest"] != source["digest"])
    state.refuse(not conflict,"INDEX_SOURCE_DRIFT_HOLD")
    if not same_source(old,source):
        state.refuse(stamp > previous,"INDEX_SOURCE_DRIFT_HOLD")


def validate_exception(value):
    state.refuse(type(value) is dict and set(value) == EXCEPTION_FIELDS,
                 "INDEX_EXCEPTION_INTEGRITY_HOLD")
    state.refuse(type(value["reason"]) is str and value["reason"] in EXCEPTION_REASONS,
                 "INDEX_EXCEPTION_INTEGRITY_HOLD")
    reconcile.token(value["approval_receipt"])
    return value


def opened(store, scope, setup_id, *, write):
    path = state.private_file_path(store)
    state.refuse(path.exists(), "LIFECYCLE_REQUIRED")
    conn = state.connect(path, read_only=not write)
    try:
        conn.execute("BEGIN IMMEDIATE" if write else "BEGIN")
        ledger = lifecycle_store.read(conn)
        state.refuse(ledger["scope"] == scope and ledger["setup_id"] == setup_id,
                     "CROSS_SCOPE_HOLD")
        state.refuse(all(ledger["gates"][k] for k in ("installation","recovery")),
                     "BOOTSTRAP_REQUIRED")
        names = {r[0] for r in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table'")}
        state.refuse(inventory_pages.TABLES <= names, "INVENTORY_REQUIRED")
        return conn, ledger, names
    except BaseException:
        conn.close()
        raise

def initialize(store, *, scope, setup_id, current_authority, ack_private_store):
    state.refuse(type(current_authority) is bool and type(ack_private_store) is bool)
    if not current_authority:
        return {"status":"ACCESS_HOLD","written":False}
    state.refuse(ack_private_store,"PRIVATE_STORAGE_APPROVAL_REQUIRED")
    conn, ledger, names = opened(store,scope,setup_id,write=True)
    try:
        if TABLE in names:
            return {"status":"ALREADY_INITIALIZED","written":False}
        state.refuse(not ledger["gates"]["index"] and not any(
            k.startswith("inventory-page-") and v["status"] == "accepted"
            for k,v in ledger["units"].items()), "INDEX_MODE_CHANGE_HOLD")
        conn.execute(SCHEMA)
        conn.execute("CREATE INDEX curator_search_ordinal ON curator_search(ordinal)")
        conn.commit()
        return {"status":"INDEX_INITIALIZED","written":True}
    finally:
        conn.close()

def write_page(store, *, scope, setup_id, current, cards, ordinal, receipt,
               expected_generation, current_authority, ack_private_store,
               current_observation_verified, allow_partial=False):
    for flag in (current_authority,ack_private_store,current_observation_verified,allow_partial):
        state.refuse(type(flag) is bool)
    if not current_authority or not current_observation_verified:
        return {"status":"ACCESS_HOLD","written":False}
    state.refuse(ack_private_store,"PRIVATE_STORAGE_APPROVAL_REQUIRED")
    observed_scope, _, sources = reconcile.validate(current)
    state.refuse(scope == observed_scope,"CROSS_SCOPE_HOLD")
    if current["viewer_check"] != "current-authorized" or any(
        r["viewer_check"] != "current-authorized" for r in sources.values()):
        return {"status":"ACCESS_HOLD","written":False}
    state.refuse(type(ordinal) is int and 0 <= ordinal < inventory_pages.MAX_PAGES)
    reconcile.token(receipt)
    state.refuse(type(expected_generation) is int and expected_generation >= 0)
    state.refuse(type(cards) is list and 0 < len(cards) <= reconcile.MAX_RECORDS)
    indexed = {}
    for card in cards:
        state.refuse(type(card) is dict and "record_id" in card)
        rid = reconcile.token(card["record_id"])
        state.refuse(rid in sources and rid not in indexed,"INDEX_MEMBERSHIP_HOLD")
        indexed[rid] = validate_card(card,sources[rid])
    state.refuse(len(state.canonical(cards).encode("utf-8")) <= MAX_PAGE_BYTES,
                 "INDEX_BATCH_SIZE_HOLD")
    conn, ledger, names = opened(store,scope,setup_id,write=True)
    try:
        state.refuse(TABLE in names,"INDEX_NOT_INITIALIZED")
        key = inventory_pages.unit_key(ordinal)
        state.refuse(key in ledger["units"],"INDEX_MEMBERSHIP_HOLD")
        # Do not decode inaccessible peers in a partial page. A corrupt
        # or denied unrelated row must not block an authorized independent unit.
        placeholders = ",".join("?" for _ in indexed)
        stored = {}
        for rid,raw,checksum in conn.execute(
            "SELECT record_id,payload,digest FROM curator_inventory_rows "
            "WHERE ordinal=? AND record_id IN (" + placeholders + ")",
            (ordinal,*indexed)):
            stored[rid] = decode(raw,checksum)
        state.refuse(set(indexed) == set(sources) == set(stored),
                     "INDEX_MEMBERSHIP_HOLD")
        if not allow_partial:
            total = conn.execute("SELECT COUNT(*) FROM curator_inventory_rows WHERE ordinal=?",
                                 (ordinal,)).fetchone()[0]
            state.refuse(total == len(indexed),"INDEX_MEMBERSHIP_HOLD")
        page_time = conn.execute("SELECT observed_at FROM curator_inventory_pages WHERE ordinal=?",
                                 (ordinal,)).fetchone()
        state.refuse(page_time is not None,"INDEX_MEMBERSHIP_HOLD")
        for rid in indexed:
            verify_initial_binding(stored[rid],sources[rid],page_time[0],current["observed_at"])
        row = ledger["units"][key]
        # Existing accepted cards may be reused only when exact stored evidence
        # matches. Read only IDs whose access was freshly checked above.
        existing = {}
        replacements = set()
        for rid,raw,checksum,source_raw,source_checksum,observed_at,status in authorized_rows(conn,indexed,with_state=True):
            state.refuse(status in ("current","excepted"), "INDEX_REFRESH_REQUIRED")
            old_card,old_source = decode(raw,checksum),decode(source_raw,source_checksum)
            if status == "excepted":
                validate_exception(old_card)
            else:
                validate_card(old_card,old_source)
            existing[rid] = (old_card,old_source)
            verify_initial_binding(old_source,sources[rid],observed_at,current["observed_at"])
            if old_card != indexed[rid] or old_source != sources[rid]:
                state.refuse(ledger["gates"]["index"] is None and
                             reconcile.timestamp(current["observed_at"]) > reconcile.timestamp(observed_at),
                             "INDEX_REPLAY_CONFLICT")
                replacements.add(rid)
        missing = set(indexed) - set(existing)
        if row["status"] == "accepted" and not replacements:
            state.refuse(not missing and (allow_partial or row["receipt"] == receipt),
                         "INDEX_REPLAY_CONFLICT")
            return {"status":"ALREADY_APPLIED","written":False}
        state.refuse(row["status"] == "pending" or
                     (row["status"] == "accepted" and replacements and not missing
                      and receipt != row["receipt"]),"INDEX_UNIT_HOLD")
        state.refuse(ledger["generation"] == expected_generation,"GENERATION_CONFLICT")
        if missing:
            conn.executemany("INSERT INTO curator_search VALUES(?,?,?,?,?,?,?,?)",
                             ((rid,ordinal,state.canonical(indexed[rid]),state.digest(indexed[rid]),
                               state.canonical(sources[rid]),state.digest(sources[rid]),
                               current["observed_at"],"current")
                              for rid in sorted(missing)))
        if replacements:
            conn.executemany("UPDATE curator_search SET payload=?,digest=?,source_payload=?,"
                             "source_digest=?,observed_at=?,status='current' WHERE record_id=? AND ordinal=?",
                             ((state.canonical(indexed[rid]),state.digest(indexed[rid]),
                               state.canonical(sources[rid]),state.digest(sources[rid]),
                               current["observed_at"],rid,ordinal) for rid in sorted(replacements)))
        readback = authorized_rows(conn,indexed)
        for rid,raw,checksum,source_raw,source_checksum in readback:
            state.refuse(decode(raw,checksum) == indexed[rid] and
                         decode(source_raw,source_checksum) == sources[rid],"INDEX_READBACK_HOLD")
        state.refuse(len(readback) == len(indexed),"INDEX_READBACK_HOLD")
        return finish_initial_page(conn,ledger,ordinal,receipt,expected_generation,
                                   allow_partial=allow_partial,changed=bool(missing or replacements))
    except sqlite3.DatabaseError as exc:
        raise state.Refused("INDEX_IO_OR_INTEGRITY_HOLD") from exc
    finally:
        conn.close()

def finish_initial_page(conn, ledger, ordinal, receipt, expected_generation, *, allow_partial, changed):
    """Commit one page/subset, with exceptions never counted as searchable."""
    key = inventory_pages.unit_key(ordinal)
    row = ledger["units"][key]
    incomplete = conn.execute(
        "SELECT 1 FROM curator_inventory_rows r LEFT JOIN curator_search s "
        "ON r.record_id=s.record_id AND r.ordinal=s.ordinal "
        "WHERE r.ordinal=? AND (s.record_id IS NULL OR s.status NOT IN ('current','excepted')) LIMIT 1",
        (ordinal,)).fetchone()
    if incomplete:
        state.refuse(allow_partial and row["status"] == "pending","INDEX_COVERAGE_HOLD")
        if not changed:
            return {"status":"ALREADY_APPLIED","written":False}
        ledger["generation"] += 1
        lifecycle_store.save_candidate(conn,ledger,expected_generation)
        conn.commit()
        return {"status":"INDEX_SUBSET_COMMITTED","written":True,
                "generation":ledger["generation"],"coverage":"PARTIAL"}
    if row["status"] == "accepted":
        state.refuse(receipt != row["receipt"],"INDEX_UNIT_HOLD")
        ledger["units"][key]["receipt"] = receipt
        ledger["generation"] += 1
        candidate = ledger
    else:
        result = lifecycle.advance(ledger,scope=ledger["scope"],setup_id=ledger["setup_id"],
            expected_generation=expected_generation,current_authority=True,
            event="accept",key=key,receipt=receipt)
        candidate = result["ledger"]
    excepted = conn.execute("SELECT 1 FROM curator_search WHERE ordinal=? AND status='excepted' LIMIT 1",
                            (ordinal,)).fetchone() is not None
    lifecycle_store.save_candidate(conn,candidate,expected_generation)
    conn.commit()
    return {"status":"INDEX_PAGE_COMMITTED","written":True,
            "generation":candidate["generation"],
            "coverage":"ADJUDICATED_PARTIAL" if excepted else "INDEXED_PAGE"}


def adjudicate_initial_exception(store, *, scope, setup_id, current, ordinal, reason,
                                approval_receipt, receipt, expected_generation,
                                current_authority, ack_private_store,
                                current_observation_verified, trusted_host, exception_approved):
    """Settle one authorized initial identity as non-searchable; no ACL bypass.

    The host verifies a specific terminal extraction outcome and explicit
    scope-appropriate exception approval. Denied/unverified access is not an
    approved extraction exception. No raw document content is stored here.
    """
    for flag in (current_authority,ack_private_store,current_observation_verified,
                 trusted_host,exception_approved):
        state.refuse(type(flag) is bool)
    if not current_authority or not current_observation_verified or not trusted_host:
        return {"status":"ACCESS_HOLD","written":False}
    if not exception_approved:
        return {"status":"EXCEPTION_APPROVAL_REQUIRED","written":False}
    state.refuse(ack_private_store,"PRIVATE_STORAGE_APPROVAL_REQUIRED")
    value = validate_exception({"reason":reason,"approval_receipt":approval_receipt})
    reconcile.token(receipt)
    observed_scope,stamp,sources = reconcile.validate(current)
    state.refuse(scope == observed_scope and len(sources) == 1,"INDEX_MEMBERSHIP_HOLD")
    rid,source = next(iter(sources.items()))
    if current["viewer_check"] != "current-authorized" or source["viewer_check"] != "current-authorized":
        return {"status":"ACCESS_HOLD","written":False}
    state.refuse(source["extraction"] in ("none","metadata"),"EXCEPTION_EVIDENCE_HOLD")
    state.refuse(type(ordinal) is int and 0 <= ordinal < inventory_pages.MAX_PAGES)
    state.refuse(type(expected_generation) is int and expected_generation >= 0)
    conn,ledger,names = opened(store,scope,setup_id,write=True)
    try:
        state.refuse(TABLE in names and ledger["gates"]["index"] is None,"INDEX_GATE_CLOSED")
        key = inventory_pages.unit_key(ordinal)
        state.refuse(key in ledger["units"],"INDEX_MEMBERSHIP_HOLD")
        old = conn.execute("SELECT r.payload,r.digest,p.observed_at FROM curator_inventory_rows r "
                           "JOIN curator_inventory_pages p ON r.ordinal=p.ordinal "
                           "WHERE r.record_id=? AND r.ordinal=?",(rid,ordinal)).fetchone()
        state.refuse(old is not None,"INDEX_MEMBERSHIP_HOLD")
        verify_initial_binding(decode(old[0],old[1]),source,old[2],current["observed_at"],exception=True)
        prior = conn.execute("SELECT ordinal,payload,digest,source_payload,source_digest,observed_at,status "
                             "FROM curator_search WHERE record_id=?",(rid,)).fetchone()
        expected = (ordinal,state.canonical(value),state.digest(value),
                    state.canonical(source),state.digest(source),current["observed_at"],"excepted")
        row = ledger["units"][key]
        if prior == expected:
            return {"status":"ALREADY_APPLIED","written":False}
        if prior is not None:
            state.refuse(prior[0] == ordinal,"INDEX_MEMBERSHIP_HOLD")
            old_value,old_source = decode(prior[1],prior[2]),decode(prior[3],prior[4])
            if prior[6] == "excepted":
                validate_exception(old_value)
            else:
                validate_card(old_value,old_source)
            verify_initial_binding(old_source,source,prior[5],current["observed_at"],exception=True)
            state.refuse(stamp > reconcile.timestamp(prior[5]),"OBSERVATION_CONFLICT_HOLD")
        state.refuse(row["status"] == "pending" or
                     (row["status"] == "accepted" and prior is not None and receipt != row["receipt"]),
                     "INDEX_UNIT_HOLD")
        state.refuse(ledger["generation"] == expected_generation,"GENERATION_CONFLICT")
        if prior is None:
            conn.execute("INSERT INTO curator_search VALUES(?,?,?,?,?,?,?,?)",(rid,*expected))
        else:
            conn.execute("UPDATE curator_search SET ordinal=?,payload=?,digest=?,source_payload=?,"
                         "source_digest=?,observed_at=?,status=? WHERE record_id=?",(*expected,rid))
        check = conn.execute("SELECT ordinal,payload,digest,source_payload,source_digest,observed_at,status "
                             "FROM curator_search WHERE record_id=?",(rid,)).fetchone()
        state.refuse(check == expected,"INDEX_READBACK_HOLD")
        return finish_initial_page(conn,ledger,ordinal,receipt,expected_generation,
                                   allow_partial=True,changed=True)
    except sqlite3.DatabaseError as exc:
        raise state.Refused("INDEX_IO_OR_INTEGRITY_HOLD") from exc
    finally:
        conn.close()


def verify_coverage(conn):
    """Internal index gate: complete disposition, not complete extraction."""
    state.refuse(not conn.execute(
        "SELECT 1 FROM curator_inventory_rows r LEFT JOIN curator_search s "
        "ON r.record_id=s.record_id AND r.ordinal=s.ordinal "
        "WHERE s.record_id IS NULL OR s.status NOT IN ('current','excepted') LIMIT 1").fetchone(),"INDEX_COVERAGE_HOLD")
    state.refuse(not conn.execute(
        "SELECT 1 FROM curator_search s LEFT JOIN curator_inventory_rows r "
        "ON r.record_id=s.record_id AND r.ordinal=s.ordinal "
        "WHERE r.record_id IS NULL LIMIT 1").fetchone(),"INDEX_COVERAGE_HOLD")
    for rid,raw,checksum,source_raw,source_checksum,read_raw,read_checksum,inventory_time,observation_time,status in conn.execute(
        "SELECT s.record_id,s.payload,s.digest,r.payload,r.digest,s.source_payload,s.source_digest,"
        "p.observed_at,s.observed_at,s.status FROM curator_search s "
        "JOIN curator_inventory_rows r ON r.record_id=s.record_id "
        "JOIN curator_inventory_pages p ON r.ordinal=p.ordinal"):
        card = decode(raw,checksum)
        source = decode(source_raw,source_checksum)
        observed = decode(read_raw,read_checksum)
        state.refuse(source["record_id"] == observed["record_id"] == rid,"INDEX_INTEGRITY_HOLD")
        verify_initial_binding(source,observed,inventory_time,observation_time,exception=status == "excepted")
        if status == "excepted":
            validate_exception(card)
        else:
            validate_card(card,observed)

def authorized_rows(conn, ids, *, with_state=False):
    """One bounded, parameterized read; never fetch unauthorized IDs."""
    state.refuse(len(ids) <= reconcile.MAX_RECORDS)
    if not ids:
        return []
    placeholders = ",".join("?" for _ in ids)
    return conn.execute(
        "SELECT record_id,payload,digest,source_payload,source_digest" +
        (",observed_at,status" if with_state else "") +
        " FROM curator_search WHERE record_id IN (" + placeholders + ")", tuple(ids)
    ).fetchall()


def terms(text):
    return set(re.findall(r"[^\W_]+",unicodedata.normalize("NFKC",text).casefold()))

def search(store, *, scope, setup_id, current, query, query_id,
           candidate_query_id, observed_snapshot_id, current_authority,
           ack_private_store,current_observation_verified, limit=10):
    """Rank only currently authorized rows. No raw candidates or hidden counts."""
    for flag in (current_authority,ack_private_store,current_observation_verified):
        state.refuse(type(flag) is bool)
    if not current_authority or not current_observation_verified:
        return {"status":"ACCESS_HOLD","results":[]}
    state.refuse(ack_private_store,"PRIVATE_STORAGE_APPROVAL_REQUIRED")
    observed_scope,_,sources = reconcile.validate(current)
    if (scope != observed_scope or current["viewer_check"] != "current-authorized"
            or current["snapshot_id"] != observed_snapshot_id or query_id != candidate_query_id):
        return {"status":"ACCESS_HOLD","results":[]}
    reconcile.token(query_id)
    state.refuse(type(query) is str and 0 < len(query) <= 512)
    state.refuse(type(limit) is int and 1 <= limit <= 50)
    wanted = terms(query)
    state.refuse(wanted and len(wanted) <= 64,"INVALID_QUERY")
    conn,ledger,names = opened(store,scope,setup_id,write=False)
    try:
        if TABLE not in names:
            return {"status":"NOT_AVAILABLE","results":[]}
        ranked = rank_authorized(conn, sources, wanted, current["observed_at"])
        return {"status":"MATCHES_CALLER_ASSERTED" if ranked else "NO_CURRENTLY_DISCLOSABLE_RESULT",
                "results":[row[2] for row in ranked[:limit]],
                "search_coverage":"CURRENT_AUTHORIZED_BATCH_NOT_EXHAUSTIVE",
                "ranking":"LEXICAL_TITLE_KEYWORD_SUMMARY"}
    finally:
        conn.close()


def rank_authorized(conn, sources, wanted, observed_at):
    """Rank only fresh authorized candidates; private cache is not authority."""
    eligible = {rid:source for rid,source in sources.items()
                if source["viewer_check"] == "current-authorized"
                and source["source_revision"] is not None}
    ranked = []
    for rid,raw,checksum,source_raw,source_checksum,stamp,status in authorized_rows(conn, eligible, with_state=True):
        if status != "current" or reconcile.timestamp(observed_at) < reconcile.timestamp(stamp):
            continue
        source = eligible[rid]
        card = decode(raw,checksum)
        observed = decode(source_raw,source_checksum)
        if not same_source(observed,source):
            continue
        if any(card[k] != source[k] for k in ("record_id","source_revision","locator_token")):
            continue
        if reconcile.ORDER.get(card["coverage"],99) > reconcile.ORDER[source["extraction"]]:
            continue
        validate_card(card,source)
        score = (3*len(wanted & terms(card["title"])) +
                 2*len(wanted & terms(" ".join(card["keywords"]))) +
                 len(wanted & terms(card["summary"] or "")))
        if score:
            ranked.append((score,rid,card))
    ranked.sort(key=lambda row:(-row[0],row[1]))
    return ranked


def discover_and_search(store, *, scope, setup_id, query, query_id, authorize,
                        current_authority, ack_private_store, trusted_host,
                        limit=10, max_batches=20):
    """Host-only adapter: no candidate IDs, stale content, or counts returned.

    The trusted callback receives opaque stored IDs, not private cards. It must
    obtain fresh per-item access, revision, locator and extraction evidence
    from the approved provider, bound to this query. It may omit denied IDs.
    It must not log, disclose, mutate or infer permission from these IDs.
    This is a Python trust boundary, not an ACL enforcement mechanism.
    """
    for flag in (current_authority,ack_private_store,trusted_host):
        state.refuse(type(flag) is bool)
    if not current_authority or not trusted_host:
        return {"status":"ACCESS_HOLD","results":[]}
    state.refuse(ack_private_store,"PRIVATE_STORAGE_APPROVAL_REQUIRED")
    state.refuse(callable(authorize),"HOST_AUTHORIZATION_REQUIRED")
    reconcile.token(query_id)
    state.refuse(type(query) is str and 0 < len(query) <= 512)
    state.refuse(type(limit) is int and 1 <= limit <= 50)
    state.refuse(type(max_batches) is int and 1 <= max_batches <= 200)
    wanted = terms(query)
    state.refuse(wanted and len(wanted) <= 64,"INVALID_QUERY")
    conn,ledger,names = opened(store,scope,setup_id,write=False)
    try:
        if TABLE not in names:
            return {"status":"NOT_AVAILABLE","results":[]}
        best = []
        after = ""
        for _ in range(max_batches):
            ids = [row[0] for row in conn.execute(
                "SELECT record_id FROM curator_search WHERE record_id>? "
                "ORDER BY record_id LIMIT ?",(after,reconcile.MAX_RECORDS))]
            if not ids:
                break
            for rid in ids:
                reconcile.token(rid)
            # Never use cached text to rank or prefilter these candidates.
            # The host must reauthorize before any payload is read.
            try:
                observation = authorize(tuple(ids),query_id)
            except Exception:
                return {"status":"HOST_AUTHORIZATION_HOLD","results":[]}
            if (type(observation) is not dict or
                    set(observation) != {"query_id","snapshot","current_observation_verified"} or
                    observation["query_id"] != query_id or
                    observation["current_observation_verified"] is not True):
                return {"status":"HOST_AUTHORIZATION_HOLD","results":[]}
            try:
                current = observation["snapshot"]
                observed_scope,_,sources = reconcile.validate(current)
                if (observed_scope != scope or current["viewer_check"] != "current-authorized"
                        or not set(sources) <= set(ids)):
                    return {"status":"HOST_AUTHORIZATION_HOLD","results":[]}
            except (reconcile.Invalid,TypeError,KeyError,ValueError):
                return {"status":"HOST_AUTHORIZATION_HOLD","results":[]}
            best = sorted(best + rank_authorized(conn,sources,wanted,current["observed_at"]),
                          key=lambda row:(-row[0],row[1]))[:limit]
            after = ids[-1]
            if len(ids) < reconcile.MAX_RECORDS:
                break
        # No stored-candidate counts or raw IDs escape the trusted boundary.
        # The budget flag concerns the search operation, not collection completeness.
        # Avoid exposing whether an undisclosed batch remains.
        return {"status":"MATCHES_CALLER_ASSERTED" if best else "NO_CURRENTLY_DISCLOSABLE_RESULT",
                "results":[row[2] for row in best],
                "search_coverage":"BOUNDED_CURRENT_AUTHORIZED_INDEX_NOT_SOURCE_EXHAUSTIVE",
                "ranking":"LEXICAL_TITLE_KEYWORD_SUMMARY"}
    finally:
        conn.close()


def refresh_existing(store, *, scope, setup_id, current, cards,
                     expected_generation, current_authority, ack_private_store,
                     current_observation_verified, trusted_host):
    """Reconcile observed catalog identities; no source or baseline mutation.

    Only the trusted private host may consume the status. An omitted item is
    not deleted or held. A verified denied/unknown observation can hold an
    existing derived card without reading its private payload. The historical
    initial inventory/gates remain historical, not current coverage evidence.
    Newly authorized identities enter the same bounded catalog after the initial
    index gate. Without a grounded card they remain held, with no searchable text.
    """
    for flag in (current_authority,ack_private_store,current_observation_verified,trusted_host):
        state.refuse(type(flag) is bool)
    if not current_authority or not current_observation_verified or not trusted_host:
        return {"status":"ACCESS_HOLD","written":False}
    state.refuse(ack_private_store,"PRIVATE_STORAGE_APPROVAL_REQUIRED")
    observed_scope,stamp,sources = reconcile.validate(current)
    state.refuse(scope == observed_scope,"CROSS_SCOPE_HOLD")
    if current["viewer_check"] != "current-authorized":
        return {"status":"ACCESS_HOLD","written":False}
    state.refuse(type(expected_generation) is int and expected_generation >= 0)
    state.refuse(type(cards) is list and len(cards) <= reconcile.MAX_RECORDS)
    state.refuse(len(state.canonical(current).encode("utf-8")) <= reconcile.MAX_BYTES,
                 "PAGE_SIZE_HOLD")
    indexed = {}
    for card in cards:
        state.refuse(type(card) is dict and "record_id" in card)
        rid = reconcile.token(card["record_id"])
        state.refuse(rid in sources and rid not in indexed,"INDEX_MEMBERSHIP_HOLD")
        state.refuse(sources[rid]["viewer_check"] == "current-authorized","ACCESS_HOLD")
        indexed[rid] = validate_card(card,sources[rid])
    state.refuse(len(state.canonical(cards).encode("utf-8")) <= MAX_PAGE_BYTES,
                 "INDEX_BATCH_SIZE_HOLD")
    conn,ledger,names = opened(store,scope,setup_id,write=True)
    try:
        state.refuse(TABLE in names and ledger["gates"]["index"] is not None,
                     "BASELINE_REQUIRED")
        state.refuse(ledger["generation"] == expected_generation,"GENERATION_CONFLICT")
        changed = False
        derived_changed = False
        if not sources:
            return {"status":"NO_DERIVED_CHANGE","written":False,
                    "operational_status":"CURRENT_SOURCE_REVALIDATION_REQUIRED"}
        placeholders = ",".join("?" for _ in sources)
        metadata = {rid:(observed_at,status,ordinal) for rid,observed_at,status,ordinal in conn.execute(
            "SELECT record_id,observed_at,status,ordinal FROM curator_search WHERE record_id IN (" +
            placeholders + ")",tuple(sources))}
        eligible = {rid for rid,source in sources.items()
                    if source["viewer_check"] == "current-authorized"
                    and source["source_revision"] is not None}
        payloads = {rid:(raw,checksum,source_raw,source_checksum)
                    for rid,raw,checksum,source_raw,source_checksum in authorized_rows(conn,eligible)}
        unresolved_membership = False
        additions = [rid for rid in sources if rid not in metadata
                     and sources[rid]["viewer_check"] == "current-authorized"]
        if additions:
            sealed = conn.execute("SELECT sealed,last_time FROM curator_inventory "
                                  "WHERE singleton=1").fetchone()
            state.refuse(sealed is not None and sealed[0] == 1 and sealed[1] is not None,
                         "BASELINE_REQUIRED")
            state.refuse(stamp > reconcile.timestamp(sealed[1]),"STALE_OBSERVATION_HOLD")
            count = conn.execute("SELECT COUNT(*) FROM curator_search").fetchone()[0]
            state.refuse(count + len(additions) <= inventory_pages.MAX_ROWS,
                         "INVENTORY_LIMIT_HOLD")
        for rid,source in sources.items():
            prior = metadata.get(rid)
            if prior is None:
                if source["viewer_check"] != "current-authorized":
                    unresolved_membership = True
                    continue
                card = indexed.get(rid)
                next_status = "current" if card is not None else "held"
                # A held, newly observed identity has no generated card. Its
                # authorized source observation and watermark support resumption.
                expected = (POST_BASELINE_ORDINAL,state.canonical(card),state.digest(card),
                            state.canonical(source),state.digest(source),
                            current["observed_at"],next_status)
                conn.execute("INSERT INTO curator_search VALUES(?,?,?,?,?,?,?,?)",
                             (rid,*expected))
                check = conn.execute("SELECT ordinal,payload,digest,source_payload,"
                                     "source_digest,observed_at,status FROM curator_search "
                                     "WHERE record_id=?",(rid,)).fetchone()
                state.refuse(check == expected,"INDEX_READBACK_HOLD")
                changed = True
                derived_changed = True
                unresolved_membership = unresolved_membership or card is None
                continue
            previous_time,status,ordinal = prior
            state.refuse(stamp >= reconcile.timestamp(previous_time),"STALE_OBSERVATION_HOLD")
            next_status = "held"
            replacement = None
            if source["viewer_check"] == "current-authorized" and source["source_revision"] is not None:
                row = payloads[rid]
                old_card = decode(row[0],row[1])
                old_source = decode(row[2],row[3])
                exception = type(old_card) is dict and set(old_card) == EXCEPTION_FIELDS
                if exception:
                    validate_exception(old_card)
                    state.refuse(status in ("excepted","held"),"INDEX_INTEGRITY_HOLD")
                pending = old_card is None or exception
                state.refuse(not pending or exception or
                             (ordinal == POST_BASELINE_ORDINAL and status == "held"),
                             "INDEX_INTEGRITY_HOLD")
                if not pending:
                    validate_card(old_card,old_source)
                conflict = (old_source["source_revision"] == source["source_revision"]
                            and old_source["digest_basis"] == source["digest_basis"] == "observed-full-bytes"
                            and old_source["digest"] != source["digest"])
                regression = not pending and reconcile.ORDER[source["extraction"]] < reconcile.ORDER[old_card["coverage"]]
                same = same_source(old_source,source)
                if not conflict and not regression:
                    if rid in indexed:
                        candidate = indexed[rid]
                        if pending or reconcile.ORDER[candidate["coverage"]] >= reconcile.ORDER[old_card["coverage"]]:
                            replacement = candidate
                            next_status = "current"
                    elif same and status in ("current","excepted"):
                        next_status = status
                if replacement == old_card and source == old_source and status == "current":
                    replacement = None
            if ordinal == POST_BASELINE_ORDINAL and next_status != "current":
                unresolved_membership = True
            if stamp == reconcile.timestamp(previous_time):
                state.refuse(replacement is None and next_status == status,
                             "OBSERVATION_CONFLICT_HOLD")
                continue
            derived_changed = derived_changed or replacement is not None or next_status != status
            if replacement is not None and next_status == "current":
                cur = conn.execute("UPDATE curator_search SET payload=?,digest=?,source_payload=?,"
                                   "source_digest=?,observed_at=?,status=? WHERE record_id=?",
                                   (state.canonical(replacement),state.digest(replacement),
                                    state.canonical(source),state.digest(source),
                                    current["observed_at"],next_status,rid))
                check = conn.execute("SELECT payload,digest,source_payload,source_digest,observed_at,status "
                                     "FROM curator_search WHERE record_id=?",(rid,)).fetchone()
                state.refuse(decode(check[0],check[1]) == replacement and
                             decode(check[2],check[3]) == source and
                             check[4:] == (current["observed_at"],next_status),"INDEX_READBACK_HOLD")
            else:
                cur = conn.execute("UPDATE curator_search SET observed_at=?,status=? WHERE record_id=?",
                                   (current["observed_at"],next_status,rid))
                state.refuse(conn.execute("SELECT observed_at,status FROM curator_search WHERE record_id=?",
                                          (rid,)).fetchone() == (current["observed_at"],next_status),
                             "INDEX_READBACK_HOLD")
            state.refuse(cur.rowcount == 1,"INDEX_READBACK_HOLD")
            changed = True
        if changed:
            ledger["generation"] += 1
            lifecycle_store.save_candidate(conn,ledger,expected_generation)
            conn.commit()
        return {"status":"MEMBERSHIP_RECONCILIATION_REQUIRED" if unresolved_membership else
                         "REFRESH_COMMITTED" if derived_changed else
                         "OBSERVATION_CHECKPOINTED" if changed else "NO_DERIVED_CHANGE",
                "written":changed,"operational_status":"CURRENT_SOURCE_REVALIDATION_REQUIRED"}
    except sqlite3.DatabaseError as exc:
        raise state.Refused("INDEX_IO_OR_INTEGRITY_HOLD") from exc
    finally:
        conn.close()
