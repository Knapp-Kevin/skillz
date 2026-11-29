#!/usr/bin/env python3
"""Reconcile one normalized CI Guard scenario against GitHub run/job receipts.

Default: offline, supplied JSON, NEVER an authenticated provider claim.
Opt-in --live: read-only GitHub REST run and per-attempt jobs via fixed
api.github.com HTTPS endpoints; never execute repository code or mutate CI.
Even direct API observations cannot authenticate branch protection, downstream
dispatch causality, side effects, provider billing, or release assurance.
Python 3.9+ standard library.
"""
from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import ssl
import sys
import urllib.error
import urllib.request

MAX_BYTES = 1024 * 1024
REPO = re.compile(r"^[A-Za-z0-9_.-]{1,100}/[A-Za-z0-9_.-]{1,100}$")
SHA = re.compile(r"^[0-9a-f]{40}$|^[0-9a-f]{64}$")
FILE = re.compile(r"^\.github/workflows/[A-Za-z0-9_.-]+\.ya?ml$")
CONCLUSIONS = {"success", "failure", "skipped", "cancelled"}
MAX_JOBS_PER_RUN = 200


class Hold(ValueError):
    pass


class TransientRead(Hold):
    """Only transient transport/provider errors permit a whole-read restart."""
    pass


def require(ok, explanation):
    if not ok:
        raise Hold(explanation)


def shape(obj, required, optional=(), label="object"):
    require(isinstance(obj, dict), label + ": expected object")
    require(set(required) <= set(obj), label + ": missing fields")
    require(not set(obj) - set(required) - set(optional),
            label + ": unexpected fields")


def identity(x, label):
    require(isinstance(x, str) and len(x) <= 120 and bool(x),
            label + ": invalid identifier")
    return x


def integer(x, label):
    require(type(x) is int and 1 <= x <= 2**53,
            label + ": invalid positive integer")
    return x


def parse_mapping(d):
    shape(d, ("schema_version", "repository", "source_revision", "scenario_id",
              "design_id", "expected_event", "workflow_runs"), label="mapping")
    require(d["schema_version"] == 1 and type(d["schema_version"]) is int,
            "unsupported mapping schema")
    require(isinstance(d["repository"], str) and REPO.fullmatch(d["repository"])
            and all(part not in {".", ".."} and not part.startswith("-")
                    for part in d["repository"].split("/")),
            "repository must be safe owner/name path components")
    require(isinstance(d["source_revision"], str) and SHA.fullmatch(d["source_revision"]),
            "source must be exact full lowercase commit SHA")
    identity(d["scenario_id"], "scenario");identity(d["design_id"], "design")
    require(d["expected_event"] in {"pull_request", "push", "release",
                                   "workflow_dispatch", "repository_dispatch",
                                   "workflow_call"}, "unsupported provider event")
    runs=d["workflow_runs"]
    require(isinstance(runs, list) and 1 <= len(runs) <= 24,
            "bounded nonempty workflow run mapping required")
    seen_jobs=set(); seen_runs=set(); seen_workflows=set()
    for w in runs:
        shape(w, ("workflow", "workflow_file", "run_id", "attempt", "jobs"),
              label="workflow mapping")
        key=identity(w["workflow"], "workflow")
        require(key not in seen_workflows,"duplicate workflow mapping")
        seen_workflows.add(key)
        require(isinstance(w["workflow_file"],str) and FILE.fullmatch(w["workflow_file"]),
                "workflow file must be .github/workflows/*.yml or *.yaml")
        pair=(integer(w["run_id"], "run id"),integer(w["attempt"], "attempt"))
        require(pair not in seen_runs,"duplicate run/attempt mapping")
        seen_runs.add(pair)
        jobs=w["jobs"]
        require(isinstance(jobs,dict) and jobs and len(jobs) <= 128,
                "workflow jobs mapping required")
        host_names=set()
        for sim_id,display_name in jobs.items():
            identity(sim_id,"simulated job")
            identity(display_name,"provider displayed job")
            require(sim_id not in seen_jobs,"duplicate simulated job mapping")
            seen_jobs.add(sim_id)
            require(display_name not in host_names,"duplicate provider job mapping")
            host_names.add(display_name)
    return d


def selected_result(sim, mapping):
    shape(sim, ("schema_version", "status", "exact_source_revision", "results"),
          ("issues", "real_provider_semantics_authenticated", "host_execution_proven",
           "event_chains_provider_authenticated", "observed_runner_savings",
           "observed_critical_path_delta","automatic_best_design_selected"),
          "simulator summary")
    require(sim["schema_version"] == 3 and sim["status"] == "STRUCTURAL_PASS",
            "simulator must be an exact-source STRUCTURAL_PASS v3")
    require(sim["exact_source_revision"] == mapping["source_revision"],
            "simulation source revision mismatches mapping")
    require(sim.get("host_execution_proven") is False and
            sim.get("real_provider_semantics_authenticated") is False,
            "reject untrusted simulator self-authentication")
    require(isinstance(sim["results"],list) and sim["results"],
            "simulator results unavailable")
    matched=[x for x in sim["results"] if isinstance(x,dict) and
             x.get("design")==mapping["design_id"] and
             x.get("scenario")==mapping["scenario_id"]]
    require(len(matched)==1,"scenario/design identity absent or ambiguous")
    x=matched[0]
    require(x.get("matches_expected") is True,
            "scenario does not match source-qualified expectation")
    require(isinstance(x.get("statuses"),dict) and
            isinstance(x.get("scheduled_jobs"),list) and
            isinstance(x.get("activated_workflows"),list),
            "source simulation job graph missing")
    require(set(x["scheduled_jobs"]) <= set(x["statuses"]),
            "scheduled job status absent")
    return x


def observe_live(mapping, token=None, getter=None):
    """Read one exact GitHub run attempt and its COMPLETE bounded job listing.

    The documented attempt-jobs response exposes total_count. Treat missing,
    changing, oversized, repeated or short pages as incomplete, NOT success.
    Inject a fake GET callback for offline tests; never dispatch CI.
    """
    parse_mapping(mapping)
    if getter is None:
        getter=_github_get
    collected=[]
    for w in mapping["workflow_runs"]:
        rid=w["run_id"]; attempt=w["attempt"]
        prefix="https://api.github.com/repos/"+mapping["repository"]+"/actions/runs/"+str(rid)
        run=getter(prefix+"/attempts/"+str(attempt),token)
        require(isinstance(run,dict), "GitHub attempt response malformed")
        require(run.get("id")==rid and run.get("run_attempt")==attempt,
                "HOST_RUN_ID_OR_ATTEMPT_MISMATCH")
        require(run.get("head_sha")==mapping["source_revision"],
                "HOST_SOURCE_REVISION_MISMATCH")
        require(run.get("event")==mapping["expected_event"],
                "HOST_EVENT_MISMATCH")
        path=run.get("path")
        require(isinstance(path,str) and
                path.split("@",1)[0]==w["workflow_file"],
                "HOST_WORKFLOW_PATH_MISMATCH")
        require(run.get("status")=="completed" and
                run.get("conclusion") in CONCLUSIONS,
                "HOST_RUN_NOT_COMPLETED_OR_CONCLUSION_UNKNOWN")

        # A failed page invalidates the entire listing; restart at page 1.
        # Smaller pages can recover size-dependent gateway failures.
        for per_page in (100, 50, 25):
            try:
                jobs=_read_job_pages(prefix, rid, attempt, mapping, token, getter, per_page)
                break
            except TransientRead:
                if per_page==25:
                    raise Hold("provider job read exhausted bounded whole-list retries")
        collected.append({"run":run,"jobs":jobs,"attempt":attempt})
    return {"schema_version":1, "repository":mapping["repository"],
            "workflow_runs":collected}


def _read_job_pages(prefix, rid, attempt, mapping, token, getter, per_page):
    jobs=[]; count=None; ids=set()
    for page in range(1, (MAX_JOBS_PER_RUN + per_page - 1)//per_page + 1):
        url=prefix+"/attempts/"+str(attempt)+"/jobs?per_page="+str(per_page)+"&page="+str(page)
        payload=getter(url,token)
        require(isinstance(payload,dict) and
                isinstance(payload.get("jobs"),list),
                "GitHub jobs response malformed")
        total=payload.get("total_count")
        require(type(total) is int and 0 <= total <= MAX_JOBS_PER_RUN,
                "missing/invalid/too many jobs in provider total_count")
        require(count is None or total==count,
                "provider job total_count changed between pages")
        count=total
        batch=payload["jobs"]
        require(len(batch) <= per_page and len(jobs)+len(batch)<=count,
                "provider job page exceeds declared total_count")
        for job in batch:
            require(isinstance(job,dict) and
                    type(job.get("id")) is int and job["id"]>0,
                    "invalid provider job row")
            require(job["id"] not in ids,
                    "duplicate provider job ID across pages")
            ids.add(job["id"])
            if job.get("run_id") is not None:
                require(job["run_id"]==rid, "job attached to other run")
            if job.get("head_sha") is not None:
                require(job["head_sha"]==mapping["source_revision"],
                        "HOST_JOB_SOURCE_REVISION_MISMATCH")
            # A previously successful carried row may report its earlier
            # attempt. Do not require job attempt == selected run attempt.
            if job.get("run_attempt") is not None:
                require(type(job["run_attempt"]) is int and
                        1 <= job["run_attempt"] <= attempt,
                        "job attached to a future/invalid attempt")
        jobs.extend(batch)
        if len(jobs)==count:
            break
        require(len(batch)==per_page,
                "incomplete provider pagination despite short job page")
    else:
        raise Hold("job pagination exceeds supported bounded read")
    require(len(jobs)==count,"incomplete provider job pagination")
    return jobs


def _github_get(url,token):
    require(url.startswith("https://api.github.com/repos/") and
            "@" not in url and "#" not in url,
            "only supported GitHub API URLs allowed")
    headers={"Accept":"application/vnd.github+json",
             "User-Agent":"ci-guard-host-reconcile/1.0",
             "X-GitHub-Api-Version":"2022-11-28"}
    if token: headers["Authorization"]="Bearer "+token
    req=urllib.request.Request(url,headers=headers,method="GET")
    # No credential leakage on redirect to another host.
    opener=urllib.request.build_opener(_NoRedirect,
        urllib.request.HTTPSHandler(context=ssl.create_default_context()))
    try:
        with opener.open(req,timeout=12) as response:
            require(response.geturl()==url, "API redirect refused")
            size=response.headers.get("Content-Length")
            if size is not None: require(int(size) <= MAX_BYTES,"oversized API response")
            raw=response.read(MAX_BYTES+1)
    except urllib.error.HTTPError as exc:
        if exc.code in (502,503,504):
            raise TransientRead("transient provider gateway failure") from exc
        raise Hold("GitHub API read failed; verify actions:read permission and run ID") from exc
    except (urllib.error.URLError, TimeoutError, ConnectionError) as exc:
        raise TransientRead("transient provider transport failure") from exc
    require(len(raw) <= MAX_BYTES,"oversized API response")
    try:
        return json.loads(raw.decode("utf-8"),object_pairs_hook=no_duplicate_keys,
                          parse_constant=lambda _: (_ for _ in ()).throw(Hold("non-finite JSON")))
    except (ValueError,UnicodeError) as exc:
        raise Hold("invalid API JSON") from exc


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):
        raise Hold("GitHub API redirect refused")


def no_duplicate_keys(pairs):
    out={}
    for key,value in pairs:
        require(key not in out,"duplicate JSON key")
        out[key]=value
    return out


def time_value(text):
    require(isinstance(text,str) and text, "missing observed timestamp")
    try:
        dt=datetime.datetime.fromisoformat(text.replace("Z","+00:00"))
    except ValueError as exc:
        raise Hold("invalid job timestamp") from exc
    require(dt.utcoffset() is not None,"timestamp must specify timezone")
    return dt


def reconcile(sim,mapping,observed,live=False):
    parse_mapping(mapping)
    source=selected_result(sim,mapping)
    shape(observed, ("schema_version", "repository", "workflow_runs"),
          label="observations")
    require(type(observed["schema_version"]) is int and observed["schema_version"]==1,
            "unsupported observations schema")
    require(observed["repository"]==mapping["repository"],
            "receipt repository mismatch")
    rows=observed["workflow_runs"]
    require(isinstance(rows,list) and len(rows)==len(mapping["workflow_runs"]),
            "missing or extra provider workflow runs")
    scheduled=set(source["scheduled_jobs"])
    expected=set(source["statuses"])
    mapped={jid for w in mapping["workflow_runs"] for jid in w["jobs"]}
    require(mapped==scheduled,"every scheduled normalized job must map exactly once")
    issues=[];bound=[]
    seen_host_jobs=set();all_observed=set()
    if set(source["activated_workflows"]) != {w["workflow"] for w in mapping["workflow_runs"]}:
        issues.append("ACTIVATED_WORKFLOW_COVERAGE_UNKNOWN")
    observed_by_key={}
    for row in rows:
        require(isinstance(row,dict) and set(row)=={"run","jobs","attempt"},
                "invalid observed run envelope")
        run=row["run"]
        require(isinstance(run,dict),"invalid provider run")
        require(isinstance(row["jobs"],list),"missing provider jobs")
        pair=(run.get("id"),row["attempt"])
        require(pair not in observed_by_key,"duplicate provider receipt")
        observed_by_key[pair]=row
    intervals=[]
    for w in mapping["workflow_runs"]:
        key=(w["run_id"],w["attempt"])
        rec=observed_by_key.get(key)
        require(rec is not None,"expected run/attempt absent")
        run=rec["run"]
        require(run.get("head_sha")==mapping["source_revision"],
                "HOST_SOURCE_REVISION_MISMATCH")
        require(run.get("event")==mapping["expected_event"],
                "HOST_EVENT_MISMATCH")
        require(run.get("status")=="completed" and
                run.get("run_attempt") == w["attempt"],
                "HOST_RUN_NOT_COMPLETED_OR_ATTEMPT_STALE")
        runpath=run.get("path")
        require(isinstance(runpath,str) and runpath.split("@",1)[0]==w["workflow_file"],
                "HOST_WORKFLOW_PATH_MISMATCH")
        require(run.get("id")==w["run_id"],"HOST_RUN_ID_MISMATCH")
        hostjobs=rec["jobs"]
        expected_states=[source["statuses"][name] for name in w["jobs"]]
        run_conclusion=run.get("conclusion")
        if run_conclusion not in CONCLUSIONS:
            issues.append("HOST_WORKFLOW_INCOMPLETE_OR_UNSUPPORTED:"+w["workflow"])
        elif all(x=="success" for x in expected_states) and run_conclusion!="success":
            issues.append("HOST_WORKFLOW_OUTCOME_DRIFT:"+w["workflow"])
        elif any(x in {"failure","cancelled"} for x in expected_states) and run_conclusion=="success":
            issues.append("HOST_WORKFLOW_FALSE_GREEN:"+w["workflow"])
        require(len(hostjobs) <= MAX_JOBS_PER_RUN,"unbounded host jobs")
        names={}
        for job in hostjobs:
            require(isinstance(job,dict) and type(job.get("id")) is int and job["id"]>0,
                    "invalid provider job identity")
            job_id=job["id"]
            require(job_id not in seen_host_jobs,"duplicate global provider job receipt")
            seen_host_jobs.add(job_id)
            name=identity(job.get("name"),"provider job name")
            require(name not in names,"duplicated provider display name")
            names[name]=job
            if job.get("run_id") is not None:
                require(job["run_id"]==w["run_id"],"job attached to other run")
            if job.get("head_sha") is not None:
                require(job["head_sha"]==mapping["source_revision"],
                        "HOST_JOB_SOURCE_REVISION_MISMATCH")
            if job.get("run_attempt") is not None:
                require(type(job["run_attempt"]) is int and
                        1 <= job["run_attempt"] <= w["attempt"],
                        "job attached to future/invalid attempt")
        permitted=set(w["jobs"].values())
        if set(names)!=permitted:
            issues.append("UNMAPPED_OR_MISSING_HOST_JOBS:"+w["workflow"])
        for sim_id,display in w["jobs"].items():
            got=names.get(display)
            if got is None:
                issues.append("MISSING_HOST_JOB:"+sim_id);continue
            state=got.get("conclusion")
            if got.get("status")!="completed" or state not in CONCLUSIONS:
                issues.append("HOST_JOB_INCOMPLETE_OR_UNSUPPORTED:"+sim_id);continue
            expected_state=source["statuses"][sim_id]
            if state!=expected_state:
                issues.append("HOST_JOB_OUTCOME_DRIFT:"+sim_id)
            start,finish=got.get("started_at"),got.get("completed_at")
            if state!="skipped":
                if not start or not finish:
                    issues.append("HOST_JOB_TIMESTAMPS_MISSING:"+sim_id)
                else:
                    began,ended=time_value(start),time_value(finish)
                    require(ended>=began,"negative observed host duration")
                    intervals.append((began,ended,sim_id))
            all_observed.add(sim_id)
            bound.append({"sim_job":sim_id,"provider_job_id":got["id"],
                          "provider_name":display,"simulated_state":expected_state,
                          "observed_state":state,"run_id":w["run_id"],
                          "attempt":w["attempt"]})
    if all_observed!=scheduled:
        issues.append("INCOMPLETE_JOB_COVERAGE")
    # Exactly one bounded run per declared workflow cannot establish absence
    # of concurrent legacy/duplicate workflows or causal dispatch lineage.
    issues=sorted(set(issues))
    observed_time=round(sum((b-a).total_seconds() for a,b,_ in intervals),3)
    observed_envelope=(round((max(b for _,b,_ in intervals)-
                              min(a for a,_,_ in intervals)).total_seconds(),3)
                       if intervals else None)
    return {"schema_version":1,"status":"HOST_JOB_RECONCILED" if not issues else "HOLD",
            "issues":issues,"scenario":mapping["scenario_id"],"design":mapping["design_id"],
            "source_revision":mapping["source_revision"],
            "observation_provenance":("OBSERVED_GITHUB_API_DIRECT" if live else
                                      "OBSERVED_AS_SUPPLIED_NOT_AUTHENTICATED"),
            "provider_job_receipts":sorted(bound,key=lambda j:(j["run_id"],j["sim_job"])),
            "observed_executed_job_seconds":observed_time,
            "observed_job_wall_envelope_seconds":observed_envelope,
            "provider_billed_minutes":"NOT_MEASURED",
            "provider_dispatch_causality":"NOT_VERIFIED",
            "protected_branch_rules":"NOT_VERIFIED",
            "old_workflow_absence":"NOT_VERIFIED",
            "artifact_custody":"NOT_VERIFIED",
            "release_side_effects":"NOT_VERIFIED",
            "end_to_end_ci_qualified":False,
            "host_api_transport_verified_at_read":bool(live),
            "source_simulator_authenticated":False,
            "automatic_cutover_authorized":False,
            "not_measured":["queue","checkout","setup","artifact_wait",
                            "dependent-critical-path","first-failure-feedback",
                            "provider_billing","monetary_cost"]}



def reconcile_targeted_retry(sim, mapping, previous, current):
    """Validate a targeted retry without counting carried-forward rows as new work.

    All observations are caller-supplied; identical timestamp windows are
    evidence of API row carry-forward, NOT authenticated runner billing.
    This narrow check supports one workflow run, two adjacent attempts.
    """
    parse_mapping(mapping)
    source = selected_result(sim, mapping)
    require(len(mapping["workflow_runs"]) == 1,
            "targeted retry currently supports exactly one workflow mapping")
    w = mapping["workflow_runs"][0]
    require(w["attempt"] >= 2, "target attempt must have a predecessor")
    required = w["jobs"]
    require(set(required) == set(source["scheduled_jobs"]) and
            all(source["statuses"].get(j) == "success" for j in required),
            "targeted retry requires complete successful source obligations")
    wanted = set(required.values())

    def inspect(envelope, attempt, run_conclusion):
        shape(envelope, ("schema_version", "repository", "workflow_runs"),
              label="retry observations")
        require(type(envelope["schema_version"]) is int and
                envelope["schema_version"] == 1 and
                envelope["repository"] == mapping["repository"],
                "retry observation source/schema mismatch")
        rows = envelope["workflow_runs"]
        require(isinstance(rows, list) and len(rows) == 1,
                "retry requires one complete workflow envelope per attempt")
        row = rows[0]
        shape(row, ("run", "jobs", "attempt"), label="retry attempt")
        require(integer(row["attempt"], "retry envelope attempt") == attempt, "retry envelope attempt mismatch")
        run = row["run"]
        require(isinstance(run, dict), "invalid retry run record")
        require(integer(run.get("id"),"retry run ID") == w["run_id"] and
                integer(run.get("run_attempt"),"retry run attempt") == attempt,
                "retry run ID/attempt mismatch")
        require(run.get("head_sha") == mapping["source_revision"],
                "retry source revision mismatch")
        require(run.get("event") == mapping["expected_event"],
                "retry event mismatch")
        path = run.get("path")
        require(isinstance(path, str) and
                path.split("@", 1)[0] == w["workflow_file"],
                "retry workflow file mismatch")
        require(run.get("status") == "completed" and
                run.get("conclusion") == run_conclusion,
                "retry attempt not in expected completed state")
        jobs = row["jobs"]
        require(isinstance(jobs, list) and len(jobs) == len(wanted) and
                len(jobs) <= MAX_JOBS_PER_RUN,
                "retry missing/extra required jobs or truncated receipt")
        named = {}
        ids = set()
        for job in jobs:
            require(isinstance(job, dict) and type(job.get("id")) is int and
                    job["id"] > 0, "invalid retry provider job ID")
            require(job["id"] not in ids, "duplicate retry provider job ID")
            ids.add(job["id"])
            name = identity(job.get("name"), "retry job name")
            require(name not in named and name in wanted,
                    "duplicate/unknown retry job name")
            if "run_id" in job:
                require(job["run_id"] == w["run_id"],
                        "retry job attached to another run")
            if "head_sha" in job:
                require(job["head_sha"] == mapping["source_revision"],
                        "retry job source revision mismatch")
            if "run_attempt" in job:
                require(integer(job["run_attempt"],"retry job attempt") <= attempt,
                        "retry job attached to another attempt")
            if "runner_id" in job:
                integer(job["runner_id"],"retry runner ID")
            if "labels" in job:
                require(isinstance(job["labels"],list) and
                        all(isinstance(x,str) and x and x==x.strip() for x in job["labels"]) and
                        len(set(job["labels"]))==len(job["labels"]),
                        "invalid retry runner labels")
            require(job.get("status") == "completed" and
                    job.get("conclusion") in {"success", "failure"},
                    "incomplete, skipped or unsupported retry job")
            began = time_value(job.get("started_at"))
            ended = time_value(job.get("completed_at"))
            require(ended >= began, "invalid retry execution interval")
            named[name] = (job, began, ended)
        require(set(named) == wanted, "incomplete required retry job set")
        return named

    before = inspect(previous, w["attempt"] - 1, "failure")
    after = inspect(current, w["attempt"], "success")
    carried = []
    executed = []
    prior_seconds = 0
    new_seconds = 0
    old_ids = {row[0]["id"]: name for name,row in before.items()}
    prior_end = max(row[2] for row in before.values())
    for name in sorted(wanted):
        old, start0, end0 = before[name]
        new, start1, end1 = after[name]
        prior_seconds += (end0 - start0).total_seconds()
        require(new["conclusion"] == "success",
                "retry has incomplete required success")
        require(new["id"] not in old_ids or old_ids[new["id"]]==name,
                "retry provider row ID reassigned to another job")
        if old["conclusion"] == "success":
            require(start0 == start1 and end0 == end1,
                    "claimed carried-forward success changed execution window")
            for field in ("runner_id","labels"):
                require((field in old)==(field in new),"incomplete retained runner metadata")
                if field in old:
                    require((sorted(old[field])==sorted(new[field]) if field=="labels" else
                             old[field]==new[field]),"retained runner metadata changed")
            if "run_attempt" in old and "run_attempt" in new:
                require(new["run_attempt"] in (old["run_attempt"],w["attempt"]),
                        "retained job attempt lineage changed")
            carried.append(name)
        else:
            require(old["conclusion"] == "failure" and
                    new["id"] != old["id"] and start1 >= prior_end and
                    ("run_attempt" not in new or new["run_attempt"]==w["attempt"]) and
                    (start0, end0) != (start1, end1),
                    "failed job did not show a distinct later retry execution")
            executed.append(name)
            new_seconds += (end1 - start1).total_seconds()
    require(executed, "no failed job was actually retried")
    # Provider job IDs and run_attempt values identify API rows, not proof
    # that a runner occupied every returned row in a later attempt.
    return {
        "schema_version": 1,
        "status": "RETRY_ACCOUNTING_RECONCILED",
        "source_revision": mapping["source_revision"],
        "run_id": w["run_id"],
        "prior_attempt": w["attempt"] - 1,
        "new_attempt": w["attempt"],
        "required_job_count": len(wanted),
        "carried_forward_jobs": carried,
        "newly_reexecuted_jobs": executed,
        "prior_job_seconds": round(prior_seconds, 3),
        "inferred_new_execution_seconds": round(new_seconds, 3),
        "provider_billed_minutes": "NOT_MEASURED",
        "observation_provenance": "OBSERVED_AS_SUPPLIED_NOT_AUTHENTICATED",
        "runner_occupancy_proven": False,
        "run_attempt_api_row_identity_not_execution_identity": True,
        "protected_branch_rules": "NOT_VERIFIED",
        "downstream_release_or_tag_retriggered": "NOT_VERIFIED",
        "end_to_end_ci_qualified": False,
        "automatic_cutover_authorized": False,
    }


def retry_preflight(sim, mapping, observed, plan, artifact_root=None):
    """Advisory same-source targeted retry and independent archive-byte check.

    No provider mutation, permission authentication, artifact extraction or
    authorization. The owner supplies dependency closure and failure evidence.
    """
    source=selected_result(sim,parse_mapping(mapping))
    require(len(mapping["workflow_runs"])==1,"retry preflight requires one mapped run")
    w=mapping["workflow_runs"][0]
    rev=mapping["source_revision"]
    names=("schema_version","repository","source_revision","run_id","attempt","scope",
           "dependency_inventory_complete","side_effects_excluded","targets","artifacts")
    shape(plan,names,label="retry preflight")
    require(type(plan["schema_version"]) is int and plan["schema_version"]==1,
            "unsupported retry preflight schema")
    require(plan["repository"]==mapping["repository"] and plan["source_revision"]==rev and
            integer(plan["run_id"],"plan run")==w["run_id"] and
            integer(plan["attempt"],"plan attempt")==w["attempt"],"stale retry plan")
    report=reconcile(sim,mapping,observed)
    row=observed["workflow_runs"][0]; run=row["run"]
    issues=[]
    require(integer(row["attempt"],"receipt attempt")==w["attempt"] and
            integer(run.get("run_attempt"),"run attempt")==w["attempt"] and
            integer(run.get("id"),"run ID")==w["run_id"],"invalid prior run identity")
    if run.get("conclusion")!="failure": issues.append("PRIOR_RUN_NOT_TERMINAL_FAILURE")
    jobs={j["id"]:j for j in row["jobs"]}
    failed={j["id"] for j in jobs.values() if j.get("conclusion")=="failure"}
    if not failed: issues.append("NO_FAILED_JOB")
    # Expected-success scenario plus actual failed jobs explains only outcome
    # drift. Everything else (missing jobs, stale identity, unsupported state)
    # remains a hold, never a permission to retry.
    allowed={"HOST_WORKFLOW_OUTCOME_DRIFT:"+w["workflow"]}
    allowed.update("HOST_JOB_OUTCOME_DRIFT:"+x["sim_job"] for x in report["provider_job_receipts"]
                   if x["provider_job_id"] in failed and x["simulated_state"]=="success")
    issues.extend("PRIOR_RECEIPT:"+x for x in report["issues"] if x not in allowed)
    if any(source["statuses"].get(k)!="success" for k in w["jobs"]):
        issues.append("SOURCE_EXPECTATION_NOT_SUCCESS")
    if any(j.get("status")!="completed" or j.get("conclusion") not in {"success","failure"}
           for j in jobs.values()): issues.append("UNSUPPORTED_PRIOR_JOB_STATE")
    if (plan["side_effects_excluded"] is not True or
            source.get("executed_side_effects")!={}):
        issues.append("SIDE_EFFECT_RETRY_UNPROVEN")
    if plan["dependency_inventory_complete"] is not True:
        issues.append("DEPENDENCY_CLOSURE_UNPROVEN")
    scope=plan["scope"]
    shape(scope,("authority_ref","job_ids","max_attempt","max_seconds","used_seconds"),
          label="declared owner scope")
    identity(scope["authority_ref"],"authority reference")
    def nonnegative(v,label):
        require(type(v) is int and 0<=v<=10**9,label+" invalid")
        return v
    def ids(values,label):
        require(isinstance(values,list) and len(values)<=MAX_JOBS_PER_RUN,label+" invalid")
        result=[integer(v,label) for v in values]
        require(len(set(result))==len(result),label+" duplicate")
        return set(result)
    scoped=ids(scope["job_ids"],"scope job IDs")
    maximum=integer(scope["max_attempt"],"maximum attempt")
    budget=nonnegative(scope["max_seconds"],"retry budget")
    used=nonnegative(scope["used_seconds"],"used retry budget")
    if w["attempt"]>=maximum: issues.append("RETRY_ATTEMPT_BUDGET_EXHAUSTED")
    targets=plan["targets"]
    require(isinstance(targets,list) and len(targets)<=MAX_JOBS_PER_RUN,"invalid retry targets")
    selected=set(); required_artifacts=set(); planned=0
    def artifact_id(v):
        require(isinstance(v,str) and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,79}",v),
                "unsafe artifact identity")
        return v
    for target in targets:
        shape(target,("job_id","classification","evidence_ref","estimated_seconds","requires"),
              label="retry target")
        jid=integer(target["job_id"],"target job")
        require(jid not in selected,"duplicate retry target")
        selected.add(jid)
        if target["classification"]!="transient-provider":
            issues.append("FAILURE_REQUIRES_DIAGNOSIS:"+str(jid))
        identity(target["evidence_ref"],"failure evidence reference")
        planned+=integer(target["estimated_seconds"],"estimated seconds")
        require(isinstance(target["requires"],list) and len(target["requires"])<=128,
                "invalid artifact requirements")
        refs=[artifact_id(x) for x in target["requires"]]
        require(len(set(refs))==len(refs),"duplicate artifact requirement")
        required_artifacts.update(refs)
    if selected!=failed or scoped!=selected: issues.append("RETRY_SCOPE_MISMATCH")
    if used+planned>budget: issues.append("RETRY_SECONDS_BUDGET_EXHAUSTED")
    records=plan["artifacts"]
    require(isinstance(records,list) and len(records)<=128,"invalid artifact records")
    artifacts={}; total=0; checked=[]
    root=Path(artifact_root).absolute() if artifact_root is not None else None
    if root is not None:
        require(root.is_dir() and not any(p.is_symlink() for p in (root,*root.parents)),
                "unsafe artifact root")
    def digest(v):
        require(isinstance(v,str) and re.fullmatch(r"[0-9a-f]{64}",v),"invalid artifact SHA-256")
        return v
    for record in records:
        shape(record,("id","producer_job_id","source_revision","run_id","attempt","path",
                      "producer_sha256","consumer_sha256"),label="retained artifact")
        aid=artifact_id(record["id"])
        require(aid not in artifacts,"duplicate artifact identity")
        artifacts[aid]=record
        require(record["path"]==aid+".zip","unexpected artifact path")
        producer=jobs.get(integer(record["producer_job_id"],"producer job"))
        if (record["source_revision"]!=rev or integer(record["run_id"],"artifact run")!=w["run_id"] or
            integer(record["attempt"],"artifact attempt")!=w["attempt"]):
            issues.append("STALE_ARTIFACT:"+aid)
        if (producer is None or producer.get("conclusion")!="success" or
                type(producer.get("run_attempt")) is not int or producer["run_attempt"]!=w["attempt"]):
            issues.append("ARTIFACT_PRODUCER_CUSTODY_UNPROVEN:"+aid)
        expected=digest(record["producer_sha256"])
        consumer=record["consumer_sha256"]
        if consumer is not None and digest(consumer)!=expected:
            issues.append("REPORTED_ARTIFACT_DIGEST_DISAGREEMENT:"+aid)
        actual=None
        if root is None:
            issues.append("INDEPENDENT_ARTIFACT_BYTES_UNAVAILABLE:"+aid)
        else:
            path=root/record["path"]
            if not path.exists():
                issues.append("INDEPENDENT_ARTIFACT_BYTES_UNAVAILABLE:"+aid)
            else:
                require(path.is_file() and not path.is_symlink(),"unsafe artifact file")
                before=path.stat()
                require(before.st_nlink==1 and before.st_size<=2*1024**3 and
                        total+before.st_size<=4*1024**3,"artifact byte limit or linked file")
                hasher=hashlib.sha256(); read=0
                with path.open("rb") as stream:
                    opened=os.fstat(stream.fileno())
                    require((opened.st_dev,opened.st_ino,opened.st_size)==
                            (before.st_dev,before.st_ino,before.st_size),"artifact changed before read")
                    for chunk in iter(lambda:stream.read(1024*1024),b""):
                        read+=len(chunk)
                        require(read<=before.st_size,"artifact grew during read")
                        hasher.update(chunk)
                    final=os.fstat(stream.fileno())
                require(read==before.st_size and (final.st_size,final.st_mtime_ns)==
                        (before.st_size,before.st_mtime_ns),"artifact changed during read")
                total+=read;actual=hasher.hexdigest()
                if actual!=expected: issues.append("INDEPENDENT_ARTIFACT_DIGEST_MISMATCH:"+aid)
        checked.append({"artifact":aid,"independent_sha256":actual,
                        "producer_consumer_reported_match":None if consumer is None else consumer==expected,
                        "local_bytes_match_producer":None if actual is None else actual==expected})
    if set(artifacts)!=required_artifacts: issues.append("ARTIFACT_REQUIREMENT_COVERAGE_MISMATCH")
    if root is not None:
        present=set()
        for path in root.iterdir():
            require(len(present)<129,"artifact directory inventory exceeds limit")
            present.add(path.name)
        if present!={r["path"] for r in records}: issues.append("ARTIFACT_DIRECTORY_INVENTORY_MISMATCH")
    return {"schema_version":1,"status":"HOLD" if issues else "RETRY_PREFLIGHT_READY_AS_SUPPLIED",
            "issues":sorted(set(issues)),"source_revision":rev,"run_id":w["run_id"],
            "prior_attempt":w["attempt"],"target_job_ids":sorted(selected),
            "estimated_retry_seconds":planned,"declared_budget_seconds":budget,
            "artifact_checks":checked,"local_archive_bytes_read":total,
            "observation_provenance":"SUPPLIED_NOT_AUTHENTICATED",
            "owner_authorization_verified":False,"retry_authorized":False,
            "failure_classification_verified":False,"dependency_closure_verified":False,
            "provider_artifact_origin_verified":False,"release_side_effects_verified":False,
            "next_action":"RESOLVE_HOLDS" if issues else "REQUEST_SEPARATE_OWNER_AND_HOST_AUTHORIZATION"}


def load_json(path):
    p=Path(path).absolute()
    require(not any(x.is_symlink() for x in (p,*p.parents)),
            "symlinked input or parent")
    require(p.is_file() and p.stat().st_size <= MAX_BYTES,
            "input absent or oversized")
    with p.open(encoding="utf-8") as src:
        return json.load(src,object_pairs_hook=no_duplicate_keys,
                         parse_constant=lambda _: (_ for _ in ()).throw(Hold("non-finite JSON")))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--simulator-results",required=True)
    p.add_argument("--mapping",required=True)
    evidence=p.add_mutually_exclusive_group(required=True)
    evidence.add_argument("--observations")
    evidence.add_argument("--live",action="store_true")
    p.add_argument("--retry-previous-observations",
                   help="Optional earlier-attempt JSON; offline targeted-retry audit only")
    p.add_argument("--retry-preflight",help="Offline advisory retry plan JSON")
    p.add_argument("--artifact-root",help="Explicit directory of retained archive bytes")
    p.add_argument("--require-pass",action="store_true")
    args=p.parse_args()
    try:
        # Reject incompatible modes before even considering a network read.
        require(not (args.retry_preflight and (args.live or args.retry_previous_observations)),
                "retry preflight requires prior offline observations only")
        require(not args.artifact_root or args.retry_preflight,"artifact root requires retry preflight")
        require(not (args.live and args.retry_previous_observations),
                "retry history mode requires two supplied offline observation files")
        sim=load_json(args.simulator_results)
        mapping=parse_mapping(load_json(args.mapping))
        if args.live:
            obs=observe_live(mapping,token=os.environ.get("GH_TOKEN"))
        else:
            obs=load_json(args.observations)
        if args.retry_preflight:
            result=retry_preflight(sim,mapping,obs,load_json(args.retry_preflight),args.artifact_root)
        elif args.retry_previous_observations:
            require(not args.live,
                    "retry history mode requires two supplied offline observation files")
            prior=load_json(args.retry_previous_observations)
            result=reconcile_targeted_retry(sim,mapping,prior,obs)
        else:
            result=reconcile(sim,mapping,obs,live=bool(args.live))
        print(json.dumps(result,sort_keys=True,allow_nan=False))
        accepted={"HOST_JOB_RECONCILED","RETRY_ACCOUNTING_RECONCILED","RETRY_PREFLIGHT_READY_AS_SUPPLIED"}
        return 3 if args.require_pass and result["status"] not in accepted else 0
    except (Hold,ValueError,OSError,UnicodeError,TypeError,KeyError) as err:
        print("CI_HOST_RECONCILE_HOLD: "+str(err),file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
