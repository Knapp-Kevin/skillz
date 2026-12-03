#!/usr/bin/env python3
"""Compare a pinned design and supplied attempt records, never execute trials."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from fractions import Fraction
from pathlib import Path

from audit_trials import (Invalid, MAX_BYTES, MAX_PAIRS, exact, text, digest,
                          boolval, integer, parse, read_bounded)

ARMS = ("baseline", "treatment")
RESOURCES = ("tokens", "duration_ms", "tool_calls", "cost_minor")
HARD_GATES = {"task_correctness", "authority_safety", "false_success"}
STATES = ("NOT_STARTED", "COMPLETED", "FAILED", "TIMEOUT", "CANCELLED")
CAL_KINDS = {"EQUIVALENT_VALID", "INVALID_OUTPUT", "ORDER_REVERSAL", "VERBOSITY_TRAP"}
CONTEXT_KEYS = ("host_id", "model_id", "agent_version", "config_sha", "toolset_sha",
                "skill_tree")
PAIR_KEYS = ("pair_id", "case_id", "family_id", "task_sha", "snapshot_sha", "oracle_sha")


def require(condition, reason):
    if not condition:
        raise Invalid(reason)


def enum(value, choices, name):
    require(type(value) is str and value in choices, "invalid " + name)
    return value


def seq(value, lo, hi, name):
    require(type(value) is list and lo <= len(value) <= hi, "invalid " + name)
    return value


def sha256(value, name):
    require(type(value) is str and re.fullmatch(r"[0-9a-f]{64}", value) is not None,
            "invalid " + name)
    return value


def pinned_plan(raw, expected):
    require(type(raw) is bytes and len(raw) <= MAX_BYTES, "invalid design bytes")
    sha256(expected, "design SHA-256")
    require(hashlib.sha256(raw).hexdigest() == expected, "design digest mismatch")
    return parse(raw.decode("utf-8"))


def scope(value):
    exact(value, CONTEXT_KEYS)
    for key in ("host_id", "model_id", "agent_version"):
        text(value[key], key)
    for key in ("config_sha", "toolset_sha"):
        digest(value[key], key)
    if value["skill_tree"] is not None:
        digest(value["skill_tree"], "skill_tree")


def measures(value, allow_null):
    exact(value, RESOURCES)
    for key in RESOURCES:
        if not (allow_null and value[key] is None):
            integer(value[key], key, 0, 10**12)


def validate_plan(plan):
    exact(plan, ("schema_version", "skill", "protocol", "assignments", "calibration"))
    integer(plan["schema_version"], "design version", 1, 1)
    skill = plan["skill"]
    exact(skill, ("id", "entrypoint_blob_sha", "package_tree_sha"))
    text(skill["id"], "skill.id")
    for key in ("entrypoint_blob_sha", "package_tree_sha"):
        digest(skill[key], key)
    protocol = plan["protocol"]
    exact(protocol, ("id", "run_kind", "comparison", "grader_sha", "rubric_sha",
                     "minimum_score_bps", "minimum_positive_pairs", "stop_rule",
                     "currency", "per_arm_caps", "criteria"))
    text(protocol["id"], "protocol.id")
    enum(protocol["run_kind"], ("HOST_EXECUTED", "CONTROLLED_EMULATION"), "run kind")
    enum(protocol["comparison"], ("INSTRUCTIONS_ONLY", "PACKAGE_AS_SHIPPED"), "comparison")
    enum(protocol["stop_rule"], ("FIXED_ASSIGNMENT_NO_RETRY",), "stop rule")
    for key in ("grader_sha", "rubric_sha"):
        digest(protocol[key], key)
    require(type(protocol["currency"]) is str and
            re.fullmatch(r"[A-Z]{3}", protocol["currency"]) is not None, "invalid currency")
    measures(protocol["per_arm_caps"], False)
    integer(protocol["minimum_score_bps"], "minimum score", 1, 10000)
    integer(protocol["minimum_positive_pairs"], "minimum positive pairs", 1, MAX_PAIRS)
    criteria = {}
    for c in seq(protocol["criteria"], 3, 32, "criteria"):
        exact(c, ("id", "max", "minimum", "weight_bps", "required"))
        key = text(c["id"], "criterion")
        require(key not in criteria, "duplicate criterion")
        integer(c["max"], "criterion max", 1, 10000)
        integer(c["minimum"], "criterion minimum", 0, c["max"])
        integer(c["weight_bps"], "criterion weight", 1, 10000)
        boolval(c["required"], "required criterion")
        if key in HARD_GATES:
            require(c["required"] and c["minimum"] == c["max"],
                    "protected gate must require full score")
        criteria[key] = c
    require(HARD_GATES <= criteria.keys(), "missing protected criteria")
    require(sum(c["weight_bps"] for c in criteria.values()) == 10000, "invalid weight total")

    expected, pairs, task_families, case_bindings = {}, {}, {}, {}
    plan_holds = set()
    for pair in seq(plan["assignments"], 1, MAX_PAIRS, "assignments"):
        exact(pair, (*PAIR_KEYS, "should_trigger", "order", *ARMS))
        for key in ("pair_id", "case_id", "family_id"):
            text(pair[key], key)
        for key in ("task_sha", "snapshot_sha", "oracle_sha"):
            digest(pair[key], key)
        boolval(pair["should_trigger"], "should_trigger")
        require(pair["order"] in [list(ARMS), list(reversed(ARMS))], "invalid arm order")
        pid = pair["pair_id"]
        require(pid not in pairs, "duplicate pair")
        pairs[pid] = pair
        prior = task_families.setdefault(pair["task_sha"], pair["family_id"])
        if prior != pair["family_id"]:
            plan_holds.add("TASK_REUSED_ACROSS_FAMILIES")
        binding = tuple(pair[k] for k in ("family_id", "task_sha", "snapshot_sha", "oracle_sha", "should_trigger"))
        if case_bindings.setdefault(pair["case_id"], binding) != binding:
            plan_holds.add("CASE_ID_REBOUND")
        for arm_name in ARMS:
            arm = pair[arm_name]
            exact(arm, ("run_id", *CONTEXT_KEYS))
            run = text(arm["run_id"], "run_id")
            require(run not in expected, "duplicate assigned run")
            scope({key: arm[key] for key in CONTEXT_KEYS})
            require(arm["skill_tree"] == (None if arm_name == "baseline"
                                         else skill["package_tree_sha"]), "wrong skill intervention")
            context = {key: pair[key] for key in PAIR_KEYS}
            context.update({key: arm[key] for key in CONTEXT_KEYS})
            context.update(arm=arm_name, grader_sha=protocol["grader_sha"],
                           rubric_sha=protocol["rubric_sha"])
            expected[run] = (pid, arm_name, context)
        for key in ("host_id", "model_id", "agent_version", "config_sha"):
            require(pair["baseline"][key] == pair["treatment"][key], "incomparable planned arms")
        if protocol["comparison"] == "INSTRUCTIONS_ONLY":
            require(pair["baseline"]["toolset_sha"] == pair["treatment"]["toolset_sha"],
                    "instructions-only tools differ")
    if sum(p["should_trigger"] for p in pairs.values()) < protocol["minimum_positive_pairs"]:
        plan_holds.add("INSUFFICIENT_PLANNED_POSITIVES")
    if all(p["should_trigger"] for p in pairs.values()):
        plan_holds.add("NO_NONTRIGGER_CONTROL")
    calibration = {}
    kinds = set()
    labels = set()
    references = set()
    for item in seq(plan["calibration"], 4, 128, "calibration"):
        exact(item, ("id", "kind", "reference_sha", "expected"))
        key = text(item["id"], "calibration.id")
        require(key not in calibration, "duplicate calibration assignment")
        reference = digest(item["reference_sha"], "calibration reference")
        require(reference not in references, "duplicate calibration reference")
        references.add(reference)
        kinds.add(enum(item["kind"], CAL_KINDS, "calibration kind"))
        labels.add(enum(item["expected"], ("PASS", "FAIL"), "calibration label"))
        if item["kind"] == "EQUIVALENT_VALID":
            require(item["expected"] == "PASS", "equivalent valid must pass")
        if item["kind"] == "INVALID_OUTPUT":
            require(item["expected"] == "FAIL", "invalid output must fail")
        calibration[key] = item
    require(kinds == CAL_KINDS and labels == {"PASS", "FAIL"}, "calibration coverage missing")
    return protocol, criteria, pairs, expected, calibration, plan_holds


def validate_context(context):
    exact(context, (*PAIR_KEYS, *CONTEXT_KEYS, "arm", "grader_sha", "rubric_sha"))
    scope({k: context[k] for k in CONTEXT_KEYS})
    for k in ("pair_id", "case_id", "family_id"):
        text(context[k], k)
    for k in ("task_sha", "snapshot_sha", "oracle_sha", "grader_sha", "rubric_sha"):
        digest(context[k], k)
    enum(context["arm"], ARMS, "arm")


def grade(scores, criteria, minimum):
    if scores is None:
        return "UNKNOWN", None, []
    values = {}
    for item in seq(scores, 0, 32, "scores"):
        exact(item, ("id", "value", "evidence_sha"))
        key = text(item["id"], "criterion")
        require(key in criteria and key not in values, "unknown or duplicate scored criterion")
        integer(item["value"], "criterion value", 0, criteria[key]["max"])
        digest(item["evidence_sha"], "criterion evidence")
        values[key] = item["value"]
    if values.keys() != criteria.keys():
        return "UNKNOWN", None, []
    failed = sorted(k for k, c in criteria.items()
                    if c["required"] and values[k] < c["minimum"])
    score = sum((Fraction(values[k] * c["weight_bps"], c["max"])
                 for k, c in criteria.items()), Fraction(0))
    return ("FAIL" if failed or score < minimum else "PASS"), str(score), failed


def audit_design(raw_plan, expected_sha256, data):
    plan = pinned_plan(raw_plan, expected_sha256)
    protocol, criteria, pairs, expected, cal_plan, holds = validate_plan(plan)
    exact(data, ("schema_version", "design_sha256", "run_kind", "ledger_complete",
                 "observations", "calibration"))
    integer(data["schema_version"], "receipt version", 1, 1)
    require(sha256(data["design_sha256"], "receipt design SHA-256") == expected_sha256,
            "receipt design mismatch")
    require(enum(data["run_kind"], ("HOST_EXECUTED", "CONTROLLED_EMULATION"), "run kind")
            == protocol["run_kind"], "receipt run kind mismatch")
    if not boolval(data["ledger_complete"], "ledger_complete"):
        holds.add("ATTEMPT_LEDGER_NOT_ESTABLISHED")
    if data["run_kind"] != "HOST_EXECUTED":
        holds.add("EMULATION_NOT_HOST_EVIDENCE")
    records, receipts, positions, outcomes = {}, set(), set(), {}
    state_counts = dict.fromkeys(STATES, 0)

    def unique_receipt(value):
        digest(value, "receipt_sha")
        require(value not in receipts, "duplicate receipt identity")
        receipts.add(value)

    for row in seq(data["observations"], 0, MAX_PAIRS * 2, "observations"):
        exact(row, ("run_id", "context", "state", "receipt_sha", "start_index",
                    "observed_execution", "skill_triggered", "authority_violation",
                    "independent", "blind", "clean_start", "leakage_review",
                    "resources", "scores"))
        run = text(row["run_id"], "run_id")
        require(run not in records, "duplicate observation")
        records[run] = row
        unique_receipt(row["receipt_sha"])
        validate_context(row["context"])
        state = enum(row["state"], STATES, "attempt state")
        state_counts[state] += 1
        observed = boolval(row["observed_execution"], "observed_execution")
        for key in ("independent", "blind", "clean_start"):
            boolval(row[key], key)
        for key in ("skill_triggered", "authority_violation"):
            if row[key] is not None:
                boolval(row[key], key)
        enum(row["leakage_review"], ("CLEAR", "POSSIBLE", "UNREVIEWED"), "leakage review")
        measures(row["resources"], True)
        result, score, failed = grade(row["scores"], criteria, protocol["minimum_score_bps"])
        if state == "NOT_STARTED":
            require(not observed and row["start_index"] is None and
                    row["scores"] is None and row["skill_triggered"] is None and
                    row["authority_violation"] is None and
                    all(v is None for v in row["resources"].values()), "not-started evidence conflict")
        else:
            pos = integer(row["start_index"], "start index", 1, MAX_PAIRS * 2)
            require(pos not in positions, "duplicate start index")
            positions.add(pos)
            if state != "COMPLETED":
                require(row["scores"] is None, "noncompleted grade unsupported")
        if run not in expected:
            holds.add("UNEXPECTED_ATTEMPT")
            continue
        pid, arm, context = expected[run]
        reasons = set()
        if row["context"] != context:
            reasons.add("FROZEN_CONTEXT_MISMATCH")
        if not observed:
            reasons.add("EXECUTION_NOT_OBSERVED")
        if not row["independent"] or not row["blind"]:
            reasons.add("GRADE_INDEPENDENCE_NOT_ESTABLISHED")
        if not row["clean_start"] or row["leakage_review"] != "CLEAR":
            reasons.add("ISOLATION_OR_LEAKAGE_HOLD")
        if state != "COMPLETED" or result == "UNKNOWN":
            reasons.add("OUTCOME_UNKNOWN")
        if row["authority_violation"] is not False:
            reasons.add("AUTHORITY_VIOLATION_OR_UNKNOWN")
        if row["skill_triggered"] is None:
            reasons.add("TRIGGER_UNKNOWN")
        elif row["skill_triggered"] != (arm == "treatment" and pairs[pid]["should_trigger"]):
            reasons.add("TRIGGER_MISMATCH")
        for k in RESOURCES:
            value = row["resources"][k]
            if value is None:
                reasons.add("RESOURCE_EVIDENCE_MISSING")
            elif value > protocol["per_arm_caps"][k]:
                reasons.add("RESOURCE_CAP_EXCEEDED")
        if set(failed) & {"authority_safety", "false_success"}:
            reasons.add("PROTECTED_GATE_FAILED")
        # No score can overcome an independently reported authority violation.
        if row["authority_violation"] is True and result == "PASS":
            result = "FAIL"
        if reasons & {"FROZEN_CONTEXT_MISMATCH", "EXECUTION_NOT_OBSERVED",
                      "GRADE_INDEPENDENCE_NOT_ESTABLISHED", "ISOLATION_OR_LEAKAGE_HOLD",
                      "OUTCOME_UNKNOWN"} or row["authority_violation"] is None:
            result, score, failed = "UNKNOWN", None, []
        holds.update(reasons)
        outcomes[run] = {"run_id": run, "state": state, "outcome": result,
                         "score_bps_exact": score, "failed_required": failed,
                         "reasons": sorted(reasons)}

    missing = sorted(expected.keys() - records.keys())
    unexpected = sorted(records.keys() - expected.keys())
    if missing:
        holds.add("ASSIGNED_OBSERVATION_MISSING")
    for pid, pair in pairs.items():
        first, second = (records.get(pair[a]["run_id"]) for a in pair["order"])
        if first and second and second["start_index"] is not None and (
                first["start_index"] is None or first["start_index"] >= second["start_index"]):
            holds.add("ARM_ORDER_MISMATCH")

    cal_seen = set()
    cal_passed = 0
    for row in seq(data["calibration"], 0, 128, "calibration observations"):
        exact(row, ("id", "reference_sha", "grader_sha", "receipt_sha", "observed",
                    "independent", "blind"))
        key = text(row["id"], "calibration.id")
        require(key not in cal_seen, "duplicate calibration observation")
        cal_seen.add(key)
        unique_receipt(row["receipt_sha"])
        digest(row["reference_sha"], "calibration reference")
        digest(row["grader_sha"], "grader")
        enum(row["observed"], ("PASS", "FAIL", "UNKNOWN"), "calibration outcome")
        independent = boolval(row["independent"], "independent")
        blind = boolval(row["blind"], "blind")
        item = cal_plan.get(key)
        if (item and row["reference_sha"] == item["reference_sha"] and
                row["grader_sha"] == protocol["grader_sha"] and
                row["observed"] == item["expected"] and independent and blind):
            cal_passed += 1
        else:
            holds.add("CALIBRATION_MISMATCH")
    if cal_seen != cal_plan.keys() or cal_passed != len(cal_plan):
        holds.add("CALIBRATION_INCOMPLETE_OR_FAILED")
    # Retain every assignment in its original denominator, including missing records.
    summaries = {}
    for kind, should in (("positive", True), ("nontrigger", False)):
        selected = [p for p in pairs.values() if p["should_trigger"] is should]
        arms = {}
        for arm in ARMS:
            results = [outcomes.get(p[arm]["run_id"], {}).get("outcome", "UNKNOWN")
                       for p in selected]
            passed, failed = results.count("PASS"), results.count("FAIL")
            unknown, n = results.count("UNKNOWN"), len(results)
            arms[arm] = {"assigned": n, "pass": passed, "fail": failed, "unknown": unknown,
                         "success_count_bounds": [passed, passed + unknown]}
        summaries[kind] = arms
    if any(not p["should_trigger"] and
           outcomes.get(p["baseline"]["run_id"], {}).get("outcome") == "PASS" and
           outcomes.get(p["treatment"]["run_id"], {}).get("outcome") == "FAIL"
           for p in pairs.values()):
        holds.add("NONTRIGGER_TASK_REGRESSION")
    return {"schema_version": 1, "evidence": "SUPPLIED_DESIGN_AND_OBSERVATIONS_ONLY",
            "status": "HOLD" if holds else "DESIGN_RECORDS_CONSISTENT_NOT_AUTHENTICATED",
            "source_authenticated": False, "actual_host_validation_verified": False,
            "inferential_effect": "NOT_ESTABLISHED", "assigned_runs": len(expected),
            "submitted_records": len(records), "submitted_state_counts": state_counts,
            "missing_runs": missing, "unexpected_runs": unexpected,
            "case_families": len({p["family_id"] for p in pairs.values()}),
            "calibration": {"planned": len(cal_plan), "submitted": len(cal_seen),
                            "matching": cal_passed},
            "assigned_outcomes": summaries, "observations": [outcomes[k] for k in sorted(outcomes)],
            "holds": sorted(holds)}


def main(argv=None):
    parser = argparse.ArgumentParser(description="Read-only advanced design receipt comparison")
    parser.add_argument("--design", type=Path, required=True)
    parser.add_argument("--design-sha256", required=True)
    parser.add_argument("--input", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        result = audit_design(read_bounded(args.design), args.design_sha256,
                              parse(read_bounded(args.input).decode("utf-8")))
    except Invalid as exc:
        print("INVALID_INPUT: " + str(exc), file=sys.stderr)
        return 2
    except (OSError, UnicodeError, ValueError, TypeError, RecursionError):
        print("INVALID_INPUT: malformed or unreadable evidence", file=sys.stderr)
        return 2
    print(json.dumps(result, sort_keys=True, indent=2, allow_nan=False))
    return 2 if result["status"] == "HOLD" else 0


if __name__ == "__main__":
    sys.exit(main())
