# P0: normalized whole-workflow scenario simulation and conformance-oracle agreement

## Use only after exact-source DISCOVER + JUSTIFY

CI Guard remains a **single standalone skill with one public SKILL.md**.
The canonical [cross-workflow command auditor](../scripts/ci_overlap.py)
is still authoritative for expanded nested verification command
deduplication. The existing [one-pass self-repair](one-pass-self-repair.md)
owns full inventory, draft readiness, actual cost diagnosis and
governed cutover.

This component is a **new optional SIMULATE phase** between read-only
justification and choosing a one-pass repair plan. It is not a
replacement for the other tools or a second overlap auditor.
For pathological CI, SIMULATE is required before paying for a full
repair qualification. For a trivial independent CI question, use the
lightweight existing components without creating elaborate paperwork.

Before preparing the normalized manifest, collect the **actual**
source files and exact SHA, trigger and paths behavior, reusable job
calls, conditional outputs, matrices, nested scripts/recipes,
terminating verifiers, on-repository conformance tests that police
workflow conditions, current branch/ruleset and normative release
requirements. Ensure each declared job `condition` and `needs`
agrees with the current test-oracle expectation. If a static YAML
validator's older allowlist rejects a legitimate new draft guard or
silently accepts a security bypass, diagnose **VALIDATOR_DRIFT**
and HOLD for explicit test repair. Never delete the conformance test
to make the simulation look green.

## Bounded, offline normalized simulation

The bundled standard-library
[ci_scenario.py](../scripts/ci_scenario.py)
takes a caller-authored JSON manifest. Schema v3 retains
separate side-effect inventories for forward/tag/regeneration/publication. It neither parses arbitrary
GitHub expressions nor executes workflow code, uses a shell, installs
dependencies, reads private projects, mutates branch protection or
publishes artifacts. It processes at most 1 MiB and requires two to
four explicitly declared candidate graphs and one to 64 scenarios.

```sh
python3 scripts/ci_scenario.py --input examples/ci-scenario-fixture.json --require-pass
python3 -B -m unittest discover -s examples -p 'test_ci_scenario.py' -v
```

A **trusted host must derive** the graph from the full exact revision,
not from an AI guess, untrusted PR body or a selectively copied
workflow. A declared `inventory.complete:true` or
`status_checks.success` is not an authenticated GitHub receipt.
The simulator returns
`real_provider_semantics_authenticated:false`,
`host_execution_proven:false`, `observed_runner_savings:NOT_MEASURED`,
`observed_critical_path_delta:NOT_MEASURED` even on
`STRUCTURAL_PASS`.

An unmapped normative obligation route or an obligation-set mismatch is a
structural HOLD even when the scenario was expected to fail. An expected
negative cannot excuse a malformed assurance inventory. Standalone
simulation can explore negative-only cases; consolidated readiness requires
matched full-ready positive and executed failure controls.

Supported *normalized subset v3* (v1/v2 inputs require explicit migration):
- Trusted-normalized path patterns only: exact path, `**` (all), or\n  `prefix/**` (descendants). Other GitHub minimatch forms are unsupported\n  and must be normalized by the host or HOLD.\n- Explicit bounded dispatch propagation from a source `role:other` job
  declaring `dispatch_target` and `emitted_event:dispatch` to a receiver
  workflow with `events:[dispatch]`, `trigger_from` and
  `token_semantics:EXTERNAL_DISPATCH_DECLARED`. A virtual event predecessor
  defers scheduling until emitter success; no cross-workflow GitHub `needs`.
- Declared event and changed-path matching, including separate
  draft, ready, push, release, dispatch and cancellation scenarios;
  explicit route-specific job eligibility;
- Same-workflow, acyclic `needs` and four simple explicit
  conditions: success/always/needs_failed/needs_skipped;
- Explicitly expanded fixed or previously evidenced matrix shards;
  optional dynamic source with exact current revision and a real
  producer dependency, never guessed output fanout;
- Single-run artifact producer and dependent verifier obligations;
  independent-lane runtime export guard presence and planted
  unexpected direct/cached artifact-export attempts;
- Exact source revision, required status conclusion and provenance
  kind; source-oracle `if`/needs agreement, unique terminal verifier
  obligation per platform/trust/shard and a separate policy gate that waits on its own same-workflow\n  prerequisites; cross-workflow required contexts are only\n  caller-declared policy input, not direct `needs`;
- Separately required named forward/tag/regeneration/publication side
  effects, where loss, failure, duplication or unapproved work is a HOLD
  regardless of whether a PR qualification gate is expected;
- Scheduled/failed/skipped/cancelled job states, estimated runner-job
  seconds, longest declared DAG path and earliest declared failure.
  These are **counterfactual estimates**, not provider billing.

**Unsupported semantics fail closed**: raw GitHub `if` expressions,
unknown `workflow_call` bindings, ambiguous `workflow_run`/
`repository_dispatch` propagation, token-trigger/permissions behavior,
undeclared dynamic matrix output, unknown job dependencies, cross-
workflow `needs`, scripts with hidden verifier/export effects and
unmapped release/native/status requirements. Do not emulate complex
provider behavior through an unsafe expression interpreter. Mark
`UNSUPPORTED_SEMANTICS` / HOLD and request narrow independent host
verification.

## Why two graphs instead of a prettier single workflow

The bundled fully fictional eight-workflow fixture compares a
**blanket artifact barrier** against a **split independent/dependent
lane** on the same normative obligations and same source revision.
Each graph separately executes its required lint, independent
checks, native/security checks, reproducibility and two matrix
proof shards. The artifact producer may succeed, fail or be skipped
in the lightweight route.

The split graph's independent check can begin immediately while the
producer runs. A blanket barrier delays it without any extra
failure detection. The fixture estimates equal total runner-job
seconds but **a longer critical path for the blanket graph**.
This is an example of why removing a paid wait or fewer runners is
not proof of faster time-to-green. Do not automatically choose a
winner from estimated numbers alone.

The simulator deliberately fails:
- a draft defer or stale same-SHA context treated as real acceptance;
- an absent, failed, skipped, cancelled or spoofed required status;
- a single failed proof matrix shard hidden by green sibling shards;
- a duplicate identical platform/trust detector or lost required job;
- an `if`/needs changed without its conformance oracle;
- a dependent job that lacks an explicit `needs` edge to its producer;
- an apparently independent CI lane that calls the shared artifact
  export API, or loses its fail-fast CI-only guard;
- an intentionally skipped producer blocking valid lightweight tests;
- a green publication claim without separately run native/release
  obligations;
- a missing, failing, duplicated or unexpected forward/tag/dispatch side effect;
- an uninspected workflow, stale or cross-revision source input, or
  unmodeled provider trigger chain.

The in-package [55 executable regression cases]
(../examples/test_ci_scenario.py) exercise these failures. Written
cases are not an independent consumer host trial.

## Phase handoffs and acceptance

1. **DISCOVER:** versioned `ci-inventory.json` created by the
   authorized host with exact source/complete paths, conformance
   oracles, authority boundary, missing sources and expiry.
2. **JUSTIFY:** authoritative execution-obligation ledger from the
   canonical overlap checker, independent platform/trust/release
   reasons and negative controls.
3. **SIMULATE:** versioned normalized manifest plus
   `scenario-results.json` with two candidate graphs, 8+ workflows
   where relevant, source-matched status scenarios, per-job results,
   unsupported semantics, aggregate estimates and explicit HOLD.
4. **OPTIMIZE:** compare actual unique detection, earliest failing
   verdict, estimated critical path, runner-job minutes, isolation and
   policy migration separately; document a Pareto tradeoff. A trial
   with invented timing cannot prove cost savings.
5. **PREPARE / PROVE / CUT OVER:** one coherent draft change, no
   expensive draft allocation, source and conformance tests, protected
   status/phase negative controls, owner-approved policy/ruleset
   changes and final exact-head qualification. Re-run the final
   simulator against the *actual* proposed workflow and test-oracle
   source before CI costs.
6. **OBSERVE / IMPROVE / ROLL BACK:** real before/after provider
   receipts for trigger/job dispatch, artifact custody,
   failure propagation, unique obligation and required contexts.
   Compare billed runner minutes **and** longest qualification
   path separately, then accept or rollback.

Each handoff includes `source_sha | input_digest | evidence state
(OBSERVED/EMULATED/ESTIMATED/UNKNOWN) | exact authority | uninspected
paths | blockers | expiry`. The Python checker does not calculate
or authenticate these external digests for you.

The distinction between *presence of a CI-only fail-fast artifact
export guard* and *its runtime enforcement* is especially important.
A manifest flag is not sufficient to claim future test code cannot
silently export. A consuming host must plant an indirect
export-request test **without** updating its static partition map,
verify fail-fast rejection in the independent lane, and preserve
ordinary local developer and producer-skipped paths.

**Completion of the skill source** requires merged exact-source
code, current-version executable tests, correct registry/rights
pins and independent source evidence. **Completion of a consumer CI
optimization** separately requires provider-verified full paths,
required statuses, actual runner allocations, trustworthy timestamps,
non-full-path preservation and measured cost/critical-path receipts.

## Normalized v2 side-effect obligations

A design declares `normative_side_effects` by event; a scenario independently
lists `required_side_effects` from reviewed repository policy. Every
`role:other` job declares `effect_kind` (`forward`, `tag`, `regenerate`,
`publish`, or `internal`). Externally consequential jobs give their action
an explicit `side_effect` identity; purely internal jobs declare no external
effect. Each required effect must have **exactly one successful** eligible
execution. The source simulator fails closed if it is absent, failed, duplicated,
unexpected or conflicts with normative policy, even where the PR qualification
gate intentionally does not run on a release/push/dispatch event.

This avoids accidentally deleting forwarding or tag validation merely because
those jobs do not contribute unique terminal verifier obligations. Neither the
JSON input nor its success output authenticates GitHub's dispatch semantics or
authorizes publication: release and token-trigger effects still need real host
receipts, safe permission checks, independent policy qualification and owner
authority. Do not infer actual side effects from synthetic simulation.

## Source validation before any host qualification

Use the [bounded source and conformance-oracle reconciliation]
(source-reconciliation.md) with the same exact normalized v3 revision.
Its read-only, text-only supported subset compares every source job,
literal `if` guard, `needs`, runner, complete workflow inventory,
SHA-256 file digests and Python AST test assertion anchors. A stale
guard/oracle, forgotten workflow or unsupported YAML must HOLD,
not be silently resolved by trusting the hand-authored scenario.
Run compiled/source local conformance tests independently; this
static subset does **not** prove GitHub effective condition semantics.

## Transition from synthetic scenario to observed host receipts

The normalized simulator **never** proves GitHub provider behavior.
After structural source qualification, the optional
[host run/job reconciliation method](host-reconciliation.md) compares a
selected scenario's exact source and scheduled jobs to supplied offline
or explicitly authorized, direct GitHub run/attempt-job receipts. It
requires exact workflow path/event/run identity, per-job outcome parity
and run-level conclusion consistency, and distinguishes supplied
observations from direct API reads. No `STRUCTURAL_PASS` or
`HOST_JOB_RECONCILED` can prove dispatch causality, old-path retirement,
branch protection, release actions or billing without separate receipts.

## Normalized v3 cross-workflow event modeling

The source job must be `role:other`, declare a matching receiver workflow
ID in `dispatch_target` and `emitted_event: dispatch`. The recipient
workflow declares `events: [dispatch]`, `trigger_from: source-job-id`,
and `token_semantics: EXTERNAL_DISPATCH_DECLARED`. Its jobs list
`eligible_events: [dispatch]`. This is a **virtual scheduling edge**,
not the GitHub `needs` API. Source fail/cancel/skip never allocates
downstream jobs. Receiver cycles, an unknown sender, missing or
contradictory dispatch target and unsupported token semantics HOLD.

A normal-form declaration cannot establish real GitHub `GITHUB_TOKEN`
event propagation, dispatch endpoint permissions, branch registration,
provider receipt custody or release/publication authority. Simulated
edges always report `provider_authenticated:false`, and the run
returns `event_chains_provider_authenticated:false`. Zero modeled
dispatch-transport delay is an estimate, never a hosted latency claim.
The consuming owner must independently authenticate source and destination
run IDs, dispatcher token, provenance, permissions, branch/ruleset,
release controls and actual host behavior before cutover.


## Native partition coverage and receipt reconciliation

For a native workload split, use the existing simulator's optional read-only
mode `python3 scripts/ci_scenario.py --native-partition manifest.json --require-pass`.
This is a separate structural/receipt check, not a provider scheduler. Supply
an independently frozen workspace inventory (including doctests and distinct
platform/target identities), a proposed lane roster and, after authorized
execution, the actual per-lane receipt roster. The caller verifies provenance,
provider identity, full artifact inventory and byte digests outside this tool.

Schema v1: `{schema_version,source_revision,inventory,lanes,run,receipts}`.
Each inventory item is `{platform,target,kind,test,occurrence}` (kind test or
doctest; positive integer occurrence distinguishes repeated instances).
Each lane is `{id,platform,items}`. IDs use ASCII letters, digits, hyphen or
underscore. No duplicate, missing, foreign or wrong-platform assignment.
A plan-only input sets run and receipts to null. Its result is
NATIVE_PLAN_COVERAGE_MATCHED, never execution evidence. After execution,
run is `{run_id,attempt}`; each receipt is
`{lane,source_revision,run_id,attempt,job_id,artifact_path,conclusion,
test_exit_code,monitor_status,items}`. Exact expected per-lane membership
and distinct job IDs are mandatory; artifact path must be native/<lane>.json
(the name is checked, not opened). Success requires the actual test exit 0
and successful conclusion. Advisory monitor status ok/failed/not_run is
reported separately; it cannot replace verifier status. One run/attempt only;
reconcile carried successes using the existing host-reconciliation contract
before proposing a future explicit multi-attempt extension. Do not silently
combine attempts. NATIVE_RECEIPTS_RECONCILED_AS_SUPPLIED is a consistency
result only, not native qualification or artifact-byte verification.

The tool cannot authenticate independent inventory or receipt content, infer
missing workspace tests, inspect actual artifact bytes, or establish runtime
resource isolation. Use trusted host inventory/receipt derivation and planted
resource contention, process-local cache/lock and monitor-exit controls on an
authorized real host. Missing evidence HOLD; no host execution or measured
savings claim. Bound: 1 MiB JSON, 128 lanes and 4096 items per roster. A valid
but discrepant manifest returns HOLD (exit 3 with --require-pass); malformed
input exits 2. A host without Python performs the same set reconciliation
manually and records unexecuted checks honestly.

## Independent enumeration and resource evidence (optional)

Extend native-partition reconciliation with separate bounded JSON files and
externally recorded SHA-256 values:

```sh
python3 scripts/ci_scenario.py --native-partition partition.json --inventory-evidence inventory.json --inventory-sha256 <digest> --resource-evidence resources.json --resource-sha256 <digest> --require-pass
```

Supply either or both evidence pairs. Never obtain expected digests by
re-hashing untrusted files and calling that authentication. The tool checks
actual file bytes against the caller's expected digest, not provenance.

Inventory schema 1: source_revision, schema_version, roster_origin,
enumerator_origin, planner_origin, targets, listings. Origins must be
separately declared; different labels do not prove independence. Each target
has platform, target, kind (test/doctest). Each listing repeats those fields
and adds source_revision, exit_code, complete, count, names (ordered string
list, including repeated names). Every roster target requires its own complete
successful listing, including zero-test targets. Derive occurrences per target
and test name; reconcile exact identities against the partition. Missing,
foreign, failed, stale, incomplete or count-inconsistent listings HOLD.
The trusted consumer derives the roster from actual workspace configuration
and independently obtains full target-aware listings; the adapter does not
run a test discovery command or verify that the roster includes every target.

Resource schema 1: source_revision, schema_version, run_id, attempt, domains,
requirements, observations. Each domain has id, clock, slots, memory_mib;
each requirement has lane, domain, exclusive_keys; each observation has lane,
job_id, domain, clock, process, start_ms, end_ms, slots, memory_mib,
guard_scope (domain/process/none), exclusive_keys. Supply a separately
reviewed domain and lane resource policy and actual same-attempt observations.
Use one comparable elapsed clock per domain, half-open intervals and integer
reserved CPU slots and MiB, not observed usage. A domain-wide exclusive key
requires a domain guard, not a per-process mutex. Overlapping reservations
beyond declared capacity or overlapping exclusive keys HOLD the resource
claim. Missing/foreign lanes, clocks or job IDs cannot pass. Cross-domain
resource identity and actual clock/guard semantics require independent host
evidence. Advisory monitor results do not override actual native test exit.

When either explicitly requested evidence check holds, --require-pass exits
3 with the original partition_status preserved separately. Digest mismatch,
invalid evidence or malformed inputs exit 2. A passing resource reconciliation
is not proof of actual runtime isolation, measured memory/swap pressure, host
execution or qualification. Plant real cross-process contention, cache/lock
scope and monitor-exit controls in a separately authorized consumer host.
No shell, test discovery or runtime commands are executed by this adapter.


## Lane health and phase evidence (FR-13/15)

Run the separately pinned multi-run diagnostic:

```sh
python3 scripts/ci_scenario.py --lane-health health.json \
  --health-sha256 "$PINNED_HEALTH_SHA256" --require-pass
```

Schema v1: schema_version, policy_origin, policies, expected,
observations. Owner policy rows: lane, comparison_sha256 (independently
established comparable workload, host, toolchain, cache, limits and
measurement scope), timeout_ms, timeout_warning_bps (1..9999),
min_available_memory_bytes, max_swap_bytes. Compare integer duration
against timeout fraction in basis points; memory at/below floor and
swap at/above ceiling warn. Freeze the independent expected roster:
lane, run_id, attempt, job_id, source_revision, comparison_sha256.
Each observation repeats those fields and adds outcome (success,
correctness-failure, timeout, oom, other-failure, cancelled, skipped,
held), duration_ms, min_available_memory_bytes, peak_swap_bytes
(nonnegative integers or null), telemetry_complete, phases.
Incomplete telemetry or incomparable identity HOLD; no unknown zero.
A single warning recommends profiling the dominant case, not raising
limits. Two distinct comparable warning run IDs (not rerun attempts)
or correctness/timeout/OOM failures recommend design reopening; a
non-success outcome never qualifies. No automatic resource changes.

Phase rows: id, basis, method, duration_ms, evidence_sha256. Direct
measured: direct-monotonic or direct-instrumentation; inferred:
completion-interval or serialization-inference. Unknown: unavailable
method and null duration/digest. Label every result without promoting
inferred timing to measured. Do not add phase durations or select a
critical path without independent phase coverage, clock and overlap
evidence; this diagnostic is not a profiler. It does not authenticate
telemetry, causality or comparison basis. Preserve and independently
review raw observations; no automatic timeout, memory, swap or
concurrency changes. Reopen is a recommendation, not a mutation.
Pinned input failure exits 2; --require-pass returns 3 for HOLD.
