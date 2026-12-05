"""Boundary regression tests for v0.4.1; fictional source assertions only."""
import contextlib
import copy
import io
import json
import tempfile
import unittest
import types
from pathlib import Path
from unittest.mock import patch

from test_continuity import planner, snap, task


class BoundaryTests(unittest.TestCase):
    def test_actual_read_bounded_after_stat(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "tasks.json"
            good = json.dumps(snap(task("work"))).encode()
            path.write_bytes(good)
            self.assertEqual(planner.read_input(path), json.loads(good))
            class Growth(io.BytesIO):
                def fileno(self):
                    return descriptor
                def read(self, size=-1):
                    self.requested = size
                    return super().read(size)
            with path.open("rb") as actual:
                descriptor = actual.fileno()
                stream = Growth(b" " * (planner.MAX_BYTES + 1) + good)
                with patch.object(planner.os, "open", return_value=descriptor), patch.object(planner.os, "fdopen", return_value=stream):
                    with self.assertRaises(planner.Invalid):
                        planner.read_input(path)
                self.assertEqual(stream.requested, planner.MAX_BYTES + 1)

    def test_blocked_doing_not_resumable(self):
        before = snap(task("work", state="doing"), task("approval"))
        for change in ({"external_blocker": True}, {"depends_on": ["approval"]}):
            after = snap(task("work", state="doing", **change), task("approval"))
            self.assertEqual(planner.compare_snapshots(before, after)["resume_candidate_ids"], [])
        self.assertEqual(planner.compare_snapshots(before, before)["resume_candidate_ids"], ["work"])

    def test_doing_milestone_not_resumable(self):
        data = snap(task("gate", kind="milestone", state="doing", effort_minutes=None, value=None))
        self.assertEqual(planner.compare_snapshots(data, data)["resume_candidate_ids"], [])

    def test_direct_dependency_identity_hold(self):
        before = snap(task("prep", label="old"), task("ship", depends_on=["prep"]))
        after = snap(task("prep", label="new", state="done"), task("ship", depends_on=["prep"]))
        delta = planner.compare_snapshots(before, after)
        self.assertEqual(delta["dependency_identity_review_ids"], ["ship"])
        self.assertEqual(delta["newly_ready_ids"], [])
        self.assertEqual(delta["current_identity_hold_ids"], ["prep", "ship"])

    def test_transitive_identity_hold_and_unaffected_work(self):
        before = snap(task("prep", label="old"), task("gate", depends_on=["prep"]),
                      task("ship", depends_on=["gate"]), task("other"))
        after = snap(task("prep", label="new", state="done"), task("gate", state="done", depends_on=["prep"]),
                     task("ship", depends_on=["gate"]), task("other"))
        delta = planner.compare_snapshots(before, after)
        self.assertEqual(delta["completed_claim_ids"], [])
        self.assertEqual(delta["newly_ready_ids"], [])
        self.assertEqual(delta["dependency_identity_review_ids"], ["gate", "ship"])
        self.assertEqual(delta["state_transition_review_ids"], ["gate", "prep"])
        with tempfile.TemporaryDirectory() as tmp:
            b, c = Path(tmp) / "before.json", Path(tmp) / "after.json"
            b.write_text(json.dumps(before))
            c.write_text(json.dumps(after))
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                self.assertEqual(planner.main(["--input", str(c), "--previous", str(b)]), 0)
            result = json.loads(out.getvalue())
        self.assertEqual([x["task_id"] for x in result["choices"]], ["other"])
        self.assertTrue(any(x.get("identity_review_hold") for x in result["blocked"] if x["task_id"] == "ship"))
        self.assertEqual(result["transition"]["current_identity_hold_ids"], ["gate", "prep", "ship"])

    def test_identity_hold_prevents_complete_and_numeric_path(self):
        before = snap(task("prep", label="old", duration_days=1),
                      task("gate", kind="milestone", effort_minutes=None, value=None, depends_on=["prep"]), goal="gate")
        after = snap(task("prep", label="new", state="done", duration_days=1),
                     task("gate", kind="milestone", state="done", effort_minutes=None, value=None, depends_on=["prep"]), goal="gate")
        delta = planner.compare_snapshots(before, after)
        result = planner.plan(after, identity_holds=delta["current_identity_hold_ids"])
        self.assertEqual(result["mode"], "BLOCKED")
        self.assertEqual(result["critical_path"]["status"], "IDENTITY_REVIEW_HOLD")
        self.assertEqual(result["choices"], [])

    def test_lower_lane_unknown_deadline_cannot_preempt_safety(self):
        out = planner.plan(snap(task("safety-work", obligation="safety"),
                                task("deadline-work", due_date="2026-11-24", deadline_evidence="owner-confirmed", effort_minutes=None)))
        self.assertEqual(out["mode"], "EXECUTE")
        self.assertEqual(out["choices"][0]["task_id"], "safety-work")
        self.assertIn("deadline-work", out["unscored_task_ids"])

    def test_lower_lane_milestone_cannot_preempt_safety(self):
        out = planner.plan(snap(task("safety-work", obligation="safety"),
                                task("deadline-gate", kind="milestone", due_date="2026-11-24", deadline_evidence="owner-confirmed", effort_minutes=None, value=None)))
        self.assertEqual(out["choices"][0]["task_id"], "safety-work")
        self.assertIn("deadline-gate", out["needs_decomposition_ids"])

    def test_milestone_unlocking_safety_inherits_lane(self):
        for ready_parent in (False, True):
            tasks = [task("gate", kind="milestone", effort_minutes=None, value=None,
                          depends_on=["prep"] if ready_parent else []),
                     task("safety-delivery", depends_on=["gate"], obligation="safety"), task("chore")]
            if ready_parent:
                tasks.append(task("prep", state="done"))
            out = planner.plan(snap(*tasks))
            self.assertEqual(out["mode"], "NEEDS_VERIFICATION" if ready_parent else "NEEDS_DECOMPOSITION")
            self.assertEqual(out["choices"][0]["task_id"], "gate")
            self.assertEqual(out["choices"][0]["priority_lane"], "MANDATORY_SAFETY")

    def test_same_lane_unknown_remains_assessment(self):
        out = planner.plan(snap(task("safety-known", obligation="safety"),
                                task("safety-unknown", obligation="safety", value=None),
                                task("deadline-gate", kind="milestone", effort_minutes=None, value=None,
                                     due_date="2026-11-24", deadline_evidence="owner-confirmed")))
        self.assertEqual(out["mode"], "NEEDS_PRIORITY_EVIDENCE")
        self.assertEqual(out["choices"][0]["task_id"], "safety-unknown")
        self.assertEqual(out["choices"][0]["priority_lane"], "MANDATORY_SAFETY")

    def test_mixed_unknown_lanes_and_input_order(self):
        data = snap(task("aa-deadline", due_date="2026-11-24", deadline_evidence="owner-confirmed", value=None),
                    task("zz-safety", obligation="safety", value=None))
        result = planner.plan(data)
        self.assertEqual([x["task_id"] for x in result["choices"]], ["zz-safety"])
        data["tasks"].reverse()
        self.assertEqual(result, planner.plan(data))


    def test_off_goal_unverified_protected_done_not_hidden(self):
        for obligation in ({"obligation": "safety"},
                           {"due_date": "2026-11-24", "deadline_evidence": "owner-confirmed"}):
            with self.subTest(obligation=obligation):
                goal = task("goal", kind="milestone", state="done",
                            effort_minutes=None, value=None)
                before = snap(goal, task("protected", label="old", **obligation), goal="goal")
                after = snap(goal, task("protected", label="new", state="done", **obligation), goal="goal")
                delta = planner.compare_snapshots(before, after)
                self.assertEqual(delta["current_identity_hold_ids"], ["protected"])
                result = planner.plan(after, identity_holds=delta["current_identity_hold_ids"])
                self.assertEqual(result["mode"], "BLOCKED")
                self.assertEqual(result["scope_extension_ids"], ["protected"])
                self.assertEqual(result["choices"], [])
                self.assertTrue(result["blocked"][0]["identity_review_hold"])
                self.assertEqual(planner.plan(after)["mode"], "COMPLETE")


    def test_targeted_mutations_are_detected(self):
        """Each isolated mutation must produce an assertion failure, not an error."""
        original = Path(planner.__file__).read_text(encoding="utf-8")
        mutations = [
          [
            "bounded_read",
            "stream.read(MAX_BYTES + 1)",
            "stream.read()",
            "test_actual_read_bounded_after_stat"
          ],
          [
            "resume_readiness",
            "and newer[key][\"state\"] == \"doing\"\n                               and ready(newer, key))",
            "and newer[key][\"state\"] == \"doing\")",
            "test_blocked_doing_not_resumable"
          ],
          [
            "dependency_hold",
            "stable_ids = set(shared) - identity_set - set(dependency_review)",
            "stable_ids = set(shared) - identity_set",
            "test_transitive_identity_hold_and_unaffected_work"
          ],
          [
            "paired_recommendation",
            "response = plan(current, identity_holds=transition[\"current_identity_hold_ids\"])",
            "response = plan(current)",
            "test_transitive_identity_hold_and_unaffected_work"
          ],
          [
            "shared_lane",
            "chosen = [key for key in ids if priority_lane(key) == best_lane]",
            "chosen = list(ids)",
            "test_lower_lane_milestone_cannot_preempt_safety"
          ]
        ]
        for name, anchor, replacement, test_name in mutations:
            with self.subTest(mutation=name):
                self.assertEqual(original.count(anchor), 1)
                mutated = types.ModuleType("mutated_effort_plan")
                mutated.__file__ = planner.__file__
                exec(compile(original.replace(anchor, replacement, 1),
                             mutated.__file__, "exec"), mutated.__dict__)
                result = unittest.TestResult()
                with patch(__name__ + ".planner", mutated):
                    BoundaryTests(test_name).run(result)
                self.assertEqual(result.testsRun, 1)
                self.assertEqual(result.errors, [])
                self.assertEqual(len(result.failures), 1,
                                 "boundary mutation survived: " + name)


if __name__ == "__main__":
    unittest.main()
