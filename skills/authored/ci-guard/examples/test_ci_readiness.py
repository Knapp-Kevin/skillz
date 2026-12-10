"""Fictional cross-component outcome-first readiness regression tests.

No third-party consumer data, host API calls or CI dispatches.
"""
import copy
import json
import shutil
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import ci_readiness

SHA = "a" * 40


def fixture():
    # Assemble inputs from the existing first-party fictional diagnostics.
    repair = json.loads((ROOT / "examples" / "ci-self-repair-fixture.json").read_text())
    repair["revision"] = SHA
    for phase in repair["phases"]:
        phase["revision"] = SHA
    overlap = json.loads((ROOT / "examples" / "ci-overlap-fixture.json").read_text())
    for row in overlap["entrypoints"]:
        row["revision"] = SHA
        if row["id"] == "standalone":
            row["active"] = False  # Fictional planned retirement, not host proof.
    fit = json.loads((ROOT / "examples" / "ci-strategy-fit-fixture.json").read_text())
    fit["revision"] = SHA
    scenario = json.loads((ROOT / "examples" / "ci-scenario-fixture.json").read_text())
    design=next(d for d in scenario["designs"] if d["id"]=="split-independent")
    return {
        "impact_preflight": impact_fixture(scenario,design),
        "schema_version": 1,
        "source_revision": SHA,
        "selected_strategy": "trusted-impact-graph",
        "selected_scenario_design": "split-independent",
        "objective": {
            "primary": "runner_and_critical_path",
            "min_runner_savings_percent": 25,
            "min_critical_path_savings_percent": 15,
            "max_first_failure_regression_minutes": 0,
        },
        "first_failure": {"baseline_minutes": 55, "candidate_minutes": 32,
                          "evidence": "estimated"},
        "controls": {k: True for k in ci_readiness.CONTROLS},
        "self_repair": repair, "overlap_graph": overlap,
        "strategy_fit": fit, "scenario_manifest": scenario,
        "source_receipt": {
            "schema_version": 1, "status": "STATIC_SOURCE_RECONCILED",
            "design": "split-independent", "claimed_source_revision": SHA,
            "workflow_files": 8, "jobs": 12, "oracle_checks": 12,
            "normalized_design_sha256": ci_readiness.ci_source_reconcile.design_digest(
                next(d for d in scenario["designs"] if d["id"] == "split-independent")),
            "source_git_head_authenticated": False,
            "compiled_oracle_execution_verified": False,
            "automatic_cutover_authorized": False,
        },
    }


def impact_fixture(manifest,design):
    change=dict(base_revision="b"*40,head_revision="c"*40,base_tree="d"*40,head_tree="e"*40,
                rows=[dict(path="README.md",status="M",old_mode="100644",new_mode="100644",
                           old_oid="1"*40,new_oid="2"*40)])
    originals={x["id"]:x for x in manifest["scenarios"]}
    cases=[]
    for name,source in (("ready-default","ready-light"),("ready-release","ready-light"),
            ("draft","draft-full"),("cancelled","cancelled"),("postmerge","postmerge-push"),
            ("forward-merge","postmerge-push"),("release","release-without-gate"),
            ("dispatch","dispatch-regeneration")):
        sc=copy.deepcopy(originals[source]);sc.update(id=name,changed_paths=["README.md"])
        # Independent synthetic oracle: no full matrix or reproducibility for
        # a known passive README; preserve forward/tag/regenerate effects.
        jobs=(["lint","independent","gate-light"] if name.startswith("ready-") else
              ["forward"] if name in {"postmerge","forward-merge"} else
              ["tag"] if name=="release" else ["regenerate"] if name=="dispatch" else [])
        mapping={"Docs claim check":"lint/generic/default","Independent docs check":"independent/generic/default"} if name.startswith("ready-") else {}
        cases.append(dict(id=name,target_ref="release" if name in {"ready-release","release"} else "main",
                          expected_jobs=jobs,max_runner_seconds=30,required_contexts=list(mapping),
                          context_obligations=mapping,scenario=sc))
    return dict(schema_version=1,source_revision=SHA,
                design_sha256=ci_readiness.ci_source_reconcile.design_digest(design),
                change=change,change_sha256=ci_readiness.canonical_digest(change),
                base_receipt=dict(revision="b"*40,tree="d"*40,contexts=["Full gate"],
                                  conclusion="success",kind="FULL_EXECUTED_VERIFIERS"),
                allowlist=[dict(path="README.md",consumers_complete=True,
                                consumers=["docs-render"],claim_jobs=["lint"])],
                cases=cases,unresolved_obligations=[])


class ReadinessContract(unittest.TestCase):
    def test_ready_is_only_bounded_advisory_not_cutover_authority(self):
        report = ci_readiness.evaluate(fixture())
        self.assertEqual(report["status"], "READY_FOR_ONE_QUALIFICATION", report["issues"])
        self.assertEqual(report["issues"], [])
        self.assertAlmostEqual(report["projected_runner_minutes_savings_percent"], 60)
        self.assertFalse(report["owner_authorization_granted"])
        self.assertFalse(report["protected_branch_rules_verified"])
        self.assertFalse(report["end_to_end_ci_qualified"])
        self.assertFalse(report["production_cutover_authorized"])
        self.assertEqual(report["observed_provider_billing"], "NOT_MEASURED")
        self.assertEqual(report["source_receipt_basis"], "SUPPLIED_STATIC_REPORT_NOT_AUTHENTICATED")

    def test_partial_scheduler_fix_fails_primary_economic_threshold(self):
        case = fixture()
        case["selected_strategy"] = "stage-separation"
        case["objective"]["min_runner_savings_percent"] = 30
        report = ci_readiness.evaluate(case)
        self.assertEqual(report["status"], "HOLD")
        self.assertIn("PRIMARY_RUNNER_SAVINGS_BELOW_THRESHOLD", report["issues"])

    def test_existing_duplicate_command_even_with_disposition_holds(self):
        case = fixture()
        case["overlap_graph"]["entrypoints"][1]["active"] = True
        case["overlap_graph"]["decisions"]["acceptance|standalone"] = {
            "disposition": "KEEP", "evidence": "owner still wants it"
        }
        result = ci_readiness.evaluate(case)
        self.assertEqual(result["status"], "HOLD")
        self.assertTrue(any(x.startswith("REPEATED_TERMINAL_STILL_ACTIVE")
                            for x in result["issues"]))

    def test_unresolved_duplicate_is_not_an_optional_phase_b(self):
        case = fixture()
        case["overlap_graph"]["entrypoints"][1]["active"] = True
        result = ci_readiness.evaluate(case)
        self.assertIn("OVERLAP_UNRESOLVED", result["issues"])

    def test_repeated_immutable_setup_not_mistaken_for_win(self):
        case = fixture()
        for name in ("first", "second"):
            case["self_repair"]["phases"].append({
                "test_id": name, "phase": "fixture", "environment": "linux",
                "revision": SHA, "p50_minutes": 20, "p90_minutes": 25,
                "evidence": "observed", "shared_key": "fictional-repeat",
                "immutable": True,
            })
        result = ci_readiness.evaluate(case)
        self.assertIn("SELF_REPAIR_NOT_READY", result["issues"])
        self.assertIn("SELF_REPAIR:IMMUTABLE_REUSE_NOT_YET_PROVEN", result["issues"])

    def test_unproven_test_internal_phase_inventory_holds(self):
        case = fixture()
        case["self_repair"]["phases"] = [x for x in
            case["self_repair"]["phases"] if x["phase"] != "test"]
        self.assertIn("SELF_REPAIR:TEST_INTERNAL_TIMING_MISSING",
                      ci_readiness.evaluate(case)["issues"])

    def test_missing_source_test_or_release_receipt_holds(self):
        for key in ("source_oracle_tests_executed", "seeded_negative_controls_executed",
                    "protected_statuses_and_release_paths_mapped",
                    "native_and_unique_detectors_preserved"):
            with self.subTest(key=key):
                case = fixture()
                case["controls"][key] = False
                self.assertIn("CONTROL_NOT_EVIDENCED:" + key,
                              ci_readiness.evaluate(case)["issues"])

    def test_owner_budget_or_rollback_missing_holds(self):
        for key in ("owner_approved_experiment_budget", "bounded_rollback_defined"):
            with self.subTest(key=key):
                case = fixture()
                case["controls"][key] = False
                self.assertEqual(ci_readiness.evaluate(case)["status"], "HOLD")

    def test_missing_old_workflow_retirement_holds(self):
        case = fixture()
        case["controls"]["old_workflow_retirement_verified"] = False
        self.assertIn("CONTROL_NOT_EVIDENCED:old_workflow_retirement_verified",
                      ci_readiness.evaluate(case)["issues"])

    def test_critical_path_not_hidden_by_runner_savings(self):
        case = fixture()
        case["objective"]["min_critical_path_savings_percent"] = 50
        self.assertIn("PRIMARY_CRITICAL_PATH_SAVINGS_BELOW_THRESHOLD",
                      ci_readiness.evaluate(case)["issues"])

    def test_first_failure_regression_is_a_blocker(self):
        case = fixture()
        case["first_failure"]["candidate_minutes"] = 60
        self.assertIn("FIRST_FAILURE_FEEDBACK_REGRESSION",
                      ci_readiness.evaluate(case)["issues"])

    def test_only_one_eligible_candidate_is_sufficient(self):
        case = fixture()
        for x in case["strategy_fit"]["alternatives"]:
            if x["id"] in ("stage-separation", "test-internal-reuse"):
                x["detector_parity"] = False
        result = ci_readiness.evaluate(case)
        self.assertEqual(result["status"], "READY_FOR_ONE_QUALIFICATION", result["issues"])
        self.assertFalse(result["production_cutover_authorized"])

    def test_insufficient_comparison_breadth_still_holds(self):
        case = fixture()
        case["strategy_fit"]["alternatives"] = [
            x for x in case["strategy_fit"]["alternatives"]
            if x["id"] in ("existing-full", "trusted-impact-graph")]
        self.assertIn("INSUFFICIENT_ALTERNATIVE_COMPARISON",
                      ci_readiness.evaluate(case)["issues"])

    def test_duplicate_baselines_do_not_establish_comparison_breadth(self):
        case = fixture()
        options = case["strategy_fit"]["alternatives"]
        baseline = copy.deepcopy(options[0])
        selected = next(x for x in options if x["id"] == case["selected_strategy"])
        for evidence in ("unknown", "observed"):
            with self.subTest(evidence=evidence):
                first = dict(baseline, id="baseline-a", evidence=evidence)
                second = dict(baseline, id="baseline-b", evidence=evidence,
                              proof_reference="renamed evidence reference")
                case["strategy_fit"]["alternatives"] = [selected, first, second]
                result = ci_readiness.evaluate(case)
                self.assertEqual(result["status"], "HOLD")
                self.assertIn("INSUFFICIENT_ALTERNATIVE_COMPARISON", result["issues"])

    def test_same_family_cost_variations_do_not_establish_breadth(self):
        case = fixture()
        options = case["strategy_fit"]["alternatives"]
        baseline = options[0]
        selected = next(x for x in options if x["id"] == case["selected_strategy"])
        case["strategy_fit"]["alternatives"] = [
            selected, baseline, dict(baseline, id="baseline-variant", job_minutes=590)]
        self.assertIn("INSUFFICIENT_ALTERNATIVE_COMPARISON",
                      ci_readiness.evaluate(case)["issues"])

    def test_relabelled_assessment_across_families_does_not_count(self):
        case = fixture()
        options = case["strategy_fit"]["alternatives"]
        baseline = options[0]
        selected = next(x for x in options if x["id"] == case["selected_strategy"])
        for changes in ({}, {"source_impact_complete": True},
                        {"transitive_dependencies_complete": False}):
            with self.subTest(changes=changes):
                case["strategy_fit"]["alternatives"] = [
                    selected, baseline,
                    dict(baseline, id="fake-stage", kind="stage",
                         proof_reference="different label", **changes)]
                self.assertIn("INSUFFICIENT_ALTERNATIVE_COMPARISON",
                              ci_readiness.evaluate(case)["issues"])

    def test_unknown_evidence_or_control_does_not_count_as_assessment(self):
        for changes in ({"evidence": "unknown"}, {"detector_parity": None}):
            with self.subTest(changes=changes):
                case = fixture()
                options = case["strategy_fit"]["alternatives"]
                case["strategy_fit"]["alternatives"] = [
                    options[0], options[2], dict(options[1], **changes)]
                result = ci_readiness.evaluate(case)
                self.assertEqual(result["status"], "HOLD")
                self.assertIn("INSUFFICIENT_ALTERNATIVE_COMPARISON", result["issues"])

    def test_distinct_assessed_rejection_counts_without_cutover_authority(self):
        case = fixture()
        options = case["strategy_fit"]["alternatives"]
        case["strategy_fit"]["alternatives"] = [
            options[0], options[2], dict(options[1], detector_parity=False)]
        result = ci_readiness.evaluate(case)
        self.assertEqual(result["status"], "READY_FOR_ONE_QUALIFICATION", result["issues"])
        self.assertFalse(result["owner_authorization_granted"])
        self.assertFalse(result["production_cutover_authorized"])

    def test_no_eligible_candidate_still_holds(self):
        case = fixture()
        for x in case["strategy_fit"]["alternatives"]:
            x["detector_parity"] = False
        result = ci_readiness.evaluate(case)
        self.assertEqual(result["status"], "HOLD")
        self.assertIn("NO_VIABLE_ARCHITECTURE_COMPARISON", result["issues"])
        self.assertIn("SELECTED_STRATEGY_UNQUALIFIED", result["issues"])
        self.assertIn("STRATEGY:DETECTOR_PARITY_UNPROVEN", result["issues"])

    def test_large_finite_saving_does_not_overflow_percentage(self):
        case = fixture()
        fit = case["strategy_fit"]
        fit["objective"]["comparison_horizon_runs"] = 1
        fit["baseline"]["job_minutes"] = 1e308
        next(x for x in fit["alternatives"] if x["id"] ==
             "trusted-impact-graph")["job_minutes"] = 1e307
        result = ci_readiness.evaluate(case)
        self.assertAlmostEqual(result["projected_runner_minutes_savings_percent"], 90)

    def test_unrepresentable_saving_percentage_holds(self):
        case = fixture()
        fit = case["strategy_fit"]
        fit["objective"]["comparison_horizon_runs"] = 1
        fit["baseline"]["job_minutes"] = 1e-308
        for x in fit["alternatives"]:
            x["maintenance_hours"] = 0
        with self.assertRaisesRegex(ci_readiness.Hold, "nonfinite derived savings percentage"):
            ci_readiness.evaluate(case)

    def test_mismatched_revision_between_canonical_modules_holds(self):
        for field in ("self_repair", "strategy_fit"):
            with self.subTest(field=field):
                case = fixture()
                case[field]["revision"] = "b" * 40
                if field == "self_repair":
                    for phase in case[field]["phases"]:
                        phase["revision"] = "b" * 40
                self.assertIn("SOURCE_REVISION_MISMATCH:" +
                              ("self-repair" if field == "self_repair" else "strategy"),
                              ci_readiness.evaluate(case)["issues"])

    def test_source_receipt_counts_must_match_selected_design(self):
        for field, value in (("workflow_files", 3), ("jobs", 13), ("oracle_checks", 11)):
            with self.subTest(field=field):
                case = fixture()
                case["source_receipt"][field] = value
                report = ci_readiness.evaluate(case)
                self.assertEqual(report["status"], "HOLD")
                self.assertIn("SOURCE_OR_ORACLE_RECEIPT_MISMATCH", report["issues"])

    def test_same_revision_same_count_changed_design_cannot_reuse_receipt(self):
        case = fixture()
        design = next(d for d in case["scenario_manifest"]["designs"]
                      if d["id"] == case["selected_scenario_design"])
        design["jobs"][0]["seconds"] += 1
        report = ci_readiness.evaluate(case)
        self.assertEqual(report["status"], "HOLD")
        self.assertIn("SOURCE_NORMALIZED_DESIGN_DIGEST_MISMATCH", report["issues"])
        handoff = ci_readiness.evaluate_handoff(
            case, SHA, ci_readiness.canonical_digest(case["objective"]))
        self.assertEqual(handoff["status"], "HOLD")

    def test_missing_legacy_design_digest_holds(self):
        case = fixture()
        del case["source_receipt"]["normalized_design_sha256"]
        self.assertIn("SOURCE_NORMALIZED_DESIGN_DIGEST_MISMATCH",
                      ci_readiness.evaluate(case)["issues"])

    def test_boolean_schema_version_is_not_integer(self):
        case = fixture()
        case["source_receipt"]["schema_version"] = True
        self.assertIn("SOURCE_OR_ORACLE_RECEIPT_MISMATCH",
                      ci_readiness.evaluate(case)["issues"])

    def test_extra_static_authority_claims_are_refused(self):
        for flag in ("provider_job_dispatch_verified", "branch_rules_verified",
                     "proves_live_ci_assurance", "proves_runner_savings"):
            with self.subTest(flag=flag):
                case = fixture()
                case["source_receipt"][flag] = True
                self.assertIn("FORGED_SOURCE_VERIFICATION_AUTHORITY",
                              ci_readiness.evaluate(case)["issues"])

    def test_source_receipt_unknown_or_forged_authority_is_refused(self):
        case = fixture()
        case["source_receipt"]["status"] = "HOLD"
        self.assertIn("SOURCE_OR_ORACLE_RECEIPT_MISMATCH",
                      ci_readiness.evaluate(case)["issues"])
        case = fixture()
        case["source_receipt"]["automatic_cutover_authorized"] = True
        self.assertIn("FORGED_SOURCE_VERIFICATION_AUTHORITY",
                      ci_readiness.evaluate(case)["issues"])

    def test_no_negative_scenario_cannot_claim_readiness(self):
        case = fixture()
        # Simulated negative cases are required even when the main status passes.
        case["scenario_manifest"]["scenarios"] = [
            x for x in case["scenario_manifest"]["scenarios"]
            if x.get("expected_qualifies") is True
        ]
        report = ci_readiness.evaluate(case)
        self.assertEqual(report["status"], "HOLD")
        self.assertIn("ADVERSE_SCENARIO_MISSING", report["issues"])

    def test_negative_only_matching_suite_cannot_claim_readiness(self):
        case = fixture()
        case["scenario_manifest"]["scenarios"] = [
            x for x in case["scenario_manifest"]["scenarios"]
            if not x["expected_qualifies"]]
        report = ci_readiness.evaluate(case)
        self.assertEqual(report["status"], "HOLD")
        self.assertIn("POSITIVE_FULL_READY_SCENARIO_MISSING", report["issues"])

    def test_light_only_success_does_not_prove_full_candidate(self):
        case = fixture()
        case["scenario_manifest"]["scenarios"] = [
            x for x in case["scenario_manifest"]["scenarios"]
            if x["id"] != "ready-full"]
        self.assertIn("POSITIVE_FULL_READY_SCENARIO_MISSING",
                      ci_readiness.evaluate(case)["issues"])

    def test_unrelated_negative_is_not_matched_detector_control(self):
        case = fixture()
        case["scenario_manifest"]["scenarios"] = [
            x for x in case["scenario_manifest"]["scenarios"]
            if x["id"] in {"ready-full", "draft-full", "stale-ready-receipt"}]
        report = ci_readiness.evaluate(case)
        self.assertEqual(report["status"], "HOLD")
        self.assertIn("MATCHED_EXECUTED_FAILURE_SCENARIO_MISSING", report["issues"])

    def test_changed_workload_cannot_supply_matched_failure(self):
        case = fixture()
        case["scenario_manifest"]["scenarios"] = [
            x for x in case["scenario_manifest"]["scenarios"]
            if x["id"] in {"ready-full", "producer-failed"}]
        case["scenario_manifest"]["scenarios"][1]["changed_paths"] = ["src/other.py"]
        self.assertIn("MATCHED_EXECUTED_FAILURE_SCENARIO_MISSING",
                      ci_readiness.evaluate(case)["issues"])

    def test_handoff_inherits_negative_only_hold(self):
        case = fixture()
        case["scenario_manifest"]["scenarios"] = [
            x for x in case["scenario_manifest"]["scenarios"]
            if not x["expected_qualifies"]]
        report = ci_readiness.evaluate_handoff(
            case, SHA, ci_readiness.canonical_digest(case["objective"]))
        self.assertEqual(report["status"], "HOLD")
        self.assertFalse(report["candidate_eligible_for_external_review"])

    def test_repaired_baseline_not_observed_holds(self):
        case = fixture()
        case["strategy_fit"]["baseline"]["evidence"] = "estimated"
        self.assertIn("BASELINE_NOT_OBSERVED",
                      ci_readiness.evaluate(case)["issues"])

    def test_cli_acceptance_and_fail_closed_exit(self):
        case = fixture()
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "in.json"
            p.write_text(json.dumps(case))
            cmd = [sys.executable, str(ROOT / "scripts" / "ci_readiness.py"),
                   "--input", str(p), "--require-ready"]
            run = subprocess.run(cmd, capture_output=True, text=True)
            self.assertEqual(run.returncode, 0, run.stderr)
            self.assertEqual(json.loads(run.stdout)["status"], "READY_FOR_ONE_QUALIFICATION")
            case["controls"]["source_oracle_tests_executed"] = False
            p.write_text(json.dumps(case))
            run = subprocess.run(cmd, capture_output=True, text=True)
            self.assertEqual(run.returncode, 3, run.stderr)
            self.assertEqual(json.loads(run.stdout)["status"], "HOLD")

    def test_duplicate_json_key_and_nonfinite_refused(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "bad.json"
            cmd = [sys.executable, str(ROOT / "scripts" / "ci_readiness.py"),
                   "--input", str(p), "--require-ready"]
            for raw in ('{"schema_version":1,"schema_version":1}', '{"bad":NaN}'):
                with self.subTest(raw=raw):
                    p.write_text(raw)
                    run = subprocess.run(cmd, capture_output=True, text=True)
                    self.assertEqual(run.returncode, 2)

    def test_no_untrusted_execution_or_network_required(self):
        # The fixture has no live URLs, tokens or source commands to execute.
        report = ci_readiness.evaluate(fixture())
        self.assertTrue(report["diagnostic_results_recomputed_from_declared_inputs"])
        self.assertFalse(report["owner_authorization_granted"])


class LocalSourceBindingTests(unittest.TestCase):
    """Independent fictional Git checkout and static source binder exercises."""

    def make_source(self):
        from test_ci_source_reconcile import Sources
        source=Sources("test_exact_source_reconciles_but_remains_unverified_host_claim")
        source.setUp()
        self.addCleanup(source.doCleanups)
        root=source.root
        def git(*args):
            result=subprocess.run(["git","-C",str(root),*args],
                                  capture_output=True,text=True,check=True,
                                  timeout=8)
            return result.stdout.strip()
        git("init","-q")
        git("add",".github/workflows/verify.yml",
            ".github/workflows/release.yml","tests/test_workflow_contract.py")
        git("-c","user.name=Fictional Fixture",
            "-c","user.email=fixture@invalid.example",
            "commit","-qm","synthetic source snapshot")
        sha=git("rev-parse","HEAD")
        scenario=copy.deepcopy(source.s)
        scenario["source_revision"]=sha
        scenario["inventory"]["source_revision"]=sha
        for design in scenario["designs"]:
            design["source_revision"]=sha
        mapping=copy.deepcopy(source.mapping)
        mapping["source_revision"]=sha
        return source,scenario,mapping,sha

    @unittest.skipUnless(shutil.which("git"),"local Git executable required")
    def test_local_git_head_and_tracked_bytes_recomputed_without_oracle_execution(self):
        source,scenario,mapping,sha=self.make_source()
        result=ci_readiness.verify_local_source(source.root,scenario,mapping)
        self.assertEqual(result["local_head"],sha)
        self.assertEqual(result["verified_tracked_files"],3)
        self.assertEqual(result["binding"],
                         "LOCAL_GIT_HEAD_AND_TRACKED_SOURCE_BYTES_MATCHED")
        self.assertFalse(result["git_remote_ref_authenticated"])
        self.assertFalse(result["compiled_oracle_execution_verified"])
        self.assertEqual(result["source_receipt"]["status"],
                         "STATIC_SOURCE_RECONCILED")
        self.assertTrue(all(not row["executed"] for row in
                            result["source_receipt"]["oracle_evidence"]))

    @unittest.skipUnless(shutil.which("git"),"local Git executable required")
    def test_repinning_dirty_local_source_cannot_override_git_head(self):
        source,scenario,mapping,_=self.make_source()
        path=".github/workflows/verify.yml"
        source.write(path,source.workflow_files[path]+"\n# altered\n")
        source.repin()
        for item in mapping["workflow_files"]:
            if item["path"]==path:
                item["sha256"]=source.hash(path)
        with self.assertRaisesRegex(ci_readiness.Hold,
                                    "LOCAL_SOURCE_BYTES_NOT_AT_HEAD"):
            ci_readiness.verify_local_source(source.root,scenario,mapping)

    @unittest.skipUnless(shutil.which("git"),"local Git executable required")
    def test_claimed_revision_cannot_borrow_other_local_commit(self):
        source,scenario,mapping,_=self.make_source()
        scenario["source_revision"]="b"*40
        scenario["inventory"]["source_revision"]="b"*40
        for design in scenario["designs"]:
            design["source_revision"]="b"*40
        mapping["source_revision"]="b"*40
        with self.assertRaisesRegex(ci_readiness.Hold,"LOCAL_GIT_HEAD_MISMATCH"):
            ci_readiness.verify_local_source(source.root,scenario,mapping)

    @unittest.skipUnless(shutil.which("git"),"local Git executable required")
    def test_ambient_git_overrides_cannot_redirect_source_binding(self):
        from unittest.mock import patch
        source,scenario,mapping,sha=self.make_source()
        with patch.dict("os.environ",{"GIT_DIR":"/fictional-missing-git-dir","GIT_WORK_TREE":"/fictional-other-root"}):
            self.assertEqual(ci_readiness.verify_local_source(source.root,scenario,mapping)["local_head"],sha)

    def test_copy_pasted_static_source_receipt_drift_is_hold(self):
        case=fixture()
        local={"binding":"LOCAL_GIT_HEAD_AND_TRACKED_SOURCE_BYTES_MATCHED",
               "source_receipt":copy.deepcopy(case["source_receipt"]),
               "local_head":SHA}
        local["source_receipt"]["jobs"]=999
        report=ci_readiness.evaluate(case,local_source=local)
        self.assertIn("LOCAL_SOURCE_RECEIPT_DRIFT:jobs",report["issues"])
        self.assertEqual(report["status"],"HOLD")

    def test_local_detail_drift_with_equal_counts_is_hold(self):
        case = fixture()
        case["source_receipt"]["source_evidence"] = [{"job": "lint", "workflow_sha256": "a" * 64}]
        local = {"binding": "LOCAL_GIT_HEAD_AND_TRACKED_SOURCE_BYTES_MATCHED",
                 "source_receipt": copy.deepcopy(case["source_receipt"]),
                 "local_head": SHA}
        local["source_receipt"]["source_evidence"][0]["workflow_sha256"] = "b" * 64
        report = ci_readiness.evaluate(case, local_source=local)
        self.assertIn("LOCAL_SOURCE_RECEIPT_DRIFT:source_evidence", report["issues"])
        self.assertFalse(report["local_git_source_binding_verified"])
        self.assertEqual(report["source_receipt_basis"], "LOCAL_SOURCE_RECEIPT_INCONSISTENT")

    def test_local_omitted_detail_cannot_hide_recomputed_receipt(self):
        case = fixture()
        local = {"binding": "LOCAL_GIT_HEAD_AND_TRACKED_SOURCE_BYTES_MATCHED",
                 "source_receipt": copy.deepcopy(case["source_receipt"]),
                 "local_head": SHA}
        local["source_receipt"]["oracle_evidence"] = [{"executed": False}]
        report = ci_readiness.evaluate(case, local_source=local)
        self.assertIn("LOCAL_SOURCE_RECEIPT_DRIFT:oracle_evidence", report["issues"])
        self.assertFalse(report["local_git_source_binding_verified"])

    def test_source_bound_cli_guard_requires_actual_source_options(self):
        case=fixture()
        with tempfile.TemporaryDirectory() as tmp:
            target=Path(tmp)/"bundle.json"
            target.write_text(json.dumps(case),encoding="utf8")
            script=ROOT/"scripts"/"ci_readiness.py"
            run=subprocess.run([sys.executable,str(script),"--input",str(target),
                                "--require-ready","--require-source-bound"],
                               capture_output=True,text=True,timeout=12)
            self.assertEqual(run.returncode,3,run.stderr)
            receipt=json.loads(run.stdout)
            self.assertEqual(receipt["status"],"HOLD")
            self.assertIn("LOCAL_SOURCE_NOT_RECOMPUTED",receipt["issues"])
            self.assertFalse(receipt["ready_only_for_one_bounded_qualification"])
            self.assertFalse(receipt["local_git_source_binding_verified"])
            self.assertFalse(receipt["remote_git_identity_authenticated"])
            no_map=subprocess.run([sys.executable,str(script),"--input",str(target),
                                   "--source-root",str(tmp),"--require-source-bound"],
                                  capture_output=True,text=True,timeout=12)
            self.assertEqual(no_map.returncode,2)
            self.assertIn("source root and map",no_map.stderr)



class IntegrationHandoff(unittest.TestCase):
    def handoff(self, case, source=SHA, objective=None):
        return ci_readiness.evaluate_handoff(
            case, source, objective or ci_readiness.canonical_digest(case["objective"]))

    def test_positive_is_advisory_and_never_authorizes(self):
        case = fixture()
        report = self.handoff(case)
        self.assertEqual(report["status"], "ADVISORY")
        self.assertTrue(report["candidate_eligible_for_external_review"])
        for key in ("owner_authorization_granted", "policy_authenticated",
                    "provider_authenticated", "execution_authorized",
                    "merge_authorized", "release_authorized",
                    "publication_authorized", "end_to_end_ci_qualified"):
            self.assertIs(report[key], False)
        self.assertEqual(report["observed_provider_billing"], "NOT_MEASURED")

    def test_mismatched_source_and_objective_hold(self):
        result = self.handoff(fixture(), "b" * 40, "c" * 64)
        self.assertEqual(result["status"], "HOLD")
        self.assertEqual(result["reason_codes"],
                         ["SOURCE_BINDING_MISMATCH", "OBJECTIVE_BINDING_MISMATCH"])
        self.assertFalse(result["candidate_eligible_for_external_review"])

    def test_objective_drift_holds(self):
        case = fixture()
        digest = ci_readiness.canonical_digest(case["objective"])
        case["objective"]["min_runner_savings_percent"] = 1
        self.assertEqual(self.handoff(case, objective=digest)["reason_codes"],
                         ["OBJECTIVE_BINDING_MISMATCH"])

    def test_canonical_failure_cannot_be_overridden(self):
        case = fixture()
        case["controls"]["native_and_unique_detectors_preserved"] = False
        self.assertEqual(self.handoff(case)["reason_codes"], ["CANONICAL_READINESS_HOLD"])
        case["status"] = "READY_FOR_ONE_QUALIFICATION"
        self.assertEqual(self.handoff(case)["reason_codes"],
                         ["INVALID_OR_UNSUPPORTED_READINESS_INPUT"])

    def test_invalid_expected_binding_and_nonfinite_input(self):
        case = fixture()
        self.assertEqual(self.handoff(case, source="main")["status"], "HOLD")
        digest = ci_readiness.canonical_digest(case["objective"])
        case["objective"]["min_runner_savings_percent"] = float("nan")
        self.assertEqual(self.handoff(case, objective=digest)["status"], "HOLD")

    def test_deterministic_and_private_diagnostics_not_copied(self):
        case = fixture()
        first = self.handoff(case)
        self.assertEqual(first, self.handoff(dict(reversed(list(case.items())))))
        case["selected_strategy"] = "private-diagnostic-marker"
        report = self.handoff(case)
        self.assertEqual(report["status"], "HOLD")
        self.assertNotIn("private-diagnostic-marker", json.dumps(report))
        self.assertNotEqual(first["input_sha256"], report["input_sha256"])

    def test_cli_hold_is_nonzero_without_require_ready(self):
        case = fixture()
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "bundle.json"
            target.write_text(json.dumps(case), encoding="utf8")
            run = subprocess.run(
                [sys.executable, str(ROOT / "scripts" / "ci_readiness.py"),
                 "--input", str(target), "--handoff", "--expected-source-revision",
                 "b" * 40, "--expected-objective-sha256",
                 ci_readiness.canonical_digest(case["objective"])],
                capture_output=True, text=True, timeout=12)
            self.assertEqual(run.returncode, 3, run.stderr)
            self.assertEqual(json.loads(run.stdout)["status"], "HOLD")




class KnownImpactTests(unittest.TestCase):
    def test_known_readme_replay_required(self):
        d=fixture();del d["impact_preflight"]
        self.assertIn("IMPACT_PREFLIGHT_MISSING",ci_readiness.evaluate(d)["issues"])

    def test_known_readme_positive_and_claim_failure_recomputed(self):
        r=ci_readiness.evaluate(fixture())
        self.assertEqual(r["status"],"READY_FOR_ONE_QUALIFICATION",r["issues"])
        p=r["known_change_impact_preflight"]
        self.assertEqual(p["status"],"KNOWN_CHANGE_REPLAY_AS_SUPPLIED")
        self.assertFalse(p["claim_oracle_executed"])
        self.assertEqual(len(p["cases"]),8)

    def test_reproducibility_leak_in_light_route_blocks(self):
        d=fixture();design=d["scenario_manifest"]["designs"][1]
        next(j for j in design["jobs"] if j["id"]=="repro")["routes"].append("light")
        r=ci_readiness.evaluate(d)
        self.assertIn("IMPACT_DISPATCH_ROSTER_MISMATCH:ready-release",r["issues"])
        self.assertIn("IMPACT_RUNNER_BUDGET_EXCEEDED:ready-release",r["issues"])

    def test_forward_cost_relocation(self):
        d=fixture();design=d["scenario_manifest"]["designs"][1]
        next(w for w in design["workflows"] if w["id"]=="repro")["events"].append("push")
        next(j for j in design["jobs"] if j["id"]=="repro")["eligible_events"].append("push")
        r=ci_readiness.evaluate(d)
        self.assertIn("IMPACT_FULL_WORK_RELOCATED:forward-merge",r["issues"])

    def test_mixed_executable_mode_rename_and_spec_full(self):
        for patch in (dict(path="src/code.py"),dict(path="spec.md"),dict(status="A"),
                      dict(status="D"),dict(status="R100"),dict(new_mode="100755"),
                      dict(new_mode="120000")):
            d=fixture();ch=d["impact_preflight"]["change"];ch["rows"][0].update(patch)
            self.assertEqual(ci_readiness.impact_route(ch,{"README.md"}),"full")
        d=fixture();ch=d["impact_preflight"]["change"]
        ch["rows"].append(dict(ch["rows"][0],path="src/code.py"))
        self.assertEqual(ci_readiness.impact_route(ch,{"README.md"}),"full")

    def test_stale_diff_base_or_consumer_inventory_blocks(self):
        d=fixture();p=d["impact_preflight"];p["change"]["rows"][0]["new_oid"]="3"*40
        p["base_receipt"]["tree"]="0"*40;p["allowlist"][0]["consumers_complete"]=False
        r=ci_readiness.evaluate(d)
        for issue in ("IMPACT_DIFF_DIGEST_MISMATCH","IMPACT_QUALIFIED_BASE_MISSING","IMPACT_CONSUMER_AUDIT_INCOMPLETE"):
            self.assertIn(issue,r["issues"])

    def test_missing_lifecycle_and_known_miss_blocks(self):
        d=fixture();p=d["impact_preflight"];p["cases"].pop()
        p["unresolved_obligations"]=["known-recurrence"]
        r=ci_readiness.evaluate(d)
        self.assertIn("IMPACT_LIFECYCLE_COVERAGE_MISSING",r["issues"])
        self.assertIn("IMPACT_KNOWN_OBLIGATION_UNRESOLVED",r["issues"])

    def test_required_status_mapping_and_claim_job_cannot_disappear(self):
        d=fixture();p=d["impact_preflight"];p["cases"][0]["required_contexts"]=[]
        p["cases"][0]["context_obligations"]={}
        self.assertIn("IMPACT_SELECTIVE_STATUS_OR_CLAIM_MISSING:ready-default",
                      ci_readiness.evaluate(d)["issues"])
        d=fixture();d["impact_preflight"]["allowlist"][0]["claim_jobs"]=["repro"]
        self.assertIn("IMPACT_DOC_CLAIM_NOT_EXECUTED:ready-default",ci_readiness.evaluate(d)["issues"])

    @unittest.skipUnless(shutil.which("git"),"Git unavailable")
    def test_exact_local_tree_diff_and_mode_recomputed(self):
        def git(root,*args):
            return subprocess.check_output(["git","-C",str(root),*args],stderr=subprocess.DEVNULL).decode().strip()
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp).resolve();git(root,"init")
            path=root/"README.md";path.write_text("before")
            git(root,"add","README.md")
            git(root,"-c","user.name=Fixture","-c","user.email=fixture@invalid.example","commit","-m","base")
            base=git(root,"rev-parse","HEAD");bt=git(root,"rev-parse","HEAD^{tree}");old=git(root,"rev-parse","HEAD:README.md")
            path.write_text("after");git(root,"add","README.md")
            git(root,"-c","user.name=Fixture","-c","user.email=fixture@invalid.example","commit","-m","head")
            head=git(root,"rev-parse","HEAD");ht=git(root,"rev-parse","HEAD^{tree}");new=git(root,"rev-parse","HEAD:README.md")
            change=dict(base_revision=base,head_revision=head,base_tree=bt,head_tree=ht,
                rows=[dict(path="README.md",status="M",old_mode="100644",new_mode="100644",old_oid=old,new_oid=new)])
            self.assertTrue(ci_readiness.read_exact_change(root,change))
            change["rows"][0]["new_mode"]="100755"
            with self.assertRaisesRegex(ci_readiness.Hold,"LOCAL_IMPACT_DIFF_MISMATCH"):
                ci_readiness.read_exact_change(root,change)


class CompletionContractTests(unittest.TestCase):
    def fixture(self):
        from test_ci_cost_model import (TemporalScopeTests, DatedEconomicTests,
            AccountingRestatementTests, CorrectionLedgerTests)
        from test_ci_matched_strategy import GovernedBatchingTests, ElapsedInvalidationTests
        from test_ci_scenario import NativeEvidenceTests, LaneHealthTests
        from test_ci_results_proof import case as outcome_case
        import ci_cost_model as cost
        sc=TemporalScopeTests().comparison()
        sc["baseline_scope"]=sc["candidate_scope"]="full-lifecycle"
        # Synthetic independent run identities. The baseline has one
        # additional execution, so the full lifecycle really differs.
        b=sc["baseline"];c=sc["candidate"]
        for at in b["observations"]["attempts"]:
            at["pages"][0]["jobs"][0]["completed_at"]="2026-01-01T00:02:00Z"
        b["accounting_sha256"]=cost.receipt_digest(cost.evaluate(b["observations"],b["lanes"]))
        account=dict(observations=c["observations"],lanes=c["lanes"])
        econ=DatedEconomicTests().fixture()
        econ.update(account,accounting_sha256=c["accounting_sha256"])
        correction,cpin=AccountingRestatementTests().fixture()
        allocation,apin=CorrectionLedgerTests().fixture()
        batch=GovernedBatchingTests().fixture(True)
        elapsed=ElapsedInvalidationTests().fixture()
        ne=NativeEvidenceTests()
        native=dict(partition=ne.fixture(),inventory=ne.inventory(),resources=ne.resources())
        health=LaneHealthTests().fixture()
        # Bind native receipt identities to actual origin executions.
        p=native["partition"];r=native["resources"]
        p["run"]["run_id"]=11
        for i,row in enumerate(p["receipts"]):
            row.update(run_id=11,attempt=1 if i==0 else 2,job_id=1 if i==0 else 4)
        # Resource reconciliation requires one native attempt; use the
        # same-attempt fixture below for the successful chain.
        obs=c["observations"]
        retry=obs["attempts"][1]["pages"][0]["jobs"][1]
        first=obs["attempts"][0]["pages"][0]
        first["jobs"].append(retry);first["total_count"]+=1
        obs["attempts"][0]["total_count"]+=1
        obs["attempts"][1]["pages"][0]["jobs"].pop()
        obs["attempts"][1]["pages"][0]["total_count"]-=1
        obs["attempts"][1]["total_count"]-=1
        from test_ci_cost_model import BoundEconomicReplayTests
        c["lanes"]=BoundEconomicReplayTests().lanes(obs)
        # Native lane IDs are the canonical accounting lanes, not aliases.
        for binding in c["lanes"]["rows"]:
            binding["lane"]={"gate":"first","native":"second"}.get(binding["lane"],binding["lane"])
        for binding in b["lanes"]["rows"]:
            binding["lane"]={"gate":"first","native":"second"}.get(binding["lane"],binding["lane"])
        b["accounting_sha256"]=cost.receipt_digest(cost.evaluate(b["observations"],b["lanes"]))
        c["attribution"]["executions"][-1]["attempt"]=1
        c["accounting_sha256"]=cost.receipt_digest(cost.evaluate(obs,c["lanes"]))
        account=dict(observations=obs,lanes=c["lanes"])
        econ.update(account,accounting_sha256=c["accounting_sha256"])
        p["receipts"][1]["attempt"]=1
        r["run_id"]=11
        for i,o in enumerate(r["observations"]):o["job_id"]=p["receipts"][i]["job_id"]
        health["policies"]=[];health["expected"]=[];health["observations"]=[]
        for n in p["receipts"]:
            h=LaneHealthTests().fixture()
            h["policies"][0]["lane"]=n["lane"]
            e=h["expected"][0];e.update(lane=n["lane"],run_id=11,attempt=1,job_id=n["job_id"])
            o=h["observations"][0];o.update(e,duration_ms=10)
            health["policies"]+=h["policies"];health["expected"].append(e);health["observations"].append(o)
        outcome=outcome_case()
        outcome["pairs"][0]["optimized"]["run_id"]="11"
        outcome["pairs"][0]["baseline"]["attempt"]=2
        outcome["failure_feedback"]=dict(baseline_seconds=120,optimized_seconds=100)
        for role,bundle in (("baseline",b),("optimized",c)):
            v=outcome["pairs"][0][role];v["head"]=SHA
            source=bundle["observations"]["attempts"][v["attempt"]-1]["pages"][0]["jobs"]
            v["jobs"]=[dict(name={"gate":"first","native":"second"}.get(j["name"],j["name"]),needs=[],started_at=j["started_at"],
                            completed_at=j["completed_at"],billed_runner_minutes=None,result="success")
                       for j in source if j["runner_id"] and j["conclusion"]=="success"]
        outcome["assurance"]["known_optimization_obligations"]=[
            dict(id="docs-recurrence",status="resolved",provider_inventory_compared=True,allocated_minutes_compared=True)]
        inputs=dict(accounting=account,economics=econ,batching=batch,elapsed=elapsed,
                    health=health,native=native,scopes=sc,readiness=fixture(),outcome=outcome)
        inputs.update({"accounting-correction":correction,"allocation-correction":allocation})
        specs={}
        for k,v in inputs.items():
            pin=cpin if k=="accounting-correction" else apin if k=="allocation-correction" else None
            report,status=ci_readiness.completion_control(k,v,pin)
            self.assertEqual(report["status"],status,(k,report))
            specs[k]=dict(input_sha256=ci_readiness.completion_digest(v),
                          report_sha256=ci_readiness.completion_digest(report),frozen_sha256=pin)
        contract=dict(schema_version=1,profile="full-empirical-transfer",source_revision=SHA,
                      objective_sha256=ci_readiness.canonical_digest(inputs["readiness"]["objective"]),
                      provider=obs["provider"],repository=obs["repository"],
                      known_obligations=["docs-recurrence"],
                      outcome_graph_sha256=ci_readiness.completion_digest(ci_readiness.outcome_graph(outcome)),controls=specs)
        return dict(schema_version=1,controls={k:copy.deepcopy(v) for k,v in inputs.items()}),contract

    def rebind(self,d,c,k):
        raw=d["controls"][k];s=c["controls"][k]
        report,_=ci_readiness.completion_control(k,raw,s["frozen_sha256"])
        s.update(input_sha256=ci_readiness.completion_digest(raw),
                 report_sha256=ci_readiness.completion_digest(report))

    def test_full_chain_recomputes_but_never_authorizes_completion(self):
        d,c=self.fixture();r=ci_readiness.completion(d,c)
        self.assertEqual(r["status"],"DECLARED_COMPLETION_EVIDENCE_RECONCILED",r["issues"])
        self.assertEqual(set(r["requirements_recomputed"]),{f"FR-{i}" for i in range(1,19)}|{"P0-known-change","P0-closure"})
        self.assertFalse(r["actual_completion_established"])
        self.assertFalse(r["acceptance_scenarios_executed_by_bridge"])
        self.assertTrue(r["outstanding_external_gates"])

    def test_missing_input_and_forged_report_hash_hold(self):
        d,c=self.fixture();del d["controls"]["health"]
        r=ci_readiness.completion(d,c)
        self.assertEqual(r["next_control"],"health")
        self.assertIn("health:MISSING_RAW_INPUT",r["issues"])
        d,c=self.fixture();c["controls"]["health"]["report_sha256"]="0"*64
        self.assertIn("health:REPORT_DIGEST_MISMATCH",ci_readiness.completion(d,c)["issues"])

    def test_green_unrelated_accounting_and_objective_drift(self):
        d,c=self.fixture();d["controls"]["economics"]["observations"]["repository"]="other/repo"
        d["controls"]["economics"]["lanes"]["repository"]="other/repo"
        import ci_cost_model as cost
        e=d["controls"]["economics"]
        e["accounting_sha256"]=cost.receipt_digest(cost.evaluate(e["observations"],e["lanes"]))
        self.rebind(d,c,"economics")
        c["objective_sha256"]="0"*64
        r=ci_readiness.completion(d,c)
        self.assertIn("ACCOUNTING_INPUT_DRIFT:economics",r["issues"])
        self.assertIn("OBJECTIVE_OR_SOURCE_DRIFT",r["issues"])

    def test_known_ledger_cannot_be_emptied(self):
        d,c=self.fixture();d["controls"]["outcome"]["assurance"]["known_optimization_obligations"]=[]
        self.rebind(d,c,"outcome")
        self.assertIn("KNOWN_OPTIMIZATION_ROSTER_DRIFT",ci_readiness.completion(d,c)["issues"])

    def test_canonical_hold_cannot_be_pinned_green(self):
        d,c=self.fixture()
        d["controls"]["health"]["observations"][0]["outcome"]="oom"
        self.rebind(d,c,"health")
        self.assertIn("health:CANONICAL_CONTROL_HOLD",ci_readiness.completion(d,c)["issues"])

    def test_health_lane_relabel_and_foreign_origin_hold(self):
        d,c=self.fixture()
        health=d["controls"]["health"]
        health["expected"][0]["job_id"]=999
        health["observations"][0]["job_id"]=999
        self.rebind(d,c,"health")
        r=ci_readiness.completion(d,c)
        self.assertIn("HEALTH_ORIGIN_NOT_IN_ACCOUNTING",r["issues"])
        self.assertIn("NATIVE_HEALTH_NOT_IN_SCOPE",r["issues"])

    def test_dependency_graph_pin_is_independent_of_report_pin(self):
        d,c=self.fixture()
        c["outcome_graph_sha256"]="0"*64
        r=ci_readiness.completion(d,c)
        self.assertIn("OUTCOME_DEPENDENCY_GRAPH_DRIFT",r["issues"])
        self.assertEqual(r["status"],"HOLD")

    def test_completion_cli_accepts_exact_pins_and_refuses_tamper(self):
        import hashlib
        d,c=self.fixture()
        with tempfile.TemporaryDirectory() as tmp:
            a,b=Path(tmp)/"input.json",Path(tmp)/"contract.json"
            for path,value in ((a,d),(b,c)):path.write_text(json.dumps(value),encoding="utf8")
            pin=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
            cmd=[sys.executable,str(ROOT/"scripts"/"ci_readiness.py"),"--input",str(a),
                 "--completion-input-sha256",pin(a),"--completion-contract",str(b),
                 "--completion-contract-sha256",pin(b)]
            result=subprocess.run(cmd,capture_output=True,text=True,timeout=20)
            self.assertEqual(result.returncode,0,result.stderr)
            self.assertFalse(json.loads(result.stdout)["actual_completion_established"])
            b.write_bytes(b.read_bytes()+b" ")
            result=subprocess.run(cmd,capture_output=True,text=True,timeout=20)
            self.assertEqual(result.returncode,2,result.stderr)
            self.assertFalse(result.stdout)

    def test_fixed_control_roster_and_raw_tamper(self):
        d,c=self.fixture();del c["controls"]["elapsed"]
        with self.assertRaisesRegex(ci_readiness.Hold,"contract incomplete"):ci_readiness.completion(d,c)
        d,c=self.fixture();d["controls"]["health"]["observations"][0]["duration_ms"]=11
        self.assertIn("health:INPUT_DIGEST_MISMATCH",ci_readiness.completion(d,c)["issues"])


if __name__ == "__main__":
    unittest.main()
