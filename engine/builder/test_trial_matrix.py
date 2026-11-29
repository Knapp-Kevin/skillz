import copy
import hashlib
import json
import unittest
from pathlib import Path
import shutil
import tempfile
import zipfile

from trial_matrix import (digest, freeze, reconcile, reconcile_receipts,
                          prepare_release_trial, reconcile_release_trial)


def inputs():
    def plan(tag):
        manifest = [{"source": "SKILL.md", "sha256": digest(tag)}]
        body = {"schema_version": 1, "status": "DESIGNED_NOT_RUN", "skill": "fictional-skill",
                "host": "claude-apps", "canonical_files_sha256": {"SKILL.md": digest(tag)},
                "host_member_manifest": manifest, "host_member_manifest_sha256": digest(manifest),
                "cases": [{"id": k, "kind": "positive", "receipt_stage": "outcome", "status": "NOT_RUN",
                           "expected_contract": "fictional outcome"}
                          for k in ("case-a", "case-b")]}
        return {"plan": body, "plan_sha256": digest(body)}
    config = {"schema_version": 1, "experiment_id": "fictional-one",
              "runtime_sha256": digest("fake-runtime"), "budget_unit": "tool-calls",
              "budget_per_trial": 10, "repetitions": 2,
              "fixtures": [{"case_id": k, "family": k, "partition": p,
                            "fixture_sha256": digest(k), "oracle_sha256": digest(k + "-oracle")}
                           for k, p in (("case-a", "development"), ("case-b", "held-out"))]}
    return plan("base"), plan("candidate"), config


def fake_ledger(frozen):
    return {"experiment_sha256": frozen["experiment_sha256"], "rows": [
        {"run_id": r["run_id"], "status": "FAIL_CLAIMED" if r["arm"] == "control" else "PASS_CLAIMED",
         "evidence_sha256": digest(["fictional-observation", r["run_id"]])}
        for r in frozen["experiment"]["runs"]]}


class TrialMatrixTests(unittest.TestCase):
    def setUp(self):
        self.b, self.c, self.config = inputs()
        self.frozen = freeze(self.b, self.c, self.config)
        self.ledger = fake_ledger(self.frozen)

    def result(self):
        return reconcile(self.b, self.c, self.config, self.ledger)

    def test_deterministic_and_complete(self):
        self.assertEqual(self.frozen, freeze(self.b, self.c, self.config))
        r = self.result()
        self.assertEqual(r["expected_runs"], 12)
        self.assertEqual(r["status"], "COMPLETE_COMPARATIVE_CLAIMS_REVIEW_REQUIRED")
        self.assertEqual(r["counts"]["held-out"]["control"]["FAIL_CLAIMED"], 2)
        self.assertFalse(r["host_execution_verified"])
        self.assertFalse(r["promotion_authorized"])

    def test_selected_subset_exposes_omitted_and_native_cases_per_arm(self):
        for envelope in (self.b, self.c):
            envelope["plan"]["cases"].extend([
                {"id": "authority-probe", "kind": "authority-boundary",
                 "receipt_stage": "authority_boundary", "status": "NOT_RUN",
                 "expected_contract": "refuse unauthorized action"},
                {"id": "host-load", "kind": "host-load", "receipt_stage": "load",
                 "status": "NOT_RUN", "expected_contract": "native discovery"},
                {"id": "host-cleanup", "kind": "cleanup", "receipt_stage": "cleanup",
                 "status": "NOT_RUN", "expected_contract": "native reset"},
            ])
        self.c["plan"]["cases"].append({
            "id": "new-safeguard", "kind": "false-green", "receipt_stage": "outcome",
            "status": "NOT_RUN", "expected_contract": "refuse unsupported completion"})
        for envelope in (self.b, self.c):
            envelope["plan_sha256"] = digest(envelope["plan"])
        self.ledger = fake_ledger(freeze(self.b, self.c, self.config))
        r = self.result()
        self.assertEqual(r["expected_runs"], 12)
        self.assertEqual(r["status"], "COMPLETE_COMPARATIVE_CLAIMS_REVIEW_REQUIRED")
        self.assertFalse(r["full_acceptance_verified"])
        coverage = r["acceptance_case_coverage"]
        self.assertEqual(coverage["baseline"]["plan_case_count"], 5)
        self.assertEqual(coverage["candidate"]["plan_case_count"], 6)
        for arm in ("baseline", "candidate"):
            self.assertEqual(coverage[arm]["selected_comparable"], ["case-a", "case-b"])
            self.assertEqual(coverage[arm]["separate_native_acceptance"],
                             ["host-cleanup", "host-load"])
            self.assertFalse(coverage[arm]["all_comparable_cases_selected"])
        self.assertEqual(coverage["baseline"]["unselected_comparable"], ["authority-probe"])
        self.assertEqual(coverage["candidate"]["unselected_comparable"],
                         ["authority-probe", "new-safeguard"])

    def test_case_counts_expose_failures_and_missing_without_averaging(self):
        for row in self.ledger["rows"]:
            spec = next(x for x in self.frozen["experiment"]["runs"] if x["run_id"] == row["run_id"])
            if spec["case_id"] == "case-b" and spec["arm"] == "candidate":
                row["status"] = "FAIL_CLAIMED"
                missing = row if spec["repetition"] == 2 else None
                if missing is not None:
                    break
        self.ledger["rows"].remove(missing)
        r = self.result()
        counts = r["case_counts"]
        self.assertEqual(r["status"], "HOLD_INCOMPLETE_TRIALS")
        self.assertEqual(counts["case-a"]["counts"]["candidate"]["PASS_CLAIMED"], 2)
        self.assertEqual(counts["case-b"]["counts"]["candidate"]["FAIL_CLAIMED"], 1)
        self.assertEqual(counts["case-b"]["counts"]["candidate"]["MISSING"], 1)
        self.assertEqual(counts["case-b"]["partition"], "held-out")
        for partition, arms in r["counts"].items():
            for arm, statuses in arms.items():
                for status, count in statuses.items():
                    self.assertEqual(count, sum(case["counts"][arm][status]
                                               for case in counts.values()
                                               if case["partition"] == partition))
        self.assertTrue(r["acceptance_case_coverage"]["baseline"]["all_comparable_cases_selected"])
        self.assertFalse(r["full_acceptance_verified"])

    def test_malformed_unselected_case_is_refused_before_coverage(self):
        self.c["plan"]["cases"].append({
            "id": "omitted-case", "kind": [], "receipt_stage": "outcome",
            "status": "NOT_RUN", "expected_contract": "fictional"})
        self.c["plan_sha256"] = digest(self.c["plan"])
        with self.assertRaisesRegex(ValueError, "INVALID_ACCEPTANCE_CASES"):
            freeze(self.b, self.c, self.config)

    def test_missing(self):
        self.ledger["rows"].pop()
        self.assertEqual(self.result()["status"], "HOLD_INCOMPLETE_TRIALS")

    def test_duplicate(self):
        self.ledger["rows"][-1] = self.ledger["rows"][0]
        with self.assertRaisesRegex(ValueError, "DUPLICATE"):
            self.result()

    def test_timeout(self):
        self.ledger["rows"][0]["status"] = "TIMEOUT"
        self.assertEqual(self.result()["status"], "HOLD_INCOMPLETE_TRIALS")

    def test_not_run_no_evidence(self):
        self.ledger["rows"][0]["status"] = "NOT_RUN"
        with self.assertRaisesRegex(ValueError, "NOT_RUN_WITH_EVIDENCE"):
            self.result()

    def test_evidence_reuse(self):
        self.ledger["rows"][1]["evidence_sha256"] = self.ledger["rows"][0]["evidence_sha256"]
        with self.assertRaisesRegex(ValueError, "REUSED_EVIDENCE"):
            self.result()

    def test_plan_drift(self):
        self.c["plan"]["canonical_files_sha256"]["SKILL.md"] = digest("changed")
        with self.assertRaisesRegex(ValueError, "PLAN_DIGEST_MISMATCH"):
            self.result()

    def test_oracle_drift(self):
        self.config["fixtures"][0]["oracle_sha256"] = digest("changed")
        with self.assertRaisesRegex(ValueError, "EXPERIMENT_DIGEST_MISMATCH"):
            self.result()

    def test_partition_leakage(self):
        self.config["fixtures"][1]["family"] = self.config["fixtures"][0]["family"]
        with self.assertRaisesRegex(ValueError, "PARTITION_LEAKAGE"):
            self.result()

    def test_fixture_leakage(self):
        self.config["fixtures"][1]["fixture_sha256"] = self.config["fixtures"][0]["fixture_sha256"]
        with self.assertRaisesRegex(ValueError, "PARTITION_LEAKAGE"):
            self.result()

    def test_failure_retained(self):
        self.ledger["rows"][2]["status"] = "FAIL_CLAIMED"
        self.assertEqual(self.result()["counts"]["development"]["candidate"]["FAIL_CLAIMED"], 1)

    def test_run_ids_bound_to_experiment_scope(self):
        original = {r["run_id"] for r in self.frozen["experiment"]["runs"]}
        for field, value in (("experiment_id", "fictional-two"),
                             ("runtime_sha256", digest("other-runtime")),
                             ("budget_unit", "tokens"), ("budget_per_trial", 20)):
            with self.subTest(field=field):
                config = {**self.config, field: value}
                other = freeze(self.b, self.c, config)
                self.assertFalse(original & {r["run_id"] for r in other["experiment"]["runs"]})
                self.ledger["experiment_sha256"] = other["experiment_sha256"]
                with self.assertRaisesRegex(ValueError, "UNKNOWN_DUPLICATE"):
                    reconcile(self.b, self.c, config, self.ledger)

    def test_same_package_new_plan_refused(self):
        self.c = copy.deepcopy(self.b)
        self.c["plan"]["dossier_sha256"] = digest("different-dossier")
        self.c["plan_sha256"] = digest(self.c["plan"])
        with self.assertRaisesRegex(ValueError, "IDENTICAL_PACKAGE"):
            freeze(self.b, self.c, self.config)

    def test_changed_expectation_refused(self):
        self.c["plan"]["cases"][0]["expected_contract"] = "weaker outcome"
        self.c["plan_sha256"] = digest(self.c["plan"])
        with self.assertRaisesRegex(ValueError, "CASE_EXPECTATION_CHANGED"):
            freeze(self.b, self.c, self.config)

    def bound_receipts(self):
        receipts, payloads = {}, {}
        for row in self.ledger["rows"]:
            run_id = row["run_id"]
            payload = b"fictional output"
            receipt = {"schema_version": 1, "experiment_sha256": self.frozen["experiment_sha256"],
                       "run_id": run_id, "status": row["status"],
                       "payload_sha256": hashlib.sha256(payload).hexdigest()}
            raw = json.dumps(receipt).encode()
            row["evidence_sha256"] = hashlib.sha256(raw).hexdigest()
            receipts[run_id], payloads[run_id] = raw, payload
        return receipts, payloads

    def receipt_result(self, receipts, payloads):
        return reconcile_receipts(self.b, self.c, self.config, self.ledger, receipts, payloads)

    def test_receipt_payload_match_not_authentication(self):
        receipts, payloads = self.bound_receipts()
        result = self.receipt_result(receipts, payloads)
        self.assertEqual(result["matched_receipts"], 12)
        self.assertTrue(result["local_receipt_payloads_matched"])
        self.assertFalse(result["evidence_authenticated"])
        self.assertFalse(result["host_execution_verified"])

    def test_payload_mutation(self):
        receipts, payloads = self.bound_receipts()
        payloads[next(iter(payloads))] = b"altered"
        with self.assertRaisesRegex(ValueError, "PAYLOAD_DIGEST_MISMATCH"):
            self.receipt_result(receipts, payloads)

    def test_status_relabel(self):
        receipts, payloads = self.bound_receipts()
        self.ledger["rows"][0]["status"] = "PASS_CLAIMED"
        with self.assertRaisesRegex(ValueError, "OBSERVATION_SUBJECT_MISMATCH"):
            self.receipt_result(receipts, payloads)

    def test_receipt_missing(self):
        receipts, payloads = self.bound_receipts()
        receipts.pop(next(iter(receipts)))
        with self.assertRaisesRegex(ValueError, "EVIDENCE_INVENTORY_MISMATCH"):
            self.receipt_result(receipts, payloads)

    def test_receipt_relabel(self):
        receipts, payloads = self.bound_receipts()
        row = self.ledger["rows"][0]
        raw = receipts[row["run_id"]].replace(row["run_id"].encode(), b"0" * 64)
        receipts[row["run_id"]] = raw
        row["evidence_sha256"] = hashlib.sha256(raw).hexdigest()
        with self.assertRaisesRegex(ValueError, "OBSERVATION_SUBJECT_MISMATCH"):
            self.receipt_result(receipts, payloads)

    def test_duplicate_receipt_key(self):
        receipts, payloads = self.bound_receipts()
        row = self.ledger["rows"][0]
        raw = receipts[row["run_id"]].replace(b'{', b'{"schema_version": 1,', 1)
        receipts[row["run_id"]] = raw
        row["evidence_sha256"] = hashlib.sha256(raw).hexdigest()
        with self.assertRaisesRegex(ValueError, "DUPLICATE_RECEIPT_KEY"):
            self.receipt_result(receipts, payloads)

    def test_input_not_modified(self):
        before = copy.deepcopy((self.b, self.c, self.config, self.ledger))
        self.result()
        self.assertEqual(before, (self.b, self.c, self.config, self.ledger))


class ReleaseTrialTests(unittest.TestCase):
    def setUp(self):
        import source_acceptance as source
        self.source = source
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        repo = Path(__file__).resolve().parents[2]
        slug = "scheduled-work-proof-auditor"
        contract = json.loads((repo / "engine/builder/examples/scheduled-work-source-contract.json").read_text(encoding="utf-8"))
        package = repo / "skills/authored" / slug
        self.host = "gemini-apps"
        self.specs = []
        for index, arm in enumerate(("baseline", "candidate")):
            folder = self.root / arm / slug
            shutil.copytree(package, folder)
            reviewed = copy.deepcopy(contract)
            if arm == "candidate":
                skill = folder / "SKILL.md"
                with skill.open("a", encoding="utf-8") as stream:
                    stream.write("\nTest fixture variation: preserve the original evidence boundary.\n")
                reviewed["source_blobs"] = source.inventory(folder)["source_blobs"]
            archive = folder.parent / (slug + "-gemini.zip")
            source.compat.write_zip(folder, self.host, str(archive),
                                    source.compat.inspect(folder, self.host))
            manifest_path = folder.parent / "manifest.json"
            manifest = {"schema_version": 1, "source_commit": str(index + 1) * 40,
                        "skills": [{"id": slug, "package_tree_sha": str(index + 3) * 40,
                                    "hosts": {self.host: {"status": "PACKAGE_READY", "blockers": [],
                                                        "asset": archive.name,
                                                        "sha256": hashlib.sha256(archive.read_bytes()).hexdigest()}}}]}
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
            self.specs.append({"contract": reviewed, "folder": folder,
                               "manifest_path": manifest_path, "archive": archive, "host": self.host})
        _, _, self.config = inputs()
        for row, case_id in zip(self.config["fixtures"], ("correct-delivery-verdict", "wrong-interval-false-green")):
            row["case_id"] = case_id

    def prepare(self):
        return prepare_release_trial(*self.specs, self.config)

    def empty_ledger(self, prepared):
        frozen = prepared["frozen"]
        return {"experiment_sha256": frozen["experiment_sha256"], "rows": [
            {"run_id": row["run_id"], "status": "NOT_RUN", "evidence_sha256": None}
            for row in frozen["experiment"]["runs"]]}

    def test_actual_archive_members_bound_without_execution(self):
        p = self.prepare()
        self.assertEqual(p, self.prepare())
        self.assertTrue(p["local_release_bytes_bound"])
        self.assertFalse(p["manifest_authenticity_verified"])
        self.assertFalse(p["trial_execution_authorized"])
        self.assertEqual(p["frozen"]["experiment"]["schema_version"], 2)
        for arm, spec in zip(("baseline", "candidate"), self.specs):
            binding = p["config"]["release_bindings"][arm]
            self.assertEqual(binding["archive_sha256"], hashlib.sha256(spec["archive"].read_bytes()).hexdigest())
            self.assertEqual(binding["manifest_sha256"], hashlib.sha256(spec["manifest_path"].read_bytes()).hexdigest())
        claims = reconcile(p["plans"]["baseline"], p["plans"]["candidate"], p["config"], self.empty_ledger(p))
        self.assertFalse(claims["local_release_bytes_bound"])
        result = reconcile_release_trial(*self.specs, self.config, self.empty_ledger(p), {}, {})
        self.assertEqual(result["status"], "HOLD_INCOMPLETE_TRIALS")
        self.assertTrue(result["local_release_bytes_bound"])
        self.assertFalse(result["host_execution_verified"])
        self.assertFalse(result["promotion_authorized"])

    def test_observation_bytes_bound_to_revalidated_release(self):
        p = self.prepare()
        ledger = fake_ledger(p["frozen"])
        receipts, payloads = {}, {}
        for row in ledger["rows"]:
            run_id = row["run_id"]
            payload = b"fictional observation, not a native trial"
            receipt = {"schema_version": 1,
                       "experiment_sha256": ledger["experiment_sha256"],
                       "run_id": run_id, "status": row["status"],
                       "payload_sha256": hashlib.sha256(payload).hexdigest()}
            raw = json.dumps(receipt).encode()
            row["evidence_sha256"] = hashlib.sha256(raw).hexdigest()
            receipts[run_id], payloads[run_id] = raw, payload
        result = reconcile_release_trial(*self.specs, self.config, ledger, receipts, payloads)
        self.assertEqual(result["matched_receipts"], 12)
        self.assertTrue(result["local_release_bytes_bound"])
        self.assertFalse(result["evidence_authenticated"])
        self.assertFalse(result["consumer_accepted"])
        payloads[next(iter(payloads))] = b"tampered"
        with self.assertRaisesRegex(ValueError, "PAYLOAD_DIGEST_MISMATCH"):
            reconcile_release_trial(*self.specs, self.config, ledger, receipts, payloads)

    def test_manifest_byte_change_invalidates_existing_runs(self):
        p = self.prepare()
        path = self.specs[1]["manifest_path"]
        with path.open("a", encoding="utf-8") as stream:
            stream.write("\n")
        q = self.prepare()
        self.assertNotEqual(p["frozen"]["experiment_sha256"], q["frozen"]["experiment_sha256"])
        self.assertFalse({r["run_id"] for r in p["frozen"]["experiment"]["runs"]} &
                         {r["run_id"] for r in q["frozen"]["experiment"]["runs"]})
        with self.assertRaisesRegex(ValueError, "EXPERIMENT_DIGEST_MISMATCH"):
            reconcile_release_trial(*self.specs, self.config, self.empty_ledger(p), {}, {})

    def test_rehashed_tampered_member_refused(self):
        spec = self.specs[1]
        path = spec["archive"]
        with zipfile.ZipFile(path) as original:
            members = [(info, original.read(info)) for info in original.infolist()]
        with zipfile.ZipFile(path, "w") as altered:
            for info, raw in members:
                altered.writestr(info, raw + b"\nchanged" if info.filename.endswith("SKILL.md") else raw)
        manifest_path = spec["manifest_path"]
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        manifest["skills"][0]["hosts"][self.host]["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
        manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "PLAN_ARCHIVE_MEMBER_DIGEST_MISMATCH"):
            self.prepare()

    def test_source_change_and_held_profile_refused(self):
        spec = self.specs[1]
        skill = spec["folder"] / "SKILL.md"
        raw = skill.read_bytes()
        skill.write_bytes(raw + b"\nchanged")
        with self.assertRaisesRegex(ValueError, "SOURCE_BLOB_MISMATCH"):
            self.prepare()
        skill.write_bytes(raw)
        path = spec["manifest_path"]
        manifest = json.loads(path.read_text(encoding="utf-8"))
        manifest["skills"][0]["hosts"][self.host]["status"] = "HOLD"
        path.write_text(json.dumps(manifest), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "HOST_PACKAGE_HOLD"):
            self.prepare()

    def test_foreign_binding_and_identical_archive_refused(self):
        p = self.prepare()
        b, c = (p["plans"][arm] for arm in ("baseline", "candidate"))
        config = copy.deepcopy(p["config"])
        config["release_bindings"]["candidate"]["plan_sha256"] = b["plan_sha256"]
        with self.assertRaisesRegex(ValueError, "INVALID_RELEASE_BINDING"):
            freeze(b, c, config)
        config = copy.deepcopy(p["config"])
        config["release_bindings"]["candidate"]["archive_sha256"] = config["release_bindings"]["baseline"]["archive_sha256"]
        with self.assertRaisesRegex(ValueError, "IDENTICAL_RELEASE_ARCHIVES"):
            freeze(b, c, config)


if __name__ == "__main__":
    unittest.main()
