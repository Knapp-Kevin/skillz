# Evidence-led CI strategy and continuity

Read this when a consumer requests material pipeline optimization, resource-aware native partitioning, batching/reuse, historical cost attribution or a multi-turn repair. This is a supplement to the existing [normative procedure](../procedure-contract.md), [strategy fit](strategy-fit.md), [outcome readiness](outcome-readiness.md) and [results proof](results-proof.md), not a second orchestration or approval system.

## Choose the mechanism from evidence, not convention

Before costly qualification, resolve the mandatory known-change impact preflight in [outcome readiness](outcome-readiness.md#mandatory-known-change-impact-preflight); a known docs-only full-matrix recurrence is a blocking missed obligation even if the rest of the pipeline improved. Before costly qualification, freeze the exact source, canonical objective, owner-approved economic/latency thresholds, independent obligation multiset, authority and host constraints. Inventory every terminal command, test-internal phase, retry, pre/postmerge and release-forward path. Rank bottlenecks by observed phase time, repeated work, first useful failure and critical path; classify measurements as OBSERVED, EMULATED, ESTIMATED or UNKNOWN. A real idle-wait fix is not evidence that the total workload objective was met.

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

1. Read actual workflows and local conformance oracles; use [source reconciliation](source-reconciliation.md), [cross-workflow deduplication](cross-workflow-deduplication.md) and [scenario simulation](scenario-simulation.md) for graph and seeded detector coverage. Unsupported semantics stay HOLD. Compare at least two assurance-preserving alternatives on the same frozen obligations.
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
