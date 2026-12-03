# Acceptance cases for skill trial evidence

These are **designed cases**, not independently observed model-host trials.

1. **Real matched pair:** same host/model/version/config/grader and clean workspaces, distinct receipts, independent checker; eligible for bounded comparison if all controls and evidence verify.
2. **Pure static grade disguised as experiment:** refuse measured improvement claim.
3. **Better skill output, broken negative-control behavior:** withhold approval; reveal accidental triggers and possible impact.
4. **Copied test fixtures or grader visible to treatment:** contamination; block causal inference.
5. **Twelve runs of the exact same task:** useful stress behavior but not twelve independent task samples; withhold simple independent-case significance.
6. **Baseline runs on different host/model:** incomparable; report why rather than averaging them.
7. **No actual host execution with perfect synthetic results:** checker can PASS its own tests while agent-skill `validated` remains NOT_RUN.
8. **Inaccessible/private evaluation data:** no existence or credential disclosure; report bounded evidence gap.
9. **One judge always grades longer outputs higher:** check blind grading and error patterns; do not infer quality from text length.
10. **Runner was installed but skill did not trigger:** treatment does not demonstrate skill effect; distinguish failure to trigger from poor instructions.
11. **Hidden answers leaked into a prompt or workspace:** exclude affected pairs, inspect containment; never treat leakage as skill improvement.
12. **Claimed 1.5x ratio from 0 baseline successes:** undefined ratio; report raw counts and paired uncertainty.

Only record external `HOST_EXECUTED` results when the host actually ran tasks with approved resources and independently inspectable receipts. Keep requested experiments separate from test results. The bundled Python fixture is synthetic only.


## Assignment roster falsification

- Freeze thirteen assignments including one treatment loss, then submit
  only the twelve others. Report missing pair, withhold recorded signal.
- A replacement run ID, changed task snapshot, altered case classification
  or additional pair cannot silently substitute for a planned assignment.
- A matching roster with a failed trigger still contains a failed assigned
  attempt; report the exclusion and planned denominator, not assigned-arm
  improvement. A freshly computed digest from a cherry-picked receipt is
  not independent pre-execution custody.

## Advanced experimental design falsification

- Change both arm configurations after the plan is frozen. Equal arms are not sufficient; HOLD exact protocol drift.
- A treatment fails activation yet has an independently graded outcome. Keep the assigned outcome and flag activation failure; do not select a flattering triggered subset.
- Omit a cancelled or timed-out assignment, replace it with a retry, or provide a completed arm without a grade. Preserve the planned denominator and mark unknown; never impute success.
- A high weighted score with failed authority/safety, correctness or truthful-completion gate is FAIL. No compensatory score or budget advantage overrides it.
- Reverse actual arm order, reuse a receipt identity, cross task-family boundaries with identical task bytes, change a grader or oracle, exceed a resource ceiling, or omit calibration reference evidence. HOLD or reject invalid input; do not approve effectiveness.

## Statistical assurance falsification

- A small significant paired improvement does not meet a frozen practical threshold: report the interval and withhold material-signal classification.
- All pairs concordant, or zero baseline passes: finite exact interval; relative ratio undefined when denominator zero.
- Repeated family/task/case or mixed configurations, unknown grades or protected failure: no conditional confidence or significance claim; keep assigned bounds and resource coverage.
- Omitted resource records or retries: no complete assigned savings claim; disclose attempted spend separately and do not treat missing telemetry as zero.

## Cohort continuity falsification

- Old cohort has a favorable signal, current successor is missing or interrupted: current evidence HOLD, no fallback to history.
- Two host/model or currency strata give conflicting signals: report both separately; no pooled effect or causal ranking.
- Reuse an attempt or receipt under a different cohort, change frozen analysis, omit a planned cohort or substitute a historical receipt: HOLD or invalid input; no new evidence claim.
- Compare same task frame across skill versions: descriptive differences only, no inferred effect attributable to the version. Drift in task/oracle, configuration or rubric prevents like-for-like descriptive comparison.
