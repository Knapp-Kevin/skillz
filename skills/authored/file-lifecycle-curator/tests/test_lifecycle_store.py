import json
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest
from unittest.mock import patch
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import lifecycle_store as store
import state

class StoreTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "curator.sqlite"
        self.snapshot = json.loads((ROOT / "examples/maintenance-current.json").read_text())
        self.snapshot["viewer_check"] = "current-authorized"
        for row in self.snapshot["records"]:
            row["viewer_check"] = "current-authorized"
        self.scope = self.snapshot["scope"]
        self.args = dict(scope=self.scope,setup_id="setup-one",
                         current_authority=True,ack_private_store=True,trusted_host=True)

    def call(self, **kw):
        return store.process(self.path, **{**self.args, **kw})

    def init(self):
        self.call(commit=True,initialize=True,expected_generation=0)

    def test_preview_does_not_create_and_restart(self):
        self.assertEqual(self.call()["status"],"COLD_START")
        self.assertFalse(self.path.exists())
        self.init()
        self.call(commit=True,expected_generation=0,event="gate",
                  key="installation",receipt="receipt-install")
        out = self.call()
        self.assertEqual(out["ledger"]["generation"],1)
        self.assertEqual(out["ledger"]["gates"]["installation"],"receipt-install")
        self.assertEqual(self.call(commit=True,initialize=True,
                                   expected_generation=0)["status"],"ALREADY_INITIALIZED")

    def test_recovery_never_certifies_current_maintenance(self):
        self.init()
        out=self.call()
        self.assertEqual(out["phase_evidence"],"HISTORICAL_CHECKPOINT")
        self.assertEqual(out["operational_status"],"CURRENT_SOURCE_REVALIDATION_REQUIRED")

    def test_default_recovery_suppresses_private_ledger(self):
        self.init()
        self.assertEqual(self.call(trusted_host=False),
                         {"status":"STATE_AVAILABLE","written":False})

    def test_stale_scope_and_revocation(self):
        self.init()
        self.call(commit=True,expected_generation=0,event="gate",
                  key="installation",receipt="receipt-install")
        with self.assertRaises(state.Refused):
            self.call(commit=True,expected_generation=0,event="gate",
                      key="recovery",receipt="receipt-recovery")
        with self.assertRaises(state.Refused):
            self.call(scope={**self.scope,"root_id":"other-root"})
        self.assertEqual(self.call(current_authority=False),
                         {"status":"ACCESS_HOLD","written":False})

    def test_failed_transaction_rolls_back(self):
        self.init()
        real = store.read
        count = 0
        def fail_second(conn):
            nonlocal count
            count += 1
            if count == 2:
                raise state.Refused("INJECTED")
            return real(conn)
        with patch.object(store,"read",side_effect=fail_second):
            with self.assertRaises(state.Refused):
                self.call(commit=True,expected_generation=0,event="gate",
                          key="installation",receipt="receipt-install")
        self.assertEqual(self.call()["ledger"]["generation"],0)

    def test_corrupt_digest_not_repaired(self):
        self.init()
        with sqlite3.connect(self.path) as conn:
            conn.execute("UPDATE curator_lifecycle SET digest='bad'")
        with self.assertRaisesRegex(state.Refused,"LIFECYCLE_INTEGRITY_HOLD"):
            self.call()

    def test_lifecycle_first_source_checkpoint(self):
        self.init()
        result=state.process(self.path,self.snapshot,None,"run-one","manual",
                             commit=True,initialize=True,expected_generation=0,
                             ack_private_store=True)
        self.assertTrue(result["checkpoint_written"])
        self.assertEqual(self.call()["ledger"]["generation"],0)

    def test_cross_scope_source_checkpoint_refused(self):
        self.init()
        self.snapshot["scope"]={**self.scope,"root_id":"other-root"}
        with self.assertRaisesRegex(state.Refused,"CROSS_SCOPE_HOLD"):
            state.process(self.path,self.snapshot,None,"run-one","manual",
                          commit=True,initialize=True,expected_generation=0,
                          ack_private_store=True)

if __name__ == "__main__":
    unittest.main()
