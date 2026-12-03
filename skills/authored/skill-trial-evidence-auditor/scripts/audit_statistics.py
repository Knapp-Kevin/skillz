#!/usr/bin/env python3
"""Bounded conditional paired statistics, not evidence authentication or trial execution."""
from __future__ import annotations

import argparse
import json
import math
import sys
from fractions import Fraction
from pathlib import Path

from audit_trials import Invalid, exact, integer, boolval, parse, read_bounded
from audit_design import audit_design, pinned_plan, sha256, require, enum, ARMS, RESOURCES, CONTEXT_KEYS

GRID = 10**6
METHOD = "SIMULTANEOUS_EXACT_BINOMIAL_BONFERRONI_GRID"


def lower_tail_numerator(n, k, g):
    """Integer numerator of P(X <= k) for p = g/GRID."""
    if k < 0:
        return 0
    if k >= n:
        return GRID**n
    if g == 0:
        return GRID**n
    if g == GRID:
        return 0
    q = GRID - g
    term = q**n
    total = term
    for i in range(k):
        term = term * (n-i) * g // ((i+1)*q)
        total += term
    return total


def lower_limit(n, x, alpha_bps):
    """Outward grid lower limit; each one-sided tail alpha/4."""
    if x == 0:
        return 0
    denominator = GRID**n
    lo, hi = 0, GRID
    while hi-lo > 1:
        g = (lo+hi)//2
        if x <= n//2:
            tail = denominator - lower_tail_numerator(n, x-1, g)
        else:
            tail = lower_tail_numerator(n, n-x, GRID-g)
        if tail * 40000 >= denominator * alpha_bps:
            hi = g
        else:
            lo = g
    return lo


def paired_interval(n, wins, losses, alpha_bps):
    integer(n, "pair count", 1, 2000)
    integer(wins, "wins", 0, n)
    integer(losses, "losses", 0, n-wins)
    integer(alpha_bps, "alpha", 100, 1000)
    wl, wu = lower_limit(n,wins,alpha_bps), GRID-lower_limit(n,n-wins,alpha_bps)
    ll, lu = lower_limit(n,losses,alpha_bps), GRID-lower_limit(n,n-losses,alpha_bps)
    return {"method": METHOD, "confidence_bps": 10000-alpha_bps,
            "scale": GRID, "lower": wl-lu, "upper": wu-ll}


def paired_p(wins, losses):
    d = wins+losses
    return min(Fraction(1), Fraction(2*sum(math.comb(d,i) for i in range(min(wins,losses)+1)),2**d))


def exact_string(numerator, denominator):
    return str(Fraction(numerator, denominator)) if denominator else None


def outcome_summary(pairs, outcomes):
    counts = dict.fromkeys(("both_pass","baseline_only","treatment_only","both_fail","unknown_pair"),0)
    lower = upper = 0
    for pair in pairs:
        b,t = (outcomes.get(pair[a]["run_id"],"UNKNOWN") for a in ARMS)
        if "UNKNOWN" in (b,t):
            counts["unknown_pair"] += 1
        else:
            key = {("PASS","PASS"):"both_pass",("PASS","FAIL"):"baseline_only",
                   ("FAIL","PASS"):"treatment_only",("FAIL","FAIL"):"both_fail"}[(b,t)]
            counts[key] += 1
        bounds = {"PASS":(1,1),"FAIL":(0,0),"UNKNOWN":(0,1)}
        bl,bu = bounds[b]; tl,tu = bounds[t]
        lower += tl-bu
        upper += tu-bl
    n=len(pairs)
    return {"assigned_pairs": n, "pair_counts":counts,
            "difference_bounds_exact":[exact_string(lower,n),exact_string(upper,n)],
            "difference_exact":exact_string(lower,n) if n and lower==upper else None,
            "relative_pass_ratio_exact":exact_string(counts["both_pass"]+counts["treatment_only"],
              counts["both_pass"]+counts["baseline_only"]) if n and not counts["unknown_pair"] else None}


def distribution(values, n, success_count=None):
    known = sorted(v for v in values if v is not None)
    complete = len(known)==n and n>0
    k=len(known)
    median = exact_string(known[(k-1)//2]+known[k//2],2) if complete else None
    return {"expected":n,"reported":k,"known_sum":sum(known),
            "complete_total":sum(known) if complete else None,
            "median_exact":median,"p95_nearest_rank":known[(95*n+99)//100-1] if complete else None,
            "per_success_exact":exact_string(sum(known),success_count)
                if complete and success_count else None}


def resources(pairs, rows, outcomes):
    result={}
    for key in RESOURCES:
        by_arm={}
        for arm in ARMS:
            ids=[p[arm]["run_id"] for p in pairs]
            values=[rows.get(i,{}).get("resources",{}).get(key) for i in ids]
            grades=[outcomes.get(i,"UNKNOWN") for i in ids]
            success=grades.count("PASS") if "UNKNOWN" not in grades else None
            by_arm[arm]=distribution(values,len(ids),success)
        b,t=(by_arm[a]["complete_total"] for a in ARMS)
        deltas=[]
        for p in pairs:
            x,y=(rows.get(p[a]["run_id"],{}).get("resources",{}).get(key) for a in ARMS)
            if x is not None and y is not None:
                deltas.append(y-x)
        deltas.sort()
        k=len(deltas)
        by_arm["paired_records"]=k
        by_arm["paired_median_delta_exact"]=exact_string(deltas[(k-1)//2]+deltas[k//2],2) if k==len(pairs) and k else None
        by_arm["treatment_minus_baseline_total"]=t-b if b is not None and t is not None else None
        result[key]=by_arm
    return result


def audit_statistics(raw_design, design_pin, receipt, raw_analysis, analysis_pin):
    # Rerun validation from raw inputs, never trust a supplied summary.
    design = pinned_plan(raw_design,design_pin)
    result = audit_design(raw_design,design_pin,receipt)
    policy = pinned_plan(raw_analysis,analysis_pin)
    exact(policy,("schema_version","design_sha256","primary","alpha_bps",
                  "minimum_effect_bps","independent_sampling_declared"))
    integer(policy["schema_version"],"analysis version",1,1)
    require(sha256(policy["design_sha256"],"analysis design pin")==design_pin,"analysis design mismatch")
    enum(policy["primary"],("ASSIGNED_POSITIVE_BINARY_DIFFERENCE",),"primary estimand")
    alpha=integer(policy["alpha_bps"],"alpha",100,1000)
    minimum=integer(policy["minimum_effect_bps"],"material threshold",1,10000)
    independent=boolval(policy["independent_sampling_declared"],"independence declaration")
    pairs=design["assignments"]
    rows={r["run_id"]:r for r in receipt["observations"]}
    outcomes={r["run_id"]:r["outcome"] for r in result["observations"]}
    cohorts={tuple(p[a][k] for a in ARMS for k in CONTEXT_KEYS) for p in pairs}
    holds=set(result["holds"])
    if not independent:
        holds.add("INDEPENDENT_SAMPLING_NOT_DECLARED")
    if len(cohorts)!=1:
        holds.add("MIXED_COHORT")
    for key in ("case_id","family_id","task_sha"):
        if len({p[key] for p in pairs})!=len(pairs):
            holds.add("REPEATED_"+key.upper())
    groups={k:[p for p in pairs if p["should_trigger"] is flag]
            for k,flag in (("positive",True),("nontrigger",False))}
    summaries={k:outcome_summary(ps,outcomes) for k,ps in groups.items()}
    if any(s["pair_counts"]["unknown_pair"] for s in summaries.values()):
        holds.add("ASSIGNED_OUTCOME_UNKNOWN")
    positive=summaries["positive"]
    n=positive["assigned_pairs"]
    if not n:
        holds.add("NO_POSITIVE_ASSIGNMENTS")
    conditional=None
    decision="WITHHELD"
    if not holds:
        counts=positive["pair_counts"]
        wins,losses=counts["treatment_only"],counts["baseline_only"]
        interval=paired_interval(n,wins,losses,alpha)
        p=paired_p(wins,losses)
        conditional={"interval":interval,"exact_two_sided_discordant_p":str(p),
                     "minimum_effect_bps":minimum}
        decision=("CONDITIONAL_MATERIAL_SIGNAL_NOT_AUTHENTICATED"
                  if interval["lower"]>=minimum*100
                  else "MATERIAL_SIGNAL_NOT_ESTABLISHED")
    submitted={k:distribution([r["resources"][k] for r in rows.values()],len(rows))
               for k in RESOURCES}
    return {"schema_version":1,"status":decision,
            "evidence":"SUPPLIED_RECORDS_CONDITIONAL_MATH_ONLY",
            "source_authenticated":False,"actual_host_validation_verified":False,
            "causal_effect_established":False,"independence_verified":False,
            "holds":sorted(holds),"assigned_outcomes":summaries,
            "conditional_statistics":conditional,
            "assigned_arm_outcomes":result["assigned_outcomes"],
            "submitted_state_counts":result["submitted_state_counts"],
            "resource_scope":"RECORDED_VALUES_DESCRIPTIVE_NOT_VERIFIED_SAVINGS",
            "declared_currency":design["protocol"]["currency"],
            "assigned_resources":{k:resources(ps,rows,outcomes) for k,ps in groups.items()},
            "submitted_attempt_resources":submitted,
            "missing_runs":result["missing_runs"],"unexpected_runs":result["unexpected_runs"]}


def main(argv=None):
    parser=argparse.ArgumentParser(description="Read-only conditional paired statistics")
    for name in ("design","input","analysis"):
        parser.add_argument("--"+name,type=Path,required=True)
    for name in ("design-sha256","analysis-sha256"):
        parser.add_argument("--"+name,required=True)
    args=parser.parse_args(argv)
    try:
        result=audit_statistics(read_bounded(args.design),args.design_sha256,
            parse(read_bounded(args.input).decode("utf-8")),
            read_bounded(args.analysis),args.analysis_sha256)
    except Invalid as exc:
        print("INVALID_INPUT: "+str(exc),file=sys.stderr)
        return 2
    except (OSError,UnicodeError,ValueError,TypeError,RecursionError):
        print("INVALID_INPUT: malformed or unreadable evidence",file=sys.stderr)
        return 2
    print(json.dumps(result,sort_keys=True,indent=2,allow_nan=False))
    return 2 if result["status"]=="WITHHELD" else 0


if __name__=="__main__":
    sys.exit(main())
