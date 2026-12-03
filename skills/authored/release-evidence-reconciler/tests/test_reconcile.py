"""Synthetic release provenance failures. No installer, network, or signature verifier."""
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "reconcile.py"
spec = importlib.util.spec_from_file_location("reconcile", SCRIPT)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
SRC = "a" * 40
OTHER = "b" * 40
PAYLOAD = b"FICTIONAL_RELEASE_PAYLOAD_V1\n"
DIGEST = hashlib.sha256(PAYLOAD).hexdigest()
DIFFERENT = hashlib.sha256(b"tampered").hexdigest()


def fixture():
    return {
        "schema_version": 1,
        "expected_channels": ["linux_x64"],
        "source": {"repository": "fictional/release", "commit": SRC,
                   "tag": "v0.1.0", "tag_target": SRC},
        "build": {"source_commit": SRC, "run_id": "synthetic_run_101",
                  "conclusion": "success", "checks_complete": True,
                  "required_checks": [{"name": "unit", "app": "actions"},
                                      {"name": "security", "app": "security"}],
                  "checks": [{"name": "unit", "app": "actions",
                              "state": "success", "head_sha": SRC},
                             {"name": "security", "app": "security",
                              "state": "success", "head_sha": SRC}]},
        "channels": [{"id": "linux_x64", "platform": "linux",
                      "architecture": "x86_64",
                      "filename": "fictional-installer.txt",
                      "build_sha256": DIGEST,
                      "published_sha256_claim": DIGEST,
                      "provenance": {"status": "reported_verified",
                                     "subject_sha256": DIGEST,
                                     "source_commit": SRC,
                                     "repository": "fictional/release",
                                     "verifier_receipt": "fictional-verifier-result"},
                      "install": {"status": "reported_pass",
                                  "artifact_sha256": DIGEST,
                                  "receipt": "fictional-installed-smoke"}}]
    }


class ReleaseEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / "fictional-installer.txt").write_bytes(PAYLOAD)

    def inspect(self, data=None):
        return m.inspect(fixture() if data is None else data, self.root)

    def hold(self, phrase, data):
        with self.assertRaisesRegex(m.Invalid, phrase):
            self.inspect(data)

    def test_all_declared_stages_match_bytes_but_not_external_authority(self):
        result = self.inspect()
        self.assertEqual(result["status"],
                         "LOCAL_BYTE_CHAIN_MATCHED_UNTRUSTED_RECEIPTS")
        self.assertEqual(result["local_artifacts"][0]["actual_local_sha256"], DIGEST)
        for field in ("build_provider_authenticated",
                      "external_attestation_signature_verified_by_this_tool",
                      "publisher_or_download_origin_authenticated",
                      "installer_execution_observed_by_this_tool",
                      "installed_product_accepted", "release_authorized"):
            self.assertFalse(result[field], field)

    def test_real_local_byte_change_blocks_claimed_digest(self):
        (self.root / "fictional-installer.txt").write_bytes(b"tampered")
        result = self.inspect()
        self.assertEqual(result["status"], "BLOCKED_CONTRADICTORY_EVIDENCE")
        self.assertIn("LOCAL_PUBLISHED_BYTES_DIGEST_DIFFERS:linux_x64",
                      result["blockers"])

    def test_missing_published_bytes_holds(self):
        (self.root / "fictional-installer.txt").unlink()
        result = self.inspect()
        self.assertEqual(result["status"], "HOLD_INCOMPLETE_EVIDENCE")
        self.assertIn("LOCAL_ARTIFACT_UNAVAILABLE_OR_UNSAFE:linux_x64",
                      result["holds"])

    def test_build_digest_claim_conflicts_with_publisher(self):
        data = fixture()
        data["channels"][0]["published_sha256_claim"] = DIFFERENT
        self.assertIn("DECLARED_BUILD_PUBLISH_DIGEST_DIFFER:linux_x64",
                      self.inspect(data)["blockers"])

    def test_tag_does_not_resolve_to_shipped_source(self):
        data = fixture()
        data["source"]["tag_target"] = OTHER
        self.assertIn("TAG_TARGET_DIFFERS_FROM_SOURCE",
                      self.inspect(data)["blockers"])

    def test_build_source_differs_from_tag_commit(self):
        data = fixture()
        data["build"]["source_commit"] = OTHER
        self.assertIn("BUILD_SOURCE_DIFFERS_FROM_RELEASE",
                      self.inspect(data)["blockers"])

    def test_build_failed_is_not_release_ready(self):
        data = fixture()
        data["build"]["conclusion"] = "failure"
        self.assertIn("BUILD_REPORTED_FAILED", self.inspect(data)["blockers"])

    def test_build_pending_unknown_are_evidence_holds(self):
        for state in ("pending", "unknown"):
            with self.subTest(state=state):
                data = fixture()
                data["build"]["conclusion"] = state
                self.assertIn("BUILD_SUCCESS_NOT_OBSERVED",
                              self.inspect(data)["holds"])

    def test_required_check_failure_is_blocking(self):
        data = fixture()
        data["build"]["checks"][0]["state"] = "failure"
        self.assertIn("REQUIRED_CHECK_REPORTED_FAILED:unit@actions",
                      self.inspect(data)["blockers"])

    def test_required_check_non_success_is_not_passing(self):
        for state in ("pending", "cancelled", "skipped", "neutral", "unknown"):
            with self.subTest(state=state):
                data = fixture()
                data["build"]["checks"][0]["state"] = state
                self.assertIn("REQUIRED_CHECK_NOT_SUCCESS:unit@actions",
                              self.inspect(data)["holds"])

    def test_check_on_earlier_sha_requires_rerun(self):
        data = fixture()
        data["build"]["checks"][0]["head_sha"] = OTHER
        self.assertIn("REQUIRED_CHECK_STALE_HEAD:unit@actions",
                      self.inspect(data)["holds"])

    def provider_checks(self):
        data = fixture()
        names = ("Socket Security: Pull Request Alerts", "Socket Security: Project Report")
        data["build"]["required_checks"] = [{"name": n, "app": "socket-security"} for n in names]
        data["build"]["checks"] = [{**c, "head_sha": SRC, "state": "success"}
                                    for c in data["build"]["required_checks"]]
        return data

    def test_exact_provider_display_names_and_local_bytes(self):
        result = self.inspect(self.provider_checks())
        self.assertEqual(result["status"], "LOCAL_BYTE_CHAIN_MATCHED_UNTRUSTED_RECEIPTS")
        self.assertEqual(result["local_artifacts"][0]["actual_local_sha256"], DIGEST)
        self.assertFalse(result["release_authorized"])

    def test_display_name_near_matches_and_app_mismatch_hold(self):
        data = self.provider_checks()
        check = data["build"]["checks"][0]
        original = check.copy()
        for replacement in ("Socket Security: Pull  Request Alerts",
                            "socket Security: Pull Request Alerts",
                            "Socket Security: PullRequest Alerts"):
            check["name"] = replacement
            result = self.inspect(data)
            self.assertEqual(result["status"], "HOLD_INCOMPLETE_EVIDENCE")
            self.assertIn("REQUIRED_CHECK_MISSING:" + original["name"] + "@socket-security",
                          result["holds"])
        check.update(original, app="different-app")
        self.assertEqual(self.inspect(data)["status"], "HOLD_INCOMPLETE_EVIDENCE")

    def test_display_names_reject_controls_edge_space_and_oversize(self):
        for name in ("", " ", " CI", "CI ", "CI\npass", "CI\tpass",
                     "CI\x00", "CI\u202e", "CI\u200b", "x" * 129, None):
            with self.subTest(name=name):
                for field in ("required_checks", "checks"):
                    data = self.provider_checks()
                    data["build"][field][0]["name"] = name
                    self.hold("invalid display name", data)

    def test_display_names_support_printable_unicode_without_folding(self):
        data = self.provider_checks()
        for field in ("required_checks", "checks"):
            data["build"][field][0]["name"] = "Build / café (Linux)"
        self.assertEqual(self.inspect(data)["status"],
                         "LOCAL_BYTE_CHAIN_MATCHED_UNTRUSTED_RECEIPTS")
        data["build"]["checks"][0]["name"] = "Build / cafe\u0301 (Linux)"
        self.assertEqual(self.inspect(data)["status"], "HOLD_INCOMPLETE_EVIDENCE")

    def test_same_name_wrong_provider_app_is_missing_check(self):
        data = fixture()
        data["build"]["checks"][1]["app"] = "untrusted"
        self.assertIn("REQUIRED_CHECK_MISSING:security@security",
                      self.inspect(data)["holds"])

    def test_required_security_check_not_present_is_hold(self):
        data = fixture()
        data["build"]["checks"].pop()
        self.assertIn("REQUIRED_CHECK_MISSING:security@security",
                      self.inspect(data)["holds"])

    def test_incomplete_check_inventory_holds_even_if_known_checks_green(self):
        data = fixture()
        data["build"]["checks_complete"] = False
        self.assertIn("REQUIRED_CHECK_INVENTORY_INCOMPLETE",
                      self.inspect(data)["holds"])

    def test_provenance_claimed_digest_differs(self):
        data = fixture()
        data["channels"][0]["provenance"]["subject_sha256"] = DIFFERENT
        self.assertIn("ATTESTATION_SUBJECT_DIGEST_DIFFERS:linux_x64",
                      self.inspect(data)["blockers"])

    def test_provenance_repo_mismatch_blocks(self):
        data = fixture()
        data["channels"][0]["provenance"]["repository"] = "other/repo"
        self.assertIn("ATTESTATION_SOURCE_OR_REPO_DIFFERS:linux_x64",
                      self.inspect(data)["blockers"])

    def test_provenance_source_commit_mismatch_blocks(self):
        data = fixture()
        data["channels"][0]["provenance"]["source_commit"] = OTHER
        self.assertIn("ATTESTATION_SOURCE_OR_REPO_DIFFERS:linux_x64",
                      self.inspect(data)["blockers"])

    def test_failed_provenance_claim_blocks(self):
        data = fixture()
        data["channels"][0]["provenance"]["status"] = "reported_failed"
        self.assertIn("ATTESTATION_REPORTED_FAILED:linux_x64",
                      self.inspect(data)["blockers"])

    def test_missing_provenance_verification_holds(self):
        data = fixture()
        data["channels"][0]["provenance"]["status"] = "not_run"
        self.assertIn("ATTESTATION_NOT_VERIFIED_EXTERNALLY:linux_x64",
                      self.inspect(data)["holds"])

    def test_missing_verifier_receipt_holds(self):
        data = fixture()
        data["channels"][0]["provenance"]["verifier_receipt"] = None
        self.assertIn("ATTESTATION_VERIFIER_RECEIPT_MISSING:linux_x64",
                      self.inspect(data)["holds"])

    def test_installer_reports_failure_blocks(self):
        data = fixture()
        data["channels"][0]["install"]["status"] = "reported_fail"
        self.assertIn("INSTALL_REPORTED_FAILED:linux_x64",
                      self.inspect(data)["blockers"])

    def test_unrun_install_holds(self):
        data = fixture()
        data["channels"][0]["install"]["status"] = "not_run"
        self.assertIn("INSTALL_NOT_TESTED:linux_x64",
                      self.inspect(data)["holds"])

    def test_install_receipt_missing_holds(self):
        data = fixture()
        data["channels"][0]["install"]["receipt"] = None
        self.assertIn("INSTALL_RECEIPT_MISSING:linux_x64",
                      self.inspect(data)["holds"])

    def test_install_target_digest_mismatch_blocks(self):
        data = fixture()
        data["channels"][0]["install"]["artifact_sha256"] = DIFFERENT
        self.assertIn("INSTALL_ARTIFACT_DIGEST_DIFFERS:linux_x64",
                      self.inspect(data)["blockers"])

    def test_reported_verified_not_claimed_as_signature_verification(self):
        result = self.inspect()
        self.assertFalse(result["external_attestation_signature_verified_by_this_tool"])

    def test_simulated_two_channel_release(self):
        data = fixture()
        data["channels"].append(copy.deepcopy(data["channels"][0]))
        data["expected_channels"].append("windows_x64")
        second = data["channels"][-1]
        second["id"] = "windows_x64"
        second["platform"] = "windows"
        second["filename"] = "fictional-windows.zip"
        (self.root / "fictional-windows.zip").write_bytes(PAYLOAD)
        result = self.inspect(data)
        self.assertEqual(result["declared_channel_count"], 2)
        self.assertEqual(result["status"],
                         "LOCAL_BYTE_CHAIN_MATCHED_UNTRUSTED_RECEIPTS")
        self.assertFalse(result["installed_product_accepted"])

    def test_missing_second_channel_files_prevent_full_match(self):
        data = fixture()
        data["channels"].append(copy.deepcopy(data["channels"][0]))
        data["expected_channels"].append("windows_x64")
        data["channels"][-1]["id"] = "windows_x64"
        data["channels"][-1]["filename"] = "missing-windows.zip"
        self.assertEqual(self.inspect(data)["status"], "HOLD_INCOMPLETE_EVIDENCE")

    def test_promised_windows_channel_missing_does_not_silently_pass(self):
        data = fixture()
        data["expected_channels"].append("windows_x64")
        result = self.inspect(data)
        self.assertEqual(result["status"], "HOLD_INCOMPLETE_EVIDENCE")
        self.assertIn("EXPECTED_RELEASE_CHANNEL_NOT_OBSERVED:windows_x64",
                      result["holds"])

    def test_undeclared_extra_channel_is_not_implicitly_accepted(self):
        data = fixture()
        data["channels"].append(copy.deepcopy(data["channels"][0]))
        data["channels"][-1]["id"] = "experimental"
        result = self.inspect(data)
        self.assertIn("UNDECLARED_RELEASE_CHANNEL:experimental", result["holds"])

    def test_duplicate_expected_channel_rejected(self):
        data = fixture()
        data["expected_channels"].append("linux_x64")
        self.hold("DUPLICATE_EXPECTED_CHANNEL_ID", data)

    def test_empty_expected_channel_contract_rejected(self):
        data = fixture()
        data["expected_channels"] = []
        self.hold("INVALID_EXPECTED_CHANNELS", data)

    def test_expected_channels_cannot_be_claimed_from_nonlist(self):
        data = fixture()
        data["expected_channels"] = "linux_x64"
        self.hold("INVALID_EXPECTED_CHANNELS", data)

    def test_missing_expected_channels_schema_holds(self):
        data = fixture()
        del data["expected_channels"]
        self.hold("missing required fields", data)

    def test_duplicate_channel_id_refused(self):
        data = fixture()
        data["channels"].append(copy.deepcopy(data["channels"][0]))
        self.hold("DUPLICATE_CHANNEL_ID", data)

    def test_empty_channel_inventory_is_explicit_evidence_hold(self):
        data = fixture()
        data["channels"] = []
        result = self.inspect(data)
        self.assertEqual(result["status"], "HOLD_INCOMPLETE_EVIDENCE")
        self.assertIn("EXPECTED_RELEASE_CHANNEL_NOT_OBSERVED:linux_x64",
                      result["holds"])

    def test_reject_more_than_32_channels(self):
        data = fixture()
        data["channels"] *= 33
        self.hold("INVALID_CHANNEL_COUNT", data)

    def test_duplicate_check_name_app_refused(self):
        data = fixture()
        data["build"]["checks"].append(copy.deepcopy(data["build"]["checks"][0]))
        self.hold("DUPLICATE_OBSERVED_CHECK", data)

    def test_duplicate_required_check_refused(self):
        data = fixture()
        data["build"]["required_checks"].append(
            copy.deepcopy(data["build"]["required_checks"][0]))
        self.hold("DUPLICATE_REQUIRED_CHECK", data)

    def test_nonboolean_checks_complete_refused(self):
        data = fixture()
        data["build"]["checks_complete"] = "true"
        self.hold("INVALID_CHECK_COMPLETENESS", data)

    def test_invalid_sha_refused(self):
        data = fixture()
        data["source"]["commit"] = "short"
        self.hold("full lowercase digest", data)

    def test_invalid_artifact_digest_refused(self):
        data = fixture()
        data["channels"][0]["build_sha256"] = "a" * 40
        self.hold("full lowercase digest", data)

    def test_path_escape_refused(self):
        for path in ("../secret", "dir/../secret", "/tmp/raw", "dir//file",
                     "./local.bin", "C:\\secret", "."):
            with self.subTest(path=path):
                data = fixture()
                data["channels"][0]["filename"] = path
                self.hold("INVALID_LOCAL_ARTIFACT_PATH", data)

    def test_root_symlink_refused_as_missing_evidence(self):
        alias = self.root / "alias"
        try:
            alias.symlink_to(self.root, target_is_directory=True)
        except (OSError, NotImplementedError):
            self.skipTest("symlink unavailable")
        result = m.inspect(fixture(), alias)
        self.assertEqual(result["status"], "HOLD_INCOMPLETE_EVIDENCE")

    def test_leaf_symlink_refused(self):
        target = self.root / "secret.txt"
        target.write_bytes(PAYLOAD)
        p = self.root / "fictional-installer.txt"
        p.unlink()
        try:
            p.symlink_to(target)
        except (OSError, NotImplementedError):
            self.skipTest("symlink unavailable")
        result = self.inspect()
        self.assertEqual(result["status"], "HOLD_INCOMPLETE_EVIDENCE")

    def test_nested_parent_symlink_refused(self):
        real = self.root / "real"
        real.mkdir()
        (real / "file.bin").write_bytes(PAYLOAD)
        alias = self.root / "link"
        try:
            alias.symlink_to(real, target_is_directory=True)
        except (OSError, NotImplementedError):
            self.skipTest("symlink unavailable")
        data = fixture()
        data["channels"][0]["filename"] = "link/file.bin"
        self.assertEqual(self.inspect(data)["status"], "HOLD_INCOMPLETE_EVIDENCE")

    def test_directory_not_accepted_as_artifact(self):
        d = self.root / "folder"
        d.mkdir()
        data = fixture()
        data["channels"][0]["filename"] = "folder"
        self.assertEqual(self.inspect(data)["status"], "HOLD_INCOMPLETE_EVIDENCE")

    def test_oversize_artifact_holds(self):
        p = self.root / "fictional-installer.txt"
        with p.open("wb") as f:
            f.truncate(m.MAX_ARTIFACT_BYTES + 1)
        result = self.inspect()
        self.assertEqual(result["status"], "HOLD_INCOMPLETE_EVIDENCE")

    def test_missing_root_holds(self):
        result = m.inspect(fixture(), self.root / "missing")
        self.assertEqual(result["status"], "HOLD_INCOMPLETE_EVIDENCE")

    def test_invalid_extra_root_schema_field_refused(self):
        data = fixture()
        data["automatic_publish"] = True
        self.hold("unexpected field", data)

    def test_nonfinite_and_duplicate_json_keys_refused(self):
        p = self.root / "invalid.json"
        for text, needle in (
                ('{"v":1,"v":2}', "DUPLICATE_JSON_KEY"),
                ('{"v":Infinity}', "NONFINITE_JSON")):
            with self.subTest(needle=needle):
                p.write_text(text)
                with self.assertRaisesRegex(m.Invalid, needle):
                    m.read_json(p)

    def test_manifest_symlink_refused(self):
        target = self.root / "manifest.json"
        target.write_text(json.dumps(fixture()))
        alias = self.root / "alias-manifest.json"
        try:
            alias.symlink_to(target)
        except (OSError, NotImplementedError):
            self.skipTest("symlink unavailable")
        with self.assertRaisesRegex(m.Invalid, "JSON_PATH_MISSING_OR_SYMLINKED"):
            m.read_json(alias)

    def test_cli_local_chain_success_but_not_release_authorization(self):
        p = self.root / "release.json"
        p.write_text(json.dumps(fixture()), encoding="utf8")
        process = subprocess.run(
            [sys.executable, str(SCRIPT), "--manifest", str(p),
             "--artifact-root", str(self.root), "--require-local-match"],
            capture_output=True, text=True)
        self.assertEqual(process.returncode, 0, process.stderr)
        result = json.loads(process.stdout)
        self.assertFalse(result["release_authorized"])

    def test_cli_mismatch_exits_three_when_required(self):
        p = self.root / "release.json"
        p.write_text(json.dumps(fixture()), encoding="utf8")
        (self.root / "fictional-installer.txt").write_bytes(b"tampered")
        process = subprocess.run(
            [sys.executable, str(SCRIPT), "--manifest", str(p),
             "--artifact-root", str(self.root), "--require-local-match"],
            capture_output=True, text=True)
        self.assertEqual(process.returncode, 3)

    def test_cli_source_input_error_exits_two(self):
        p = self.root / "invalid.json"
        p.write_text("{}")
        process = subprocess.run(
            [sys.executable, str(SCRIPT), "--manifest", str(p),
             "--artifact-root", str(self.root), "--require-local-match"],
            capture_output=True, text=True)
        self.assertEqual(process.returncode, 2)

    def test_aggregate_budget_counts_each_measured_occurrence(self):
        data = fixture()
        data["expected_channels"].append("second")
        second = copy.deepcopy(data["channels"][0])
        second["id"] = "second"
        data["channels"].append(second)
        with mock.patch.object(m, "MAX_TOTAL_ARTIFACT_BYTES", len(PAYLOAD)):
            result = self.inspect(data)
        self.assertEqual(result["measured_artifact_bytes"], len(PAYLOAD))
        self.assertIn("AGGREGATE_ARTIFACT_BUDGET_EXHAUSTED:second", result["holds"])
        self.assertEqual(result["status"], "HOLD_INCOMPLETE_EVIDENCE")
        self.assertIsNone(result["local_artifacts"][1]["actual_local_sha256"])

    def test_aggregate_exact_boundary_accepts_two_reads(self):
        data = fixture()
        data["expected_channels"].append("second")
        second = copy.deepcopy(data["channels"][0])
        second["id"] = "second"
        data["channels"].append(second)
        with mock.patch.object(m, "MAX_TOTAL_ARTIFACT_BYTES", 2 * len(PAYLOAD)):
            result = self.inspect(data)
        self.assertEqual(result["measured_artifact_bytes"], 2 * len(PAYLOAD))
        self.assertEqual(result["status"], "LOCAL_BYTE_CHAIN_MATCHED_UNTRUSTED_RECEIPTS")
        self.assertFalse(result["target_context_bound"])
        self.assertFalse(result["installed_product_accepted"])

    def test_malformed_enum_containers_refused(self):
        for stage, field, error in (
                ("check", "state", "INVALID_CHECK_STATE"),
                ("provenance", "status", "INVALID_ATTEST_STATUS"),
                ("install", "status", "INVALID_INSTALL_STATUS")):
            for value in ([], {}, True, None):
                with self.subTest(stage=stage, value=value):
                    data = fixture()
                    record = (data["build"]["checks"][0] if stage == "check"
                              else data["channels"][0][stage])
                    record[field] = value
                    self.hold(error, data)

    def test_deep_json_controlled_hold(self):
        p = self.root / "deep.json"
        p.write_text("[" * (m.MAX_JSON_DEPTH + 1) + "0" + "]" * (m.MAX_JSON_DEPTH + 1))
        with self.assertRaisesRegex(m.Invalid, "INPUT_JSON_TOO_DEEP"):
            m.read_json(p)
        process = subprocess.run(
            [sys.executable, str(SCRIPT), "--manifest", str(p),
             "--artifact-root", str(self.root)], capture_output=True, text=True)
        self.assertEqual(process.returncode, 2)
        self.assertIn("RELEASE_HOLD: INPUT_JSON_TOO_DEEP", process.stderr)
        self.assertNotIn("Traceback", process.stderr)

    def test_json_depth_exact_boundary_and_quoted_delimiters(self):
        p = self.root / "depth.json"
        value = '[{]}"\\' * 200
        raw = "[" * m.MAX_JSON_DEPTH + json.dumps(value) + "]" * m.MAX_JSON_DEPTH
        p.write_text(raw, encoding="utf-8")
        result = m.read_json(p)
        for _ in range(m.MAX_JSON_DEPTH):
            self.assertEqual(len(result), 1)
            result = result[0]
        self.assertEqual(result, value)

    def test_json_mixed_container_depth_rejected(self):
        p = self.root / "mixed.json"
        raw = '{"x":[' * 33 + '0' + ']}' * 33
        p.write_text(raw, encoding="utf-8")
        with self.assertRaisesRegex(m.Invalid, "INPUT_JSON_TOO_DEEP"):
            m.read_json(p)

    def test_decoder_recursion_exception_is_controlled(self):
        p = self.root / "recursion.json"
        p.write_text("{}")
        with mock.patch.object(m.json, "loads", side_effect=RecursionError):
            with self.assertRaisesRegex(m.Invalid, "INPUT_JSON_TOO_DEEP"):
                m.read_json(p)

    def test_manifest_growth_beyond_stat_limit_refused(self):
        p = self.root / "manifest.json"
        p.write_text("{}")
        with mock.patch.object(m, "MAX_JSON", 8), mock.patch.object(
                Path, "open", return_value=__import__("io").BytesIO(b" " * 9)):
            with self.assertRaisesRegex(m.Invalid, "INPUT_JSON_TOO_LARGE"):
                m.read_json(p)

    def test_cli_invalid_utf8_does_not_echo_source_path(self):
        p = self.root / "fictional-private-manifest.json"
        p.write_bytes(b"\xff")
        process = subprocess.run(
            [sys.executable, str(SCRIPT), "--manifest", str(p),
             "--artifact-root", str(self.root)], capture_output=True, text=True)
        self.assertEqual(process.returncode, 2)
        self.assertIn("RELEASE_HOLD: INVALID_OR_UNAVAILABLE_INPUT", process.stderr)
        self.assertNotIn(str(p), process.stderr)
        self.assertNotIn("Traceback", process.stderr)

    def target_fixture(self):
        data = m.read_json(ROOT / "examples" / "synthetic-target-release.json")
        contract = m.read_json(ROOT / "examples" / "synthetic-target-contract.json")
        return data, contract

    def two_targets(self):
        data, contract = self.target_fixture()
        second = copy.deepcopy(data["channels"][0])
        second.update(id="windows_x64", platform="windows")
        second["install"].update(channel_id="windows_x64", platform="windows",
                                 environment_id="fictional-windows-clean",
                                 receipt="fictional-windows-install")
        data["expected_channels"].append(second["id"])
        data["channels"].append(second)
        target = copy.deepcopy(contract["targets"][0])
        target.update(id=second["id"], platform="windows",
                      environment_id="fictional-windows-clean")
        contract["targets"].append(target)
        return data, contract

    def test_v2_exact_target_contract_positive_never_authenticates(self):
        data, contract = self.target_fixture()
        result = m.inspect(data, self.root, contract)
        self.assertTrue(result["target_context_bound"])
        self.assertEqual(result["status"], "LOCAL_BYTE_CHAIN_MATCHED_UNTRUSTED_RECEIPTS")
        for name in ("target_contract_authenticated", "release_authorized",
                     "installed_product_accepted", "installer_execution_observed_by_this_tool",
                     "external_attestation_signature_verified_by_this_tool"):
            self.assertFalse(result[name])

    def test_v2_absent_separate_contract_holds(self):
        data, _ = self.target_fixture()
        result = m.inspect(data, self.root)
        self.assertIn("EXPECTED_TARGET_CONTRACT_MISSING", result["holds"])
        self.assertFalse(result["target_context_bound"])

    def test_v2_wrong_expected_release_identity_blocks(self):
        for name in ("repository", "commit", "tag", "build_run_id"):
            with self.subTest(name=name):
                data, contract = self.target_fixture()
                contract[name] = OTHER if name == "commit" else "fictional-other"
                result = m.inspect(data, self.root, contract)
                self.assertIn("TARGET_CONTRACT_RELEASE_IDENTITY_DIFFERS:" + name,
                              result["blockers"])
                self.assertFalse(result["target_context_bound"])

    def test_v2_expected_target_inventory_cannot_be_shrunk(self):
        data, contract = self.two_targets()
        data["expected_channels"].pop()
        data["channels"].pop()
        result = m.inspect(data, self.root, contract)
        self.assertIn("EXPECTED_CHANNELS_DIFFER_FROM_TARGET_CONTRACT", result["blockers"])

    def test_v2_target_platform_architecture_and_artifact_drift_blocks(self):
        for name in ("platform", "architecture", "artifact_id"):
            with self.subTest(name=name):
                data, contract = self.target_fixture()
                data["channels"][0][name] = "fictional-other"
                result = m.inspect(data, self.root, contract)
                self.assertIn("CHANNEL_TARGET_DIFFERS:linux_x64", result["blockers"])

    def test_v2_install_target_context_drift_blocks(self):
        for name in m.TARGET_FIELDS:
            with self.subTest(name=name):
                data, contract = self.target_fixture()
                data["channels"][0]["install"][name] = "fictional-other"
                result = m.inspect(data, self.root, contract)
                self.assertIn("INSTALL_EXPECTED_TARGET_DIFFERS:linux_x64", result["blockers"])

    def test_v2_install_release_context_drift_blocks(self):
        for name in ("repository", "source_commit", "build_run_id", "channel_id"):
            with self.subTest(name=name):
                data, contract = self.target_fixture()
                data["channels"][0]["install"][name] = OTHER if name == "source_commit" else "other"
                result = m.inspect(data, self.root, contract)
                self.assertIn("INSTALL_RELEASE_CONTEXT_DIFFERS:linux_x64", result["blockers"])

    def test_v2_valid_shared_artifact_requires_distinct_install_receipts(self):
        data, contract = self.two_targets()
        result = m.inspect(data, self.root, contract)
        self.assertTrue(result["target_context_bound"])
        self.assertEqual(result["measured_artifact_bytes"], 2 * len(PAYLOAD))
        data["channels"][1]["install"]["receipt"] = data["channels"][0]["install"]["receipt"]
        result = m.inspect(data, self.root, contract)
        self.assertIn("INSTALL_RECEIPT_REUSED:windows_x64", result["blockers"])
        self.assertFalse(result["target_context_bound"])

    def test_v2_provenance_reuse_with_changed_context_blocks(self):
        data, contract = self.two_targets()
        second = data["channels"][1]
        second["artifact_id"] = "fictional-other-artifact"
        second["install"]["artifact_id"] = second["artifact_id"]
        second["provenance"]["artifact_id"] = second["artifact_id"]
        contract["targets"][1]["artifact_id"] = second["artifact_id"]
        result = m.inspect(data, self.root, contract)
        self.assertIn("PROVENANCE_RECEIPT_CONTEXT_REUSED:windows_x64", result["blockers"])
        second["provenance"]["verifier_receipt"] = "fictional-other-verifier"
        self.assertTrue(m.inspect(data, self.root, contract)["target_context_bound"])

    def test_v2_provenance_build_and_policy_drift_blocks(self):
        for name in ("build_run_id", "artifact_id", "builder_id", "verification_policy_id"):
            with self.subTest(name=name):
                data, contract = self.target_fixture()
                data["channels"][0]["provenance"][name] = "fictional-other"
                result = m.inspect(data, self.root, contract)
                expected = ("PROVENANCE_BUILD_CONTEXT_DIFFERS:" if name in
                            ("build_run_id", "artifact_id") else "PROVENANCE_EXPECTED_POLICY_DIFFERS:")
                self.assertIn(expected + "linux_x64", result["blockers"])

    def test_v2_build_artifact_id_cannot_claim_different_digests(self):
        data, contract = self.two_targets()
        data["channels"][1]["build_sha256"] = DIFFERENT
        result = m.inspect(data, self.root, contract)
        self.assertIn("BUILD_ARTIFACT_ID_DIGEST_CONFLICT:windows_x64", result["blockers"])

    def test_v2_duplicate_target_contract_ids_refused(self):
        data, contract = self.target_fixture()
        contract["targets"].append(copy.deepcopy(contract["targets"][0]))
        with self.assertRaisesRegex(m.Invalid, "DUPLICATE_TARGET_CONTRACT_ID"):
            m.inspect(data, self.root, contract)

    def test_v2_missing_install_binding_is_invalid(self):
        data, contract = self.target_fixture()
        del data["channels"][0]["install"]["environment_id"]
        with self.assertRaisesRegex(m.Invalid, "missing required fields"):
            m.inspect(data, self.root, contract)

    def test_v2_contract_rejects_extra_fields_and_legacy_use(self):
        data, contract = self.target_fixture()
        with self.assertRaisesRegex(m.Invalid, "LEGACY_SCHEMA_TARGET_CONTRACT_UNSUPPORTED"):
            m.inspect(fixture(), self.root, contract)
        contract["authorize_release"] = True
        with self.assertRaisesRegex(m.Invalid, "unexpected field"):
            m.inspect(data, self.root, contract)

    def test_cli_require_target_context_refuses_legacy_match(self):
        p = self.root / "legacy.json"
        p.write_text(json.dumps(fixture()), encoding="utf-8")
        result = subprocess.run(
            [sys.executable, str(SCRIPT), "--manifest", str(p),
             "--artifact-root", str(self.root), "--require-target-context"],
            capture_output=True, text=True)
        self.assertEqual(result.returncode, 3, result.stderr)
        self.assertFalse(json.loads(result.stdout)["target_context_bound"])

    def test_cli_v2_exact_separate_contract(self):
        data, contract = self.target_fixture()
        p, c = self.root / "release.json", self.root / "target.json"
        p.write_text(json.dumps(data), encoding="utf-8")
        c.write_text(json.dumps(contract), encoding="utf-8")
        result = subprocess.run(
            [sys.executable, str(SCRIPT), "--manifest", str(p),
             "--artifact-root", str(self.root), "--target-contract", str(c),
             "--require-target-context"], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(json.loads(result.stdout)["target_context_bound"])

    def release_fixture(self):
        return (m.read_json(ROOT / "examples" / "synthetic-bound-release.json"),
                m.read_json(ROOT / "examples" / "synthetic-release-contract.json"))

    def two_bound_targets(self):
        data, contract = self.release_fixture()
        second = copy.deepcopy(data["channels"][0])
        second.update(id="windows_x64", platform="windows")
        second["download"].update(channel_id="windows_x64", receipt="fictional-download-102")
        second["install"].update(channel_id="windows_x64", platform="windows",
                                 environment_id="fictional-windows-clean",
                                 receipt="fictional-install-102",
                                 download_receipt=second["download"]["receipt"])
        target = copy.deepcopy(contract["targets"][0])
        target.update(id="windows_x64", platform="windows",
                      environment_id="fictional-windows-clean")
        data["channels"].append(second)
        data["expected_channels"].append(second["id"])
        contract["targets"].append(target)
        return data, contract

    def test_v3_complete_contract_matches_without_authentication(self):
        data, contract = self.release_fixture()
        result = m.inspect(data, self.root, contract)
        self.assertTrue(result["release_contract_bound"])
        self.assertTrue(result["target_context_bound"])
        self.assertFalse(result["target_contract_authenticated"])
        self.assertFalse(result["publisher_or_download_origin_authenticated"])
        self.assertFalse(result["installed_product_accepted"])
        self.assertFalse(result["release_authorized"])

    def test_v3_candidate_cannot_remove_expected_required_check(self):
        data, contract = self.release_fixture()
        data["build"]["required_checks"].pop()
        data["build"]["checks"][-1]["state"] = "failure"
        result = m.inspect(data, self.root, contract)
        self.assertIn("REQUIRED_CHECKS_DIFFER_FROM_TARGET_CONTRACT", result["blockers"])
        self.assertIn("REQUIRED_CHECK_REPORTED_FAILED:security@security", result["blockers"])
        self.assertFalse(result["release_contract_bound"])

    def test_v3_candidate_cannot_substitute_check_app(self):
        data, contract = self.release_fixture()
        data["build"]["required_checks"][0]["app"] = "different"
        data["build"]["checks"][0]["app"] = "different"
        result = m.inspect(data, self.root, contract)
        self.assertIn("REQUIRED_CHECKS_DIFFER_FROM_TARGET_CONTRACT", result["blockers"])
        self.assertIn("REQUIRED_CHECK_MISSING:unit@actions", result["holds"])

    def test_v3_expected_check_order_is_not_identity(self):
        data, contract = self.release_fixture()
        contract["required_checks"].reverse()
        self.assertTrue(m.inspect(data, self.root, contract)["release_contract_bound"])

    def test_v3_duplicate_expected_checks_rejected(self):
        data, contract = self.release_fixture()
        contract["required_checks"].append(copy.deepcopy(contract["required_checks"][0]))
        self.hold_contract("DUPLICATE_REQUIRED_CHECK", data, contract)

    def hold_contract(self, phrase, data, contract):
        with self.assertRaisesRegex(m.Invalid, phrase):
            m.inspect(data, self.root, contract)

    def test_v3_wrong_publisher_or_asset_identity_blocks(self):
        for field in m.PUBLICATION_FIELDS:
            with self.subTest(field=field):
                data, contract = self.release_fixture()
                ch = data["channels"][0]
                ch[field] = ch["download"][field] = "fictional-substituted"
                self.assertIn("PUBLICATION_IDENTITY_DIFFERS:linux_x64",
                              m.inspect(data, self.root, contract)["blockers"])

    def test_v3_expected_digest_cannot_be_replaced_by_consistent_claims(self):
        data, contract = self.release_fixture()
        contract["targets"][0]["expected_sha256"] = DIFFERENT
        result = m.inspect(data, self.root, contract)
        self.assertIn("EXPECTED_ARTIFACT_DIGEST_DIFFERS:linux_x64", result["blockers"])
        self.assertFalse(result["release_contract_bound"])

    def test_v3_download_context_drift_blocks(self):
        for field in ("channel_id", "publisher_id", "published_asset_id", "artifact_sha256"):
            with self.subTest(field=field):
                data, contract = self.release_fixture()
                data["channels"][0]["download"][field] = DIFFERENT if field == "artifact_sha256" else "other"
                self.assertIn("DOWNLOAD_CONTEXT_DIFFERS:linux_x64",
                              m.inspect(data, self.root, contract)["blockers"])

    def test_v3_unobserved_or_failed_download_is_not_bound(self):
        for state, field, prefix in (("not_run", "holds", "DOWNLOAD_NOT_OBSERVED"),
                                      ("reported_failed", "blockers", "DOWNLOAD_REPORTED_FAILED")):
            with self.subTest(state=state):
                data, contract = self.release_fixture()
                data["channels"][0]["download"]["status"] = state
                result = m.inspect(data, self.root, contract)
                self.assertIn(prefix + ":linux_x64", result[field])
                self.assertFalse(result["release_contract_bound"])

    def test_v3_download_receipt_missing_and_install_binding_missing_hold(self):
        data, contract = self.release_fixture()
        ch = data["channels"][0]
        ch["download"]["receipt"] = ch["install"]["download_receipt"] = None
        result = m.inspect(data, self.root, contract)
        self.assertIn("DOWNLOAD_RECEIPT_MISSING:linux_x64", result["holds"])
        self.assertIn("INSTALL_DOWNLOAD_BINDING_MISSING:linux_x64", result["holds"])

    def test_v3_install_download_binding_mismatch_blocks(self):
        data, contract = self.release_fixture()
        data["channels"][0]["install"]["download_receipt"] = "other"
        self.assertIn("INSTALL_DOWNLOAD_RECEIPT_DIFFERS:linux_x64",
                      m.inspect(data, self.root, contract)["blockers"])

    def test_v3_shared_published_asset_with_distinct_evidence_is_valid(self):
        data, contract = self.two_bound_targets()
        self.assertTrue(m.inspect(data, self.root, contract)["release_contract_bound"])
        first, second = data["channels"]
        second["download"]["receipt"] = second["install"]["download_receipt"] = first["download"]["receipt"]
        result = m.inspect(data, self.root, contract)
        self.assertIn("DOWNLOAD_RECEIPT_REUSED:windows_x64", result["blockers"])

    def test_v3_published_identity_digest_conflict(self):
        data, contract = self.two_bound_targets()
        data["channels"][1]["published_sha256_claim"] = DIFFERENT
        self.assertIn("PUBLICATION_IDENTITY_DIGEST_CONFLICT:windows_x64",
                      m.inspect(data, self.root, contract)["blockers"])

    def test_v3_missing_contract_and_incompatible_schema(self):
        data, contract = self.release_fixture()
        self.assertIn("EXPECTED_TARGET_CONTRACT_MISSING", m.inspect(data, self.root)["holds"])
        _, old = self.target_fixture()
        self.hold_contract("missing required fields", data, old)
        contract["schema_version"] = True
        self.hold_contract("UNSUPPORTED_TARGET_CONTRACT_SCHEMA", data, contract)

    def test_v3_malformed_download_state_refused(self):
        data, contract = self.release_fixture()
        data["channels"][0]["download"]["status"] = []
        self.hold_contract("INVALID_DOWNLOAD_STATUS", data, contract)

    def test_v3_cli_strict_contract_does_not_accept_v2(self):
        data, contract = self.target_fixture()
        p, c = self.root / "release.json", self.root / "contract.json"
        p.write_text(json.dumps(data), encoding="utf-8")
        c.write_text(json.dumps(contract), encoding="utf-8")
        process = subprocess.run(
            [sys.executable, str(SCRIPT), "--manifest", str(p), "--target-contract", str(c),
             "--artifact-root", str(self.root), "--require-release-contract"],
            capture_output=True, text=True)
        self.assertEqual(process.returncode, 3, process.stderr)
        self.assertTrue(json.loads(process.stdout)["target_context_bound"])
        self.assertFalse(json.loads(process.stdout)["release_contract_bound"])

    def test_v3_cli_exact_full_contract(self):
        data, contract = self.release_fixture()
        p, c = self.root / "release.json", self.root / "contract.json"
        p.write_text(json.dumps(data), encoding="utf-8")
        c.write_text(json.dumps(contract), encoding="utf-8")
        process = subprocess.run(
            [sys.executable, str(SCRIPT), "--manifest", str(p), "--target-contract", str(c),
             "--artifact-root", str(self.root), "--require-release-contract"],
            capture_output=True, text=True)
        self.assertEqual(process.returncode, 0, process.stderr)
        self.assertTrue(json.loads(process.stdout)["release_contract_bound"])

    def test_example_manifest_and_bytes_match(self):
        manifest = m.read_json(ROOT / "examples" / "synthetic-release.json")
        result = m.inspect(manifest, ROOT / "examples" / "artifacts")
        self.assertEqual(result["status"],
                         "LOCAL_BYTE_CHAIN_MATCHED_UNTRUSTED_RECEIPTS")
        self.assertEqual(result["local_artifacts"][0]["actual_local_sha256"], DIGEST)
        self.assertFalse(result["release_authorized"])


if __name__ == "__main__":
    unittest.main()
