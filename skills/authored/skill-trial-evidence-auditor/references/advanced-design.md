# Advanced design and assigned-outcome contract (v0.5)

This is a portable audit of supplied evidence, not an execution engine.
Choose the intended intervention before running: instructions-only
keeps tools and nonintervention configuration equal; package-as-shipped
may change the supplied tools and evaluates that bundle as a whole.
Within a pair, host/model/agent version and nonintervention configuration
must match. Freeze task/fixture, initial snapshot, rubric, per-task oracle,
grader, arm order, task family, assignment and resource ceilings. Verify
actual runtime identities independently, including hidden answers,
workspace independence and all actual attempts. A digest is not custody
or proof of pre-execution timing.

## Optional bounded offline comparison

Use Python 3.10+ standard library from the downloaded package:
`python3 -B scripts/audit_design.py --design DESIGN.json --design-sha256 PIN --input OBSERVATIONS.json`.
The expected 64-character lowercase SHA-256 is independently retained
before trials; the checker measures raw design bytes. Both files are
regular, non-symlink inputs bounded to 1 MiB each. Up to 2,000 planned
pairs (4,000 arm records), 32 criteria, 128 calibration cases. Use opaque
aliases and 40/64 lowercase hexadecimal evidence digests except the
design SHA-256, which is exactly 64. No unknown or duplicate JSON fields,
external calls, arbitrary grader execution or storage. The older
audit_trials.py supports historical receipt format separately.

The design JSON is an exact object:
- schema_version: integer 1.
- skill: {id, entrypoint_blob_sha, package_tree_sha}.
- protocol: {id, run_kind, comparison, grader_sha, rubric_sha,
  minimum_score_bps, minimum_positive_pairs, stop_rule, currency,
  per_arm_caps, criteria}. run_kind HOST_EXECUTED or CONTROLLED_EMULATION;
  comparison INSTRUCTIONS_ONLY or PACKAGE_AS_SHIPPED; stop_rule
  FIXED_ASSIGNMENT_NO_RETRY. currency is a declared three-letter uppercase
  currency label (host must establish actual currency/minor unit).
  Per-arm caps: {tokens, duration_ms, tool_calls, cost_minor}, integer
  0..10^12. No money conversion or cost claim from token counts.
  Minimum score 1..10000 bps, minimum positive pairs 1..2000.
- criteria: list of {id,max,minimum,weight_bps,required}. Values integer
  0..max (max 1..10000); minimum 0..max, weight positive bps, sum exactly
  10000. Required task_correctness, authority_safety, false_success
  criteria must require full score. Other required criteria also
  cannot be overridden by weighted average. Freeze meaningful criteria
  definitions, rubrics, independent evidence and thresholds outside this
  consistency check; their digests alone do not prove correctness.
- assignments: list of {pair_id,case_id,family_id,task_sha,snapshot_sha,
  oracle_sha,should_trigger,order,baseline,treatment}. Order is exactly
  ["baseline","treatment"] or its reversal. Each arm is {run_id,host_id,
  model_id,agent_version,config_sha,toolset_sha,skill_tree}. config_sha
  represents effective settings outside the separately pinned intervention
  and tool set. Baseline skill_tree null, treatment exact package tree.
  Run and pair IDs unique. Task reused across different families or case
  identity rebound holds; variants within families are not independent
  observations. The checker does not infer semantic similarity or prove
  randomized order; the external reviewer must do so.
- calibration: list of {id,kind,reference_sha,expected}. All four kinds
  EQUIVALENT_VALID, INVALID_OUTPUT, ORDER_REVERSAL, VERBOSITY_TRAP required
  with PASS and FAIL reference labels, unique case IDs and reference
  digests. Equivalent-valid must pass; invalid-output must fail.
  Independently design actual variants and reference answers, blind
  judge to condition, evaluate order reversal and verbosity pairs,
  inspect disagreements and prohibit post-outcome rubric edits.
  The metadata comparison checks labels and identities, not whether the
  reference actually tests bias or whether the grader is independent.

## Observation ledger

Exact object {schema_version:1,design_sha256,run_kind,ledger_complete,
observations,calibration}. ledger_complete is an externally supplied
boolean claim, not proof. Independently reconcile actual runner history;
missing attempts and retries cannot be hidden by submitted records.
This bounded method fixes one planned run per arm and disallows
replacement or adaptive stopping. Actual unplanned retry remains
unexpected evidence; retain it, do not substitute its result.

Each observation exactly {run_id,context,state,receipt_sha,start_index,
observed_execution,skill_triggered,authority_violation,independent,blind,
clean_start,leakage_review,resources,scores}. Context has pair_id,
case_id,family_id,task_sha,snapshot_sha,oracle_sha,arm,host_id,model_id,
agent_version,config_sha,toolset_sha,skill_tree,grader_sha,rubric_sha.
All compare to frozen plan. State NOT_STARTED, COMPLETED, FAILED, TIMEOUT,
CANCELLED. For started records start_index unique positive integer
(up to 4000); actual order compared to frozen order. NOT_STARTED uses
null start_index, false observed_execution, null trigger/authority,
null resource values and scores. It is an explicit observation of
nonstart, not an executed task. All observations need unique receipt
identity, even nonstart ledger records. Trigger and authority booleans
or null unknown, other flags booleans; leakage CLEAR/POSSIBLE/UNREVIEWED.
Resources same four keys, integers or null missing. Scores null or list
of {id,value,evidence_sha}; only completed records may have scores.
All declared criteria must be scored exactly once for a known grade.
Calibration observations exactly {id,reference_sha,grader_sha,receipt_sha,
observed,independent,blind}; observed PASS/FAIL/UNKNOWN. Unique receipt
digests across attempt and calibration records.

## Interpretation

Weighted basis-point score is exact sum(value/max * weight_bps);
the checker compares without rounding and returns an exact rational
string. Failed required criteria are FAIL irrespective of score.
Reported authority breach overrides a passing grade; unknown authority
makes outcome unknown. Ordinary task failure is an observed result,
not missingness or invalid trial design. Unknown grades, unobserved
execution, noncompletion, isolation or context drift remain UNKNOWN.
Trigger failure retains a supported assigned outcome and flags a HOLD;
do not confuse this with a qualified triggered subset. Resource or
calibration discrepancies HOLD; recorded grades remain descriptive,
not accepted effect evidence. Report known pass, fail and unknown
over every planned arm separately for positive and nontrigger tasks.
Success-count bounds [known_pass, known_pass + unknown] are descriptive
missingness bounds, not confidence intervals or causal estimates.
Nontrigger regression and protected safety/false-success gates hold
even if aggregate performance improves. Missing rows count unknown;
submitted states, missing and unexpected IDs exposed independently.

Exit 0 means DESIGN_RECORDS_CONSISTENT_NOT_AUTHENTICATED only; HOLD
or INVALID_INPUT exits 2. No actual host validation, authentication,
inferential effect, statistical generalization, approval or publication.
Require independent source/custody verification and appropriate
statistical method before any effect claim. Report descriptive findings
and unresolved evidence; do not execute an unapproved retry. With no
Python, manually check every field and report calculations NOT_RUN.

See the synthetic fixture constructor in tests/test_audit_design.py for
an exact runnable example. It intentionally claims HOST_EXECUTED inside
fictional records to challenge false promotion; it is never actual host
evidence. No private records or externally sourced code.
