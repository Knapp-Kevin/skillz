"""Synthetic SQLite search fixtures; not live source authorization."""
import copy
from pathlib import Path
import sqlite3
import sys
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import search_catalog as search
import lifecycle_store as life
import state
import test_inventory_pages


class SearchCatalogTests(unittest.TestCase):
    def setUp(self):
        fixture = test_inventory_pages.InventoryPagesTests()
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        self.f = fixture
        self.path = fixture.path
        self.args = {k:v for k,v in fixture.args.items() if k != 'trusted_host'}
        self.snapshot = fixture.snapshot(0,0,2)
        fixture.page(commit=True,expected_page=0,snapshot=self.snapshot,
                     final=True,seal_receipt="receipt-seal")
        search.initialize(self.path,**self.args)
        self.fresh = copy.deepcopy(self.snapshot)
        self.fresh["snapshot_id"]="snapshot-fresh"
        self.fresh["observed_at"]="2026-12-08T12:01:00+00:00"
        for row in self.fresh["records"]:
            row["extraction"]="excerpt"
        self.cards = [
            dict(record_id=row["record_id"],source_revision=row["source_revision"],
                 locator_token=row["locator_token"],coverage="excerpt",
                 title=title,keywords=keywords,summary=summary,citation_locator="page:1")
            for row,title,keywords,summary in zip(
                self.fresh["records"],["IMG_0842.pdf","Budget.xlsx"],
                [["refrigerator","warranty"],["budget"]],
                ["Refrigerator warranty expires next year.","Monthly expenses."])
        ]

    def write(self,**kw):
        args=dict(current=self.fresh,cards=self.cards,ordinal=0,
                  receipt="receipt-index-page",
                  expected_generation=self.f.life()["ledger"]["generation"],
                  current_observation_verified=True)
        return search.write_page(self.path,**{**self.args,**args,**kw})

    def query(self,**kw):
        args=dict(current=self.fresh,query="refrigerator warranty",query_id="query-one",
                  candidate_query_id="query-one",observed_snapshot_id="snapshot-fresh",
                  current_observation_verified=True)
        return search.search(self.path,**{**self.args,**args,**kw})

    def test_retrieve_by_subject_after_reopen_and_complete_gate(self):
        self.assertTrue(self.write()["written"])
        self.assertEqual(self.write()["status"],"ALREADY_APPLIED")
        result=self.query()
        self.assertEqual(result["results"][0]["title"],"IMG_0842.pdf")
        self.assertEqual(len(result["results"]),1)
        ledger=self.f.life()["ledger"]
        self.assertEqual(self.f.life(commit=True,expected_generation=ledger["generation"],
            event="gate",key="index",receipt="receipt-index")["phase"],"BASELINE_VERIFICATION")

    def test_revoked_stale_unknown_or_wrong_query_suppressed(self):
        self.write()
        for change in ({"viewer_check":"denied"},{"source_revision":"r2"},
                       {"source_revision":None},{"locator_token":"new-locator"},
                       {"extraction":"metadata"}):
            current=copy.deepcopy(self.fresh)
            current["records"][0].update(change)
            self.assertEqual(self.query(current=current)["results"],[])
        self.assertEqual(self.query(candidate_query_id="other-query")["results"],[])
        self.assertEqual(self.query(current_authority=False)["results"],[])

    def test_same_revision_conflicting_full_digest_suppressed(self):
        self.fresh["records"][0].update(digest="a"*64,digest_basis="observed-full-bytes")
        self.write()
        current=copy.deepcopy(self.fresh)
        current["records"][0]["digest"]="b"*64
        self.assertEqual(self.query(current=current)["results"],[])

    def test_partial_page_and_direct_accept_refused(self):
        with self.assertRaises(state.Refused):
            self.write(cards=self.cards[:1])
        with self.assertRaisesRegex(state.Refused,"INDEX_PAGE_COMMIT_REQUIRED"):
            self.f.life(commit=True,expected_generation=self.f.life()["ledger"]["generation"],
                        event="accept",key="inventory-page-000000",receipt="receipt-bypass")
        self.assertEqual(self.query()["results"],[])

    def test_independent_subset_survives_unavailable_peer(self):
        first=copy.deepcopy(self.fresh)
        first["records"]=first["records"][:1]
        out=self.write(current=first,cards=self.cards[:1],allow_partial=True)
        self.assertEqual(out["status"],"INDEX_SUBSET_COMMITTED")
        ledger=self.f.life()["ledger"]
        self.assertEqual(ledger["units"]["inventory-page-000000"]["status"],"pending")
        self.assertEqual(self.query()["results"][0]["title"],"IMG_0842.pdf")
        with self.assertRaises(state.Refused):
            self.f.life(commit=True,expected_generation=ledger["generation"],
                        event="gate",key="index",receipt="receipt-bypass")
        self.assertEqual(self.write(current=first,cards=self.cards[:1],
                                    allow_partial=True)["status"],"ALREADY_APPLIED")
        second=copy.deepcopy(self.fresh)
        second["records"]=second["records"][1:]
        out=self.write(current=second,cards=self.cards[1:],allow_partial=True)
        self.assertEqual(out["status"],"INDEX_PAGE_COMMITTED")
        self.assertEqual(self.f.life()["ledger"]["units"]["inventory-page-000000"]["status"],"accepted")

    def test_atomic_rollback(self):
        with patch.object(life,"save_candidate",side_effect=state.Refused("INJECTED")):
            with self.assertRaisesRegex(state.Refused,"INJECTED"):
                self.write()
        self.assertEqual(self.query()["results"],[])
        self.assertEqual(self.f.life()["ledger"]["units"]["inventory-page-000000"]["status"],"pending")

    def test_authorized_rows_one_statement_and_empty_no_read(self):
        self.write()
        with sqlite3.connect(self.path) as conn:
            statements = []
            conn.set_trace_callback(statements.append)
            self.assertEqual(search.authorized_rows(conn, []), [])
            self.assertEqual(statements, [])
            rows = search.authorized_rows(conn, ["record-0", "record-1"])
            self.assertEqual(len(rows), 2)
            self.assertEqual(len(statements), 1)
            statements.clear()
            rows = search.authorized_rows(conn, ["record-0"])
            self.assertEqual([row[0] for row in rows], ["record-0"])
            self.assertEqual(len(statements), 1)

    def test_cold_discovery_without_filename_or_record_id(self):
        self.write()
        calls = []
        def authorize(ids, query_id):
            calls.append((ids,query_id))
            current = copy.deepcopy(self.fresh)
            current["records"] = [r for r in current["records"] if r["record_id"] in ids]
            return dict(query_id=query_id,snapshot=current,current_observation_verified=True)
        args = dict(query="refrigerator warranty",query_id="query-one",
                    authorize=authorize,trusted_host=True)
        out = search.discover_and_search(self.path,**{**self.args,**args})
        self.assertEqual([r["title"] for r in out["results"]],["IMG_0842.pdf"])
        self.assertEqual(len(calls),1)
        self.assertNotIn("candidate_ids",out)
        calls.clear()
        self.assertEqual(search.discover_and_search(self.path,
            **{**self.args,**args,"trusted_host":False})["status"],"ACCESS_HOLD")
        self.assertEqual(calls,[])

    def test_discovery_denied_and_out_of_batch_authority(self):
        self.write()
        def authorize(ids, query_id):
            current = copy.deepcopy(self.fresh)
            current["records"][0]["viewer_check"] = "denied"
            return dict(query_id=query_id,snapshot=current,current_observation_verified=True)
        args = dict(query="refrigerator warranty",query_id="query-one",
                    authorize=authorize,trusted_host=True)
        self.assertEqual(search.discover_and_search(self.path,**{**self.args,**args})["results"],[])
        def wrong(ids, query_id):
            obs = authorize(ids,query_id)
            obs["snapshot"]["records"][0]["record_id"] = "outside-record"
            return obs
        self.assertEqual(search.discover_and_search(self.path,
            **{**self.args,**args,"authorize":wrong}),
            {"status":"HOST_AUTHORIZATION_HOLD","results":[]})

    def test_discovery_callback_failure_does_not_disclose(self):
        self.write()
        def fail(ids, query_id):
            raise RuntimeError("private source identity")
        args = dict(query="refrigerator warranty",query_id="query-one",
                    authorize=fail,trusted_host=True)
        self.assertEqual(search.discover_and_search(self.path,**{**self.args,**args}),
                         {"status":"HOST_AUTHORIZATION_HOLD","results":[]})

    def baseline(self):
        self.write()
        for key in ("index","retrieval","cold_walk"):
            gen=self.f.life()["ledger"]["generation"]
            self.f.life(commit=True,expected_generation=gen,event="gate",
                        key=key,receipt="receipt-"+key)

    def refresh(self,current,cards=(),**kw):
        args=dict(current=current,cards=list(cards),trusted_host=True,
                  expected_generation=self.f.life()["ledger"]["generation"],
                  current_observation_verified=True)
        return search.refresh_existing(self.path,**{**self.args,**args,**kw})

    def changed(self):
        current=copy.deepcopy(self.fresh)
        current["snapshot_id"]="snapshot-changed"
        current["observed_at"]="2026-12-08T12:02:00+00:00"
        current["records"][0]["source_revision"]="r2"
        return current

    def current_query(self,current,**kw):
        return self.query(current=current,observed_snapshot_id=current["snapshot_id"],**kw)

    def test_selective_refresh_and_historical_baseline(self):
        self.baseline()
        baseline=self.f.life()["ledger"]
        current=self.changed()
        current["records"]=current["records"][:1]
        with sqlite3.connect(self.path) as conn:
            initial=conn.execute("SELECT * FROM curator_inventory_rows ORDER BY record_id").fetchall()
            peer=conn.execute("SELECT * FROM curator_search WHERE record_id='record-1'").fetchone()
        self.assertEqual(self.refresh(current)["status"],"REFRESH_COMMITTED")
        self.assertEqual(self.query()["results"],[])
        self.assertEqual(self.current_query(current)["results"],[])
        self.assertEqual(self.query(query="budget")["results"][0]["title"],"Budget.xlsx")
        # Rebuild only the affected card from later fresh evidence.
        current["snapshot_id"]="snapshot-refreshed"
        current["observed_at"]="2026-12-08T12:03:00+00:00"
        card=copy.deepcopy(self.cards[0])
        card.update(source_revision="r2",summary="Refrigerator warranty renewed.")
        self.assertEqual(self.refresh(current,[card])["status"],"REFRESH_COMMITTED")
        self.assertEqual(self.current_query(current)["results"],[card])
        self.assertEqual(self.query()["results"],[])
        self.assertEqual(self.refresh(current,[card])["status"],"NO_DERIVED_CHANGE")
        with sqlite3.connect(self.path) as conn:
            self.assertEqual(conn.execute("SELECT * FROM curator_inventory_rows ORDER BY record_id").fetchall(),initial)
            self.assertEqual(conn.execute("SELECT * FROM curator_search WHERE record_id='record-1'").fetchone(),peer)
        ledger=self.f.life()
        self.assertEqual(ledger["ledger"]["gates"],baseline["gates"])
        self.assertEqual(ledger["operational_status"],"CURRENT_SOURCE_REVALIDATION_REQUIRED")

    def test_revocation_and_no_implicit_reactivation(self):
        self.baseline()
        current=self.changed()
        current["records"]=current["records"][:1]
        current["records"][0]["viewer_check"]="denied"
        self.assertEqual(self.refresh(current)["status"],"REFRESH_COMMITTED")
        self.assertEqual(self.query()["results"],[])
        with self.assertRaisesRegex(state.Refused,"STALE_OBSERVATION_HOLD"):
            self.refresh(self.fresh,self.cards)
        restored=copy.deepcopy(self.fresh)
        restored["snapshot_id"]="snapshot-restored"
        restored["observed_at"]="2026-12-08T12:03:00+00:00"
        restored["records"]=restored["records"][:1]
        self.refresh(restored)
        self.assertEqual(self.current_query(restored)["results"],[])
        restored["observed_at"]="2026-12-08T12:04:00+00:00"
        restored["snapshot_id"]="snapshot-reindexed"
        self.refresh(restored,self.cards[:1])
        self.assertEqual(self.current_query(restored)["results"],self.cards[:1])

    def test_refresh_stale_writer_and_rollback(self):
        self.baseline()
        current=self.changed()
        before=self.f.life()["ledger"]
        with self.assertRaisesRegex(state.Refused,"GENERATION_CONFLICT"):
            self.refresh(current,expected_generation=0)
        with patch.object(life,"save_candidate",side_effect=state.Refused("INJECTED")):
            with self.assertRaisesRegex(state.Refused,"INJECTED"):
                self.refresh(current)
        self.assertEqual(self.f.life()["ledger"],before)
        self.assertEqual(self.query()["results"],self.cards[:1])
        self.assertEqual(self.refresh(current,trusted_host=False),
                         {"status":"ACCESS_HOLD","written":False})

    def test_refresh_new_membership_is_not_complete(self):
        self.baseline()
        current=self.changed()
        current["records"][0]["record_id"]="new-record"
        self.assertEqual(self.refresh(current)["status"],"MEMBERSHIP_RECONCILIATION_REQUIRED")
        self.assertEqual(self.query()["results"],self.cards[:1])

    def new_member(self):
        current=self.changed()
        current["records"]=current["records"][:1]
        current["records"][0]["record_id"]="new-record"
        card=copy.deepcopy(self.cards[0])
        card.update(record_id="new-record",source_revision="r2",
                    title="New appliance receipt",summary="Refrigerator warranty added.")
        return current,card

    def test_new_membership_persists_and_resolves_after_restart(self):
        self.baseline()
        current,card=self.new_member()
        with sqlite3.connect(self.path) as conn:
            initial=conn.execute("SELECT * FROM curator_inventory_rows ORDER BY record_id").fetchall()
        out=self.refresh(current)
        self.assertEqual(out["status"],"MEMBERSHIP_RECONCILIATION_REQUIRED")
        self.assertTrue(out["written"])
        self.assertEqual(self.current_query(current)["results"],[])
        with sqlite3.connect(self.path) as conn:
            self.assertEqual(conn.execute("SELECT ordinal,payload,status FROM curator_search "
                "WHERE record_id='new-record'").fetchone(),(-1,"null","held"))
        current["snapshot_id"]="snapshot-new-card"
        current["observed_at"]="2026-12-08T12:03:00+00:00"
        self.assertEqual(self.refresh(current,[card])["status"],"REFRESH_COMMITTED")
        self.assertEqual(self.current_query(current)["results"],[card])
        self.assertEqual(self.refresh(current,[card])["status"],"NO_DERIVED_CHANGE")
        with sqlite3.connect(self.path) as conn:
            self.assertEqual(conn.execute("SELECT * FROM curator_inventory_rows ORDER BY record_id").fetchall(),initial)
        self.assertEqual(self.f.life()["operational_status"],"CURRENT_SOURCE_REVALIDATION_REQUIRED")

    def test_new_membership_with_card_is_atomic_and_idempotent(self):
        self.baseline()
        current,card=self.new_member()
        before=self.f.life()["ledger"]
        with patch.object(life,"save_candidate",side_effect=state.Refused("INJECTED")):
            with self.assertRaisesRegex(state.Refused,"INJECTED"):
                self.refresh(current,[card])
        self.assertEqual(self.f.life()["ledger"],before)
        self.assertEqual(self.current_query(current)["results"],[])
        self.assertEqual(self.refresh(current,[card])["status"],"REFRESH_COMMITTED")
        self.assertEqual(self.current_query(current)["results"],[card])
        self.assertEqual(self.refresh(current,[card])["status"],"NO_DERIVED_CHANGE")
        with sqlite3.connect(self.path) as conn:
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM curator_search").fetchone()[0],3)

    def test_new_membership_denied_stale_or_capacity_held(self):
        self.baseline()
        current,card=self.new_member()
        denied=copy.deepcopy(current)
        denied["records"][0]["viewer_check"]="denied"
        self.assertFalse(self.refresh(denied)["written"])
        self.assertEqual(self.current_query(denied)["results"],[])
        old=copy.deepcopy(current)
        old["observed_at"]=self.snapshot["observed_at"]
        with self.assertRaisesRegex(state.Refused,"STALE_OBSERVATION_HOLD"):
            self.refresh(old,[card])
        with patch.object(search.inventory_pages,"MAX_ROWS",2):
            with self.assertRaisesRegex(state.Refused,"INVENTORY_LIMIT_HOLD"):
                self.refresh(current,[card])
        with sqlite3.connect(self.path) as conn:
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM curator_search").fetchone()[0],2)

    def test_initial_revision_drift_rebinds_without_rewriting_inventory(self):
        current=self.changed()
        current["records"]=current["records"][:1]
        card=copy.deepcopy(self.cards[0])
        card.update(source_revision="r2",summary="Refrigerator warranty renewed.")
        with sqlite3.connect(self.path) as conn:
            original=conn.execute("SELECT * FROM curator_inventory_rows ORDER BY record_id").fetchall()
        self.assertEqual(self.write(current=current,cards=[card],allow_partial=True)["status"],
                         "INDEX_SUBSET_COMMITTED")
        self.assertEqual(self.current_query(current)["results"],[card])
        self.assertEqual(self.query()["results"],[])
        other=copy.deepcopy(self.fresh)
        other["records"]=other["records"][1:]
        self.assertEqual(self.write(current=other,cards=self.cards[1:],allow_partial=True)["status"],
                         "INDEX_PAGE_COMMITTED")
        gen=self.f.life()["ledger"]["generation"]
        self.f.life(commit=True,expected_generation=gen,event="gate",key="index",receipt="receipt-index")
        with sqlite3.connect(self.path) as conn:
            self.assertEqual(conn.execute("SELECT * FROM curator_inventory_rows ORDER BY record_id").fetchall(),original)

    def test_initial_accepted_page_rebind_requires_new_receipt_and_fresh_evidence(self):
        self.write()
        current=self.changed()
        current["records"]=current["records"][:1]
        card=copy.deepcopy(self.cards[0])
        card.update(source_revision="r2",summary="Refrigerator warranty renewed.")
        with self.assertRaisesRegex(state.Refused,"INDEX_UNIT_HOLD"):
            self.write(current=current,cards=[card],allow_partial=True)
        self.assertEqual(self.write(current=current,cards=[card],allow_partial=True,
                                   receipt="receipt-rebound")["status"],"INDEX_PAGE_COMMITTED")
        self.assertEqual(self.f.life()["ledger"]["units"]["inventory-page-000000"]["receipt"],
                         "receipt-rebound")
        self.assertEqual(self.current_query(current)["results"],[card])
        with self.assertRaisesRegex(state.Refused,"STALE_OBSERVATION_HOLD"):
            self.write(allow_partial=True)
        gen=self.f.life()["ledger"]["generation"]
        self.f.life(commit=True,expected_generation=gen,event="gate",key="index",receipt="receipt-index")
        newer=copy.deepcopy(current)
        newer["observed_at"]="2026-12-08T12:03:00+00:00"
        newer["snapshot_id"]="snapshot-later"
        newer["records"][0]["source_revision"]="r3"
        latest={**card,"source_revision":"r3"}
        with self.assertRaisesRegex(state.Refused,"INDEX_REPLAY_CONFLICT"):
            self.write(current=newer,cards=[latest],allow_partial=True,receipt="receipt-later")

    def test_initial_rebind_same_revision_digest_conflict_and_stale_time_hold(self):
        self.fresh["records"][0].update(digest="a"*64,digest_basis="observed-full-bytes")
        self.write()
        current=copy.deepcopy(self.fresh)
        current["observed_at"]="2026-12-08T12:02:00+00:00"
        current["snapshot_id"]="snapshot-conflict"
        current["records"][0]["digest"]="b"*64
        with self.assertRaisesRegex(state.Refused,"INDEX_SOURCE_DRIFT_HOLD"):
            self.write(current=current,receipt="receipt-conflict")
        current=self.changed()
        current["observed_at"]=self.snapshot["observed_at"]
        card={**self.cards[0],"source_revision":"r2"}
        with self.assertRaisesRegex(state.Refused,"INDEX_SOURCE_DRIFT_HOLD"):
            self.write(current=current,cards=[card,self.cards[1]],receipt="receipt-stale")
        self.assertEqual(self.query()["results"],self.cards[:1])

    def adjudicate(self,current,**kw):
        args=dict(current=current,ordinal=0,reason="unsupported-format",
                  approval_receipt="approved-exception",receipt="receipt-exception",
                  expected_generation=self.f.life()["ledger"]["generation"],
                  current_observation_verified=True,trusted_host=True,exception_approved=True)
        return search.adjudicate_initial_exception(self.path,**{**self.args,**args,**kw})

    def exception_observation(self):
        current=copy.deepcopy(self.fresh)
        current["snapshot_id"]="snapshot-exception"
        current["observed_at"]="2026-12-08T12:02:00+00:00"
        current["records"]=current["records"][1:]
        current["records"][0]["extraction"]="metadata"
        return current

    def test_approved_exception_settles_page_without_false_full_coverage(self):
        first=copy.deepcopy(self.fresh)
        first["records"]=first["records"][:1]
        self.write(current=first,cards=self.cards[:1],allow_partial=True)
        current=self.exception_observation()
        out=self.adjudicate(current)
        self.assertEqual(out["coverage"],"ADJUDICATED_PARTIAL")
        self.assertEqual(self.adjudicate(current)["status"],"ALREADY_APPLIED")
        self.assertEqual(self.current_query(current,query="budget")["results"],[])
        for key in ("index","retrieval","cold_walk"):
            self.f.life(commit=True,expected_generation=self.f.life()["ledger"]["generation"],
                        event="gate",key=key,receipt="receipt-"+key)
        self.assertEqual(self.f.life()["phase"],"MAINTAINING_PARTIAL")
        self.assertEqual(self.query()["results"],self.cards[:1])
        later=copy.deepcopy(current)
        later["observed_at"]="2026-12-08T12:03:00+00:00"
        later["snapshot_id"]="snapshot-later"
        self.refresh(later)
        self.assertEqual(self.f.life()["phase"],"MAINTAINING_PARTIAL")
        self.assertEqual(self.current_query(later,query="budget")["results"],[])
        later["observed_at"]="2026-12-08T12:04:00+00:00"
        later["snapshot_id"]="snapshot-resolved"
        later["records"][0]["extraction"]="excerpt"
        self.refresh(later,self.cards[1:])
        self.assertEqual(self.current_query(later,query="budget")["results"],self.cards[1:])
        self.assertEqual(self.f.life()["phase"],"MAINTAINING")

    def test_exception_requires_authority_and_approval_and_rolls_back(self):
        current=self.exception_observation()
        before=self.f.life()["ledger"]
        self.assertEqual(self.adjudicate(current,exception_approved=False)["status"],
                         "EXCEPTION_APPROVAL_REQUIRED")
        denied=copy.deepcopy(current)
        denied["records"][0]["viewer_check"]="denied"
        self.assertEqual(self.adjudicate(denied)["status"],"ACCESS_HOLD")
        self.assertEqual(self.adjudicate(current,trusted_host=False)["status"],"ACCESS_HOLD")
        invalid=copy.deepcopy(current)
        invalid["records"][0]["extraction"]="complete"
        with self.assertRaisesRegex(state.Refused,"EXCEPTION_EVIDENCE_HOLD"):
            self.adjudicate(invalid)
        with patch.object(life,"save_candidate",side_effect=state.Refused("INJECTED")):
            with self.assertRaisesRegex(state.Refused,"INJECTED"):
                self.adjudicate(current)
        self.assertEqual(self.f.life()["ledger"],before)
        with sqlite3.connect(self.path) as conn:
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM curator_search").fetchone()[0],0)

    def test_all_exceptions_cannot_pass_retrieval_gate(self):
        second=self.exception_observation()
        first=copy.deepcopy(second)
        first["records"]=copy.deepcopy(self.fresh["records"][:1])
        first["records"][0]["extraction"]="metadata"
        self.adjudicate(first,receipt="receipt-first")
        self.adjudicate(second)
        self.f.life(commit=True,expected_generation=self.f.life()["ledger"]["generation"],
                    event="gate",key="index",receipt="receipt-index")
        with self.assertRaisesRegex(state.Refused,"NO_SEARCHABLE_COVERAGE_HOLD"):
            self.f.life(commit=True,expected_generation=self.f.life()["ledger"]["generation"],
                        event="gate",key="retrieval",receipt="receipt-retrieval")

    def test_pre_index_exception_replacement_requires_new_evidence(self):
        current=self.exception_observation()
        self.adjudicate(current)
        first=copy.deepcopy(self.fresh)
        first["records"]=first["records"][:1]
        self.write(current=first,cards=self.cards[:1],allow_partial=True)
        later=copy.deepcopy(current)
        later["observed_at"]="2026-12-08T12:03:00+00:00"
        later["snapshot_id"]="snapshot-recovered"
        later["records"][0]["extraction"]="excerpt"
        self.assertEqual(self.write(current=later,cards=self.cards[1:],allow_partial=True,
                                   receipt="receipt-resolved")["coverage"],"INDEXED_PAGE")
        self.assertEqual(self.current_query(later,query="budget")["results"],self.cards[1:])
        self.f.life(commit=True,expected_generation=self.f.life()["ledger"]["generation"],
                    event="gate",key="index",receipt="receipt-index")

    def test_corrupted_card_fails_closed(self):
        self.write()
        with sqlite3.connect(self.path) as conn:
            conn.execute("UPDATE curator_search SET digest='bad' WHERE record_id='record-0'")
        with self.assertRaisesRegex(state.Refused,"INDEX_INTEGRITY_HOLD"):
            self.query()

if __name__ == "__main__":
    unittest.main()
