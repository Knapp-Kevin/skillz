#!/usr/bin/env python3
"""Bounded collection of independently assessed cohort records; no pooled inference."""
from __future__ import annotations

import argparse
import json
import sys
from fractions import Fraction
from pathlib import Path

from audit_trials import Invalid, MAX_BYTES, exact, integer, text, parse, read_bounded
from audit_design import pinned_plan, sha256, require, enum, seq, validate_plan, ARMS, CONTEXT_KEYS
from audit_statistics import audit_statistics

MAX_COHORTS = 12
STATES = ("NOT_RUN", "INTERRUPTED", "COMPLETE")


def validate_manifest(manifest):
    exact(manifest, ("schema_version", "skill_id", "collection_id", "cohorts"))
    integer(manifest["schema_version"], "collection version", 1, 1)
    text(manifest["skill_id"], "skill_id")
    text(manifest["collection_id"], "collection_id")
    planned, lineages, pins = {}, {}, set()
    for item in seq(manifest["cohorts"], 1, MAX_COHORTS, "cohorts"):
        exact(item, ("id", "lineage_id", "epoch", "predecessor",
                     "design_sha256", "analysis_sha256"))
        key = text(item["id"], "cohort id")
        lineage = text(item["lineage_id"], "lineage id")
        integer(item["epoch"], "epoch", 1, 1000000)
        require(key not in planned, "duplicate cohort identity")
        for field in ("design_sha256", "analysis_sha256"):
            pin = sha256(item[field], field)
            require(pin not in pins, "reused plan identity")
            pins.add(pin)
        if item["predecessor"] is not None:
            text(item["predecessor"], "predecessor")
        planned[key] = item
        lineages.setdefault(lineage, []).append(item)
    for entries in lineages.values():
        entries.sort(key=lambda x: x["epoch"])
        prior = None
        for i, item in enumerate(entries):
            require(item["epoch"] == i+1 and item["predecessor"] == prior,
                    "invalid lineage chain")
            prior = item["id"]
    return planned, lineages


def raw_json(value):
    require(type(value) is str, "raw JSON string required")
    raw = value.encode("utf-8")
    require(len(raw) <= MAX_BYTES, "embedded record too large")
    return raw


def identities(design, receipt):
    run_ids = {p[a]["run_id"] for p in design["assignments"] for a in ARMS}
    receipt_ids = set()
    if receipt is not None:
        run_ids.update(x["run_id"] for x in receipt["observations"])
        receipt_ids.update(x["receipt_sha"] for x in receipt["observations"])
        receipt_ids.update(x["receipt_sha"] for x in receipt["calibration"])
    return run_ids, receipt_ids


def descriptive_frame(design, policy):
    # Exclude only run identity, arm order and the treatment skill version.
    # Task frame is matched exactly; reordering input lists is not drift.
    tasks = []
    for p in design["assignments"]:
        ctx = tuple(p[a][k] for a in ARMS for k in CONTEXT_KEYS if k != "skill_tree")
        tasks.append((p["case_id"],p["family_id"],p["task_sha"],p["snapshot_sha"],
                      p["oracle_sha"],p["should_trigger"],ctx))
    protocol = dict(design["protocol"])
    protocol.pop("id")
    protocol["criteria"] = sorted(protocol["criteria"], key=lambda c: c["id"])
    analysis = {k:v for k,v in policy.items() if k!="design_sha256"}
    calibration = sorted((x["kind"],x["reference_sha"],x["expected"])
                         for x in design["calibration"])
    return (sorted(tasks), protocol, analysis, calibration)


def audit_cohorts(raw_manifest, manifest_pin, data):
    manifest = pinned_plan(raw_manifest,manifest_pin)
    planned, lineages = validate_manifest(manifest)
    exact(data, ("schema_version","manifest_sha256","records"))
    integer(data["schema_version"], "collection receipt version",1,1)
    require(sha256(data["manifest_sha256"],"manifest pin")==manifest_pin,
            "collection identity mismatch")
    rows, frames, all_runs, all_receipts = {}, {}, {}, {}
    holds = set()
    total_bytes = 0
    for row in seq(data["records"],0,MAX_COHORTS,"collection records"):
        exact(row, ("id","state","design_json","analysis_json","receipt_json","receipt_sha256"))
        key = text(row["id"],"cohort id")
        require(key not in rows, "duplicate cohort record")
        require(key in planned,"unplanned cohort record")
        state = enum(row["state"], STATES,"cohort state")
        item = planned[key]
        d_raw,a_raw = raw_json(row["design_json"]),raw_json(row["analysis_json"])
        total_bytes += len(d_raw)+len(a_raw)
        design = pinned_plan(d_raw,item["design_sha256"])
        policy = pinned_plan(a_raw,item["analysis_sha256"])
        validate_plan(design)
        require(design["skill"]["id"]==manifest["skill_id"],"collection skill mismatch")
        # Validate the same policy shape even without execution.
        exact(policy,("schema_version","design_sha256","primary","alpha_bps",
                      "minimum_effect_bps","independent_sampling_declared"))
        integer(policy["schema_version"],"analysis version",1,1)
        require(policy["design_sha256"]==item["design_sha256"],"analysis design mismatch")
        enum(policy["primary"],("ASSIGNED_POSITIVE_BINARY_DIFFERENCE",),"primary")
        integer(policy["alpha_bps"],"alpha",100,1000)
        integer(policy["minimum_effect_bps"],"material threshold",1,10000)
        require(type(policy["independent_sampling_declared"]) is bool,"invalid independence")
        receipt = None
        summary = None
        if row["receipt_json"] is None:
            require(row["receipt_sha256"] is None and state!="COMPLETE","missing complete receipt")
        else:
            require(state!="NOT_RUN","not-run receipt conflict")
            r_raw = raw_json(row["receipt_json"])
            total_bytes += len(r_raw)
            receipt = pinned_plan(r_raw,row["receipt_sha256"])
            summary = audit_statistics(d_raw,item["design_sha256"],receipt,a_raw,item["analysis_sha256"])
        require(total_bytes<=MAX_BYTES,"collection embedded bytes exceed 1MiB")
        runs, receipts = identities(design,receipt)
        for values,seen,label in ((runs,all_runs,"REUSED_RUN_ID"),(receipts,all_receipts,"REUSED_RECEIPT_ID")):
            for value in values:
                if value in seen:
                    holds.add(label)
                seen[value]=key
        if state!="COMPLETE":
            holds.add("COHORT_NOT_COMPLETE")
        if summary is not None and summary["holds"]:
            holds.add("COHORT_EVIDENCE_HOLD")
        if state=="COMPLETE":
            require(summary is not None,"missing complete summary")
        # Interrupted receipts may be inspected but not promoted.
        conditional = summary["conditional_statistics"] if summary and state=="COMPLETE" else None
        local_status = summary["status"] if summary and state=="COMPLETE" else "WITHHELD"
        rows[key]={"id":key,"state":state,"skill_tree":design["skill"]["package_tree_sha"],
                   "contexts":[dict(zip(CONTEXT_KEYS,ctx)) for ctx in sorted({tuple(p[a][k] for k in CONTEXT_KEYS) for p in design["assignments"] for a in ARMS},key=repr)],
                   "local_status":local_status,"conditional_statistics":conditional,
                   "assigned_outcomes":summary["assigned_outcomes"] if summary else None,
                   "assigned_resources":summary["assigned_resources"] if summary else None,
                   "submitted_attempt_resources":summary["submitted_attempt_resources"] if summary else None,
                   "declared_currency":design["protocol"]["currency"],
                   "local_holds":summary["holds"] if summary else ["NO_EXECUTED_RECEIPT"]}
        frames[key]=descriptive_frame(design,policy)
    missing=sorted(planned.keys()-rows.keys())
    if missing:
        holds.add("PLANNED_COHORT_MISSING")
    for key in missing:
        rows[key]={"id":key,"state":"MISSING","local_status":"WITHHELD",
                   "conditional_statistics":None,"assigned_outcomes":None,
                   "local_holds":["PLANNED_COHORT_MISSING"]}
    transitions=[]
    current=[]
    for lineage,entries in sorted(lineages.items()):
        head=entries[-1]["id"]
        current.append({"lineage_id":lineage,"current_id":head,
                        "current_status":rows[head]["local_status"]})
        for first,second in zip(entries,entries[1:]):
            a,b=first["id"],second["id"]
            left,right=rows[a],rows[b]
            delta=None
            if (left["state"]!="COMPLETE" or right["state"]!="COMPLETE" or
                    left["local_holds"] or right["local_holds"]):
                status="WITHHELD_INCOMPLETE_OR_HELD"
            elif frames[a]!=frames[b]:
                status="NOT_LIKE_FOR_LIKE"
            else:
                x=left["assigned_outcomes"]["positive"]["difference_exact"]
                y=right["assigned_outcomes"]["positive"]["difference_exact"]
                if x is None or y is None:
                    status="WITHHELD_INCOMPLETE_OR_HELD"
                else:
                    status="DESCRIPTIVE_CHANGE_ONLY"
                    delta=str(Fraction(y)-Fraction(x))
            transitions.append({"from":a,"to":b,"status":status,
                                "change_in_recorded_difference_exact":delta})
    # Collection-wide integrity holds cannot be bypassed by a favorable local verdict.
    if holds:
        for row in current:
            row["current_status"]="WITHHELD_COLLECTION_HOLD"
        for row in transitions:
            row["status"]="WITHHELD_COLLECTION_HOLD"
            row["change_in_recorded_difference_exact"]=None
    return {"schema_version":1,"collection_id":manifest["collection_id"],
            "status":"HOLD" if holds else "SEPARATE_COHORT_RECORDS_NOT_AUTHENTICATED",
            "source_authenticated":False,"actual_host_validation_verified":False,
            "pooled_inference":"NOT_PERFORMED","version_effect":"NOT_ESTABLISHED",
            "planned_cohorts":len(planned),"submitted_cohorts":len(data["records"]),
            "missing_cohorts":missing,"holds":sorted(holds),
            "current":current,"transitions":transitions,
            "cohorts":[rows[k] for k in sorted(rows)]}


def main(argv=None):
    parser=argparse.ArgumentParser(description="Read-only cohort collection reconciliation")
    parser.add_argument("--manifest",type=Path,required=True)
    parser.add_argument("--manifest-sha256",required=True)
    parser.add_argument("--input",type=Path,required=True)
    args=parser.parse_args(argv)
    try:
        result=audit_cohorts(read_bounded(args.manifest),args.manifest_sha256,
                             parse(read_bounded(args.input).decode("utf-8")))
    except Invalid as exc:
        print("INVALID_INPUT: "+str(exc),file=sys.stderr)
        return 2
    except (OSError,UnicodeError,ValueError,TypeError,RecursionError):
        print("INVALID_INPUT: malformed or unreadable evidence",file=sys.stderr)
        return 2
    print(json.dumps(result,sort_keys=True,indent=2,allow_nan=False))
    return 2 if result["status"]=="HOLD" else 0


if __name__=="__main__":
    sys.exit(main())
