"""Synthetic lifecycle tests; no real consumer data or scheduler."""
import copy
from pathlib import Path
import sys
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import lifecycle
import state

class LifecycleTests(unittest.TestCase):
    def setUp(self):
        self.scope = dict(collection_id="collection-one",root_id="root-one",
                          principal_id="principal-one",audience_id="audience-one")
        self.ledger = dict(setup_id="setup-one",scope=self.scope,generation=0,
                           gates=dict.fromkeys(lifecycle.GATES),units={},sealed=False)

    def step(self, event, key=None, receipt=None, **changes):
        args = dict(scope=self.scope,setup_id="setup-one",
                    expected_generation=self.ledger["generation"],
                    current_authority=True,event=event,key=key,receipt=receipt)
        result = lifecycle.advance(self.ledger, **{**args, **changes})
        if "ledger" in result:
            self.ledger = result["ledger"]
        return result

    def boot(self):
        self.step("gate","installation","receipt-install")
        self.step("gate","recovery","receipt-recovery")

    def test_full_initial_lifecycle(self):
        self.assertEqual(lifecycle.phase(self.ledger),"BOOTSTRAP")
        self.boot()
        self.assertEqual(lifecycle.phase(self.ledger),"INITIALIZING")
        self.step("add","unit-one")
        self.step("seal",receipt="receipt-inventory")
        self.assertEqual(lifecycle.phase(self.ledger),"INITIALIZING")
        self.step("accept","unit-one","receipt-unit")
        self.step("gate","index","receipt-index")
        self.assertEqual(lifecycle.phase(self.ledger),"BASELINE_VERIFICATION")
        self.step("gate","retrieval","receipt-retrieval")
        self.assertEqual(self.step("gate","cold_walk","receipt-walk")["phase"],"MAINTAINING")

    def test_no_false_completion_or_unauthorized_transition(self):
        self.boot()
        self.step("add","unit-one")
        self.step("seal",receipt="receipt-inventory")
        with self.assertRaises(state.Refused):
            self.step("gate","index","receipt-index")
        with self.assertRaises(state.Refused):
            self.step("add","unit-two")
        before=copy.deepcopy(self.ledger)
        self.assertEqual(self.step("accept","unit-one","receipt-unit",
                                   current_authority=False),
                         {"status":"ACCESS_HOLD","written":False})
        self.assertEqual(self.ledger,before)

    def test_hold_retry_replay_and_generation(self):
        self.boot()
        self.step("add","unit-one")
        self.step("seal",receipt="receipt-inventory")
        self.step("hold","unit-one","receipt-held")
        self.step("retry","unit-one")
        self.step("accept","unit-one","receipt-unit")
        self.assertEqual(self.step("accept","unit-one","receipt-unit")["status"],"ALREADY_APPLIED")
        with self.assertRaises(state.Refused):
            self.step("accept","unit-one","receipt-other")
        with self.assertRaises(state.Refused):
            self.step("gate","index","receipt-index",expected_generation=0)
        with self.assertRaises(state.Refused):
            self.step("gate","index","receipt-index",scope={**self.scope,"root_id":"other-root"})

if __name__ == "__main__":
    unittest.main()
