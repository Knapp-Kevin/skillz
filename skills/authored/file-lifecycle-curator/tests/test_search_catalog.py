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
        self.args = fixture.args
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

    def test_corrupted_card_fails_closed(self):
        self.write()
        with sqlite3.connect(self.path) as conn:
            conn.execute("UPDATE curator_search SET digest='bad' WHERE record_id='record-0'")
        with self.assertRaisesRegex(state.Refused,"INDEX_INTEGRITY_HOLD"):
            self.query()

if __name__ == "__main__":
    unittest.main()
