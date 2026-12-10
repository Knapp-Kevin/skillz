# Evidence-led CI strategy and continuity

Read this when a consumer requests material pipeline optimization, resource-aware native partitioning, batching/reuse, historical cost attribution or a multi-turn repair. This is a supplement to the existing [normative procedure](../procedure-contract.md), [strategy fit](strategy-fit.md), [outcome readiness](outcome-readiness.md) and [results proof](results-proof.md), not a second orchestration or approval system.

## Choose the mechanism from evidence, not convention

Before costly qualification, resolve the mandatory known-change impact preflight in [outcome readiness](outcome-readiness.md#mandatory-known-change-impact-preflight); a known docs-only full-matrix recurrence is a blocking missed obligation for the overall optimization even if the rest of the pipeline improved. A necessary separately scoped corrective delivery follows the outcome-readiness boundary and does not resolve the broader obligation. Before costly qualification, freeze the exact source, canonical objective, owner-approved economic/latency thresholds, independent obligation multiset, authority and host constraints. Inventory every terminal command, test-internal phase, retry, pre/postmerge and release-forward path. Rank bottlenecks by observed phase time, repeated work, first useful failure and critical path; classify measurements as OBSERVED, EMULATED, ESTIMATED or UNKNOWN. A real idle-wait fix is not evidence that the total workload objective was met.

| Candidate | Applicability | Disconfirming case / hold |
| --- | --- | --- |
| Direct exact-head qualification | Default when no safer material gain is demonstrated | Repeated equivalent executions, measured meaningful cost or latency opportunity |
| Early gate / selective artifact consumers | Independent required work can start early; a credible detector prevents downstream waste | Blanket barrier delays useful failure; stale artifact, hidden consumer or skipped producer produces false green |
| Runtime/harness tuning or process isolation | Phase attribution distinguishes compiler workers, harness threads, nested pools, CPU quota, RAM, I/O, process-local caches and locks | Lower thread cap slows workload; isolated tests recompute expensive fixtures; resource guard is per process not cross-process |
| Resource-aware native partitioning | Independent workspace inventory; exact per-lane multiset by target and obligation, doctests and fail-closed aggregate | Same total but wrong lane, duplicate/foreign/missing/failed receipts, producer absorption or missing target |
| Coalescing/batching/speculation | Same source-bound obligations, compatible changes, explicit urgent bypass and policy-approved grouping; measured or modeled failure/recovery and queue terms | Composite failure forces full split, correlated defects, merge wait exceeds benefit, postmerge or release obligation omitted |
| Cache, same-source retry or cross-source reuse | Proven input/host/toolchain/trust and attempt identity; retained artifact custody; exact current-head aggregate | Partial page read, stale receipt, changed source, wrong origin, hidden input, deterministic failure or missing independent proof |

For each option record the claim, evidence source/version, applicability, counterexample, projected tradeoff, actual outcome or NOT_MEASURED, decision and reopen trigger. Retain negative experiments. Do not transfer provider semantics or paper effect sizes across platforms. Maintain separate compiler/harness/fixture timings and native/release/security obligations.

## Evidence path through existing tools

1. Read actual workflows and local conformance oracles; use [source reconciliation](source-reconciliation.md), [cross-workflow deduplication](cross-workflow-deduplication.md) and [scenario simulation](scenario-simulation.md) for graph and seeded detector coverage. Unsupported semantics stay HOLD. Compare at least three substantively assessed strategy families on the same frozen obligations before one-run readiness (the incumbent and assessed rejections may count; only the selected replacement must be eligible). Follow the conservative comparison-breadth contract in [outcome readiness](outcome-readiness.md).
2. Route exact attempt/page evidence through [host reconciliation](host-reconciliation.md). The optional [cost model](../scripts/ci_cost_model.py) accounts for normalized allocation and dated SKU price sensitivity, never actual billing. Verify provider origin and raw pages outside the tool; keep public/private capacity mismatch, credits, storage, invoice and self-hosted TCO separate. Do not change budgets or spend authority.
3. Use [matched finite traces](../scripts/ci_matched_strategy.py) for equal-input grouping sensitivity. This is a declared finite-trace comparison, not a scheduler, measured benefit or universal failure distribution. Pair comparable independent run IDs through [strict comparison](../scripts/compare_ci_runs.py) and [results proof](../scripts/ci_results_proof.py); shared baseline reuse is not additive independent evidence. Unknown billing stays unknown.
4. Use [strategy fit](../scripts/ci_strategy_fit.py) and [readiness](../scripts/ci_readiness.py) to decide the next bounded experiment, not to authorize it. Compare total lifecycle allocation, critical path, first failure, release continuity, resource pressure and maintenance. Prove every retained unique detector; direct qualification remains default when benefit is unproven. Keep accepted no-adoption decisions with reopen predicates.

For optional governance-engine integration, use the [private advisory handoff](outcome-readiness.md#optional-portable-governance-engine-handoff-schema-v1). It recomputes existing readiness against independently selected source and objective bindings; it cannot authorize operations or replace authenticated host evidence. No engine connection is required.

Every helper is optional and read-only unless its own explicit contract says otherwise. A host without script execution can inspect source and reconcile declared evidence manually under the same rules; it cannot claim an executed test or provider observation. A missing input or unsupported host capability blocks the affected claim, not all safe work. No external policy engine, internet access, install or separate skill is required for manual reasoning. Actual provider operations, credentials, writes and costs require independent authority.

## Runner Capacity Guard (disk-first component)

For ENOSPC, disk quota or inode failures and large native builds, use
the [runner disk capacity preflight](host-reconciliation.md#runner-disk-capacity-preflight).
Capacity is a per-runner, per-backing-domain constraint, not organization
artifact/cache billing. Compare build output, extraction overlap, cache
restore, concurrent compilation and retained evidence before expensive
dispatch. Do not count free space on another mount as available or assume
a cleanup is safe. The existing Agent Workspace Footprint Assessor is an
optional separate capability for persistent agent-owned workspace inventory;
neither skill grants cleanup authority. The CI Guard component works alone
with manual evidence. Use phase-bound sampled pressure reconciliation
after a separately authorized run; retain every reserve breach and label
unsampled peaks unknown. An optional one-shot POSIX sampler provides raw
filesystem metadata without starting workloads; the optional effective
capacity bridge reconciles complete independently declared quota bounds
against the raw read windows. The window-aware trace recomputes those
bundles and checks phase-edge proximity, baseline and worst-case sample
gaps without manufacturing simultaneous instants. Quota provenance and
actual clock identity remain independent host duties. The optional conditional
allocation lifetime forecast evaluates earliest allocation/latest release,
retained outputs, independent consumers and simultaneous writers; preserve
the original conservative forecast. Phase timing alone cannot justify reclaim or
overlap discounts. Use the separate [persistent storage exposure lens](host-reconciliation.md#persistent-artifact-and-cache-storage-exposure)
for artifact byte-time and per-repository hourly cache peaks; never infer
billing from local disk measurements or a current object listing.
Compare matched cache retention/rebuild scenarios with the same workload,
artifact lifetimes and obligations, explicit compute/transfer rates and
per-job latency budgets. A lower modeled cost is not measured savings.

## Reconcile the canonical DOD across turns

At each material action or continuation, read the approved live definition of done (DOD), revision and exact current refs. Keep one criterion ledger, not a parallel task database. For each criterion preserve its acceptance predicate, exact source, evidence pointer and tier, state, blocker and next authorized step.

Use NOT_STARTED / IN_PROGRESS / BLOCKED / DONE_SOURCE_STAGE / DONE_VERIFIED / INVALIDATED / OWNER_WAIVED. DONE_SOURCE_STAGE does not satisfy a merge, provider or consumer outcome predicate. OWNER_WAIVED needs an explicit scoped decision, not a substitute green receipt. Invalidate only affected evidence when identity, policy or inputs change. Keep already qualified work at the unchanged scope; do not rerun it merely because another attempt exists. A stale checklist must be corrected from current exact evidence, not from narrative comments.

After commit, PR transition, native receipt, merge or observed outcome, reconcile the canonical tracker in the same authorized action. If no tracker write tool or permission, provide the exact proposed update and HOST_ACTION_REQUIRED. Resume at the first authorized incomplete criterion. Ambiguous mutation response: read authoritative state and exact tree/parent/operation custody before retry; never blindly duplicate the mutation. Distinguish interim safety correction, whole objective, accepted deferral and measured benefit.

Before an expensive run, freeze readiness at the actual candidate head and execute cheap exact-head checks, including the conformance oracle. When instrumentation is advisory, preserve actual verifier status and isolate tests from live environment and recorder state. No successful simulation, historical green, transport success, draft skip or unexecuted matrix establishes acceptance. Follow existing [readiness](outcome-readiness.md) and [cutover](one-pass-self-repair.md) requirements.

## Portable acceptance examples

- A cheap artifact-wait fix leaves a known duplicate verifier and repeated harness startup; HOLD substantial optimization credit until the primary objective has been compared.
- Same aggregate native job count but a test moves to the wrong target; HOLD even when every displayed status is green. Use the [native partition mode](scenario-simulation.md) for executable plan and same-attempt receipt membership reconciliation; require independent inventory and actual host custody before native qualification.
- A batch saves allocation in successful traces but costs more after split and repair, or delays an urgent member; retain direct or narrow candidate, not unconditional batching.
- A partial provider read looks successful; no evidence, retry whole bounded read or execute fallback. Shared-control run IDs cannot increase independent sample count.
- A prior merged source stage is still unchecked in the DOD; reconcile from exact evidence without repeating it. A source commit without host gate remains source-stage only.
- Missing Python or provider access: preserve the same acceptance predicates and return manual evidence/NOT_RUN/HOLD, never weaken controls.

These are instruction-level scenarios, not observed agent tests or provider replay.


## Governed empirical requirements register (external trial #861)

Use this register at intake, after each material change and before claiming
completion. The IDs refer to the anonymized transfer in the maintainer
issue, not to any consumer. Source controls below are implemented or partial
at this revision; none implies native/provider acceptance. Freeze the
actual consumer's requirement/obligation roster, evidence and applicability
separately; unaddressed applicable requirements HOLD completion. For each
row keep source revision, expected predicate, positive/refuse test,
private receipt digest, state, blocker and next action. Mark N/A only with
explicit rationale and authority, never because evidence is missing.

| Requirement | Existing deterministic path / outstanding work | Acceptance IDs |
| --- | --- | --- |
| FR-1 membership | cost replay exact frozen runs/attempts/pages; acquisition independent | AS-1 |
| FR-2 row validity | cost model strict types/source/terminal/allocation and priced SKU; replay requires rate | AS-2, AS-7 |
| FR-3 allocation | cost model runner assignment, unallocated wait proxy and negative interval count | AS-3, AS-4 |
| FR-4 carried executions | fixed-corpus independent stable lane binding, UTC, per-attempt uniqueness, metadata | AS-5, AS-6, AS-13, AS-16, AS-17, AS-21 |
| FR-5 attempt reporting | separate enumerated, represented and empty-run counts | additional empty-run control |
| FR-6 corrections | pinned temporal allocation and complete accounting restatement ledgers; changed context explicitly separated, original preserved | additional delta/control |
| FR-7 terms | four explicit dated equal-duration pricing models, allocation/rounded equivalents/compute equivalents separated from unavailable billing | AS-7 |
| FR-8 rates | dated SKU cards, policy periods and cross-period/retrieval-date sensitivity flags | additional cross-period control |
| FR-9 self-hosted | separate platform compute equivalent and scoped TCO, unknown retained, security review required | AS-8 |
| FR-10 matched batching | governed matched v4 finite spread, win/tie/loss, both ratios and all/batched staging tails; v3 speculative sensitivity separate | AS-14 |
| FR-11 attributed inputs | v4 explicit attributed/proxy/synthetic basis, common cause and incident rosters, direct default until validation | AS-9 |
| FR-12 composite custody | v4 declared exact composite tree/obligation receipt, split or complete retry and postmerge policies; actual custody independently verified | additional composite control |
| FR-13 lane warnings | pinned multi-run lane health thresholds, incomplete/comparability HOLD, distinct-run reopen and profile recommendation | AS-10 |
| FR-14 inventory join | native_partition/native_inventory exact lane, target and doctest membership | AS-11 |
| FR-15 inferred timing | typed measured/inferred/unknown phase evidence and method consistency in lane health; independent profiler/coverage required | AS-12 |
| FR-16 integrity | fixed replay pins all input bytes and expected full accounting report | AS-15 |
| FR-17 temporal units | matched schema v3 half-open elapsed windows, independent ancestry and distinct per-edge/coalesced charging; no provider invalidation proof | AS-18, AS-19, AS-20 |
| FR-18 scopes | pinned four-scope replay with per-execution/PR/global conservation and same-scope comparison; independent attribution/consumer evidence required | AS-22, AS-23 |

P0 known cheap-change recurrence: mandatory impact preflight, whole-graph
modeled lifecycle replay and closure ledger are implemented; actual branch
rules, independent prose claim oracles, provider cancellation, release
custody and matched full-lifecycle measurements remain required. The
normalized model is advisory, not a proof of real routing.

Execution sequence: freeze objective, exact source and requirement roster;
collect independent provider run/lane inventory and raw page evidence;
replay fixed corpus; preserve baseline and corrections; identify serialized
critical unit and resource guard; compare matched strategies with full
custody and event graph; run readiness and real conformance negatives;
obtain authority for one bounded exact-head qualification; reconcile
merge, postmerge/release and actual resource outcomes; reopen on negative
evidence. The next step is the first applicable unmet acceptance predicate,
not the next arbitrary optimization. A missing tool uses equivalent manual
predicates with NOT_RUN, never a green synthetic receipt. Keep all
provider-specific facts and dated assumptions explicit.


The [full empirical transfer completion replay](outcome-readiness.md#full-empirical-transfer-completion-replay) now recomputes the fixed FR/AS control roster and checks independent contract pins, cross-control source/scope/identity and known obligation consistency. It is a declared-evidence reconciliation gate, never actual completion. Do not skip independent external acceptance or confuse a synthetic acceptance case with a native consumer outcome.


Release scope freeze: land the existing 18 requirements and 23 acceptance scenarios plus the P0 recurrence controls. Only correctness, evidence-integrity, packaging or usability defects in this scope block source release. New telemetry collectors, additional optimization modes and generalized orchestration are follow-on work, not moving acceptance targets. Independent consumer outcome and provider claims remain unqualified until real evidence is available.


**Additional case-study transfer (FR-DOC-1 through FR-DOC-4):** The [documentation delivery procedure](change-classification-and-budget.md#case-study-transfer-low-latency-documentation-delivery-fr-doc-1-through-fr-doc-4) records the later acceptance addenda, including full producer success/framing, audited non-README paths and assets, minimum sufficient real obligations, cumulative qualified anchor lineage/renewal and actual full-lifecycle delivery speed. This is within the existing P0 release scope. The planner's optional scripts and consumer conformance checklist support it; actual host evidence remains NOT_RUN until observed. No application or additional orchestration is required.
