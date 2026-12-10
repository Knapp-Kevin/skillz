#!/usr/bin/env python3
"""CI Guard outcome-first pre-qualification receipt.

Thin, read-only composition of CI Guard's existing canonical diagnostics.
Never executes workflow commands, contacts GitHub or authorizes qualification.
All evidence is caller-supplied and not independently authenticated.
Python 3.9+ standard library only.
"""
from __future__ import annotations

import argparse
import json
import math
import hashlib
import os
import subprocess
from pathlib import Path
import sys

import ci_self_repair
import ci_overlap
import ci_strategy_fit
import ci_scenario
import ci_source_reconcile
import ci_cost_model
import ci_matched_strategy
import ci_results_proof

MAX_BYTES = 1024 * 1024
CONTROLS = (
    "source_oracle_tests_executed",
    "seeded_negative_controls_executed",
    "protected_statuses_and_release_paths_mapped",
    "native_and_unique_detectors_preserved",
    "old_workflow_retirement_verified",
    "bounded_rollback_defined",
    "owner_approved_experiment_budget",
)
OBJECTIVES = {"runner_and_critical_path", "runner_minutes", "critical_path"}


class Hold(ValueError):
    pass


def need(ok, message):
    if not ok:
        raise Hold(message)


def bounded(value, label):
    need(isinstance(value, str) and bool(value.strip()) and
         len(value) <= 128, label + ": nonempty short string required")
    return value


def percent(value, label):
    need(type(value) in (int, float) and math.isfinite(value) and
         0 <= value <= 100, label + ": expected 0..100 finite number")
    return float(value)


def minutes(value, label):
    need(type(value) in (int, float) and math.isfinite(value) and
         0 <= value <= 1000000, label + ": invalid nonnegative minutes")
    return float(value)



def verify_local_source(root, manifest, source_map):
    """Recompute static source/oracle evidence and compare bytes to local Git HEAD.

    Uses only fixed, read-only git builtins, never status/filter/checkout/hooks.
    This does NOT authenticate a remote ref, GitHub semantics or oracle execution.
    """
    directory=ci_source_reconcile.root_dir(root)
    evidence=ci_source_reconcile.reconcile(str(directory),manifest,source_map)
    revision=bounded(manifest["source_revision"],"source revision")
    need(len(revision)==40 and all(c in "0123456789abcdef" for c in revision),
         "local Git bridge currently supports SHA-1 repositories only")
    def git(*args):
        command=["git","--no-replace-objects","-C",str(directory),"-c","core.fsmonitor=false",*args]
        env={k:v for k,v in os.environ.items() if not k.startswith("GIT_")}
        env.update({"GIT_CONFIG_NOSYSTEM":"1", "GIT_CONFIG_GLOBAL":os.devnull,
                    "GIT_OPTIONAL_LOCKS":"0","GIT_TERMINAL_PROMPT":"0",
                    "GIT_ATTR_NOSYSTEM":"1"})
        try:
            run=subprocess.run(command,env=env,capture_output=True,
                               timeout=8,check=False)
        except (FileNotFoundError,subprocess.TimeoutExpired,OSError) as exc:
            raise Hold("local Git evidence unavailable") from exc
        need(run.returncode==0 and len(run.stdout)<=4096,
             "local Git evidence unavailable or invalid")
        try:return run.stdout.decode("utf-8").strip()
        except UnicodeError as exc:
            raise Hold("invalid local Git output") from exc
    top=Path(git("rev-parse","--show-toplevel"))
    need(top==directory,"source root must be exact Git worktree root")
    need(git("rev-parse","--show-object-format")=="sha1",
         "unsupported Git repository object format")
    head=git("rev-parse","HEAD")
    need(head==revision,"LOCAL_GIT_HEAD_MISMATCH")
    paths=[x["path"] for x in source_map["workflow_files"]]+[
        x["path"] for x in source_map["oracle_files"]]
    need(len(set(paths))==len(paths) and bool(paths),
         "duplicated or missing declared source paths")
    for path in sorted(paths):
        ci_source_reconcile.path_id(path,"tracked source path")
        listing=git("ls-tree","HEAD","--",path)
        line=listing.split("\n")
        need(len(line)==1 and "\t" in listing,
             "LOCAL_SOURCE_NOT_TRACKED_AT_HEAD:"+path)
        header,gitpath=listing.split("\t",1)
        words=header.split()
        need(gitpath==path and len(words)==3 and
             words[0] in {"100644","100755"} and words[1]=="blob" and
             len(words[2])==40 and
             all(c in "0123456789abcdef" for c in words[2]),
             "LOCAL_SOURCE_GIT_TREE_INVALID:"+path)
        file=directory.joinpath(*path.split("/"))
        need(not file.is_symlink() and file.is_file(),
             "LOCAL_SOURCE_PATH_MISSING_OR_LINKED:"+path)
        with file.open("rb") as stream:
            raw=stream.read(ci_source_reconcile.MAX_BYTES+1)
        need(len(raw)<=ci_source_reconcile.MAX_BYTES,
             "LOCAL_SOURCE_OVERSIZED:"+path)
        blob=hashlib.sha1(b"blob "+str(len(raw)).encode("ascii")+b"\0"+raw).hexdigest()
        need(blob==words[2],"LOCAL_SOURCE_BYTES_NOT_AT_HEAD:"+path)
    return {"source_receipt":evidence,
            "binding":"LOCAL_GIT_HEAD_AND_TRACKED_SOURCE_BYTES_MATCHED",
            "local_head":head, "verified_tracked_files":len(paths),
            "git_remote_ref_authenticated":False,
            "compiled_oracle_execution_verified":False,
            "effective_github_semantics_verified":False}


IMPACT_EVENTS = {
    "ready-default": "ready", "ready-release": "ready", "draft": "draft",
    "cancelled": "cancelled", "postmerge": "push", "forward-merge": "push",
    "release": "release", "dispatch": "dispatch",
}


def impact_fields(obj, names):
    need(isinstance(obj,dict) and set(obj)==set(names.split()), "invalid impact schema")


def impact_ids(items, label, nonempty=False):
    need(isinstance(items,list) and len(items)<=512 and
         all(isinstance(x,str) and 0<len(x)<=256 and x==x.strip() for x in items) and
         len(set(items))==len(items) and (bool(items) or not nonempty),
         "invalid "+label)
    return set(items)


def impact_sha(value):
    need(isinstance(value,str) and len(value)==40 and
         all(c in "0123456789abcdef" for c in value),"exact Git SHA-1 required")
    return value


def impact_route(change, allowlist):
    """Narrow existing-file-only prose probe; all other changes stay full."""
    impact_fields(change,"base_revision head_revision base_tree head_tree rows")
    for k in ("base_revision","head_revision","base_tree","head_tree"):
        impact_sha(change[k])
    need(change["base_revision"]!=change["head_revision"] and
         change["base_tree"]!=change["head_tree"],"distinct exact change trees required")
    need(isinstance(change["rows"],list) and 0<len(change["rows"])<=512,"complete nonempty diff required")
    seen=set();light=True
    for row in change["rows"]:
        impact_fields(row,"path status old_mode new_mode old_oid new_oid")
        path=row["path"]
        need(isinstance(path,str) and 0<len(path)<=512 and
             not any(x in ("",".","..") for x in path.split("/")) and
             not any(ord(c)<32 or c=="\\" for c in path) and path not in seen,
             "invalid or duplicate diff path")
        seen.add(path)
        for k in ("old_oid","new_oid"):impact_sha(row[k])
        for k in ("old_mode","new_mode","status"):
            need(isinstance(row[k],str) and 0<len(row[k])<=16,"invalid raw diff field")
        if (path not in allowlist or row["status"]!="M" or
                row["old_mode"]!="100644" or row["new_mode"]!="100644" or
                row["old_oid"]==row["new_oid"] or
                "0"*40 in (row["old_oid"],row["new_oid"])):
            light=False
    return "light" if light else "full"


def read_exact_change(root, change):
    """Optional read-only local recomputation; no remote/base trust inference."""
    directory=ci_source_reconcile.root_dir(root)
    for k in ("base_revision","head_revision"):impact_sha(change[k])
    env={k:v for k,v in os.environ.items() if not k.startswith("GIT_")}
    env.update({"GIT_CONFIG_NOSYSTEM":"1","GIT_CONFIG_GLOBAL":os.devnull,
                "GIT_OPTIONAL_LOCKS":"0","GIT_TERMINAL_PROMPT":"0"})
    def git(*args):
        run=subprocess.run(["git","--no-replace-objects","-C",str(directory),
            "-c","core.fsmonitor=false",*args],env=env,capture_output=True,timeout=8)
        need(run.returncode==0 and len(run.stdout)<=MAX_BYTES,"local exact diff unavailable")
        return run.stdout
    need(Path(git("rev-parse","--show-toplevel").decode().strip())==directory and
         git("rev-parse","--show-object-format").strip()==b"sha1","unsupported exact diff root")
    for name in ("base","head"):
        ref=change[name+"_revision"]
        need(git("rev-parse","--verify",ref+"^{commit}").decode().strip()==ref,
             "local probe commit mismatch")
        need(git("rev-parse",ref+"^{tree}").decode().strip()==change[name+"_tree"],
             "local probe tree mismatch")
    raw=git("diff-tree","--no-commit-id","-r","--no-renames","--no-ext-diff",
            "--no-abbrev","--raw","-z",change["base_revision"],change["head_revision"])
    parts=raw.split(b"\0")
    need(parts[-1]==b"" and len(parts)%2==1,"malformed exact diff")
    rows=[]
    for i in range(0,len(parts)-1,2):
        words=parts[i].decode("ascii").split()
        need(len(words)==5 and words[0].startswith(":"),"invalid local raw diff")
        rows.append(dict(path=parts[i+1].decode("utf-8"),status=words[4],
                         old_mode=words[0][1:],new_mode=words[1],
                         old_oid=words[2],new_oid=words[3]))
    need(sorted(rows,key=lambda x:x["path"])==sorted(change["rows"],key=lambda x:x["path"]),
         "LOCAL_IMPACT_DIFF_MISMATCH")
    return True


def evaluate_impact(impact, design, sha):
    """Recompute a known missed cheap-change obligation on the prospective graph."""
    impact_fields(impact,"schema_version source_revision design_sha256 change change_sha256 base_receipt allowlist cases unresolved_obligations")
    need(type(impact["schema_version"]) is int and impact["schema_version"]==1,"invalid impact version")
    issues=[]
    if impact["source_revision"]!=sha or impact["design_sha256"]!=ci_source_reconcile.design_digest(design):
        issues.append("IMPACT_PROSPECTIVE_GRAPH_DRIFT")
    change=impact["change"]
    if impact["change_sha256"]!=canonical_digest(change):
        issues.append("IMPACT_DIFF_DIGEST_MISMATCH")
    receipt=impact["base_receipt"]
    impact_fields(receipt,"revision tree contexts conclusion kind")
    contexts=impact_ids(receipt["contexts"],"base required contexts",True)
    if (receipt["revision"]!=change["base_revision"] or receipt["tree"]!=change["base_tree"] or
            receipt["conclusion"]!="success" or receipt["kind"]!="FULL_EXECUTED_VERIFIERS"):
        issues.append("IMPACT_QUALIFIED_BASE_MISSING")
    need(isinstance(impact["allowlist"],list) and 0<len(impact["allowlist"])<=512,"trusted exact allowlist required")
    paths={};claim_jobs=set()
    for row in impact["allowlist"]:
        impact_fields(row,"path consumers_complete consumers claim_jobs")
        path=row["path"]
        need(isinstance(path,str) and path not in paths and
             (path=="README.md" or (path.startswith("docs/") and path.endswith(".md"))),
             "narrow prose allowlist required")
        need(type(row["consumers_complete"]) is bool,"invalid consumer completeness")
        impact_ids(row["consumers"],"audited consumers")
        jobs=impact_ids(row["claim_jobs"],"claim verifier jobs",True)
        paths[path]=row
        if not row["consumers_complete"]:issues.append("IMPACT_CONSUMER_AUDIT_INCOMPLETE")
    route=impact_route(change,paths)
    if route!="light":issues.append("IMPACT_KNOWN_DOCS_PROBE_NOT_ELIGIBLE")
    changed=[x["path"] for x in change["rows"]]
    for path in changed:
        if path in paths:claim_jobs.update(paths[path]["claim_jobs"])
    if impact_ids(impact["unresolved_obligations"],"known unresolved optimization obligations"):
        issues.append("IMPACT_KNOWN_OBLIGATION_UNRESOLVED")
    need(isinstance(impact["cases"],list) and len(impact["cases"])<=16,"bounded lifecycle cases required")
    seen=set();reports=[];targets={}
    jmap={j["id"]:j for j in design["jobs"]}
    for case in impact["cases"]:
        impact_fields(case,"id target_ref expected_jobs max_runner_seconds required_contexts context_obligations scenario")
        name=case["id"]
        need(name in IMPACT_EVENTS and name not in seen,"invalid or duplicate impact event")
        seen.add(name)
        targets[name]=bounded(case["target_ref"],"event target")
        expected=impact_ids(case["expected_jobs"],"independent job roster")
        required=impact_ids(case["required_contexts"],"required status contexts")
        mapping=case["context_obligations"]
        need(isinstance(mapping,dict) and set(mapping)==required and
             all(isinstance(v,str) for v in mapping.values()),"exact protected context mapping required")
        sc=case["scenario"]
        impact_fields(sc,"id source_revision event route changed_paths expected_qualifies required_obligations forced_outcomes runtime_api_calls provider_semantics receipt_revision status_checks required_side_effects")
        if (sc["source_revision"]!=sha or sc["receipt_revision"]!=sha or
                sc["event"]!=IMPACT_EVENTS[name] or set(sc["changed_paths"])!=set(changed) or
                len(sc["changed_paths"])!=len(changed) or sc["forced_outcomes"] or sc["runtime_api_calls"]):
            issues.append("IMPACT_SCENARIO_BINDING_MISMATCH:"+name)
            continue
        ready=name.startswith("ready-")
        if ready and (sc["route"]!=route or sc["expected_qualifies"] is not True or
                not required or set(mapping.values())!=set(sc["required_obligations"]) or
                not claim_jobs<=expected):
            issues.append("IMPACT_SELECTIVE_STATUS_OR_CLAIM_MISSING:"+name)
        if name=="release" and sc["route"]!="full":
            issues.append("IMPACT_RELEASE_FULL_ROUTE_REQUIRED")
        result=ci_scenario.eval_design(design,sc,sha)
        actual=set(result["scheduled_jobs"])
        if actual!=expected:issues.append("IMPACT_DISPATCH_ROSTER_MISMATCH:"+name)
        limit=minutes(case["max_runner_seconds"],"impact runner-second budget")
        if result["estimated_runner_seconds"]>limit:
            issues.append("IMPACT_RUNNER_BUDGET_EXCEEDED:"+name)
        if name!="release":
            if any(jmap[j]["role"] in {"verify","produce","qualify"} and "light" not in jmap[j]["routes"]
                   for j in actual):
                issues.append("IMPACT_FULL_WORK_RELOCATED:"+name)
        if name in {"draft","cancelled"} and actual:
            issues.append("IMPACT_DRAFT_OR_CANCEL_ALLOCATED:"+name)
        if not result["matches_expected"] or any(x.startswith((
            "UNSUPPORTED","VALIDATOR_DRIFT","NORMATIVE_","UNEXPECTED_SIDE_EFFECT",
            "MISSING_OR_FAILED_SIDE_EFFECT","DUPLICATE_SIDE_EFFECT",
            "QUALIFICATION_GATE_MISSING","INDEPENDENT_LANE_GUARD_ABSENT",
            "ARTIFACT_PRODUCER_NOT_IN_NEEDS","MATRIX_PLAN_NOT_IN_NEEDS"))
            for x in result["issues"]):
            issues.append("IMPACT_LIFECYCLE_SCENARIO_HOLD:"+name)
        if ready:
            for job in sorted(claim_jobs):
                if job not in actual or jmap[job]["role"]!="verify" or not all(
                        v=="success" for v in result["shard_states"].get(job,{}).values()):
                    issues.append("IMPACT_DOC_CLAIM_NOT_EXECUTED:"+name)
                    continue
                bad=dict(sc,forced_outcomes={job:"failure"},expected_qualifies=False)
                negative=ci_scenario.eval_design(design,bad,sha)
                if negative["actual_qualifies"] or not any(v=="failure" for v in
                        negative["shard_states"].get(job,{}).values()):
                    issues.append("IMPACT_DOC_CLAIM_FALSIFIER_MISSING:"+name)
        reports.append(dict(case=name,scheduled_jobs=result["scheduled_jobs"],
                            estimated_runner_seconds=result["estimated_runner_seconds"]))
    if seen!=set(IMPACT_EVENTS):issues.append("IMPACT_LIFECYCLE_COVERAGE_MISSING")
    if targets.get("ready-default")==targets.get("ready-release"):
        issues.append("IMPACT_READY_TARGETS_NOT_DISTINCT")
    return dict(status="HOLD" if issues else "KNOWN_CHANGE_REPLAY_AS_SUPPLIED",
                issues=sorted(set(issues)),route=route,cases=reports,
                provider_authenticated=False,base_authenticated=False,
                target_semantics_verified=False,claim_oracle_executed=False,
                actual_runner_savings="NOT_MEASURED",cutover_authorized=False)


def evaluate(data, local_source=None):
    """Recompute the declared diagnostics; never accept a caller-forged PASS."""
    need(isinstance(data, dict), "root object required")
    keys = {"schema_version", "source_revision", "selected_strategy",
            "selected_scenario_design", "objective", "first_failure",
            "controls", "self_repair", "overlap_graph", "strategy_fit",
            "scenario_manifest", "source_receipt"}
    need(set(data) in (keys, keys | {"impact_preflight"}) and type(data["schema_version"]) is int
         and data["schema_version"] == 1, "readiness schema mismatch")
    sha = bounded(data["source_revision"], "source revision")
    need(len(sha) == 40 and all(c in "0123456789abcdef" for c in sha),
         "full lowercase Git SHA-1 required")
    strategy_id = bounded(data["selected_strategy"], "selected strategy")
    design_id = bounded(data["selected_scenario_design"], "scenario design")
    obj = data["objective"]
    need(isinstance(obj, dict) and set(obj) == {
        "primary", "min_runner_savings_percent",
        "min_critical_path_savings_percent", "max_first_failure_regression_minutes"
    }, "explicit primary objective and economic thresholds required")
    need(obj["primary"] in OBJECTIVES, "unsupported primary objective")
    min_runner = percent(obj["min_runner_savings_percent"], "runner threshold")
    min_critical = percent(obj["min_critical_path_savings_percent"], "critical threshold")
    max_failure = minutes(obj["max_first_failure_regression_minutes"],
                          "maximum first failure regression")
    fail = data["first_failure"]
    need(isinstance(fail, dict) and set(fail) == {
        "baseline_minutes", "candidate_minutes", "evidence"
    }, "first failure observations or estimates required")
    first_before = minutes(fail["baseline_minutes"], "first failure baseline")
    first_after = minutes(fail["candidate_minutes"], "first failure candidate")
    need(first_before > 0 and fail["evidence"] in {"observed", "estimated"},
         "first failure comparison provenance missing")
    controls = data["controls"]
    need(isinstance(controls, dict) and set(controls) == set(CONTROLS),
         "all required qualification preflight controls must be declared")
    need(all(type(value) is bool for value in controls.values()),
         "qualification controls must be actual booleans")
    issues = []
    for name in CONTROLS:
        if not controls[name]:
            issues.append("CONTROL_NOT_EVIDENCED:" + name)

    # Reuse the canonical implementations; supplied summaries are not a PASS.
    pre = ci_self_repair.preflight(data["self_repair"])
    overlap = ci_overlap.audit(data["overlap_graph"])
    fit = ci_strategy_fit.evaluate(data["strategy_fit"])
    scenario = ci_scenario.run(data["scenario_manifest"])

    for label, actual in (("self-repair", pre["revision"]),
                          ("strategy", fit["revision"]),
                          ("scenario", scenario["exact_source_revision"])):
        if actual != sha:
            issues.append("SOURCE_REVISION_MISMATCH:" + label)
    if pre["status"] != "PREFLIGHT_READY":
        issues.append("SELF_REPAIR_NOT_READY")
    for problem in pre["issues"]:
        issues.append("SELF_REPAIR:" + problem)
    if overlap["unresolved"]:
        issues.append("OVERLAP_UNRESOLVED")
    for finding in overlap["findings"]:
        if finding["classification"] in (
            "EXACT_DUPLICATE_CANDIDATE", "PARTIAL_OVERLAP", "UNPROVEN"
        ):
            issues.append("REPEATED_TERMINAL_STILL_ACTIVE:" + finding["pair"])
    entries = data["overlap_graph"]["entrypoints"]
    stages = set()
    for e in entries:
        if e.get("revision") != sha:
            issues.append("OVERLAP_REVISION_NOT_BOUND:" + str(e.get("id")))
        if e.get("active") is not False:
            stages.add(e.get("stage"))
    if not {"candidate", "release"} <= stages:
        issues.append("CANDIDATE_OR_RELEASE_PATH_UNMAPPED")

    if fit["decision"] != "OPTIONS_FOR_EXPERIMENT":
        issues.append("NO_VIABLE_ARCHITECTURE_COMPARISON")
    alt = next((a for a in fit["alternatives"] if a["id"] == strategy_id), None)
    need(alt is not None, "selected strategy is not in canonical comparison")
    # Count assessed strategy families, not submitted IDs.  The input has
    # no authenticated architecture identity: identical declared assessments
    # relabeled across families are ambiguous and cannot establish breadth.
    # Explicit negative controls may justify rejection; unknown inputs cannot.
    assessed = {}
    for item in data["strategy_fit"]["alternatives"]:
        fields = ("detector_parity", "required_status_and_spec_compatible",
                  "stale_and_missing_receipts_refused", "rollback_defined")
        if item["kind"] in {"coarse", "dependency"}:
            fields += ("source_impact_complete", "transitive_dependencies_complete")
        if item["evidence"] == "unknown" or any(item[k] is None for k in fields):
            continue
        signature = tuple(item[k] for k in (
            "job_minutes", "critical_path_minutes", "maintenance_hours",
            "detector_parity", "required_status_and_spec_compatible",
            "stale_and_missing_receipts_refused", "rollback_defined"))
        # Selective-only fields are checked above for completeness, but
        # cannot distinguish a renamed nonselective assessment.
        assessed.setdefault(signature, set()).add(item["kind"])
    families = {next(iter(kinds)) for kinds in assessed.values() if len(kinds) == 1}
    if len(families) < 3 or alt["kind"] not in families:
        issues.append("INSUFFICIENT_ALTERNATIVE_COMPARISON")
    if alt["disposition"] != "CANDIDATE_FOR_VALIDATION":
        issues.append("SELECTED_STRATEGY_UNQUALIFIED")
    for block in alt["blockers"]:
        issues.append("STRATEGY:" + block)
    if data["strategy_fit"]["baseline"]["evidence"] != "observed":
        issues.append("BASELINE_NOT_OBSERVED")
    baseline = data["strategy_fit"]["baseline"]
    base_runner = float(baseline["job_minutes"])
    base_critical = float(baseline["critical_path_minutes"])
    runner_saving = 100 * ((base_runner - alt["job_minutes"]) / base_runner)
    critical_saving = 100 * ((base_critical - alt["critical_path_minutes"]) / base_critical)
    need(math.isfinite(runner_saving) and math.isfinite(critical_saving),
         "nonfinite derived savings percentage")
    if obj["primary"] in {"runner_and_critical_path", "runner_minutes"} and runner_saving < min_runner:
        issues.append("PRIMARY_RUNNER_SAVINGS_BELOW_THRESHOLD")
    if obj["primary"] in {"runner_and_critical_path", "critical_path"} and critical_saving < min_critical:
        issues.append("PRIMARY_CRITICAL_PATH_SAVINGS_BELOW_THRESHOLD")
    if first_after - first_before > max_failure:
        issues.append("FIRST_FAILURE_FEEDBACK_REGRESSION")
    if scenario["status"] != "STRUCTURAL_PASS" or scenario["issues"]:
        issues.append("SCENARIOS_NOT_STRUCTURALLY_QUALIFIED")
    selected = [x for x in scenario["results"] if x["design"] == design_id]
    if not selected or any(not row["matches_expected"] for row in selected):
        issues.append("SCENARIO_DESIGN_NOT_COVERED")
    if not any(row.get("actual_qualifies") is False for row in selected):
        issues.append("ADVERSE_SCENARIO_MISSING")

    # A negative-only suite can match every expected outcome while the
    # candidate never qualifies. Require a clean full ready path and a
    # matched injected failure that actually changes an executed shard.
    cases = {row["id"]: row for row in data["scenario_manifest"]["scenarios"]}
    positives = [row for row in selected if row["actual_qualifies"] is True
                 and cases[row["scenario"]]["event"] == "ready"
                 and cases[row["scenario"]]["route"] == "full"
                 and not cases[row["scenario"]]["forced_outcomes"]
                 and not cases[row["scenario"]]["runtime_api_calls"]]
    if not positives:
        issues.append("POSITIVE_FULL_READY_SCENARIO_MISSING")
    matched = False
    for good in positives:
        original = cases[good["scenario"]]
        for bad in selected:
            negative = cases[bad["scenario"]]
            if bad["actual_qualifies"] is not False or not negative["forced_outcomes"]:
                continue
            if any(original[field] != negative[field] for field in (
                    "source_revision", "event", "route", "changed_paths",
                    "required_obligations", "required_side_effects",
                    "runtime_api_calls", "provider_semantics",
                    "receipt_revision", "status_checks")):
                continue
            # An ignored injection on an unscheduled job or foreign shard
            # is not proof of a working detector.
            for target, outcome in negative["forced_outcomes"].items():
                if outcome not in {"failure", "cancelled"}:
                    continue
                job, sep, shard = target.partition("#")
                before = good["shard_states"].get(job, {})
                after = bad["shard_states"].get(job, {})
                targets = [shard] if sep else before
                if (job in good["scheduled_jobs"] and job in bad["scheduled_jobs"]
                        and any(before.get(k) == "success" and after.get(k) == outcome
                                for k in targets)):
                    matched = True
    if not matched:
        issues.append("MATCHED_EXECUTED_FAILURE_SCENARIO_MISSING")

    # Supplied source receipt from existing static source reconciler. Cannot
    # authenticate Git tree, actual oracle execution, or GitHub semantics.
    source = data["source_receipt"]
    need(isinstance(source, dict), "canonical source receipt required")
    required = ("schema_version", "status", "design", "claimed_source_revision",
                "workflow_files", "jobs", "oracle_checks", "source_git_head_authenticated",
                "compiled_oracle_execution_verified", "automatic_cutover_authorized")
    need(all(k in source for k in required), "incomplete source receipt")
    design = next((d for d in data["scenario_manifest"]["designs"]
                   if d["id"] == design_id), None)
    need(design is not None, "selected normalized design missing")
    impact_report = None
    if "impact_preflight" not in data:
        issues.append("IMPACT_PREFLIGHT_MISSING")
    else:
        impact_report = evaluate_impact(data["impact_preflight"],design,sha)
        issues.extend(impact_report["issues"])
    expected_counts = {"workflow_files": len(design["workflows"]),
                       "jobs": len(design["jobs"]),
                       "oracle_checks": len(design["jobs"])}
    if not (type(source["schema_version"]) is int and source["schema_version"] == 1 and
            source["status"] == "STATIC_SOURCE_RECONCILED" and
            source["design"] == design_id and
            source["claimed_source_revision"] == sha and
            all(type(source[k]) is int and source[k] == count
                for k, count in expected_counts.items())):
        issues.append("SOURCE_OR_ORACLE_RECEIPT_MISMATCH")
    if source.get("normalized_design_sha256") != ci_source_reconcile.design_digest(design):
        issues.append("SOURCE_NORMALIZED_DESIGN_DIGEST_MISMATCH")
    static_only = ("source_git_head_authenticated", "compiled_oracle_execution_verified",
                   "automatic_cutover_authorized", "yaml_effective_semantics_verified",
                   "nested_commands_reconciled", "provider_job_dispatch_verified",
                   "branch_rules_verified", "proves_live_ci_assurance",
                   "proves_runner_savings")
    if any(source.get(k, False) is not False for k in static_only):
        issues.append("FORGED_SOURCE_VERIFICATION_AUTHORITY")

    local_binding_consistent = False
    if local_source is not None:
        need(isinstance(local_source,dict) and
             local_source.get("binding")=="LOCAL_GIT_HEAD_AND_TRACKED_SOURCE_BYTES_MATCHED",
             "invalid local source-bound evidence")
        recomputed=local_source.get("source_receipt")
        need(isinstance(recomputed,dict),"local source receipt unavailable")
        for field in sorted(set(source) | set(recomputed)):
            if (field not in source or field not in recomputed or
                    canonical_digest(source[field]) != canonical_digest(recomputed[field])):
                issues.append("LOCAL_SOURCE_RECEIPT_DRIFT:"+field)
        if local_source.get("local_head")!=sha:
            issues.append("LOCAL_SOURCE_HEAD_DRIFT")
        if any(local_source.get(k, False) is not False for k in (
                "git_remote_ref_authenticated", "compiled_oracle_execution_verified",
                "effective_github_semantics_verified")):
            issues.append("LOCAL_SOURCE_FORGED_AUTHORITY")
        local_binding_consistent = not any(
            issue.startswith(("LOCAL_SOURCE_", "SOURCE_OR_ORACLE_",
                              "SOURCE_NORMALIZED_", "FORGED_SOURCE_"))
            for issue in issues)

    verdict = "HOLD" if issues else "READY_FOR_ONE_QUALIFICATION"
    return {
        "schema_version": 1, "status": verdict, "issues": sorted(set(issues)),
        "source_revision": sha, "selected_strategy": strategy_id,
        "selected_scenario_design": design_id,
        "primary_objective": obj["primary"],
        "known_change_impact_preflight": impact_report,
        "projected_runner_minutes_savings_percent": round(runner_saving, 4),
        "projected_critical_path_savings_percent": round(critical_saving, 4),
        "projected_first_failure_feedback_delta_minutes": round(first_before - first_after, 4),
        "cost_basis": "ANALYST_DECLARED_ESTIMATE_NOT_MEASURED_SAVINGS",
        "source_receipt_basis": ("LOCAL_TRACKED_BYTES_RECOMPUTED_NOT_REMOTE_AUTHENTICATED"
                                  if local_binding_consistent else
                                  "LOCAL_SOURCE_RECEIPT_INCONSISTENT" if local_source is not None else
                                  "SUPPLIED_STATIC_REPORT_NOT_AUTHENTICATED"),
        "local_git_source_binding_verified": local_binding_consistent,
        "remote_git_identity_authenticated": False,
        "source_oracle_runtime_executed_by_bridge": False,
        "diagnostic_results_recomputed_from_declared_inputs": True,
        "ready_only_for_one_bounded_qualification": verdict == "READY_FOR_ONE_QUALIFICATION",
        "owner_authorization_granted": False,
        "protected_branch_rules_verified": False,
        "end_to_end_ci_qualified": False,
        "production_cutover_authorized": False,
        "observed_provider_billing": "NOT_MEASURED",
        "next_action": ("REQUEST_SEPARATE_OWNER_AND_HOST_QUALIFICATION"
                        if verdict == "READY_FOR_ONE_QUALIFICATION"
                        else "RESOLVE_READINESS_HOLDS_BEFORE_EXPENSIVE_CI"),
    }


HANDOFF_SCHEMA = "skillz.ci-guard.readiness-handoff/v1"


def canonical_digest(value):
    """SHA-256 of bounded, sorted, compact, ASCII-escaped Python JSON."""
    raw = json.dumps(value, ensure_ascii=True, sort_keys=True,
                     separators=(",", ":"), allow_nan=False).encode("ascii")
    need(len(raw) <= MAX_BYTES, "handoff input exceeds byte bound")
    return hashlib.sha256(raw).hexdigest()


def evaluate_handoff(data, expected_source_revision, expected_objective_sha256):
    """Private declared-evidence advisory, not an authorization token."""
    result = {
        "schema": HANDOFF_SCHEMA, "status": "HOLD", "reason_codes": [],
        "source_revision": None, "objective_sha256": None, "input_sha256": None,
        "evidence_basis": "CALLER_DECLARED_NOT_AUTHENTICATED",
        "candidate_eligible_for_external_review": False,
        "owner_authorization_granted": False, "policy_authenticated": False,
        "provider_authenticated": False, "execution_authorized": False,
        "merge_authorized": False, "release_authorized": False,
        "publication_authorized": False, "end_to_end_ci_qualified": False,
        "observed_provider_billing": "NOT_MEASURED",
        "next_evidence": ["RESOLVE_HANDOFF_HOLDS"],
    }
    try:
        for value, length in ((expected_source_revision, 40),
                              (expected_objective_sha256, 64)):
            need(isinstance(value, str) and len(value) == length
                 and all(c in "0123456789abcdef" for c in value),
                 "invalid expected binding")
        need(isinstance(data, dict) and isinstance(data.get("objective"), dict),
             "raw readiness and objective required")
        result["input_sha256"] = canonical_digest(data)
        result["objective_sha256"] = canonical_digest(data["objective"])
        if data.get("source_revision") != expected_source_revision:
            result["reason_codes"].append("SOURCE_BINDING_MISMATCH")
        else:
            result["source_revision"] = expected_source_revision
        if result["objective_sha256"] != expected_objective_sha256:
            result["reason_codes"].append("OBJECTIVE_BINDING_MISMATCH")
        if result["reason_codes"]:
            return result
        report = evaluate(data)
        if report["status"] != "READY_FOR_ONE_QUALIFICATION":
            result["reason_codes"].append("CANONICAL_READINESS_HOLD")
            return result
        result["status"] = "ADVISORY"
        result["candidate_eligible_for_external_review"] = True
        result["reason_codes"] = ["DECLARED_PREFLIGHT_RECOMPUTED"]
        result["next_evidence"] = [
            "AUTHENTICATE_SOURCE_AND_EFFECTIVE_POLICY",
            "VERIFY_REAL_ORACLES_AND_NEGATIVE_CONTROLS",
            "OBTAIN_SEPARATE_SCOPED_OWNER_AND_HOST_AUTHORIZATION",
            "COLLECT_EXACT_HEAD_PROVIDER_RECEIPTS",
        ]
    except (ValueError, TypeError, KeyError, OSError, OverflowError,
            RecursionError, AttributeError, IndexError):
        # Never copy private diagnostic strings into the handoff.
        result["reason_codes"] = ["INVALID_OR_UNSUPPORTED_READINESS_INPUT"]
    return result


# Fixed full-transfer profile, not an agent-selectable checklist.
COMPLETION_REQUIREMENTS = {
    "accounting": ("FR-1","FR-2","FR-3","FR-4","FR-5","FR-16"),
    "accounting-correction": ("FR-6",),
    "allocation-correction": ("FR-6",),
    "economics": ("FR-7","FR-8","FR-9"),
    "batching": ("FR-10","FR-11","FR-12"),
    "health": ("FR-13","FR-15"),
    "native": ("FR-14",),
    "elapsed": ("FR-17",),
    "scopes": ("FR-18",),
    "readiness": ("P0-known-change",),
    "outcome": ("P0-closure",),
}
COMPLETION_ACCEPTANCE = {
    "accounting": (1,2,3,4,5,6,13,15,16,17,21),
    "accounting-correction": (), "allocation-correction": (),
    "economics": (7,8), "batching": (9,14),
    "health": (10,12), "native": (11,), "elapsed": (18,19,20),
    "scopes": (22,23), "readiness": (), "outcome": (),
}
COMPLETION_ORDER = tuple(COMPLETION_REQUIREMENTS)


def completion_digest(value):
    return ci_cost_model.receipt_digest(value)


def completion_pin(value):
    need(isinstance(value,str) and len(value)==64 and
         all(c in "0123456789abcdef" for c in value),"completion: SHA-256 required")
    return value


def completion_control(name, raw, frozen_pin=None):
    """Only canonical read-only evaluators; never execute arbitrary commands."""
    if name=="accounting":
        impact_fields(raw,"observations lanes")
        need(raw["observations"]["pricing"] is not None,"completion: priced accounting required")
        return ci_cost_model.evaluate(raw["observations"],raw["lanes"]), "ACCOUNTED_AS_SUPPLIED"
    if name=="accounting-correction":
        return ci_cost_model.accounting_corrections(raw,completion_pin(frozen_pin)), "ACCOUNTING_RESTATEMENT_AS_SUPPLIED"
    if name=="allocation-correction":
        return ci_cost_model.correction_ledger(raw,completion_pin(frozen_pin)), "CORRECTION_RECONCILED_AS_SUPPLIED"
    if name=="economics":
        return ci_cost_model.economic_scenarios(raw), "DATED_EQUAL_DURATION_ECONOMICS_AS_SUPPLIED"
    if name=="batching":
        return ci_matched_strategy.governed_batching(raw), "GOVERNED_MATCHED_BATCHING_AS_SUPPLIED"
    if name=="health":
        return ci_scenario.lane_health(raw), "LANE_HEALTH_RECONCILED_AS_SUPPLIED"
    if name=="native":
        impact_fields(raw,"partition inventory resources")
        p=raw["partition"]
        reports={"partition":ci_scenario.native_partition(p),
                 "inventory":ci_scenario.native_inventory(p,raw["inventory"]),
                 "resources":ci_scenario.native_resources(p,raw["resources"])}
        ok=all(reports[k]["status"]==v for k,v in (
            ("partition","NATIVE_RECEIPTS_RECONCILED_AS_SUPPLIED"),
            ("inventory","NATIVE_INVENTORY_RECONCILED_AS_SUPPLIED"),
            ("resources","NATIVE_RESOURCE_RESERVATIONS_RECONCILED_AS_SUPPLIED")))
        return dict(status="NATIVE_COMPONENTS_RECONCILED_AS_SUPPLIED" if ok else "HOLD",
                    reports=reports), "NATIVE_COMPONENTS_RECONCILED_AS_SUPPLIED"
    if name=="elapsed":
        return ci_matched_strategy.elapsed_invalidation(raw), "MODELED_MATCHED_ELAPSED_INVALIDATION"
    if name=="scopes":
        need(raw["baseline_scope"]==raw["candidate_scope"]=="full-lifecycle",
             "completion: full-lifecycle comparison required")
        return ci_cost_model.compare_temporal_scopes(raw), "MATCHED_SCOPE_DELTA_AS_SUPPLIED"
    if name=="readiness":
        return evaluate(raw), "READY_FOR_ONE_QUALIFICATION"
    if name=="outcome":
        report=ci_results_proof.report(raw)
        ok=(report["comparison_eligibility"]["status"]=="STRICT_AS_SUPPLIED" and
            report["assurance_parity"]["verdict"]=="QUALIFIED" and
            report["assurance_parity"]["optimization_closure"]=="RESOLVED_AS_SUPPLIED" and
            report["decision"]["indicated_effect"]=="IMPROVEMENT_AS_SUPPLIED")
        return dict(status="OUTCOME_RECONCILED_AS_SUPPLIED" if ok else "HOLD", report=report), "OUTCOME_RECONCILED_AS_SUPPLIED"
    raise Hold("completion: unknown control")


def outcome_graph(outcome):
    """Canonical independent expected DAG roster, without timing or billing."""
    return sorted([dict(role=role,run_id=pair[role]["run_id"],attempt=pair[role]["attempt"],
                        head=pair[role]["head"],
                        jobs=sorted([dict(lane=j["name"],needs=sorted(j["needs"]))
                                     for j in pair[role]["jobs"]],key=lambda j:j["lane"]))
                   for pair in outcome["pairs"] for role in ("baseline","optimized")],
                  key=lambda x:(x["role"],x["run_id"],x["attempt"]))


def completion(data, contract):
    """Recompute full transfer profile; externally pinned declarations remain advisory."""
    impact_fields(contract,"schema_version profile source_revision objective_sha256 provider repository known_obligations outcome_graph_sha256 controls")
    need(type(contract["schema_version"]) is int and contract["schema_version"]==1 and
         contract["profile"]=="full-empirical-transfer","completion: unsupported profile")
    sha=impact_sha(contract["source_revision"])
    objective=completion_pin(contract["objective_sha256"])
    provider=bounded(contract["provider"],"provider")
    repo=bounded(contract["repository"],"repository")
    known=impact_ids(contract["known_obligations"],"known optimization roster",True)
    graph_pin=completion_pin(contract["outcome_graph_sha256"])
    impact_fields(data,"schema_version controls")
    need(type(data["schema_version"]) is int and data["schema_version"]==1,"completion: invalid input schema")
    specs=contract["controls"];raws=data["controls"]
    need(isinstance(specs,dict) and set(specs)==set(COMPLETION_ORDER),
         "completion: independent control contract incomplete")
    need(isinstance(raws,dict) and not set(raws)-set(COMPLETION_ORDER),"completion: unexpected control")
    rows=[];issues=[];reports={}
    for name in COMPLETION_ORDER:
        spec=specs[name]
        impact_fields(spec,"input_sha256 report_sha256 frozen_sha256")
        completion_pin(spec["input_sha256"]);completion_pin(spec["report_sha256"])
        if name in ("accounting-correction","allocation-correction"):
            completion_pin(spec["frozen_sha256"])
        else:
            need(spec["frozen_sha256"] is None,"completion: unexpected frozen pin")
        row=dict(control=name,requirements=list(COMPLETION_REQUIREMENTS[name]),
                 acceptance_scenario_refs=["AS-"+str(x) for x in COMPLETION_ACCEPTANCE[name]],
                 status="HOLD",reason=None)
        rows.append(row)
        if name not in raws:
            row["reason"]="MISSING_RAW_INPUT"
        elif completion_digest(raws[name])!=spec["input_sha256"]:
            row["reason"]="INPUT_DIGEST_MISMATCH"
        else:
            try:
                report,expected=completion_control(name,raws[name],spec["frozen_sha256"])
                reports[name]=report
                if report.get("status")!=expected:
                    row["reason"]="CANONICAL_CONTROL_HOLD"
                elif completion_digest(report)!=spec["report_sha256"]:
                    row["reason"]="REPORT_DIGEST_MISMATCH"
                else:
                    row["status"]="RECOMPUTED_AS_SUPPLIED"
            except (ValueError,TypeError,KeyError,OSError,OverflowError,RecursionError,
                    AttributeError,IndexError,ci_scenario.Invalid,ci_results_proof.strict.EvidenceError):
                row["reason"]="INVALID_OR_UNSUPPORTED_CONTROL_INPUT"
        if row["reason"]:issues.append(name+":"+row["reason"])
    # Cross-control reconciliation. A collection of green unrelated inputs
    # is not one evidence chain. Historical corrections are deliberately
    # separate frozen replays, not a requirement that the current data err.
    if not issues:
        account=raws["accounting"];economics=raws["economics"]
        scopes=raws["scopes"];candidate=scopes["candidate"]
        native=raws["native"]["partition"];health=raws["health"]
        readiness=raws["readiness"];outcome=raws["outcome"]
        def match(ok,code):
            if not ok:issues.append(code)
        match(readiness["source_revision"]==sha and canonical_digest(readiness["objective"])==objective,
              "OBJECTIVE_OR_SOURCE_DRIFT")
        match(all(raws[k]["matched"]["revision"]==sha for k in ("batching","elapsed")) and
              native["source_revision"]==sha,"CANDIDATE_REVISION_DRIFT")
        match(completion_digest(raws["batching"]["matched"]["scenarios"])==
              completion_digest(raws["elapsed"]["matched"]["scenarios"]),"MATCHED_SCENARIO_DRIFT")
        def direct(raw):
            return next(x for x in raw["matched"]["strategies"] if x["kind"]=="direct")
        match(completion_digest(direct(raws["batching"]))==completion_digest(direct(raws["elapsed"])),
              "DIRECT_COMPARATOR_DRIFT")
        for label,obs,lanes in (
            ("economics",economics["observations"],economics["lanes"]),
            ("scope-candidate",candidate["observations"],candidate["lanes"])):
            match(completion_digest(dict(observations=obs,lanes=lanes))==completion_digest(account),
                  "ACCOUNTING_INPUT_DRIFT:"+label)
        for report in (reports["accounting"],reports["accounting-correction"]["frozen_report"],
                       reports["accounting-correction"]["corrected_report"],
                       raws["allocation-correction"]["frozen"]["observations"],
                       raws["allocation-correction"]["corrected"]["observations"]):
            match((report["provider"],report["repository"])==(provider,repo),"REPOSITORY_SCOPE_DRIFT")
        match(sha in {x["final_head"] for x in candidate["attribution"]["prs"]},
              "CANDIDATE_HEAD_NOT_IN_SCOPE")
        executions=[]
        ci_cost_model.evaluate(account["observations"],account["lanes"],execution_rows=executions)
        origins={(x["lane"],x["run_id"],x["attempt"],x["job_id"],x["head"],x["conclusion"]) for x in executions}
        health_rows={(x["lane"],x["run_id"],x["attempt"],x["job_id"],x["source_revision"],x["outcome"])
                     for x in health["observations"]}
        match(health_rows<=origins,"HEALTH_ORIGIN_NOT_IN_ACCOUNTING")
        match(completion_digest(outcome_graph(outcome))==graph_pin,"OUTCOME_DEPENDENCY_GRAPH_DRIFT")
        for x in native["receipts"]:
            identity=(x["run_id"],x["attempt"],x["job_id"],sha,"success")
            match((x["lane"],*identity) in origins,"NATIVE_ORIGIN_NOT_IN_ACCOUNTING")
            match((x["lane"],*identity) in health_rows,"NATIVE_HEALTH_NOT_IN_SCOPE")
        match(set(x["id"] for x in outcome["assurance"]["known_optimization_obligations"])==known,
              "KNOWN_OPTIMIZATION_ROSTER_DRIFT")
        for role,bundle in (("baseline",scopes["baseline"]),("optimized",candidate)):
            heads={x["run_id"]:x["head"] for x in bundle["observations"]["inventory"]}
            for pair in outcome["pairs"]:
                run=pair[role]
                # Results proof accepts textual run IDs; require exact
                # canonical positive integer identity for this join.
                rawid=run["run_id"]
                ok=isinstance(rawid,str) and rawid.isascii() and rawid.isdecimal() and len(rawid)<=16
                linked=ok and str(int(rawid))==rawid and heads.get(int(rawid))==run["head"]
                match(linked,"OUTCOME_RUN_OUTSIDE_SCOPE:"+role)
                if not linked:continue
                obs=bundle["observations"]
                bindings=ci_cost_model.lane_bindings(obs,bundle["lanes"])
                actual=set()
                for envelope in obs["attempts"]:
                    if envelope["run_id"]!=int(rawid) or envelope["attempt"]!=run["attempt"]:continue
                    for page in envelope["pages"]:
                        for j in page["jobs"]:
                            if j["runner_id"] and j["conclusion"]=="success":
                                lane=bindings[(int(rawid),run["attempt"],j["id"])][1]
                                actual.add((lane,ci_cost_model.instant(j["started_at"]),
                                            ci_cost_model.instant(j["completed_at"])))
                declared={(j["name"],ci_cost_model.instant(j["started_at"]),
                           ci_cost_model.instant(j["completed_at"])) for j in run["jobs"]}
                match(bool(actual) and actual==declared,"OUTCOME_JOB_WINDOW_DRIFT:"+role)
        obj=readiness["objective"];scope_report=reports["scopes"]
        before=scope_report["baseline_allocated_micros"]
        delta=scope_report["baseline_minus_candidate_micros"]
        if obj["primary"] in ("runner_and_critical_path","runner_minutes"):
            match(before>0 and delta>0 and 100*delta>=before*obj["min_runner_savings_percent"],
                  "FULL_LIFECYCLE_RUNNER_THRESHOLD_NOT_MET")
        metrics=reports["outcome"]["report"]["metrics"]
        critical=metrics["summaries"]["critical_path_seconds"]["saved_percent"]
        if obj["primary"] in ("runner_and_critical_path","critical_path"):
            match(critical is not None and critical>0 and critical>=obj["min_critical_path_savings_percent"],
                  "CRITICAL_PATH_THRESHOLD_NOT_MET")
        feedback=metrics["first_failure_feedback"]
        match(isinstance(feedback,dict) and feedback["optimized_seconds"]-feedback["baseline_seconds"]<=
              60*obj["max_first_failure_regression_minutes"],"FIRST_FAILURE_THRESHOLD_NOT_ESTABLISHED")
    # Even perfect supplied evidence cannot establish actual provider custody.
    holds=sorted(set(issues))
    return dict(schema_version=1,status="HOLD" if holds else "DECLARED_COMPLETION_EVIDENCE_RECONCILED",
                source_revision=sha,objective_sha256=objective,controls=rows,issues=holds,
                requirements_recomputed=sorted({r for row in rows if row["status"]=="RECOMPUTED_AS_SUPPLIED"
                                                 for r in row["requirements"]}),
                next_control=next((row["control"] for row in rows if row["status"]=="HOLD"),
                                  "CROSS_CONTROL_RECONCILIATION" if holds else "INDEPENDENT_HOST_AND_OWNER_REVIEW"),
                acceptance_scenarios_executed_by_bridge=False,
                actual_completion_established=False,provider_authenticated=False,
                owner_authorization_granted=False,qualification_authorized=False,
                release_authorized=False,publication_authorized=False,
                outstanding_external_gates=["AUTHENTICATE_ACQUISITION_AND_EXACT_TREE",
                    "EXECUTE_REAL_ACCEPT_AND_REFUSE_ORACLES","VERIFY_EFFECTIVE_PROVIDER_RULES_AND_LIFECYCLE",
                    "RECONCILE_ACTUAL_OUTCOMES_AND_OWNER_THRESHOLDS","OBTAIN_INDEPENDENT_ACCEPTANCE"])


def unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        need(key not in result, "duplicate JSON key")
        result[key] = value
    return result


def load(path):
    target = Path(path).absolute()
    need(target.is_file() and target.stat().st_size <= MAX_BYTES and
         not any(x.is_symlink() for x in (target, *target.parents)),
         "missing, oversized or symlinked input")
    with target.open(encoding="utf-8") as handle:
        return json.load(handle, object_pairs_hook=unique_pairs,
                         parse_constant=lambda _: (_ for _ in ()).throw(Hold("nonfinite JSON")))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True)
    parser.add_argument("--require-ready", action="store_true")
    parser.add_argument("--completion-contract")
    parser.add_argument("--completion-contract-sha256")
    parser.add_argument("--completion-input-sha256")
    parser.add_argument("--handoff", action="store_true", help="Private advisory integration record")
    parser.add_argument("--expected-source-revision")
    parser.add_argument("--expected-objective-sha256")
    parser.add_argument("--source-root",
                        help="Opt-in exact local Git worktree root; read-only source binding")
    parser.add_argument("--impact-root", help="Opt-in exact local probe diff recomputation")
    parser.add_argument("--source-map",
                        help="Existing CI Guard static source map for the selected design")
    parser.add_argument("--require-source-bound", action="store_true",
                        help="Exit nonzero unless local Git HEAD and all mapped source bytes match")
    args = parser.parse_args(argv)
    try:
        if args.completion_contract:
            need(not (args.source_root or args.source_map or args.require_source_bound or
                      args.impact_root or args.handoff or args.require_ready or
                      args.expected_source_revision or args.expected_objective_sha256),
                 "completion: separate pinned composition mode")
            contract=ci_cost_model.read_bound_json(args.completion_contract,args.completion_contract_sha256)
            data=ci_cost_model.read_bound_json(args.input,args.completion_input_sha256)
            report=completion(data,contract)
            print(json.dumps(dict(report,contract_sha256=args.completion_contract_sha256,
                input_sha256=args.completion_input_sha256),indent=2,sort_keys=True,allow_nan=False))
            return 3 if report["status"]=="HOLD" else 0
        need(not (args.completion_contract_sha256 or args.completion_input_sha256),
             "completion: contract path required")
        need(bool(args.source_root)==bool(args.source_map),
             "source root and map must be provided together")
        data=load(args.input)
        if args.handoff:
            need(not (args.source_root or args.source_map or args.require_source_bound or args.impact_root),
                 "handoff is declared-only; use separate source-bound preflight")
            report = evaluate_handoff(data, args.expected_source_revision,
                                      args.expected_objective_sha256)
            print(json.dumps(report, indent=2, sort_keys=True, allow_nan=False))
            return 3 if report["status"] == "HOLD" else 0
        need(args.expected_source_revision is None and args.expected_objective_sha256 is None,
             "expected bindings require --handoff")
        bound=(verify_local_source(args.source_root,data["scenario_manifest"],
               ci_source_reconcile.load_json(args.source_map))
               if args.source_root else None)
        if args.impact_root:
            read_exact_change(args.impact_root,data["impact_preflight"]["change"])
        report = evaluate(data, local_source=bound)
        report["local_impact_diff_recomputed"]=bool(args.impact_root)
        if args.require_source_bound and bound is None:
            report["status"]="HOLD"
            report["issues"]=sorted(set(report["issues"]+
                                        ["LOCAL_SOURCE_NOT_RECOMPUTED"]))
            report["ready_only_for_one_bounded_qualification"]=False
            report["next_action"]="RECOMPUTE_LOCAL_SOURCE_EVIDENCE"
        print(json.dumps(report, indent=2, sort_keys=True, allow_nan=False))
        needs_qualification=args.require_ready or args.require_source_bound
        return (3 if needs_qualification and
                report["status"]!="READY_FOR_ONE_QUALIFICATION" else 0)
    except (Hold, ValueError, TypeError, OSError, KeyError, OverflowError, RecursionError,
            AttributeError, IndexError, ci_scenario.Invalid, ci_results_proof.strict.EvidenceError,
            subprocess.TimeoutExpired) as err:
        print("CI_READINESS_HOLD: " + str(err), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
