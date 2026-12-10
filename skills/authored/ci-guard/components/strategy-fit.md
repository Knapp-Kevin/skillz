# CI strategy fit: choose architecture before adopting an impact graph

**Use when:** evaluating expensive CI, generating a new gate, choosing selective
execution, or determining whether a dependency graph is worth its complexity.
This is an optional *evaluation component*, not a new mandatory CI workflow,
execution engine, service or authorization to change branch protection.

## Architecture should follow observed needs, not vice versa

**Never make a transitive dependency graph the automatic answer.** Preserve
existing governed assurance until a different architecture is justified by
source evidence, unique-detector coverage, cost and failure tests. A small
repository may correctly run every check on every change; a large monorepo
may justify an exact source-to-obligation graph. Both outcomes are legitimate.

Compare at least three substantively assessed strategy families before one-run readiness, following the [readiness breadth contract](outcome-readiness.md). The standalone comparison helper may evaluate two approaches for preliminary diagnosis; this does not satisfy readiness. Relevant families include:

1. **Keep full:** all changes legitimately require the same checks, or
   unknown source/spec/release dependencies prevent a safe narrower scope.
2. **Stage-based:** cheap nonqualifying developer feedback, full exact-head
   candidate, protected main, native/release or production checks according
   to their actual threat and authority boundaries.
3. **Coarse impact:** provider-native or trusted-base package/path selection
   *only* when transitive consumers and generated inputs cannot escape it.
4. **Dependency graph:** validated base/HEAD source inputs and transitive
   consumer closure select individual execution obligations; use the existing
   [dependency qualification contract](dependency-graph-and-qualification.md)
   and [plan/execute/qualify reference](../scripts/ci_plan.py). Do not build
   a competing engine.
5. **Execution efficiency:** reduce proven repeated setup, verifier overlap,
   serial waits or test-internal work while retaining each necessary check.
   This approach may complement another option.

Stage separation is not the same as a cheaper protected merge gate. A
nonqualifying draft result must never pass for exact-head merge qualification.

## Graph-fit decision and proof requirements

Assess source identity, diff completeness, rename/deletion handling,
generated/model input authority, actual Cargo/Lean/build consumers, required
host and release checks, event triggers, nested terminal verifiers, protected
statuses and negative-control failures. Missing dependencies, inaccessible
rulesets, unknown GitHub semantics or changed selector policy => FULL or
HOLD under existing normative governance, not a guessed cheap pass.

Graph selection is justified only if evidence demonstrates **all** of:

- meaningful mixed change cohorts and avoided *actual* runner work;
- a complete, maintained transitive map from changed inputs to individually
  necessary verification obligations, including unknown-file fallback;
- source-pinned trusted policy, current-HEAD executable receipts, independent
  fail-closed qualification, and preserved unique native/security/release
  detection;
- a benefit/risk comparison against simpler alternatives, including full
  gate critical path, earliest failure, complexity, expected run frequency,
  maintenance cost and rollback;
- a governed SPEC/branch-required-status migration when the current norm
  requires full candidate qualification, rather than silently changing it.

The owner sets economic and latency thresholds. The skill provides no
universal numeric test, no assumption that Rust or model-backed repos
automatically deserve graph selection, and no implicit approval to skip work.
A small scheduler repair can be useful without satisfying the broader CI
optimization objective.

## Optional, offline strategy comparison

[ci_strategy_fit.py](../scripts/ci_strategy_fit.py) evaluates two to twenty
**analyst-declared** alternatives against a baseline. Try:

```sh
python3 scripts/ci_strategy_fit.py --input examples/ci-strategy-fit-fixture.json
python3 -m unittest discover -s examples -p test_ci_strategy_fit.py
```

The [fictional scenario](../examples/ci-strategy-fit-fixture.json) includes
full, stage, dependency-graph and test-internal alternatives. Input schema v1
requires a pinned revision, objective name, explicit comparison horizon,
owner-defined minimum runner-hours saving per graph maintenance hour,
maximum accepted critical-path regression, baseline job minutes/critical path,
and each alternative's kind, predicted metrics, evidence state, maintenance
hours, source-proof reference, detector parity, required status/spec mapping,
fresh-receipt guard, rollback, and (for coarse or graph selection) complete
source-impact and transitive-consumer coverage. Coarse coverage may be
established by a simple conservative source rule; no graph is required.
False or unknown coverage holds these selective candidates. An input or
safeguard with unknown status is not PASS.

A graph is `HOLD` if its source/consumer closure is incomplete, it lacks
fresh assurance receipts, it exceeds the owner's critical-path tolerance,
or it cannot justify its complexity over the declared horizon. Coarse
selection also holds on incomplete or unknown source/consumer coverage; the graph-specific payback threshold does not apply to coarse
selection. Other strategies remain eligible where their source obligations
are proven.
The output `OPTIONS_FOR_EXPERIMENT` only ranks *declared* candidates by
ascending job minutes, then critical-path minutes, maintenance hours and ID.
The objective name is descriptive; it does not change this ordering.
Do not select the first entry automatically. Apply the actual owner objective,
including latency or early failure feedback when relevant, and compare
lifecycle allocation, validation, maintenance and migration costs for every
strategy, not only dependency graphs. A graph-specific payback threshold is
not a general return-on-investment decision. Keep the incumbent if no
candidate justifies its total cost.
`CANDIDATE_FOR_VALIDATION` does **not** mean deployable, approved or
economically proved. The tool does not inspect GitHub, evaluate workflow YAML,
authenticate supplied evidence, execute tests, change required checks or
measure actual provider billing. Inputs must be trusted local regular files;
invalid or excessive input and nonfinite arithmetic produce a structured HOLD.
The loader is not a race-proof filesystem custody mechanism. The exact
source/oracle and simulator checks elsewhere in CI Guard remain mandatory
for consequential changes.

## Decision record and rollout

Record: source revision | owner's objective | incumbent obligations and
measured baseline | three or more substantively assessed strategy families with rejection reasons | graph need or reason
against it | modeled vs observed costs | independent detectors | critical
path and first failure | unknowns | rollback | selected next experiment.
Use DISCOVER → JUSTIFY → SIMULATE → OPTIMIZE → PREPARE → PROVE → CUT OVER
→ OBSERVE (and ROLL BACK when necessary). Only comparable live outcomes
demonstrate ROI. If nothing is defensibly better, keep the current gate,
state the limitations, and avoid complexity for its own sake.

## Matched finite-trace economic sensitivity (optional)

Use `scripts/ci_matched_strategy.py --input <normalized-traces.json>` to
compare alternative grouping policies against exactly the same underlying
member outcomes and workload, before supplying economic estimates to the
existing strategy-fit preflight. This is not a scheduler, provider adapter,
causal estimator, or substitute for the v3 structural simulator. No random
draws occur; the analyst supplies each common scenario once.

Input schema v1 is an object containing `schema_version: 1`, exact full
lowercase Git `revision`, `scenarios` and `strategies`:
- Each scenario is `{id, members}`. Each member has
  `id, gate_seconds, extra_seconds, repair_gate_seconds, post_seconds,
  failed, urgent`. Gate cost is positive. All durations are nonnegative
  integer aggregate runner-seconds, except waits (elapsed seconds).
  Member extra work is supplied, e.g. infrastructure recovery; repair
  cost is positive only for a failed member and zero otherwise.
- Each strategy is `{id, kind, traces}`, where kind is direct, batch or
  speculative. Each trace is `{scenario, groups}` and covers the complete
  same scenario set. Groups are `{members, admitted, composite_seconds,
  extra_seconds, waits_seconds}`. Every scenario member occurs exactly
  once; waits map each member ID to its supplied elapsed staging delay.
  Admission must be explicitly true, not unknown or false; this is a
  declaration, not authenticated exact-tree admission evidence.
- A singleton uses the common direct gate and null composite_seconds.
  Direct strategies have zero strategy-specific extra work and wait.
  Batch groups of multiple members require positive composite gate cost
  and explicit extra work (including any invalidation or infrastructure
  recovery). If any member fails, charge the composite plus a full
  individual gate for every member and the failed members' repair gates.
  A batch singleton cannot add extra cost in this limited schema.
  Urgent members must bypass grouping, staging delay and strategy-specific
  extra work. Conflicts must be resolved into explicitly admitted groups
  or singleton fallback before using this lens.
- Speculative strategies use singleton gates and caller-supplied extra
  work, not guessed wasted gates. Supply only independently reasoned or
  evidenced overlap/invalidation costs; the lens does not predict them.
  Every postmerge obligation is charged per member, regardless of grouping.
  This is a deliberate conservative model and not an assertion that all
  providers land composites the same way.

Outputs include per-trace baseline, modeled cost and signed delta
(candidate minus direct), aggregate seconds and delta, the fraction of
supplied traces with strictly lower modeled compute, and mean/maximum
member staging wait including urgent bypass. Equal trace weighting is
not an estimated failure distribution. Totals weight by workload.
Identical direct strategies yield exactly zero delta. These outputs
cannot imply measured savings, latency, actual throughput, failure
probability, provider semantics or qualification. A scenario with a
positive modeled saving is an experiment lead, not permission to change
required checks. Preserve complete source, admission, independent
detectors and release custody with the existing strategy-fit and
scenario-simulation gates.

Use a trusted external host to derive and bind inputs to exact
provider/source evidence; the tool does not authenticate caller-supplied
data. Bounds: 4 MiB input, 100 scenarios, 100 members per scenario,
20 strategies, 100 groups per trace. Invalid inputs exit 2, with no
partial result. No network, file writes, CI dispatch or policy mutation.

Synthetic positive and negative controls:
```sh
python3 -B -m unittest discover -s examples -p 'test_ci_matched_strategy.py' -v
```


## Bounded matched capacity and queue sensitivity (optional)

The same `ci_matched_strategy.py --input` accepts schema v2:
`{schema_version:2, matched:<complete schema v1 document>, capacity:[...]}`.
Exactly one direct comparator, two to ten strategies and up to twenty
matched scenarios. Each capacity row is `{scenario,pools,members}`.
Pools have `{id,slots}` (1–100 simultaneous single-slot tasks).
Members have `{id,arrival_seconds,pool}`; every matched member appears
exactly once. A composite must share one pool; all group arrivals plus
declared waits must yield the same release instant. These are fixed
exogenous admission traces, not a batching policy generator.

The deterministic event model schedules ready tasks on fixed pool slots,
prioritizes urgent ready work without preemption, then earlier ready time
and stable input task order. Each aggregate runner duration is treated
as one serial slot reservation. Group extra work precedes the gate;
failed composites charge full split gates and repair; postmerge work
remains per member and is scheduled after modeled gate completion.
The existing v1 total accounting is independently reconciled exactly.
No cost from unexecuted work is subtracted as realized savings.

Report modeled runner and ready-queue seconds, member staging and gate/
lifecycle latency, first modeled failed-gate completion (scenario clock),
lifecycle makespan, failed composite work, supplied strategy extra work,
and paired deltas versus direct. Queue seconds are sums across tasks,
not wall-clock delay; gate latency includes staging and modeled repair.
Postmerge timing assumes immediate merge after gate; no provider queue
traffic, merge service, capacity changes, preemption, repair think time,
or speculative overlap/cancellation is predicted. Urgent bypass means
no added staging, not guaranteed zero wait on busy capacity.

Do not feed parallel aggregate job-seconds into this serial model and
claim actual critical path. Use a trusted workload abstraction whose
tasks are equivalent single-slot serial work; use the normalized scenario
graph for actual parallel job dependencies. Distinct OS/architecture
pools must remain distinct. Compare alternative capacity settings in
separate labeled sensitivity runs, not as measured equivalent hardware.
MODELED_MATCHED_CAPACITY is not observed throughput, bill, provider
semantics, approval or qualification. No execution or network access.


## Matched elapsed-window invalidation sensitivity (FR-17)

The same ci_matched_strategy.py --input accepts schema v3:
schema_version=3, matched (complete v1 matched document), windows.
Require exactly one direct and one speculative strategy, singleton
admissions and zero speculative group extra_seconds: invalidation is
computed rather than double-charged. Each window row: scenario, basis
(arrival-plus-span-proxy or historical-half-open), ancestry_complete
(true only for independent complete speculative ancestry), members.
Member rows: id, arrival_seconds, span_seconds, start_seconds,
end_seconds, predecessors. Every member appears once; predecessor IDs
must be earlier in the independently supplied queue order. List ALL
speculative ancestors, not just immediate dependencies. Urgent bypasses
are outside this speculative ancestry. A model of other dependency
semantics needs a separate explicit contract.

For proxy windows use arrival plus supplied staging wait and positive
elapsed span; historical start/end must be null. For historical windows
use actual supplied half-open elapsed start/end on a shared scenario
clock, with null span and start no earlier than arrival plus staging
wait. Do not infer queue delay or use aggregate compute as span.
Overlap requires max(start)<min(end) AND declared ancestry. Failed
predecessor overlap edges are potential invalidations in this limited
model, not authenticated invalidation events. Keep compute independent:
charge a full successor gate plus its fixed gate overhead per failed
edge, or once per affected successor under coalescing. Both use the
same matched exogenous outcomes, ancestry and elapsed intervals.
The original direct accounting includes repairs and postmerge work;
no additional postmerge cost or cancellation credit is assumed.
A successful trace has identical direct/speculative compute. Do not
interpret the two assumptions as proven bounds on cascading retries,
future invalidations, or actual provider costs. No rerun scheduling,
capacity or throughput prediction. If a real provider uses different
invalidation semantics, explicitly model and validate them before
adoption. Invalid coverage or mixed units exits 2 without totals.
Direct gating remains the default absent independent outcome evidence.


## Governed matched batching (FR-10/11/12)

Schema v4 wraps the existing v1 direct/batch matched trace document:
schema_version, matched, input_basis (attributed-member, cohort-proxy or
synthetic-sensitivity), evidence, scenarios, plans. Exactly one direct
comparator; use v3 for speculative overlap. All outcomes are fixed.
Scenario rows: scenario, members (id, cause, evidence, gate_obligations,
post_obligations), incidents (id, kind, affected_members, evidence).
Causes: none/deterministic/infrastructure/conflict/unknown; unknown cannot
be called attributed. Incident kinds: conflict/invalidation/infrastructure.
Each policy plan: strategy, traces; trace: scenario, groups, incident_effects.
Every incident has one effect row (id, charges, reason) per strategy.
Charges list affected group members and positive seconds, summing exactly
to that group's declared extra_seconds; empty charges explicitly mean no
modeled effect. The v1 admission/urgent rules still apply, so direct has
no added staging/extra. Match exogenous incidents before pricing policies;
do not invent policy-specific random histories.

Every composite group requires one receipt: members, tree (exact candidate
tree), gate_obligations (exact union of independent member gate obligations),
evidence, resolution (none, split-full, retry-composite), resolution_tree,
resolution_seconds, resolution_obligations, post_policy (per-member or
per-composite), post_seconds, post_obligations (exact union). Failed
composites charge split full member gates/repairs or a full new composite
gate. Only infrastructure failure can retry the same tree. A full retry
has its own positive cost and exact gate roster; the declared retry is
a modeled successful resolution, not actual acceptance. For none/split,
resolution tree and seconds are null, roster empty. Per-member post
charges retain frozen costs; post_seconds null. Per-composite post is
only supported after successful initial composite, with explicit cost
and exact post obligation union. Independently validate shared obligation
semantics and exact-tree custody, including source-to-tree derivation
and unique member obligations; a syntactically exact hash is not proof.

Outputs: per-trial deltas; equal-weight finite mean, population standard
deviation, min/max and nearest-rank p95; matched win/tie/loss counts and
fractions; exact rational mean trial cost ratio and ratio of mean costs;
all-member and batched-only staging distributions (null if no batch).
No population confidence or universal break-even threshold. Proxy or
synthetic inputs carry explicit caveat; direct default until independent
validation even when attributed. No adoption based only on a modeled win.
No provider/custody authentication, actual savings or authority.
