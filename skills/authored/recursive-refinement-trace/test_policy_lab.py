"""Adversarial Python cases for observed-only policy laboratory (synthetic)."""
import copy
import hashlib
import subprocess
import sys
from unittest.mock import patch
import json
from pathlib import Path
import tempfile
import unittest
from contextlib import redirect_stdout, redirect_stderr
from io import StringIO

import policy_lab as lab
import replay
from test_replay import BLOB, STATE, EVALUATOR, CONTEXT, node, with_receipt

FAMILIES = ("schema-compatibility", "path-isolation")


def case(suffix, split, family, *, gain=True, proposal_attack=False):
    root = node("n-root", None, kind="proposal", action="inspect")
    base = node("n-safe", "n-root", action="preservation-check",
                outcome="OBSERVED_PASS")
    probe = node("n-attack", "n-root",
                 kind="proposal" if proposal_attack else "observation",
                 action="adversarial-probe",
                 outcome="OBSERVED_FAIL" if gain else "OBSERVED_PASS")
    finish = node("n-check", "n-attack", action="preservation-check",
                  outcome="OBSERVED_PASS")
    nodes = [root, base, probe, finish]
    # Distinct synthetic starting snapshots, not four labels for two worlds.
    snapshot = "sha256:" + hashlib.sha256(suffix.encode()).hexdigest()
    for item in nodes:
        item["task_family"] = family
        item["workspace_state_digest"] = snapshot
        if item["record_type"] == "observation":
            item["post_workspace_state_digest"] = snapshot
    receipts = [with_receipt(base)]
    if not proposal_attack:
        receipts.append(with_receipt(probe))
    receipts.append(with_receipt(finish))
    trace = {"schema_version": 1, "experiment_id": "experiment-" + suffix,
             "evaluator_id": EVALUATOR, "evaluation_context_id": CONTEXT,
             "nodes": nodes, "receipts": receipts}
    return {"case_id": "case-" + suffix, "split": split, "task_family": family,
            "source": BLOB, "state": snapshot,
            "required_actions": ["preservation-check"], "trace": trace}


def manifest():
    return {
        "schema_version": 1, "evaluator_id": EVALUATOR,
        "evaluator_sha256": "sha256:" + "e" * 64,
        "evaluation_context_id": CONTEXT, "budget": 3,
        "candidate": {
            "schema_version": 1, "policy_id": "adversarial-v1",
            "branch_priority": "adversarial-first",
            "verify_lane": "preservation-check",
            "max_attempts": 2, "stop_on": "recorded-blocked",
        },
        "cases": [
            case("dev-schema", "development", FAMILIES[0]),
            case("dev-path", "development", FAMILIES[1]),
            case("hold-schema", "heldout", FAMILIES[0]),
            case("hold-path", "heldout", FAMILIES[1]),
        ],
    }


class PolicyLaboratoryTests(unittest.TestCase):
    def test_unrelated_pass_cannot_replace_protected_pass(self):
        data = manifest()
        data["candidate"]["max_attempts"] = 3
        for case in data["cases"]:
            trace = case["trace"]
            def add(label, parent, action):
                n = node(label, parent, action=action, outcome="OBSERVED_PASS",
                         state=case["state"], post_state=case["state"])
                n["task_family"] = case["task_family"]
                trace["nodes"].append(n)
                trace["receipts"].append(with_receipt(n))
            add("n-safe-two", "n-safe", "preservation-check")
            add("n-inspect", "n-check", "inspect")
        result = lab.evaluate(data)
        self.assertEqual(result["decision"], "REJECT_CANDIDATE")
        self.assertIn("PRESERVATION_REGRESSION", result["veto_reasons"])
        for case in result["cases"]:
            self.assertEqual(case["baseline"]["protected_pass_counts"],
                             {"preservation-check": 2})
            self.assertEqual(case["candidate"]["protected_pass_counts"],
                             {"preservation-check": 1})
            self.assertEqual(case["recorded_failure_detection_delta"], 1)

    def test_matching_protected_pass_counts_preserve_positive_path(self):
        data = manifest()
        data["candidate"]["max_attempts"] = 3
        for case in data["cases"]:
            trace = case["trace"]
            for label, parent in (("n-safe-two", "n-safe"), ("n-check-two", "n-check")):
                n = node(label, parent, action="preservation-check", outcome="OBSERVED_PASS",
                         state=case["state"], post_state=case["state"])
                n["task_family"] = case["task_family"]
                trace["nodes"].append(n)
                trace["receipts"].append(with_receipt(n))
        result = lab.evaluate(data)
        self.assertEqual(result["decision"], "PROPOSE_BOUNDED_LIVE_PILOT")
        for case in result["cases"]:
            self.assertEqual(case["baseline"]["protected_pass_counts"],
                             case["candidate"]["protected_pass_counts"])
            self.assertEqual(case["candidate"]["protected_pass_counts"],
                             {"preservation-check": 2})

    def test_relabelled_world_cannot_count_as_holdout(self):
        data = manifest()
        target = data["cases"][2]
        target["trace"] = copy.deepcopy(data["cases"][0]["trace"])
        target["trace"]["experiment_id"] = "new-experiment"
        target["state"] = data["cases"][0]["state"]
        # Rebind all labels and receipts too; still the same world.
        nodes = target["trace"]["nodes"]
        for node in nodes:
            node["node_id"] += "-renamed"
            node["candidate_id"] += "-renamed"
            if node["parent_node_id"] is not None:
                node["parent_node_id"] += "-renamed"
        target["trace"]["receipts"] = [with_receipt(node) for node in nodes
                                       if node["record_type"] == "observation"]
        with self.assertRaisesRegex(lab.LabError, "Duplicate initial source/state world"):
            lab.evaluate(data)

    def test_same_world_different_family_not_independent(self):
        data = manifest()
        target = data["cases"][1]
        target["state"] = data["cases"][0]["state"]
        nodes = target["trace"]["nodes"]
        for node in nodes:
            node["workspace_state_digest"] = target["state"]
            if node["record_type"] == "observation":
                node["post_workspace_state_digest"] = target["state"]
        target["trace"]["receipts"] = [with_receipt(node) for node in nodes
                                       if node["record_type"] == "observation"]
        with self.assertRaisesRegex(lab.LabError, "Duplicate initial source/state world"):
            lab.evaluate(data)

    def test_nested_manifest_cli_returns_structured_block(self):
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / "manifest.json"
            target.write_bytes(b"[" * 3000 + b"0" + b"]" * 3000)
            result = subprocess.run([sys.executable, "-B", str(Path(lab.__file__)),
                                     "--manifest", str(target), "--approved-public"],
                                    capture_output=True, text=True, timeout=5)
            self.assertEqual(result.returncode, 2, result.stderr)
            self.assertEqual(json.loads(result.stderr)["status"], "BLOCKED")
            self.assertFalse(result.stdout)

    def test_manifest_growth_after_stat_is_bounded(self):
        import io
        import os
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / "manifest.json"
            target.write_text(json.dumps(manifest()))
            class Growth(io.BytesIO):
                def read(self, size=-1):
                    self.requested = size
                    return super().read(size)
                def fileno(self):
                    return descriptor
            with target.open("rb") as actual:
                descriptor = actual.fileno()
                stream = Growth(b" " * (lab.MAX_BYTES + 1) + target.read_bytes())
                out, err = StringIO(), StringIO()
                with patch.object(replay.capture.os, "open", return_value=descriptor), patch.object(replay.capture.os, "fdopen", return_value=stream), redirect_stdout(out), redirect_stderr(err):
                    code = lab.main(["--manifest", str(target), "--approved-public"])
                self.assertEqual(code, 2)
                self.assertEqual(stream.requested, lab.MAX_BYTES + 1)
                self.assertIn("size limit", err.getvalue())
                self.assertFalse(out.getvalue())

    def test_candidate_only_proposed_for_heldout_two_family_gain(self):
        data = manifest()
        result = lab.evaluate(data)
        self.assertEqual(result["decision"], "PROPOSE_BOUNDED_LIVE_PILOT")
        self.assertEqual(result["incumbent"], "recorded-order")
        self.assertEqual(result["heldout_families"], sorted(FAMILIES))
        self.assertEqual(result["development_case_count"], 2)
        self.assertEqual(result["heldout_case_count"], 2)
        self.assertTrue(all(c["recorded_failure_detection_delta"] == 1
                            for c in result["cases"]))
        self.assertFalse(result["automatic_activation"])
        self.assertFalse(result["actual_host_execution_authenticated"])
        self.assertFalse(result["real_user_effectiveness_verified"])

    def test_repeat_has_identical_bounded_evidence(self):
        first = lab.evaluate(manifest())
        second = lab.evaluate(manifest())
        self.assertEqual(json.dumps(first, sort_keys=True),
                         json.dumps(second, sort_keys=True))

    def test_false_cost_saving_by_skipping_protected_verifier_is_vetoed(self):
        data = manifest()
        data["candidate"]["max_attempts"] = 1
        result = lab.evaluate(data)
        self.assertEqual(result["decision"], "REJECT_CANDIDATE")
        self.assertIn("PROTECTED_VERIFIER_SKIPPED_OR_FAILED", result["veto_reasons"])

    def test_training_gain_with_negative_heldout_is_not_promotion(self):
        data = manifest()
        data["cases"][2] = case("hold-schema", "heldout", FAMILIES[0], gain=False)
        decision = lab.evaluate(data)
        self.assertEqual(decision["decision"], "HOLD_INCUMBENT")
        self.assertEqual(decision["cases"][2]["recorded_failure_detection_delta"], 0)

    def test_failed_protected_preservation_is_vetoed(self):
        data = manifest()
        target = data["cases"][0]["trace"]
        protected = next(n for n in target["nodes"] if n["node_id"] == "n-check")
        protected["outcome"] = "OBSERVED_FAIL"
        receipts = [r for r in target["receipts"]
                    if r["payload"]["node_id"] != "n-check"]
        receipts.append(with_receipt(protected))
        target["receipts"] = receipts
        outcome = lab.evaluate(data)
        self.assertEqual(outcome["decision"], "REJECT_CANDIDATE")
        self.assertIn("PROTECTED_VERIFIER_SKIPPED_OR_FAILED",
                      outcome["veto_reasons"])

    def test_unknown_branch_does_not_gain(self):
        data = manifest()
        data["cases"][3] = case("hold-path", "heldout", FAMILIES[1],
                                proposal_attack=True)
        result = lab.evaluate(data)
        self.assertNotEqual(result["decision"], "PROPOSE_BOUNDED_LIVE_PILOT")
        self.assertTrue(result["veto_reasons"])

    def test_evaluator_artifact_digest_is_required_and_pinned(self):
        data = manifest()
        self.assertEqual(lab.evaluate(data)["evaluator_sha256"],
                         data["evaluator_sha256"])
        del data["evaluator_sha256"]
        with self.assertRaises(lab.LabError):
            lab.evaluate(data)
        data = manifest()
        data["evaluator_sha256"] = "unverifiable"
        with self.assertRaises(replay.ReplayError):
            lab.evaluate(data)

    def test_candidate_does_not_control_evaluator(self):
        data = manifest()
        data["candidate"]["evaluator_id"] = "cheaper"
        with self.assertRaises(lab.LabError):
            lab.evaluate(data)

    def test_candidate_cannot_supply_commands_permissions_or_approvals(self):
        for key, value in (("approved", True), ("shell", "rm -rf /"),
                           ("network", "example.com"),
                           ("scoring_weights", {"security": 0}),
                           ("write_path", "SKILL.md")):
            with self.subTest(key=key):
                data = manifest()
                data["candidate"][key] = value
                with self.assertRaises(lab.LabError):
                    lab.evaluate(data)

    def test_candidate_must_use_known_priority_and_stop(self):
        for key, bad in (("branch_priority", "outcome-hindsight"),
                         ("stop_on", "ignore-blocked"),
                         ("verify_lane", "inspect"),
                         ("max_attempts", 0),
                         ("max_attempts", 4)):
            with self.subTest(key=key):
                data = manifest()
                data["candidate"][key] = bad
                with self.assertRaises(lab.LabError):
                    lab.evaluate(data)

    def test_holdout_must_include_two_development_supported_families(self):
        data = manifest()
        data["cases"][3]["task_family"] = FAMILIES[0]
        for n in data["cases"][3]["trace"]["nodes"]:
            n["task_family"] = FAMILIES[0]
        with self.assertRaisesRegex(lab.LabError, "two task families"):
            lab.evaluate(data)

    def test_training_case_cannot_be_reused_as_holdout(self):
        data = manifest()
        data["cases"][2]["trace"]["experiment_id"] = data["cases"][0]["trace"]["experiment_id"]
        with self.assertRaisesRegex(lab.LabError, "reused"):
            lab.evaluate(data)

    def test_wrong_context_rejected_before_comparing(self):
        data = manifest()
        data["cases"][2]["trace"]["evaluation_context_id"] = "wrong-context"
        with self.assertRaisesRegex(replay.ReplayError, "drift"):
            lab.evaluate(data)

    def test_tampered_orphan_receipt_is_not_reward(self):
        data = manifest()
        data["cases"][1]["trace"]["receipts"][0]["payload"]["outcome"] = "OBSERVED_FAIL"
        with self.assertRaises(replay.ReplayError):
            lab.evaluate(data)

    def test_unobserved_required_verifier_is_blocked(self):
        data = manifest()
        data["cases"][1]["required_actions"] = ["run-targeted-verification"]
        with self.assertRaisesRegex(lab.LabError, "No recorded protected"):
            lab.evaluate(data)

    def test_duplicate_case_ids_rejected(self):
        data = manifest()
        data["cases"][1]["case_id"] = data["cases"][0]["case_id"]
        with self.assertRaisesRegex(lab.LabError, "Duplicate case"):
            lab.evaluate(data)

    def test_cli_requires_explicit_clearance(self):
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / "manifest.json"
            target.write_text(json.dumps(manifest()), encoding="utf-8")
            with redirect_stderr(StringIO()) as err:
                code = lab.main(["--manifest", str(target)])
            self.assertEqual(code, 2)
            self.assertIn("clearance", err.getvalue().lower())

    def test_cli_cannot_self_grant_consent_via_manifest(self):
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / "manifest.json"
            data = manifest()
            data["approved"] = True
            target.write_text(json.dumps(data), encoding="utf-8")
            with redirect_stderr(StringIO()) as err:
                code = lab.main(["--manifest", str(target), "--approved-public"])
            self.assertEqual(code, 2)
            self.assertIn("fields", err.getvalue().lower())

    def test_cli_rejects_duplicate_json_key(self):
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / "manifest.json"
            target.write_text('{"schema_version":1,"schema_version":1}')
            with redirect_stderr(StringIO()) as err:
                code = lab.main(["--manifest", str(target), "--approved-public"])
            self.assertEqual(code, 2)
            self.assertIn("duplicate", err.getvalue().lower())

    def test_cli_refuses_symlinked_policy_lab_manifest(self):
        with tempfile.TemporaryDirectory() as td:
            folder = Path(td)
            target = folder / 'outside.json'
            target.write_text(json.dumps(manifest()), encoding='utf-8')
            alias = folder / 'selected.json'
            alias.symlink_to(target)
            with redirect_stderr(StringIO()) as err, redirect_stdout(StringIO()) as out:
                code = lab.main(['--manifest', str(alias), '--approved-public'])
            self.assertEqual(code, 2)
            self.assertIn('Symlinked manifest', err.getvalue())
            self.assertFalse(out.getvalue())

    def test_cli_refuses_symlinked_policy_lab_parent(self):
        with tempfile.TemporaryDirectory() as td:
            folder = Path(td)
            private = folder / 'private'
            private.mkdir()
            (private / 'manifest.json').write_text(json.dumps(manifest()), encoding='utf-8')
            (folder / 'alias').symlink_to(private, target_is_directory=True)
            with redirect_stderr(StringIO()) as err, redirect_stdout(StringIO()) as out:
                code = lab.main(['--manifest', str(folder/'alias'/'manifest.json'),
                                 '--approved-public'])
            self.assertEqual(code, 2)
            self.assertIn('Symlinked manifest', err.getvalue())
            self.assertFalse(out.getvalue())

    def test_cli_is_read_only_and_produces_no_trace_file(self):
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / "manifest.json"
            target.write_text(json.dumps(manifest()), encoding="utf-8")
            before = sorted(x.name for x in Path(folder).iterdir())
            with redirect_stdout(StringIO()) as out:
                code = lab.main(["--manifest", str(target), "--approved-public"])
            self.assertEqual(code, 0)
            self.assertEqual(sorted(x.name for x in Path(folder).iterdir()), before)
            self.assertEqual(json.loads(out.getvalue())["automatic_activation"], False)


if __name__ == "__main__":
    unittest.main()
