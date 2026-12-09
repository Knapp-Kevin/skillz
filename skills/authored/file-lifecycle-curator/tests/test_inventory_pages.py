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
        self.page(commit=True,initialize=True,continuation_mode=getattr(self,"mode",None))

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

    def host_bound_fixture(self):
        f=InventoryPagesTests()
        f.mode="host-bound"
        f.setUp()
        self.addCleanup(f.doCleanups)
        return f

    def test_host_bound_resume_and_exact_replay(self):
        f=self.host_bound_fixture()
        first=dict(commit=True,expected_page=0,snapshot=f.snapshot(0,0,2),
                   next_ref="handle-one",continuation_verified=True)
        self.assertTrue(f.page(**first)["written"])
        self.assertEqual(f.page(**first)["status"],"ALREADY_APPLIED")
        self.assertNotIn("continuation_ref",f.page())
        self.assertNotIn("continuation_ref",f.page(resume_authorized=True))
        self.assertEqual(f.page(resume_authorized=True,continuation_verified=True)["continuation_ref"],
                         "handle-one")
        self.assertEqual(f.page(current_authority=False,resume_authorized=True,
                                continuation_verified=True),{"status":"ACCESS_HOLD","written":False})
        with self.assertRaisesRegex(state.Refused,"CONTINUATION_EVIDENCE_HOLD"):
            f.page(commit=True,expected_page=1,snapshot=f.snapshot(1,2,1),
                   provider_ref="handle-one",next_ref="handle-two")
        self.assertTrue(f.page(commit=True,expected_page=1,snapshot=f.snapshot(1,2,1),
                     provider_ref="handle-one",continuation_verified=True,
                     final=True,seal_receipt="receipt-seal")["written"])
        self.assertNotIn("continuation_ref",f.page(resume_authorized=True,continuation_verified=True))

    def test_expired_continuation_recovery_and_overlap_hold(self):
        f=self.host_bound_fixture()
        f.page(commit=True,expected_page=0,snapshot=f.snapshot(0,0,2),
               next_ref="handle-one",continuation_verified=True)
        before=f.life()["ledger"]
        args=dict(commit=True,expected_page=1,snapshot=f.snapshot(1,2,2),
                  provider_ref="replacement-handle",next_ref="handle-two",
                  continuation_verified=True)
        with self.assertRaisesRegex(state.Refused,"CONTINUATION_RECOVERY_HOLD"):
            f.page(**args)
        with self.assertRaisesRegex(state.Refused,"DUPLICATE_RECORD_HOLD"):
            f.page(**{**args,"snapshot":f.snapshot(1,1,2),"recovery_receipt":"suffix-proof"})
        with self.assertRaisesRegex(state.Refused,"CONTINUATION_PROGRESS_HOLD"):
            f.page(**{**args,"next_ref":"handle-one","recovery_receipt":"suffix-proof"})
        self.assertEqual(f.life()["ledger"],before)
        self.assertTrue(f.page(**args,recovery_receipt="suffix-proof")["written"])
        self.assertEqual(f.page(resume_authorized=True,continuation_verified=True)["continuation_ref"],
                         "handle-two")
        self.assertEqual(f.page(**args,recovery_receipt="suffix-proof")["status"],"ALREADY_APPLIED")
        with self.assertRaisesRegex(state.Refused,"PAGE_REPLAY_CONFLICT"):
            f.page(**args,recovery_receipt="different-proof")

    def test_continuation_mode_immutable_and_atomic_rollback(self):
        f=self.host_bound_fixture()
        with self.assertRaisesRegex(state.Refused,"CONTINUATION_MODE_HOLD"):
            f.page(commit=True,initialize=True,continuation_mode="manual")
        with self.assertRaisesRegex(state.Refused,"CONTINUATION_MODE_HOLD"):
            self.page(commit=True,expected_page=0,snapshot=self.snapshot(0,0,1),
                      next_ref="handle-one",continuation_verified=True)
        with patch.object(lifecycle,"save_candidate",side_effect=state.Refused("INJECTED")):
            with self.assertRaisesRegex(state.Refused,"INJECTED"):
                f.page(commit=True,expected_page=0,snapshot=f.snapshot(0,0,2),
                       next_ref="handle-one",continuation_verified=True)
        status=f.page(resume_authorized=True,continuation_verified=True)
        self.assertEqual(status["next_page"],0)
        self.assertIsNone(status["continuation_ref"])

    def test_batch_membership_select_count_and_index(self):
        statements=[]
        connect=state.connect
        def traced(*args,**kwargs):
            conn=connect(*args,**kwargs)
            conn.set_trace_callback(statements.append)
            return conn
        with patch.object(state,"connect",side_effect=traced):
            self.page(commit=True,expected_page=0,snapshot=self.snapshot(0,0,500))
        lookups=[sql for sql in statements if sql.startswith(
            "SELECT 1 FROM curator_inventory_rows WHERE record_id")]
        self.assertEqual(len(lookups),1)
        self.assertIn(" IN (",lookups[0])
        with sqlite3.connect(self.path) as conn:
            plan=conn.execute("EXPLAIN QUERY PLAN SELECT COUNT(*) FROM curator_inventory_rows "
                              "WHERE ordinal=?",(0,)).fetchall()
            self.assertIn("curator_inventory_rows_ordinal",str(plan))



if __name__ == "__main__":
    unittest.main()
