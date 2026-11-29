"""Controller-side input projection tests; no actual process isolation."""
import copy
import unittest
from unittest.mock import patch

import trial_custody as custody
import trial_matrix as matrix
from test_trial_matrix import inputs


class CustodyTests(unittest.TestCase):
    def setUp(self):
        self.b, self.c, self.config = inputs()
        self.runtime = b"fictional controller environment"
        self.fixtures = {"case-a": b"development task", "case-b": b"held-out task"}
        self.oracles = {"case-a": b"private oracle a", "case-b": b"private oracle b"}
        self.config["runtime_sha256"] = custody.sha(self.runtime)
        self.repin()
        self.commitment = self.commit()
        self.frozen = matrix.freeze(self.b, self.c, self.config)

    def repin(self):
        for row in self.config["fixtures"]:
            case = row["case_id"]
            row["fixture_sha256"] = custody.sha(self.fixtures[case])
            row["oracle_sha256"] = custody.sha(self.oracles[case])

    def args(self):
        return self.config, self.runtime, self.fixtures, self.oracles

    def commit(self):
        return custody.precommit(*self.args())

    def prepare(self):
        return custody.prepare(self.b, self.c, *self.args(), self.commitment)

    def projection(self, run_id):
        return custody.trial_input(self.b, self.c, *self.args(), self.commitment,
                                   self.frozen["experiment_sha256"], run_id)

    def test_development_view_withholds_heldout_and_all_oracles(self):
        view = custody.development_inputs(*self.args(), self.commitment)
        self.assertEqual(view, {"case-a": b"development task"})
        view["case-a"] = b"changed"
        self.assertEqual(custody.development_inputs(*self.args(), self.commitment),
                         {"case-a": b"development task"})

    def test_each_arm_gets_same_fixture_only(self):
        for row in self.frozen["experiment"]["runs"]:
            self.assertEqual(self.projection(row["run_id"]), self.fixtures[row["case_id"]])
        with self.assertRaisesRegex(ValueError, "UNKNOWN_CUSTODY_RUN"):
            self.projection("f" * 64)

    def test_rehashed_oracle_or_fixture_cannot_replace_precommit(self):
        for store in (self.fixtures, self.oracles):
            with self.subTest(store=store):
                original = store["case-b"]
                store["case-b"] = b"changed and rehashed"
                with self.assertRaisesRegex(ValueError, "CUSTODY_DIGEST_MISMATCH"):
                    self.prepare()
                self.repin()
                with self.assertRaisesRegex(ValueError, "CUSTODY_PRECOMMIT_MISMATCH"):
                    self.prepare()
                store["case-b"] = original
                self.repin()

    def test_runtime_and_budget_are_precommitted(self):
        self.runtime = b"changed runtime"
        self.config["runtime_sha256"] = custody.sha(self.runtime)
        with self.assertRaisesRegex(ValueError, "CUSTODY_PRECOMMIT_MISMATCH"):
            self.prepare()
        self.runtime = b"fictional controller environment"
        self.config["runtime_sha256"] = custody.sha(self.runtime)
        self.config["budget_per_trial"] += 1
        with self.assertRaisesRegex(ValueError, "CUSTODY_PRECOMMIT_MISMATCH"):
            self.prepare()

    def test_candidate_drift_invalidates_projection_not_input_precommit(self):
        self.c["plan"]["canonical_files_sha256"]["SKILL.md"] = matrix.digest("new")
        self.c["plan"]["host_member_manifest"][0]["sha256"] = matrix.digest("new")
        self.c["plan"]["host_member_manifest_sha256"] = matrix.digest(self.c["plan"]["host_member_manifest"])
        self.c["plan_sha256"] = matrix.digest(self.c["plan"])
        self.assertEqual(self.commit(), self.commitment)
        with self.assertRaisesRegex(ValueError, "CUSTODY_EXPERIMENT_MISMATCH"):
            self.projection(self.frozen["experiment"]["runs"][0]["run_id"])

    def test_inventory_and_role_collisions_refused(self):
        missing = self.oracles.pop("case-b")
        with self.assertRaisesRegex(ValueError, "CUSTODY_INVENTORY_MISMATCH"):
            self.commit()
        self.oracles["case-b"] = missing
        self.oracles["case-a"] = self.fixtures["case-b"]
        self.repin()
        with self.assertRaisesRegex(ValueError, "CUSTODY_ROLE_COLLISION"):
            self.commit()

    def test_same_oracle_allowed_cross_partition_and_order_independent(self):
        self.oracles["case-b"] = self.oracles["case-a"]
        self.repin()
        digest = self.commit()
        self.config["fixtures"].reverse()
        self.assertEqual(self.commit(), digest)
        self.config["fixtures"][0]["family"] = self.config["fixtures"][1]["family"]
        with self.assertRaisesRegex(ValueError, "PARTITION_LEAKAGE"):
            self.commit()

    def test_size_bounds_and_unauthenticated_status(self):
        result = self.prepare()
        self.assertTrue(result["controller_input_bytes_matched"])
        self.assertEqual(result["status"], "CONTROLLER_INPUT_BYTES_MATCHED_NOT_RUN")
        for key in ("commitment_timing_verified", "independent_custody_verified",
                    "host_isolation_verified", "execution_authorized"):
            self.assertFalse(result[key])
        with patch.object(custody, "MAX_ITEM_BYTES", 1):
            with self.assertRaisesRegex(ValueError, "INVALID_CUSTODY_BYTES"):
                self.commit()
        with patch.object(custody, "MAX_TOTAL_BYTES", len(self.runtime)):
            with self.assertRaisesRegex(ValueError, "CUSTODY_SIZE_LIMIT"):
                self.commit()

    def test_release_config_preserves_precommit_and_binds_experiment(self):
        bound = copy.deepcopy(self.config)
        bound["schema_version"] = 2
        bound["release_bindings"] = {}
        for arm, plan in (("baseline", self.b), ("candidate", self.c)):
            bound["release_bindings"][arm] = {
                "plan_sha256": plan["plan_sha256"], "manifest_sha256": matrix.digest(arm + "manifest"),
                "archive_sha256": matrix.digest(arm + "archive"), "source_commit": "1" * 40,
                "package_tree_sha": "2" * 40, "asset": "fictional-skill-claude.zip",
                "receipt_sha256": matrix.digest(arm + "receipt")}
        self.config = bound
        self.assertEqual(self.commit(), self.commitment)
        result = self.prepare()
        self.assertNotEqual(result["experiment_sha256"], self.frozen["experiment_sha256"])
        self.assertFalse(result["independent_custody_verified"])


if __name__ == "__main__":
    unittest.main()
