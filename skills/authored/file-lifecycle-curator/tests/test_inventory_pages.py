"""Controlled SQLite fixtures for initial inventory and lifecycle integration."""
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest
from unittest.mock import patch
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import inventory_pages as pages
import lifecycle_store as lifecycle
import state


class InventoryPagesTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "curator.sqlite"
        self.scope = dict(collection_id="collection-one",root_id="root-one",
                          principal_id="principal-one",audience_id="audience-one")
        self.args = dict(scope=self.scope,setup_id="setup-one",
                         current_authority=True,ack_private_store=True,trusted_host=True)
        self.life(commit=True,initialize=True,expected_generation=0)
        self.life(commit=True,expected_generation=0,event="gate",
                  key="installation",receipt="receipt-install")
        self.life(commit=True,expected_generation=1,event="gate",
                  key="recovery",receipt="receipt-recovery")
        self.page(commit=True,initialize=True)

    def life(self, **kw):
        return lifecycle.process(self.path, **{**self.args, **kw})

    def page(self, **kw):
        return pages.process(self.path, **{**{k:v for k,v in self.args.items() if k != "trusted_host"},"scan_id":"scan-one", **kw})

    def snapshot(self, n, start, count):
        return dict(schema_version=1,snapshot_id="snapshot-%d" % n,
                    observed_at="2026-12-08T12:%02d:00+00:00" % n,
                    scope=self.scope,coverage="partial",viewer_check="current-authorized",
                    records=[dict(record_id="record-%d" % i,source_revision="r1",
                                  locator_token="locator-%d" % i,extraction="metadata",
                                  digest=None,digest_basis="not-computed",
                                  viewer_check="current-authorized")
                             for i in range(start,start+count)])

    def test_501_records_restart_replay_and_lifecycle(self):
        first=self.snapshot(0,0,500)
        last=self.snapshot(1,500,1)
        self.assertTrue(self.page(commit=True,expected_page=0,snapshot=first)["written"])
        self.assertEqual(self.page()["status"],"RESUME_REQUIRED")
        self.assertNotIn("next_page",self.page())
        self.assertEqual(self.page(resume_authorized=True)["next_page"],1)
        self.assertEqual(self.page(commit=True,expected_page=0,snapshot=first)["status"],
                         "ALREADY_APPLIED")
        self.assertTrue(self.page(commit=True,expected_page=1,snapshot=last,
                                  final=True,seal_receipt="receipt-seal")["written"])
        ledger=self.life()["ledger"]
        self.assertTrue(ledger["sealed"])
        self.assertEqual(ledger["gates"]["inventory"],"receipt-seal")
        self.assertEqual(set(ledger["units"]),{pages.unit_key(0),pages.unit_key(1)})
        with sqlite3.connect(self.path) as conn:
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM curator_inventory_rows").fetchone()[0],501)
        with self.assertRaises(state.Refused):
            self.life(commit=True,expected_generation=ledger["generation"],event="gate",
                      key="index",receipt="receipt-index")
        for key in sorted(ledger["units"]):
            gen=self.life()["ledger"]["generation"]
            self.life(commit=True,expected_generation=gen,event="accept",
                      key=key,receipt="receipt-"+key)
        gen=self.life()["ledger"]["generation"]
        self.assertEqual(self.life(commit=True,expected_generation=gen,event="gate",
                                   key="index",receipt="receipt-index")["phase"],
                         "BASELINE_VERIFICATION")

    def test_duplicate_stale_and_direct_seal_refused(self):
        self.page(commit=True,expected_page=0,snapshot=self.snapshot(0,0,2))
        before=self.life()["ledger"]
        for ordinal, snap in ((1,self.snapshot(1,1,2)),(0,self.snapshot(1,2,2))):
            with self.assertRaises(state.Refused):
                self.page(commit=True,expected_page=ordinal,snapshot=snap)
        with self.assertRaisesRegex(state.Refused,"INVENTORY_SEAL_REQUIRED"):
            self.life(commit=True,expected_generation=before["generation"],event="seal",
                      receipt="receipt-bypass")
        self.assertEqual(self.life()["ledger"],before)
        self.assertEqual(self.page(resume_authorized=True)["next_page"],1)

    def test_atomic_rollback_and_revocation(self):
        before=self.life()["ledger"]
        with patch.object(lifecycle,"save_candidate",side_effect=state.Refused("INJECTED")):
            with self.assertRaisesRegex(state.Refused,"INJECTED"):
                self.page(commit=True,expected_page=0,snapshot=self.snapshot(0,0,2))
        self.assertEqual(self.life()["ledger"],before)
        self.assertEqual(self.page(resume_authorized=True)["next_page"],0)
        with sqlite3.connect(self.path) as conn:
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM curator_inventory_rows").fetchone()[0],0)
        self.assertEqual(self.page(current_authority=False,resume_authorized=True),
                         {"status":"ACCESS_HOLD","written":False})

    def test_corrupt_row_blocks_final_seal(self):
        self.page(commit=True,expected_page=0,snapshot=self.snapshot(0,0,2))
        with sqlite3.connect(self.path) as conn:
            conn.execute("UPDATE curator_inventory_rows SET digest='bad' WHERE record_id='record-0'")
        with self.assertRaisesRegex(state.Refused,"INVENTORY_INTEGRITY_HOLD"):
            self.page(commit=True,expected_page=1,snapshot=self.snapshot(1,2,1),
                      final=True,seal_receipt="receipt-seal")
        self.assertFalse(self.life()["ledger"]["sealed"])
        self.assertEqual(self.page(resume_authorized=True)["next_page"],1)


if __name__ == "__main__":
    unittest.main()
