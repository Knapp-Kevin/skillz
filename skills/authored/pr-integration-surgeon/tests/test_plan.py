"""Synthetic adversarial PR integration plan tests; no GitHub calls or writes."""
import copy
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "plan.py"
spec = importlib.util.spec_from_file_location("integration_plan", SCRIPT)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
A, B, C = "a" * 40, "b" * 40, "c" * 40


def pr(number, head=B, **updates):
    value = {"number": number, "head_sha": head, "base_sha": A, "draft": False,
             "mergeability": "clean", "review": {"state": "approved", "head_sha": head},
             "checks": [{"name": "unit", "app": "actions", "state": "success", "head_sha": head},
                        {"name": "security", "app": "security", "state": "success", "head_sha": head}],
             "depends_on": [], "touched_paths": ["src/component_%s.py" % number],
             "paths_complete": True, "issue_refs": [number + 300]}
    value.update(updates)
    return value


def data(*prs):
    return {"schema_version": 1, "repository": "fictional/example", "observed_at": "2026-11-22T21:00:00Z",
            "base_branch": "main", "base_sha": A,
            "policy": {"observed_complete": True, "merge_queue": "none", "review_required": True,
                       "required_checks": [{"name": "unit", "app": "actions"},
                                           {"name": "security", "app": "security"}]},
            "prs": list(prs) if prs else [pr(101)]}


class IntegrationTest(unittest.TestCase):
    def result(self, d=None):
        return mod.plan(data() if d is None else d)

    def hold(self, needle, d):
        with self.assertRaisesRegex(mod.Hold, needle):
            mod.plan(d)

    def test_only_live_recheck_candidate_never_a_merged_outcome(self):
        r = self.result()
        self.assertEqual(r["prs"][0]["state"], "LIVE_RECHECK_CANDIDATE")
        self.assertEqual(r["first_recheck_candidate"], 101)
        for k in ("live_provider_verified", "actual_merge_eligibility_verified",
                  "review_and_security_rules_independently_verified",
                  "merge_queue_group_ci_verified", "merge_performed",
                  "postmerge_delivery_verified", "issues_closed"):
            self.assertFalse(r[k], k)
        self.assertEqual(r["prs"][0]["declared_issue_refs_not_closed"], [401])

    def test_draft_requires_blocker_fix(self):
        result = self.result(data(pr(1, draft=True)))["prs"][0]
        self.assertEqual(result["state"], "BLOCKED")
        self.assertIn("DRAFT_PR", result["blocking_reasons"])

    def test_reported_merge_conflict_requires_fix(self):
        self.assertIn("OBSERVED_CONFLICT_NEEDS_REPAIR",
                      self.result(data(pr(1, mergeability="conflicting")))["prs"][0]["blocking_reasons"])

    def test_unknown_mergeability_must_not_recommend_merge(self):
        r = self.result(data(pr(1, mergeability="unknown")))["prs"][0]
        self.assertEqual(r["state"], "HOLD_RECHECK")
        self.assertIn("MERGEABILITY_NOT_ESTABLISHED", r["unverified_requirements"])

    def test_provider_reported_blocked_kept_distinct(self):
        r = self.result(data(pr(1, mergeability="blocked")))["prs"][0]
        self.assertIn("PROVIDER_REPORTED_BLOCKED", r["blocking_reasons"])

    def test_stale_check_at_previous_head_is_held(self):
        p = pr(1)
        p["checks"][0]["head_sha"] = C
        r = self.result(data(p))["prs"][0]
        self.assertIn("STALE_CHECK_HEAD:unit@actions", r["unverified_requirements"])
        self.assertEqual(r["state"], "HOLD_RECHECK")

    def test_missing_required_security_check_holds(self):
        p = pr(1)
        p["checks"].pop()
        self.assertIn("REQUIRED_CHECK_NOT_OBSERVED:security@security",
                      self.result(data(p))["prs"][0]["unverified_requirements"])

    def test_failed_required_check_is_blocked(self):
        p = pr(1)
        p["checks"][0]["state"] = "failure"
        r = self.result(data(p))["prs"][0]
        self.assertIn("REQUIRED_CHECK_FAILED:unit@actions", r["blocking_reasons"])

    def test_neutral_skipped_and_pending_are_not_silent_success(self):
        for status in ("neutral", "skipped", "pending", "cancelled", "unknown"):
            with self.subTest(status=status):
                p = pr(1)
                p["checks"][0]["state"] = status
                r = self.result(data(p))["prs"][0]
                self.assertIn("REQUIRED_CHECK_NOT_CONFIRMED_SUCCESS:unit@actions",
                              r["unverified_requirements"])

    def test_same_check_name_different_app_is_not_equivalent(self):
        d = data()
        d["policy"]["required_checks"][0]["app"] = "trusted-app"
        self.assertIn("REQUIRED_CHECK_NOT_OBSERVED:unit@trusted-app",
                      self.result(d)["prs"][0]["unverified_requirements"])

    def provider_checks(self):
        d = data()
        names = ("Socket Security: Pull Request Alerts", "Socket Security: Project Report")
        d["policy"]["required_checks"] = [{"name": n, "app": "socket-security"} for n in names]
        d["prs"][0]["checks"] = [{**c, "head_sha": B, "state": "success"}
                                  for c in d["policy"]["required_checks"]]
        return d

    def test_provider_display_names_with_spaces_and_colon(self):
        d = self.provider_checks()
        self.assertEqual(self.result(d)["first_recheck_candidate"], 101)
        d["prs"][0]["draft"] = True
        row = self.result(d)["prs"][0]
        self.assertEqual(row["state"], "BLOCKED")
        self.assertIn("DRAFT_PR", row["blocking_reasons"])

    def test_display_names_preserve_exact_whitespace_case_and_app(self):
        d = self.provider_checks()
        check = d["prs"][0]["checks"][0]
        original = check.copy()
        for replacement in ("Socket Security: Pull  Request Alerts",
                            "socket Security: Pull Request Alerts",
                            "Socket Security: PullRequest Alerts"):
            check["name"] = replacement
            row = self.result(d)["prs"][0]
            self.assertEqual(row["state"], "HOLD_RECHECK")
            self.assertIn("REQUIRED_CHECK_NOT_OBSERVED:" + original["name"] + "@socket-security",
                          row["unverified_requirements"])
        check.update(original, app="different-app")
        self.assertEqual(self.result(d)["prs"][0]["state"], "HOLD_RECHECK")

    def test_display_names_reject_controls_edge_space_and_oversize(self):
        for name in ("", " ", " CI", "CI ", "CI\npass", "CI\tpass",
                     "CI\x00", "CI\u202e", "CI\u200b", "x" * 129, None):
            with self.subTest(name=name):
                for required in (True, False):
                    d = self.provider_checks()
                    rows = (d["policy"]["required_checks"] if required
                            else d["prs"][0]["checks"])
                    rows[0]["name"] = name
                    self.hold("invalid display name", d)

    def test_display_names_support_printable_unicode_without_folding(self):
        d = self.provider_checks()
        d["policy"]["required_checks"][0]["name"] = "Build / café (Linux)"
        d["prs"][0]["checks"][0]["name"] = "Build / café (Linux)"
        self.assertEqual(self.result(d)["first_recheck_candidate"], 101)
        d["prs"][0]["checks"][0]["name"] = "Build / cafe\u0301 (Linux)"
        self.assertEqual(self.result(d)["prs"][0]["state"], "HOLD_RECHECK")

    def test_approval_on_old_head_is_not_accepted(self):
        p = pr(1)
        p["review"]["head_sha"] = C
        self.assertIn("REVIEW_NOT_BOUND_TO_CURRENT_HEAD",
                      self.result(data(p))["prs"][0]["unverified_requirements"])

    def test_changes_requested_blocks_instead_of_counting_approval(self):
        p = pr(1)
        p["review"]["state"] = "changes_requested"
        self.assertIn("REVIEW_CHANGES_REQUESTED",
                      self.result(data(p))["prs"][0]["blocking_reasons"])

    def test_unknown_or_pending_review_holds(self):
        for state in ("pending", "unknown"):
            p = pr(1)
            p["review"]["state"] = state
            self.assertIn("REQUIRED_REVIEW_NOT_APPROVED",
                          self.result(data(p))["prs"][0]["unverified_requirements"])

    def test_explicit_no_review_policy_with_verified_policy_is_allowed_as_candidate(self):
        d = data()
        d["policy"]["review_required"] = False
        d["prs"][0]["review"] = {"state": "unknown", "head_sha": None}
        self.assertEqual(self.result(d)["prs"][0]["state"], "LIVE_RECHECK_CANDIDATE")

    def test_unverified_branch_policy_blocks_eligibility_inference(self):
        d = data()
        d["policy"]["observed_complete"] = False
        self.assertIn("BRANCH_POLICY_NOT_COMPLETELY_OBSERVED",
                      self.result(d)["prs"][0]["unverified_requirements"])

    def test_merge_queue_unknown_blocks_eligibility_inference(self):
        d = data()
        d["policy"]["merge_queue"] = "unknown"
        self.assertIn("MERGE_QUEUE_POLICY_UNKNOWN",
                      self.result(d)["prs"][0]["unverified_requirements"])

    def test_merge_queue_required_is_candidate_only_not_queue_pass(self):
        d = data()
        d["policy"]["merge_queue"] = "required"
        r = self.result(d)
        self.assertEqual(r["first_recheck_candidate"], 101)
        self.assertFalse(r["merge_queue_group_ci_verified"])

    def test_base_sha_not_equal_snapshot_requires_recheck(self):
        p = pr(1, base_sha=C)
        self.assertIn("BASE_REVISION_MISMATCH",
                      self.result(data(p))["prs"][0]["unverified_requirements"])

    def test_simple_dependency_orders_parent_but_blocks_child(self):
        d = data(pr(103, depends_on=[102]), pr(102))
        r = self.result(d)
        self.assertEqual(r["plan_order"], [102, 103])
        self.assertEqual(r["first_recheck_candidate"], 102)
        self.assertEqual(r["prs"][1]["state"], "HOLD_RECHECK")
        self.assertIn("WAIT_FOR_PARENT_INTEGRATION_AND_REFRESH:#102",
                      r["prs"][1]["unverified_requirements"])

    def test_multiple_stacked_dependencies_ordered_deterministically(self):
        d = data(pr(4, depends_on=[3, 2]), pr(3, depends_on=[2]), pr(2))
        self.assertEqual(self.result(d)["plan_order"], [2, 3, 4])

    def test_missing_dependency_needs_evidence_not_automatic_assumption(self):
        r = self.result(data(pr(2, depends_on=[1])))
        self.assertIn("DEPENDENCY_NOT_IN_OPEN_SNAPSHOT_OR_PROVEN_MERGED:#1",
                      r["prs"][0]["unverified_requirements"])

    def test_cycle_is_invalid_even_if_every_pr_has_green_checks(self):
        self.hold("DEPENDENCY_CYCLE", data(pr(1, depends_on=[2]), pr(2, depends_on=[1])))

    def test_self_dependency_holds(self):
        self.hold("invalid/self PR dependency", data(pr(1, depends_on=[1])))

    def test_duplicate_dependency_is_rejected(self):
        self.hold("duplicate entries", data(pr(2, depends_on=[1, 1])))

    def test_same_file_modified_by_two_prs_is_only_advisory(self):
        p1 = pr(1, touched_paths=["src/core.py"])
        p2 = pr(2, touched_paths=["src/core.py"])
        rows = self.result(data(p1, p2))["prs"]
        self.assertEqual(rows[0]["state"], "LIVE_RECHECK_CANDIDATE")
        self.assertEqual(rows[0]["overlapping_paths_advisory"],
                         [{"with_pr": 2, "paths": ["src/core.py"]}])
        self.assertEqual(rows[1]["overlapping_paths_advisory"][0]["with_pr"], 1)

    def test_incomplete_paths_hold_without_false_no_collision(self):
        row = self.result(data(pr(1, paths_complete=False), pr(2)))["prs"][0]
        self.assertEqual(row["overlapping_paths_advisory"], [])
        self.assertIn("CHANGED_PATH_INVENTORY_INCOMPLETE", row["unverified_requirements"])

    def test_invalid_traversal_and_absolute_paths_are_refused(self):
        for path in ("../private", "src/../private", "/etc/passwd", "./src/a.py", "src//a.py", "C:\\secrets"):
            with self.subTest(path=path):
                self.hold("unsafe or ambiguous touched path", data(pr(1, touched_paths=[path])))

    def test_duplicate_changed_paths_refused(self):
        self.hold("duplicate entries", data(pr(1, touched_paths=["src/a", "src/a"])))

    def test_duplicate_pr_number_is_refused(self):
        self.hold("duplicate PR number", data(pr(2), pr(2)))

    def test_invalid_head_sha_refused(self):
        self.hold("exact 40-char lowercase SHA", data(pr(1, head_sha="fake")))

    def test_wrong_review_sha_refused(self):
        self.hold("review HEAD", data(pr(1, review={"state": "approved", "head_sha": "a"})))

    def test_malformed_required_app_identity_refused(self):
        d = data()
        d["policy"]["required_checks"][0]["app"] = ""
        self.hold("invalid label", d)

    def test_unknown_policy_fields_refused(self):
        d = data()
        d["policy"]["override_merge_checks"] = True
        self.hold("unexpected fields", d)

    def test_unknown_PR_fields_refused(self):
        d = data()
        d["prs"][0]["close_all_issues"] = True
        self.hold("unexpected fields", d)

    def test_duplicate_check_name_and_app_refused(self):
        p = pr(1)
        p["checks"].append(copy.deepcopy(p["checks"][0]))
        self.hold("duplicate check identity", data(p))

    def test_issue_reference_never_closes_issue(self):
        r = self.result(data(pr(1, issue_refs=[500, 501])))
        self.assertEqual(r["prs"][0]["declared_issue_refs_not_closed"], [500, 501])
        self.assertFalse(r["issues_closed"])

    def test_empty_pr_snapshot_has_no_auto_merge(self):
        d = data()
        d["prs"] = []
        r = self.result(d)
        self.assertEqual(r["plan_order"], [])
        self.assertIsNone(r["first_recheck_candidate"])

    def test_exact_snapshot_time_requires_timezone(self):
        d = data()
        d["observed_at"] = "2026-11-22T21:00:00"
        self.hold("requires timezone", d)

    def test_nonboolean_draft_refused(self):
        self.hold("nonboolean draft", data(pr(1, draft="false")))

    def test_nonboolean_policy_completeness_refused(self):
        d = data()
        d["policy"]["observed_complete"] = 1
        self.hold("nonboolean policy completeness", d)

    def test_optional_review_does_not_hide_reported_changes_requested(self):
        d = data(pr(1, review={"state": "changes_requested", "head_sha": B}))
        d["policy"]["review_required"] = False
        row = self.result(d)["prs"][0]
        self.assertEqual(row["state"], "BLOCKED")
        self.assertIn("REVIEW_CHANGES_REQUESTED", row["blocking_reasons"])

    def test_optional_stale_negative_review_requires_refresh(self):
        d = data(pr(1, review={"state": "changes_requested", "head_sha": C}))
        d["policy"]["review_required"] = False
        row = self.result(d)["prs"][0]
        self.assertIn("REVIEW_CHANGES_REQUESTED", row["blocking_reasons"])
        self.assertIn("REVIEW_NOT_BOUND_TO_CURRENT_HEAD", row["unverified_requirements"])

    def test_overlap_samples_bounded_with_exact_counts_and_stable_order(self):
        paths = ["src/shared_%02d.py" % i for i in range(20)]
        prs = [pr(n, touched_paths=list(reversed(paths))) for n in range(1, 22)]
        result = self.result(data(*reversed(prs)))
        row = result["prs"][0]
        self.assertEqual(row["overlap_peer_count"], 20)
        self.assertEqual(row["overlap_path_occurrence_count"], 400)
        self.assertTrue(row["overlap_advisory_truncated"])
        self.assertEqual(len(row["overlapping_paths_advisory"]), mod.MAX_OVERLAP_PEERS)
        self.assertEqual(row["overlapping_paths_advisory"][0],
                         {"with_pr": 2, "paths": sorted(paths)[:mod.MAX_OVERLAP_PATHS]})
        self.assertEqual(result, self.result(data(*prs)))
        self.assertEqual(row["state"], "LIVE_RECHECK_CANDIDATE")
        self.assertFalse(result["actual_merge_eligibility_verified"])

    def test_overlap_exact_sample_boundary_not_truncated(self):
        paths = ["src/x%d.py" % i for i in range(mod.MAX_OVERLAP_PATHS)]
        prs = [pr(n, touched_paths=paths) for n in range(1, mod.MAX_OVERLAP_PEERS + 2)]
        row = self.result(data(*prs))["prs"][0]
        self.assertFalse(row["overlap_advisory_truncated"])
        self.assertEqual(row["overlap_peer_count"], mod.MAX_OVERLAP_PEERS)

    def test_other_incomplete_inventory_explicitly_disclaims_overlap_coverage(self):
        rows = self.result(data(pr(1), pr(2, paths_complete=False)))["prs"]
        self.assertFalse(rows[0]["overlap_inventory_complete"])
        self.assertFalse(rows[1]["overlap_inventory_complete"])
        self.assertEqual(rows[0]["overlap_peer_count"], 0)
        self.assertIn("CHANGED_PATH_INVENTORY_INCOMPLETE", rows[1]["unverified_requirements"])

    def test_malformed_enum_types_hold_directly(self):
        for field in ("merge_queue", "mergeability", "review", "check"):
            for bad in ([], {}, None, True):
                with self.subTest(field=field, bad=bad):
                    d = data()
                    target, key = {
                        "merge_queue": (d["policy"], "merge_queue"),
                        "mergeability": (d["prs"][0], "mergeability"),
                        "review": (d["prs"][0]["review"], "state"),
                        "check": (d["prs"][0]["checks"][0], "state"),
                    }[field]
                    target[key] = bad
                    self.hold("invalid", d)

    def test_unhashable_or_boolean_list_items_hold_directly(self):
        for field in ("depends_on", "touched_paths", "issue_refs"):
            for bad in ({}, [], True, None):
                with self.subTest(field=field, bad=bad):
                    self.hold("invalid item type", data(pr(1, **{field: [bad]})))

    def test_number_bounds_for_dependencies_and_issue_refs(self):
        self.hold("invalid/self PR dependency", data(pr(1, depends_on=[mod.MAX_NUMBER + 1])))
        self.hold("invalid issue reference", data(pr(1, issue_refs=[mod.MAX_NUMBER + 1])))

    def test_zero_sha_not_identity_at_all_bindings(self):
        for field in ("base", "head", "review", "check"):
            with self.subTest(field=field):
                d = data()
                if field == "base":
                    d["base_sha"] = "0" * 40
                elif field == "head":
                    d["prs"][0]["head_sha"] = "0" * 40
                elif field == "review":
                    d["prs"][0]["review"]["head_sha"] = "0" * 40
                else:
                    d["prs"][0]["checks"][0]["head_sha"] = "0" * 40
                self.hold("zero SHA is not an identity", d)

    def test_explicit_depth_boundary_and_quoted_delimiters(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "depth.json"
            value = '[{]}"\\' * 100
            path.write_text("[" * mod.MAX_JSON_DEPTH + json.dumps(value) +
                            "]" * mod.MAX_JSON_DEPTH, encoding="utf8")
            actual = mod.read_json(path)
            for _ in range(mod.MAX_JSON_DEPTH):
                actual = actual[0]
            self.assertEqual(actual, value)
            path.write_text("[" * (mod.MAX_JSON_DEPTH + 1) + "0" +
                            "]" * (mod.MAX_JSON_DEPTH + 1), encoding="utf8")
            with self.assertRaisesRegex(mod.Hold, "nesting exceeds"):
                mod.read_json(path)

    def bound_fixture(self):
        snapshot = mod.read_json(ROOT / "examples" / "synthetic-bound-backlog.json")
        contract = mod.read_json(ROOT / "examples" / "synthetic-expected-scope.json")
        return snapshot, contract

    def test_v2_matching_scope_is_consistency_only(self):
        d, c = self.bound_fixture()
        r = mod.plan(d, c)
        self.assertTrue(r["expected_scope_bound"])
        self.assertEqual(r["first_recheck_candidate"], 101)
        self.assertEqual(r["prs"][1]["state"], "HOLD_RECHECK")
        for name in ("expected_scope_authenticated", "live_provider_verified",
                     "actual_merge_eligibility_verified", "merge_performed", "issues_closed"):
            self.assertFalse(r[name])

    def test_v2_absent_contract_holds_all_candidates(self):
        d, _ = self.bound_fixture()
        r = mod.plan(d)
        self.assertIn("EXPECTED_SCOPE_MISSING", r["scope_holds"])
        self.assertIsNone(r["first_recheck_candidate"])
        self.assertFalse(r["expected_scope_bound"])

    def test_v2_required_check_omission_keeps_expected_failure(self):
        d, c = self.bound_fixture()
        d["policy"]["required_checks"].pop()
        d["prs"][0]["checks"][1]["state"] = "failure"
        r = mod.plan(d, c)
        self.assertIn("REQUIRED_CHECKS_DIFFER_FROM_EXPECTED_SCOPE", r["scope_blockers"])
        self.assertIn("REQUIRED_CHECK_FAILED:security@security", r["prs"][0]["blocking_reasons"])
        self.assertIsNone(r["first_recheck_candidate"])

    def test_v2_required_check_provider_substitution_cannot_satisfy_original(self):
        d, c = self.bound_fixture()
        d["policy"]["required_checks"][0]["app"] = "other"
        d["prs"][0]["checks"][0]["app"] = "other"
        r = mod.plan(d, c)
        self.assertIn("REQUIRED_CHECK_NOT_OBSERVED:unit@actions", r["prs"][0]["unverified_requirements"])
        self.assertFalse(r["expected_scope_bound"])

    def test_v2_exact_empty_check_policy_permitted(self):
        d, c = self.bound_fixture()
        for policy in (d["policy"], c["policy"]):
            policy["required_checks"] = []
            policy["review_required"] = False
        r = mod.plan(d, c)
        self.assertTrue(r["expected_scope_bound"])
        self.assertEqual(r["first_recheck_candidate"], 101)

    def test_v2_policy_drift_holds_entire_snapshot(self):
        for name, value in (("merge_queue", "required"), ("review_required", False)):
            with self.subTest(name=name):
                d, c = self.bound_fixture()
                d["policy"][name] = value
                r = mod.plan(d, c)
                self.assertIn("POLICY_DIFFERS_FROM_EXPECTED_SCOPE:" + name, r["scope_blockers"])
                self.assertIsNone(r["first_recheck_candidate"])

    def test_v2_expected_review_not_suppressed_by_candidate_policy(self):
        d, c = self.bound_fixture()
        d["policy"]["review_required"] = False
        r = mod.plan(d, c)
        row = next(row for row in r["prs"] if row["number"] == 105)
        self.assertIn("REQUIRED_REVIEW_NOT_APPROVED", row["unverified_requirements"])
        self.assertFalse(r["expected_scope_bound"])

    def test_v2_scope_repository_branch_base_identity_drift(self):
        for name in ("repository", "base_branch", "base_sha"):
            with self.subTest(name=name):
                d, c = self.bound_fixture()
                c[name] = C if name == "base_sha" else "other"
                r = mod.plan(d, c)
                self.assertIn("EXPECTED_SCOPE_DIFFERS:" + name, r["scope_blockers"])
                self.assertIsNone(r["first_recheck_candidate"])

    def test_v2_wrong_pr_target_same_base_sha_is_not_candidate(self):
        for name in ("base_repository", "base_branch", "base_sha"):
            with self.subTest(name=name):
                d, c = self.bound_fixture()
                d["prs"][0][name] = C if name == "base_sha" else "other"
                r = mod.plan(d, c)
                self.assertIn("PR_BASE_TARGET_DIFFERS:#101", r["scope_blockers"])
                self.assertIsNone(r["first_recheck_candidate"])

    def test_v2_missing_or_added_pr_inventory_not_candidate(self):
        d, c = self.bound_fixture()
        d["prs"].pop()
        new = copy.deepcopy(d["prs"][0])
        new["number"] = 999
        d["prs"].append(new)
        r = mod.plan(d, c)
        self.assertEqual(r["missing_expected_prs"], [106])
        self.assertEqual(r["unexpected_prs"], [999])
        self.assertIn("PR_INVENTORY_DIFFERS_FROM_EXPECTED_SCOPE", r["scope_blockers"])
        self.assertIsNone(r["first_recheck_candidate"])

    def test_v2_dropped_dependency_or_issue_obligation_holds_all(self):
        for name in ("depends_on", "issue_refs"):
            with self.subTest(name=name):
                d, c = self.bound_fixture()
                d["prs"][1][name] = []
                r = mod.plan(d, c)
                self.assertIn("PR_OBLIGATIONS_DIFFER_FROM_EXPECTED_SCOPE:#102:" + name,
                              r["scope_blockers"])
                self.assertIsNone(r["first_recheck_candidate"])

    def test_v2_pr_head_drift_requires_recapture(self):
        d, c = self.bound_fixture()
        d["prs"][0]["head_sha"] = C
        r = mod.plan(d, c)
        self.assertIn("PR_HEAD_DIFFERS_FROM_EXPECTED_SCOPE:#101", r["scope_blockers"])
        self.assertIsNone(r["first_recheck_candidate"])

    def test_v2_incomplete_policy_not_bound(self):
        d, c = self.bound_fixture()
        d["policy"]["observed_complete"] = False
        r = mod.plan(d, c)
        self.assertIn("BRANCH_POLICY_NOT_COMPLETELY_OBSERVED", r["scope_holds"])
        self.assertFalse(r["expected_scope_bound"])
        self.assertIsNone(r["first_recheck_candidate"])

    def test_v2_scope_order_independent(self):
        d, c = self.bound_fixture()
        before = mod.plan(d, c)
        c["prs"].reverse()
        c["policy"]["required_checks"].reverse()
        self.assertEqual(before, mod.plan(d, c))

    def test_v2_expected_duplicate_pr_or_check_refused(self):
        for name in ("prs", "checks"):
            with self.subTest(name=name):
                d, c = self.bound_fixture()
                target = c["prs"] if name == "prs" else c["policy"]["required_checks"]
                target.append(copy.deepcopy(target[0]))
                with self.assertRaisesRegex(mod.Hold, "duplicate expected PR|duplicate required check"):
                    mod.plan(d, c)

    def test_v2_expected_unknown_queue_or_extra_authority_refused(self):
        d, c = self.bound_fixture()
        c["policy"]["merge_queue"] = "unknown"
        with self.assertRaisesRegex(mod.Hold, "expected queue policy unknown"):
            mod.plan(d, c)
        c["policy"]["merge_queue"] = "none"
        c["merge_authorized"] = True
        with self.assertRaisesRegex(mod.Hold, "unexpected fields"):
            mod.plan(d, c)

    def test_legacy_snapshot_cannot_satisfy_strict_scope(self):
        legacy = ROOT / "examples" / "synthetic-backlog.json"
        p = subprocess.run([sys.executable, str(SCRIPT), "--input", str(legacy),
                            "--require-bound-scope"], capture_output=True, text=True)
        self.assertEqual(p.returncode, 3, p.stderr)
        self.assertFalse(json.loads(p.stdout)["expected_scope_bound"])
        _, c = self.bound_fixture()
        with self.assertRaisesRegex(mod.Hold, "legacy snapshot"):
            mod.plan(data(), c)

    def test_v2_cli_bound_scope_requires_contract_and_accepts_exact(self):
        d = ROOT / "examples" / "synthetic-bound-backlog.json"
        c = ROOT / "examples" / "synthetic-expected-scope.json"
        base = [sys.executable, str(SCRIPT), "--input", str(d), "--require-bound-scope"]
        missing = subprocess.run(base, capture_output=True, text=True)
        self.assertEqual(missing.returncode, 3, missing.stderr)
        exact = subprocess.run(base + ["--expected-scope", str(c), "--require-candidate"],
                               capture_output=True, text=True)
        self.assertEqual(exact.returncode, 0, exact.stderr)
        self.assertTrue(json.loads(exact.stdout)["expected_scope_bound"])

    def test_v2_exact_empty_inventory_is_bound_but_no_candidate(self):
        d, c = self.bound_fixture()
        d["prs"] = c["prs"] = []
        r = mod.plan(d, c)
        self.assertTrue(r["expected_scope_bound"])
        self.assertIsNone(r["first_recheck_candidate"])

    def fresh_fixture(self):
        return (mod.read_json(ROOT / "examples" / "synthetic-fresh-backlog.json"),
                mod.read_json(ROOT / "examples" / "synthetic-fresh-scope.json"))

    def test_v3_fresh_scope_positive_never_authenticates(self):
        d, c = self.fresh_fixture()
        r = mod.plan(d, c)
        self.assertTrue(r["expected_scope_bound"])
        self.assertTrue(r["capture_window_bound"])
        self.assertEqual(r["capture_window_holds"], [])
        self.assertEqual(r["first_recheck_candidate"], 101)
        for key in ("capture_times_authenticated", "expected_scope_authenticated",
                    "parent_integration_independently_verified", "live_provider_verified",
                    "actual_merge_eligibility_verified", "merge_performed", "issues_closed"):
            self.assertFalse(r[key])

    def test_v3_expired_snapshot_suppresses_all_candidates(self):
        d, c = self.fresh_fixture()
        c["as_of"] = "2026-11-22T21:03:00Z"
        r = mod.plan(d, c)
        self.assertIn("EVIDENCE_CAPTURE_EXPIRED:snapshot", r["capture_window_holds"])
        self.assertTrue(r["expected_scope_bound"])
        self.assertFalse(r["capture_window_bound"])
        self.assertIsNone(r["first_recheck_candidate"])

    def test_v3_exact_age_boundary_and_timezone_equivalence(self):
        d, c = self.fresh_fixture()
        c["as_of"] = "2026-11-22T16:01:30-05:00"
        r = mod.plan(d, c)
        self.assertTrue(r["capture_window_bound"])
        c["as_of"] = "2026-11-22T21:01:30.001Z"
        r = mod.plan(d, c)
        self.assertIn("EVIDENCE_CAPTURE_EXPIRED:policy", r["capture_window_holds"])
        self.assertFalse(r["capture_window_bound"])

    def test_v3_future_snapshot_or_later_component_holds(self):
        d, c = self.fresh_fixture()
        d["observed_at"] = "2026-11-22T21:01:01Z"
        r = mod.plan(d, c)
        self.assertIn("EVIDENCE_CAPTURE_AFTER_BOUNDARY:snapshot", r["capture_window_holds"])
        d, c = self.fresh_fixture()
        d["policy"]["captured_at"] = "2026-11-22T21:00:01Z"
        r = mod.plan(d, c)
        self.assertIn("EVIDENCE_CAPTURE_AFTER_BOUNDARY:policy", r["capture_window_holds"])
        self.assertIsNone(r["first_recheck_candidate"])

    def test_v3_stale_policy_pr_review_and_check_captures_hold(self):
        for field, expected in (("policy", "policy"), ("pr", "PR#101"),
                                ("review", "PR#101:review"), ("check", "PR#101:check:unit@actions")):
            with self.subTest(field=field):
                d, c = self.fresh_fixture()
                target = {"policy": d["policy"], "pr": d["prs"][0],
                          "review": d["prs"][0]["review"], "check": d["prs"][0]["checks"][0]}[field]
                target["captured_at"] = "2026-11-22T20:58:59Z"
                r = mod.plan(d, c)
                self.assertIn("EVIDENCE_CAPTURE_EXPIRED:" + expected, r["capture_window_holds"])
                self.assertFalse(r["capture_window_bound"])
                self.assertIsNone(r["first_recheck_candidate"])

    def test_v3_review_or_check_capture_after_pr_capture_holds(self):
        for field, expected in (("review", "review"), ("check", "check:unit@actions")):
            with self.subTest(field=field):
                d, c = self.fresh_fixture()
                pr = d["prs"][0]
                target = pr["review"] if field == "review" else pr["checks"][0]
                target["captured_at"] = "2026-11-22T20:59:31Z"
                r = mod.plan(d, c)
                self.assertIn("EVIDENCE_CAPTURE_AFTER_BOUNDARY:PR#101:" + expected,
                              r["capture_window_holds"])
                self.assertFalse(r["capture_window_bound"])

    def test_v3_policy_revision_drift_holds_scope(self):
        d, c = self.fresh_fixture()
        d["policy"]["revision_id"] = "other-revision"
        r = mod.plan(d, c)
        self.assertIn("POLICY_REVISION_DIFFERS_FROM_EXPECTED_SCOPE", r["scope_blockers"])
        self.assertFalse(r["capture_window_bound"])
        self.assertIsNone(r["first_recheck_candidate"])

    def test_v3_invalid_window_or_naive_timestamp_refused(self):
        for value in (0, -1, True, 1.5, mod.MAX_FRESHNESS_SECONDS + 1, "120"):
            with self.subTest(value=value):
                d, c = self.fresh_fixture()
                c["max_age_seconds"] = value
                with self.assertRaisesRegex(mod.Hold, "invalid freshness window"):
                    mod.plan(d, c)
        d, c = self.fresh_fixture()
        c["as_of"] = "2026-11-22T21:01:00"
        with self.assertRaisesRegex(mod.Hold, "requires timezone"):
            mod.plan(d, c)

    def test_v3_missing_capture_fields_or_malformed_scope_refused(self):
        d, c = self.fresh_fixture()
        del d["prs"][0]["review"]["captured_at"]
        with self.assertRaisesRegex(mod.Hold, "missing required fields"):
            mod.plan(d, c)
        d, c = self.fresh_fixture()
        c["schema_version"] = 1
        with self.assertRaisesRegex(mod.Hold, "unsupported expected scope schema"):
            mod.plan(d, c)

    def test_v3_absent_contract_cannot_be_fresh(self):
        d, _ = self.fresh_fixture()
        r = mod.plan(d)
        self.assertFalse(r["capture_window_bound"])
        self.assertIsNone(r["first_recheck_candidate"])

    def test_v3_missing_parent_never_resolved_by_matching_fresh_scope(self):
        d, c = self.fresh_fixture()
        d["prs"][0]["depends_on"] = c["prs"][0]["depends_on"] = [999]
        r = mod.plan(d, c)
        self.assertTrue(r["capture_window_bound"])
        self.assertIsNone(r["first_recheck_candidate"])
        self.assertIn("DEPENDENCY_NOT_IN_OPEN_SNAPSHOT_OR_PROVEN_MERGED:#999",
                      r["prs"][0]["unverified_requirements"])
        self.assertFalse(r["parent_integration_independently_verified"])
        d["prs"][0]["parent_merged"] = True
        with self.assertRaisesRegex(mod.Hold, "unexpected fields"):
            mod.plan(d, c)

    def test_v3_new_base_without_recapture_never_passes(self):
        d, c = self.fresh_fixture()
        d["base_sha"] = c["base_sha"] = C
        r = mod.plan(d, c)
        self.assertIn("PR_BASE_TARGET_DIFFERS:#101", r["scope_blockers"])
        self.assertFalse(r["capture_window_bound"])

    def test_v3_strict_mode_refuses_older_scope_and_accepts_fresh(self):
        cases = (("synthetic-bound-backlog.json", "synthetic-expected-scope.json", 3),
                 ("synthetic-fresh-backlog.json", "synthetic-fresh-scope.json", 0))
        for snapshot, contract, expected in cases:
            with self.subTest(snapshot=snapshot):
                p = subprocess.run([sys.executable, str(SCRIPT), "--input",
                                    str(ROOT / "examples" / snapshot), "--expected-scope",
                                    str(ROOT / "examples" / contract), "--require-fresh-scope"],
                                   capture_output=True, text=True)
                self.assertEqual(p.returncode, expected, p.stderr)
                self.assertEqual(json.loads(p.stdout)["capture_window_bound"], expected == 0)

    def test_normalized_fictional_fixture(self):
        fixture = mod.read_json(ROOT / "examples" / "synthetic-backlog.json")
        r = mod.plan(fixture)
        self.assertEqual(r["plan_order"], [101, 102, 103, 104, 105, 106])
        self.assertEqual(r["first_recheck_candidate"], 101)
        self.assertEqual(r["prs"][1]["state"], "HOLD_RECHECK")
        self.assertEqual(r["prs"][2]["state"], "BLOCKED")
        self.assertEqual(r["prs"][3]["state"], "BLOCKED")
        self.assertEqual(r["prs"][4]["state"], "HOLD_RECHECK")
        self.assertEqual(r["prs"][5]["state"], "HOLD_RECHECK")
        self.assertFalse(r["live_provider_verified"])

    def test_cli_return_zero_for_plan_but_not_merge_authority(self):
        path = ROOT / "examples" / "synthetic-backlog.json"
        p = subprocess.run([sys.executable, str(SCRIPT), "--input", str(path)], capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stderr)
        r = json.loads(p.stdout)
        self.assertFalse(r["merge_performed"])

    def test_cli_require_candidate_exits_three_on_all_blocked(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "blocked.json"
            path.write_text(json.dumps(data(pr(1, draft=True))), encoding="utf8")
            p = subprocess.run([sys.executable, str(SCRIPT), "--input", str(path), "--require-candidate"], capture_output=True, text=True)
            self.assertEqual(p.returncode, 3, p.stderr)

    def test_json_duplicate_keys_refused(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "dup.json"
            path.write_text('{"key": 1, "key": 2}', encoding="utf8")
            with self.assertRaisesRegex(mod.Hold, "duplicate JSON key"):
                mod.read_json(path)

    def test_symlinked_input_refused(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "input.json"
            path.write_text(json.dumps(data()), encoding="utf8")
            link = Path(td) / "alias.json"
            try:
                link.symlink_to(path)
            except (OSError, NotImplementedError):
                self.skipTest("symlinks unavailable")
            with self.assertRaisesRegex(mod.Hold, "symlinked"):
                mod.read_json(link)

    def test_oversized_input_refused(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "oversize.json"
            path.write_bytes(b"x" * (mod.MAX_BYTES + 1))
            with self.assertRaisesRegex(mod.Hold, "one MiB"):
                mod.read_json(path)

    def test_cli_rejects_deep_json_and_does_not_echo_private_path(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "PRIVATE-CONFIDENTIAL-SOURCE.json"
            base = [sys.executable, str(SCRIPT), "--input", str(path)]
            missing = subprocess.run(base, capture_output=True, text=True, timeout=10)
            self.assertEqual(missing.returncode, 2)
            self.assertNotIn("PRIVATE-CONFIDENTIAL-SOURCE", missing.stderr)
            path.write_text("[" * 2000 + "0" + "]" * 2000, encoding="utf8")
            malformed = subprocess.run(base, capture_output=True, text=True, timeout=10)
            self.assertEqual(malformed.returncode, 2)
            self.assertNotIn("Traceback", malformed.stderr)
            self.assertNotIn("PRIVATE-CONFIDENTIAL-SOURCE", malformed.stderr)

    def test_nonfinite_json_refused(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "nonfinite.json"
            path.write_text('{"n":NaN}', encoding="utf8")
            with self.assertRaisesRegex(mod.Hold, "nonfinite JSON"):
                mod.read_json(path)

    def test_unbounded_prs_refused(self):
        d = data()
        d["prs"] = [pr(n) for n in range(1, 258)]
        self.hold("too many PRs", d)

    def test_integration_after_merge_requires_new_live_snapshot(self):
        row = self.result()["prs"][0]
        self.assertEqual(row["next_required_action"], "FETCH_LIVE_PR_HEAD_RULESETS_CHECKS_REVIEWS_AND_MERGE_QUEUE")
        self.assertIn("After any merge", self.result()["mandatory_follow_up"])


if __name__ == "__main__":
    unittest.main()
