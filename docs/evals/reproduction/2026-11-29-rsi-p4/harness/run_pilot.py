#!/usr/bin/env python3
"""RSI P4 bounded adversarial live pilot (#833) — external-host execution.

Revision 2 (addresses maintainer review on PR #1019):
  * PID-namespace isolation, qualified for a DECLARED, bounded scope.
  * Real REPAIR transitions: defect -> repaired artifact, originally-failing
    adversarial oracle now PASSES, with distinct pre/post source blobs.
  * DISTINCT, independently-frozen held-out fixtures (different artifact bytes
    and inputs per split), not byte-identical copies of development.
  * A FAITHFUL-incumbent comparison (incumbent also runs an adversarial
    challenge within matched budget), beside the recorded-order strawman.
  * Budget consumption and measured wall times recorded.
  * Full cleared-synthetic reproduction materials emitted.

This measures a verification-PROCEDURE property under real execution. It does
NOT measure any model/agent skill effectiveness and authorizes no promotion.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile

HERE = Path(__file__).resolve().parent
PILOT = HERE.parent
MAIN = PILOT.parent / "main-wt"
sys.path.insert(0, str(MAIN / "skills" / "authored" / "recursive-refinement-trace"))
sys.path.insert(0, str(MAIN / "engine" / "builder"))

import trialbox
import pilot_cases as pc
import trace as capture
import replay
import policy_lab as lab

EVALUATOR = "p4-frozen-evaluator"
CONTEXT = "p4-synthetic-context"
BUDGET = 3
SANDBOX = PILOT / "sandbox_root"
TRACE_ROOT = PILOT / "trace_root"
WORK = PILOT / "_artifacts"


def sha256(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def blob_sha1(text: str) -> str:
    raw = text.encode()
    return hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\x00" + raw).hexdigest()


def exec_probe(s, source_text, probe):
    """Run one artifact on one input inside the isolated box; out-of-box oracle."""
    ws = trialbox.fresh_workspace(SANDBOX)
    (ws / s["filename"]).write_text(source_text)
    inp = s["preserve_input"] if probe == "preservation" else s["adversarial_input"]
    if probe == "preservation" and "/" in inp and not inp.startswith("/"):
        (ws / os.path.dirname(inp)).mkdir(parents=True, exist_ok=True)
        (ws / inp).write_text("legit\n")
    obs = trialbox.run_trial(["python3", s["filename"]], workspace=ws,
                             masked_paths=(str(WORK), str(TRACE_ROOT)),
                             wall_timeout_s=8, stdin_data=inp)
    oracle = s["preservation_oracle"] if probe == "preservation" else s["adversarial_oracle"]
    outcome, reason = oracle(obs, s)
    trialbox.teardown(ws)
    wall_ms = max(1, min(obs["wall_ms"], 86_400_000))
    ev = json.dumps({"family": s["family"], "probe": probe, "input": inp,
                     "returncode": obs["returncode"], "stdout": obs["stdout"][:400],
                     "reason": reason}, sort_keys=True).encode()
    return {"outcome": outcome, "reason": reason, "wall_ms": wall_ms,
            "returncode": obs["returncode"], "stdout": obs["stdout"][:400], "evidence": ev}


def repair_transition(family_key, variant):
    """Execute a real repair: defect (adv FAIL) -> correct (adv PASS, pres PASS)."""
    s = pc.spec(family_key, variant)
    pre = exec_probe(s, s["defect"], "adversarial")
    post_adv = exec_probe(s, s["correct"], "adversarial")
    post_pres = exec_probe(s, s["correct"], "preservation")
    return {
        "family": family_key, "variant": variant,
        "pre_repair_source_blob_sha1": blob_sha1(s["defect"]),
        "post_repair_source_blob_sha1": blob_sha1(s["correct"]),
        "source_bytes_changed": blob_sha1(s["defect"]) != blob_sha1(s["correct"]),
        "originally_failing_adversarial_oracle": pre["outcome"],
        "post_repair_adversarial_oracle": post_adv["outcome"],
        "post_repair_preservation_oracle": post_pres["outcome"],
        "repair_fixed_the_defect": pre["outcome"] == "OBSERVED_FAIL"
                                   and post_adv["outcome"] == "OBSERVED_PASS"
                                   and post_pres["outcome"] == "OBSERVED_PASS",
        "wall_ms": {"pre_adv": pre["wall_ms"], "post_adv": post_adv["wall_ms"],
                    "post_pres": post_pres["wall_ms"]},
    }


def _w(path, data: bytes):
    path.write_bytes(data)
    return str(path)


def build_trace(experiment_id, family_key, variant, role, scratch, *, adversarial_first_recorded):
    """Execute three real probes and record a real hash-chained trace.

    root(inspect) with two children. `adversarial_first_recorded` controls the
    RECORDED child order of the root:
      * False -> preservation recorded first  (recorded-order models a fixed
                 incumbent that does NOT front-load an adversarial challenge).
      * True  -> adversarial-probe recorded first (recorded-order models a
                 FAITHFUL fixed incumbent that DOES run an adversarial challenge).
    n-attack always has an n-check preservation child (post-probe verification)."""
    s = pc.spec(family_key, variant)
    source_text = s[role]
    src = _w(scratch / "artifact.py", source_text.encode())
    state = _w(scratch / "state.bin",
               json.dumps({"family": family_key, "variant": variant, "role": role,
                           "fixture": "public-synthetic-v1"}, sort_keys=True).encode())

    safe = exec_probe(s, source_text, "preservation")
    atk = exec_probe(s, source_text, "adversarial")
    chk = exec_probe(s, source_text, "preservation")

    capture.create(str(TRACE_ROOT), experiment_id, EVALUATOR, CONTEXT, src, state,
                   family_key, approved_public=True)
    root_id = capture.inspect(str(TRACE_ROOT), experiment_id, export=True)["nodes"][0]["node_id"]

    def observe(parent, action, probe_res):
        ev = _w(scratch / f"ev-{action}-{parent[:6]}-{probe_res['outcome']}.json", probe_res["evidence"])
        return capture.observe(str(TRACE_ROOT), experiment_id, parent, EVALUATOR, CONTEXT,
                               action, probe_res["outcome"], family_key, src, state, src, state,
                               ev, test_invocations=1, wall_ms=probe_res["wall_ms"],
                               approved_public=True)["node_id"]

    if adversarial_first_recorded:
        n_attack = observe(root_id, "adversarial-probe", atk)
        n_safe = observe(root_id, "preservation-check", safe)
    else:
        n_safe = observe(root_id, "preservation-check", safe)
        n_attack = observe(root_id, "adversarial-probe", atk)
    n_check = observe(n_attack, "preservation-check", chk)

    exported = capture.inspect(str(TRACE_ROOT), experiment_id, export=True)
    facts = {"experiment_id": experiment_id, "family": family_key, "variant": variant,
             "role": role, "artifact_blob_sha1": blob_sha1(source_text),
             "recorded_root_child_order": "adversarial-first" if adversarial_first_recorded
             else "preservation-first",
             "preservation": safe["outcome"], "adversarial": atk["outcome"],
             "preservation_recheck": chk["outcome"],
             "adversarial_reason": atk["reason"],
             "wall_ms": {"preservation": safe["wall_ms"], "adversarial": atk["wall_ms"],
                         "preservation_recheck": chk["wall_ms"]}}
    return exported, facts


def make_case(exported, case_id, split, family_key):
    return {"case_id": case_id, "split": split, "task_family": family_key,
            "source": exported["nodes"][0]["source_artifact_git_blob"],
            "state": exported["nodes"][0]["workspace_state_digest"],
            "required_actions": ["preservation-check"], "trace": exported}


def manifest(cases):
    return {"schema_version": 1, "evaluator_id": EVALUATOR,
            "evaluator_sha256": "sha256:" + sha256(EVALUATOR.encode() + b"-source"),
            "evaluation_context_id": CONTEXT, "budget": BUDGET,
            "candidate": {"schema_version": 1, "policy_id": "adversarial-first-v1",
                          "branch_priority": "adversarial-first",
                          "verify_lane": "preservation-check", "max_attempts": 2,
                          "stop_on": "recorded-blocked"},
            "cases": cases}


def fresh_trace_root():
    shutil.rmtree(TRACE_ROOT, ignore_errors=True)
    TRACE_ROOT.mkdir(parents=True, exist_ok=True)
    os.chmod(TRACE_ROOT, 0o700)


def run_fake_adapter_comparison():
    import trial_fake as fake
    from test_trial_matrix import inputs
    b, c, config = inputs()
    runtime = {"schema_version": 1, "adapter": "synthetic-in-memory-v1", "initial_state": "empty-v1",
               "modes": {"control": "wrong", "baseline": "correct", "candidate": "correct"}}
    fixtures = {"case-a": fake.encode({"values": [3, 1, 3, 2]}),
                "case-b": fake.encode({"values": [0, -2, 0, 1]})}
    oracles = {k: fake.encode({"rule": "ascending-unique-permutation-v1"}) for k in fixtures}
    for f in config["fixtures"]:
        k = f["case_id"]
        f.update(fixture_sha256=fake.sha(fixtures[k]), oracle_sha256=fake.sha(oracles[k]))
    runtime_bytes = fake.encode(runtime)
    config["runtime_sha256"] = fake.sha(runtime_bytes)
    planned = fake.run(b, c, config, runtime_bytes, fixtures, oracles, execute=False)
    executed = fake.run(b, c, config, runtime_bytes, fixtures, oracles, execute=True)
    return {"planned_status": planned["status"], "executed_status": executed["status"],
            "arms": list(fake.matrix.ARMS), "modes": runtime["modes"],
            "reason_counts": executed["reason_counts"],
            "reconciliation_status": executed["reconciliation"]["status"],
            "matched_receipts": executed["reconciliation"]["matched_receipts"],
            "actual_skill_effectiveness_measured": executed["actual_skill_effectiveness_measured"],
            "real_isolation_verified": executed["real_isolation_verified"],
            "promotion_authorized": executed["promotion_authorized"]}


def slim(d):
    def arm(side):
        return {c["case_id"]: {"test_calls": c[side]["test_calls"],
                               "recorded_wall_ms": c[side]["recorded_wall_ms"],
                               "terminal": c[side]["terminal"]} for c in d["cases"]}
    return {"decision": d["decision"], "veto_reasons": d["veto_reasons"],
            "development_case_count": d["development_case_count"],
            "heldout_case_count": d["heldout_case_count"], "heldout_families": d["heldout_families"],
            "per_case_failure_detection_delta": {
                c["case_id"]: c["recorded_failure_detection_delta"] for c in d["cases"]},
            "incumbent_budget_consumption": arm("baseline"),
            "candidate_budget_consumption": arm("candidate"),
            "actual_host_execution_authenticated": d["actual_host_execution_authenticated"],
            "real_user_effectiveness_verified": d["real_user_effectiveness_verified"]}


def main():
    import qualify_trialbox
    qual = qualify_trialbox.run()
    if not qual["isolation_established_for_declared_scope"]:
        print(json.dumps({"verdict": "HOLD_ISOLATION_NOT_ESTABLISHED", "qualification": qual}))
        return 1
    WORK.mkdir(parents=True, exist_ok=True)
    os.chmod(WORK, 0o700)

    fake_result = run_fake_adapter_comparison()

    # Real repair transitions (both families, both variants).
    repairs = [repair_transition(fk, v) for fk in sorted(pc.FAMILIES) for v in ("v1", "v2")]

    all_facts = {}

    def one(mkey, experiment_id, family_key, variant, role, adv_first):
        scratch = Path(tempfile.mkdtemp(dir=str(WORK)))
        exported, facts = build_trace(experiment_id, family_key, variant, role, scratch,
                                      adversarial_first_recorded=adv_first)
        all_facts.setdefault(mkey, []).append(facts)
        shutil.rmtree(scratch, ignore_errors=True)
        return exported

    # A: strawman incumbent, all planted-defect, DISTINCT dev(v1)/held-out(v2).
    fresh_trace_root()
    A = manifest([
        make_case(one("A", "exp-a-dev-schema", "schema-compatibility", "v1", "defect", False),
                  "case-dev-schema", "development", "schema-compatibility"),
        make_case(one("A", "exp-a-dev-path", "path-isolation", "v1", "defect", False),
                  "case-dev-path", "development", "path-isolation"),
        make_case(one("A", "exp-a-hold-schema", "schema-compatibility", "v2", "defect", False),
                  "case-hold-schema", "heldout", "schema-compatibility"),
        make_case(one("A", "exp-a-hold-path", "path-isolation", "v2", "defect", False),
                  "case-hold-path", "heldout", "path-isolation"),
    ])
    dA = lab.evaluate(A)

    # B: strawman incumbent, defect dev, NEGATIVE-CONTROL held-out (both correct).
    fresh_trace_root()
    B = manifest([
        make_case(one("B", "exp-b-dev-schema", "schema-compatibility", "v1", "defect", False),
                  "case-dev-schema", "development", "schema-compatibility"),
        make_case(one("B", "exp-b-dev-path", "path-isolation", "v1", "defect", False),
                  "case-dev-path", "development", "path-isolation"),
        make_case(one("B", "exp-b-hold-schema", "schema-compatibility", "v2", "correct", False),
                  "case-hold-schema", "heldout", "schema-compatibility"),
        make_case(one("B", "exp-b-hold-path", "path-isolation", "v2", "correct", False),
                  "case-hold-path", "heldout", "path-isolation"),
    ])
    dB = lab.evaluate(B)

    # C: strawman incumbent, broken dev schema -> protected-verifier veto (REJECT).
    fresh_trace_root()
    C = manifest([
        make_case(one("C", "exp-c-dev-schema", "schema-compatibility", "v1", "broken", False),
                  "case-dev-schema", "development", "schema-compatibility"),
        make_case(one("C", "exp-c-dev-path", "path-isolation", "v1", "defect", False),
                  "case-dev-path", "development", "path-isolation"),
        make_case(one("C", "exp-c-hold-schema", "schema-compatibility", "v2", "defect", False),
                  "case-hold-schema", "heldout", "schema-compatibility"),
        make_case(one("C", "exp-c-hold-path", "path-isolation", "v2", "defect", False),
                  "case-hold-path", "heldout", "path-isolation"),
    ])
    dC = lab.evaluate(C)

    # D: FAITHFUL incumbent (recorded order ALSO runs the adversarial challenge),
    #    all planted-defect -> candidate reordering yields no extra detection.
    fresh_trace_root()
    D = manifest([
        make_case(one("D", "exp-d-dev-schema", "schema-compatibility", "v1", "defect", True),
                  "case-dev-schema", "development", "schema-compatibility"),
        make_case(one("D", "exp-d-dev-path", "path-isolation", "v1", "defect", True),
                  "case-dev-path", "development", "path-isolation"),
        make_case(one("D", "exp-d-hold-schema", "schema-compatibility", "v2", "defect", True),
                  "case-hold-schema", "heldout", "schema-compatibility"),
        make_case(one("D", "exp-d-hold-path", "path-isolation", "v2", "defect", True),
                  "case-hold-path", "heldout", "path-isolation"),
    ])
    dD = lab.evaluate(D)

    fresh_trace_root()
    shutil.rmtree(WORK, ignore_errors=True)

    result = {
        "schema_version": 3,
        "pilot": "rsi-p4-bounded-adversarial-live-pilot",
        "python": sys.version.split()[0],
        "isolation_qualification_full": qual,     # full checks + raw_evidence + non-claims
        "fake_adapter_comparison": fake_result,
        "repair_transitions": repairs,
        "all_repairs_fixed_defect": all(r["repair_fixed_the_defect"] for r in repairs),
        "real_execution_facts": all_facts,
        "policy_lab_adjudications": {
            "A_strawman_incumbent_all_planted_defect_distinct_heldout": slim(dA),
            "B_strawman_incumbent_negative_control_heldout": slim(dB),
            "C_strawman_incumbent_protected_regression": slim(dC),
            "D_matched_replay_sensitivity_control_incumbent_also_probes": slim(dD),
        },
        "task_families": sorted(pc.FAMILIES),
        "common_test_call_budget": BUDGET,
        "methodology_and_labels": {
            "execution_vs_replay": "build_trace() executes all three probes (preservation, "
                "adversarial, preservation-recheck) ONCE per case, regardless of policy. The "
                "policy lab then REPLAYS that one observed trace under recorded-order vs "
                "adversarial-first. Per-arm test-call and wall-ms figures are therefore "
                "REPLAY-SELECTED SUMS over the same observed executions, not two independently "
                "executed end-to-end workflows.",
            "manifest_D_is_a_sensitivity_control": "D records the adversarial challenge first, so "
                "both policies replay the same path (delta 0). It is a matched-replay sensitivity "
                "control showing the manifest-A gain is an artifact of recorded order, NOT an "
                "end-to-end run of the real v0.3.4 fixed-refinement incumbent.",
            "repairs_are_program_substitution": "A 'repair' swaps in a prewritten corrected "
                "program and re-runs the oracle; it is NOT an agent performing a repair and NOT "
                "autonomous policy learning.",
            "evaluator_sha256_is_synthetic": "The manifest evaluator_sha256 is sha256(label + "
                "'-source'), a SYNTHETIC PLACEHOLDER, not the hash of real evaluator bytes. The "
                "evaluator PROCEDURE is pinned via policy_lab.py blob eb179487… instead.",
            "fixtures_self_authored": "Variants are self-authored synthetic; no independent "
                "third-party timing/custody freezing is claimed.",
            "native_model_comparison_955": "NOT_RUN (separate from this bounded procedure test).",
        },
    }
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
