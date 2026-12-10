# CI Guard: normative procedure contract

Mandatory bundled procedure. Read applicable sections before deciding or changing CI. Relative links resolve from this package root. Missing or inaccessible required guidance is HOLD, not permission to omit a safeguard.

**Applicability:** bind work to the actual requested outcome and potential blast radius. For a bounded read-only diagnosis or localized correction with unchanged routing and assurance, inspect the affected source, consumers, required checks, trust and failure boundary; expand scope when a dependency or uncertainty demands it. For a whole-pipeline, dispatch, selective-execution or required-gate redesign, retain the complete applicable inventory, comparison, negative controls and cutover evidence below. Do not use a narrow label to conceal broader effects; report uninspected scope and never infer whole-repository assurance from a bounded result. Use equivalent verified methods; no mandatory simulator, new dependency graph or empirical optimization profile for unrelated routine work.

## P0: closed-loop selective execution

**Apply this closed-loop graph contract when a source-backed strategy-fit
evaluation justifies dependency-aware execution.** It is not an instruction
to build a dependency graph in every repository. A complete yet simple full
gate, a coarse source rule or an execution-only repair can be better when
transitive selection offers little benefit or cannot preserve the existing
security/release authority. See [strategy fit](components/strategy-fit.md).

**Known cheap-change recurrence is a P0 missed optimization obligation.**
For pathological CI repair, run the executable [impact preflight](components/outcome-readiness.md#mandatory-known-change-impact-preflight) before a ready transition or expensive qualification for the overall optimization, using the prospective source-bound graph. A separately scoped necessary corrective delivery is governed by the outcome-readiness corrective-delivery boundary, not a waiver of this optimization obligation. Replay the exact narrowly eligible documentation diff with a qualified base, audited consumers and real claim-check oracles; mixed, unknown, normative, mode, add/delete or rename changes must select full or HOLD. Replay ready on default/release targets, draft/cancel, postmerge, forward, release and dispatch, including independent reproducibility. No fake green, paths-ignore alone or label trust. Unsupported branch/event semantics HOLD until independently evidenced. Selective evidence never substitutes for full release custody. Confirm cancellation of only the superseded run via provider. Compare actual before/after complete job inventory and allocated runner minutes across equal lifecycle scope before closing a known miss; a model does not close it.

**Classification alone is not a CI optimization.** An existing monolithic
bootstrap that still runs for every change defeats a new classification step.

A completed workflow must deliver **three separate capabilities**:

1. **Classify** changed, renamed and deleted files from the exact trusted
   base/merge-base/HEAD, including source-to-build/test, model-input,
   generated output, shared infrastructure and transitive graph consumers.
2. **Execute** the complete dependency closure as real commands in
   selected CI groups; use a trusted-base execution manifest that covers
   **every obligation**. Share expensive bootstrap/setup where it reduces
   actual cost. Missing verifier commands fail rather than simulate success.
3. **Qualify** the exact plan: recompute source and manifest digests and
   changed-file closure at the final gate; require completed GitHub job
   status **and** per-obligation execution receipts for every selected
   group on the current HEAD, base, merge base, run ID and attempt.
   Missing, skipped, failed, canceled, misrouted, tampered or stale work
   must fail. Unselected work must be genuinely skipped. Before executing,
   independently verify the actual candidate checkout HEAD and tracked files
   match the plan, and recheck before reporting success. Do not pass
   `GITHUB_OUTPUT`, runner tokens or similar evidence-control channels
   into child checks. A shared same-user runner is **not** a hostile-code
   sandbox; high-risk PR execution requires stronger process isolation.

**Documentation verification is mandatory when docs are selected.**
A `run_docs`/docs label without a real docs job, verified execution and
final-gate accounting is a P0 failure. The new reference explicitly wires
`docs`, `rust`, `model` and `trust` groups into a stable
`CI policy gate`, and rejects incomplete/incorrect job evidence.
A consumer's real command scripts, graph and policy are independently
required; the generic example does not invent project-specific acceptance.

**Never classify a README as passive merely by extension.** A README
may be a model input; the reference fixture maps it to model-consumer
validation plus its Rust-build dependency. Rust edits select build/test
closure; workflow, trust-policy and unknown changes select full.
The [complete execution contract](components/dependency-graph-and-qualification.md)
and [modular bootstrap procedure](components/modular-bootstrap-and-migration.md)
are bundled and require no external Skillz checkout.

For an expensive bootstrap, inventory constituent verification commands,
shared setup, native/proof obligations, dependencies and billable startup.
A logical check split is not automatically a new runner. Move expensive
work behind actual plan-dependent dispatch, then confirm **all old
unconditional workflows and reusable entrypoints are no longer running
unchanged** before claiming savings. Prove detection parity in shadow
mode, migrate branch-protected checks with owner authority, and
measure real runner minutes and critical-path time. Preserve independent
release/signature/production controls and a safe rollback.

## P0: diagnose artifact-blocked paid runners before treating tests as slow

An apparent 30-minute **test** can be a seven-second computation after
a 30-minute wait for a shared generated artifact. Demand source-bound
artifact request, arrival, consumer finish timestamps and runner-allocation
evidence before attributing slow CI to compilation, test algorithms or
duplicated assertions. Multiple independent consumer tests may detect
different failures while **all pay to wait for one producer**.

Classify such spans as `DEPENDENCY_WAIT_ON_PAID_RUNNER`, not
redundant compilation or algorithm time. Investigate an explicit producer
job plus scheduling edges so consumers acquire runners only when
same-run verified artifacts are ready. A GitHub Actions `needs` relation
alone is insufficient: preserve producer failure propagation and a
deliberately producer-skipped **legitimate non-full verification route**.
A skipped `needs` prerequisite can skip its dependent job; consider an
explicit safe alternate branch or separate jobs with trustworthy
conditions, not a false `always()` green. Gate any migration on
source-bound negative tests for success, fail and intentional skip;
protect artifact custody, current revision and exact-head status.

The [self-repair procedure](components/one-pass-self-repair.md)
requires a complete artifact-wait inventory and example negative cases.
Its offline `ci_self_repair.py` now reports wait/cause separately from
test-phase minutes, and HOLDs when scheduling, custody, failure
propagation or alternate-path safeguards are unproven. Both observed
job-minute reduction and critical-path effect remain NOT_MEASURED
until comparable provider receipts are collected; waiting phases may
overlap reported test durations, so do not add them twice.

## P0: whole-system one-pass CI self-repair, including test-internal cost

When a consumer reports **pathological fanout, slow CI, self-blocking gates
or repeated expensive verification during repairs**, activate
`CI_SELF_REPAIR` and follow the [one-pass self-repair method](
components/one-pass-self-repair.md). This requirement comes **before
opening or readying an expensive corrective PR**, not after a partial
draft-skip optimization has already triggered legacy full matrices.

Use the read-only `DISCOVER → PREPARE → PROVE → CUT OVER → OBSERVE →
ROLL BACK` procedure. Inventory all workflows and recursive commands,
plus legacy/co-triggering events, protected required contexts, release and
repository-spec obligations, and **phase timings inside test bodies**. Do
not assume compilation dominates just because the job invokes a compiler.
Explicitly forecast event/path/matrix fanout for *each planned intermediate
commit and draft/ready/push/release transition*. A simple formatting
correction must not launch dozens of unrelated jobs by accident.
Compose one coordinated source+tests+workflow+spec+qualification+rollback
change set on a cheap draft before invoking the minimum authorized
current-exact-HEAD expensive verification. Preserve fresh required-check
status and *all* unique failure detection; old statuses or protection
exceptions are not substitutes for normative verification.

Below terminal verifiers, distinguish shared fixture generation, immutable
project checks, compilation, test assertions, mutations, fresh-directory
determinism and process isolation. Classify each repeated phase as
`REPEATED_IMMUTABLE_SETUP`, `JUSTIFIED_ISOLATION`,
`UNIQUE_DETECTION`, `REDUNDANT_SAME_REVISION`, or `UNPROVEN`.
No sharing of mutable fixture or elimination of an independent detector
without planted negative-control proof. Profile p50/p90 *where samples
support them*; report total job-runtime/billed minutes separately
from critical-path wall-clock latency. Fewer runner jobs or fewer
compiler command invocations do not alone demonstrate meaningful savings.

An optional, standalone [read-only self-repair preflight](
scripts/ci_self_repair.py) evaluates declared fanout, fixed revisions and
phase ledgers before spending budget, without parsing untrusted workflow
code or altering any host. Its `PREFLIGHT_READY` only means the
declared structural inputs allow the **next authorized verification**
step; it never means the new CI is deployed, protected, effective or
measurably cheaper. The existing [cross-workflow overlap auditor](
scripts/ci_overlap.py) remains the single source of nested execution
deduplication and [strict cutover proof](components/cross-workflow-deduplication.md).
This self-repair lens is complementary, not a second overlap engine.

## P0: executable whole-workflow scenario simulation before expensive CI edits

For multi-workflow repair, **the terminal-command inventory and fanout
estimate are necessary but not sufficient**. After DISCOVER/JUSTIFY,
run the bundled [bounded scenario SIMULATE phase]
(components/scenario-simulation.md) **before** a costly corrective PR
is marked ready. This extends the canonical overlap auditor and
`CI_SELF_REPAIR` procedure; do not create another competing skill,
command-graph auditor or unrelated always-running service.

Derive two or more source-pinned candidate graphs from all workflows,
nested/reusable invocations, conformance tests that police workflow
conditions, native/release policy, current trigger/branch rules and
source-evidence receipts. The optional standard-library
[normalized scenario checker](scripts/ci_scenario.py) takes only
a bounded, **trusted caller-authored normal form**, not arbitrary
GitHub Actions YAML expressions. Compare changed path/event/route,
draft→ready same-SHA, push/release, producer success/failure/skip,
required status omitted/skipped/cancelled/stale, dynamic matrix shards,
on-repository validator drift, duplicate/missing obligations,
partial workflow chains and source-revision mismatches.

**Fail closed** if the real GitHub event/conditional/dispatch or
reusable-workflow behavior is outside the supported subset; the
checker must return `HOLD` or `UNSUPPORTED_SEMANTICS`, not guess.
A GitHub `needs` edge is within a workflow and can skip dependent
jobs when a producer intentionally does not run. Preserve the
producer-skipped narrow path and distinct independent/native/release
checks. Require source-checked conformance-oracle agreement between
YAML conditions and repository tests. A static test-ID partition must
also be challenged by a **runtime fail-fast indirect artifact-export
probe** on the declared independent CI lane. Merely setting a
manifest `runtime_guard` flag is not proof it actually blocks code.

Report **each candidate's** declared scheduled jobs, per-shard
verification, explicit required statuses, estimated billed runner-job
time, predicted critical path and earliest failure signal. Do not
automatically select the candidate with fewer jobs. The v1.5.9 normalized v3 event-chain model also executes explicitly
declared dispatch edges between workflows. A successful source job can
activate its dispatch-only receiver after the emitter completes, while
failed, canceled or skipped sources do not allocate downstream runners.
The source must be a non-verifier job with a matching dispatch target;
unknown token behavior, missing source identities and circular chains
fail closed. This is a caller-authored simulation with no provider
authentication, publication authority or measured scheduling claims.

The v1.5.7 normalized v2 contract additionally requires independent
event-level forward/tag/regeneration side-effect obligations. A missing,
failed, duplicated, unexpected or policy-drifted effect HOLDs the candidate
even if the push/release event intentionally has no PR qualification gate.
This declared structural evidence is not release authority. The simulator
never authenticates external workflow semantics or real provider
receipts and reports runner-minute and critical-path savings
`NOT_MEASURED`; user/host execution and a final exact-head
qualification are separate.

## P0: reconcile workflow source and local acceptance oracles

Do not claim a declared simulator graph matches the repository merely
because it qualifies in a synthetic scenario. The optional
[exact-source workflow/oracle binder](components/source-reconciliation.md)
uses `scripts/ci_source_reconcile.py` to compare the current v3 job/needs
manifest against the complete `.github/workflows/` file inventory,
literal job-level `if`, `needs` and `runs-on`, exact source SHA-256
digests, and bounded Python AST static acceptance-test anchors.
Unexpected workflow files, missing or renamed verifiers, obsolete checker
conditions, stale digests, unsupported YAML, matrix or reusable-workflow
semantics, and symlinks/path traversal **HOLD** rather than allowing a
false source-qualified graph.

This intentionally supports **only a narrow literal YAML subset**.
`STATIC_SOURCE_RECONCILED` establishes textual evidence, not a full
GitHub YAML parse, an executed conformance test, authentication of
the claimed Git commit or proof that `if` expressions behave as
their normalized labels imply. Execute the repository's own
source checks and negative controls on the exact checkout before
costly CI qualification. Reconcile actual provider run/job evidence
separately, and never silence a stale validator by deleting its tests.

## P0: reconcile actual host run/job receipts with the normalized graph

Do not equate `STRUCTURAL_PASS` with a real GitHub run. After simulation,
use the [read-only host reconciliation adapter](components/host-reconciliation.md)
to match the exact source revision, workflow path/event, run ID and
attempt, complete host workflow conclusion and every scheduled job to
explicit GitHub Actions receipts. The portable
[ci_host_reconcile.py](scripts/ci_host_reconcile.py) defaults to offline,
unauthenticated JSON; an **opt-in owner-authorized** `--live` mode reads
only bounded direct GitHub REST run and per-attempt job endpoints using
`actions:read`. No dispatches, permissions changes, publication, or
untrusted repository execution occur. All observed jobs must be mapped.
Stale SHA, unknown/missing/extra jobs, unsupported conditions, skipped
required checks, contradictory workflow conclusions and mixed retry
attempts HOLD.

For **direct GitHub attempt reads**, enforce the provider's `total_count`
across every bounded job page, the exact expected number of distinct job
rows and run identity **before** any job paging. Changed totals, short pages,
duplicate IDs, cross-source job SHAs or future attempts HOLD. A provided
offline jobs array cannot claim the pagination was verified or that its
timestamps reflect billed runner time.

For a **targeted retry**, do not count every provider job row from the
later run attempt as newly executed compute. The optional
`--retry-previous-observations` path compares *two complete, adjacent,
caller-supplied attempt receipts* with identical source/workflow/run
identity. It refuses missing obligations, stale source, changed carried-success
execution timestamps, incomplete attempts and a purported retry with
no distinct new failed-job execution. A successful
`RETRY_ACCOUNTING_RECONCILED` is an *offline, timestamp-based inference*,
not a billing measurement, branch-qualified gate or proof that a completed
downstream release/tag process automatically restarted. Do not substitute
a later attempt's API row ID or run_attempt for actual runner occupancy.
See [host reconciliation](components/host-reconciliation.md) and its
fully fictional adversarial tests.

A `HOST_JOB_RECONCILED` outcome establishes narrow run/job parity for
the *supplied mapping* only. It **does not** establish external workflow
absence, actual forward/tag/publication effects, dispatch API causality,
token authority, verified artifact custody, protected branch rules,
independent conformance-test acceptance or provider-billed savings.
Live API reads are distinguished from caller-supplied offline receipts
but are not cryptographically signed reports and may not upgrade
simulator assertions to trusted host policy. Preserve separate host
seeded-fault testing and end-to-end owner acceptance before cutover.

## P0: outcome-first readiness before expensive qualification

For substantial CI optimization, require the consolidated
[outcome-first readiness gate](components/outcome-readiness.md) before
requesting a costly live qualification. The optional, standard-library
[readiness validator](scripts/ci_readiness.py) recomputes existing
self-repair, cross-workflow overlap, strategy-fit and normalized scenario
diagnostics, then checks a supplied static source/oracle receipt and the
owner's actual economic and failure-feedback thresholds. It must HOLD
if an idle-runner scheduler fix still leaves active duplicate terminal
execution, repeated test-internal startup, unqualified protection,
unresolved failed/skip scenarios or inadequate measured-baseline and
projected cost/latency benefit. A partial fix may be reported as an
interim correction, never as completion of a materially cheaper
normative CI objective.

For costly CI qualification, supplement the declared-readiness analysis
with `ci_readiness.py --source-root /exact/checkout --source-map
/path/to/source-map.json --require-ready --require-source-bound`.
That optional **strict source-bound mode** re-runs the existing static
workflow/oracle binder, matches all declared source files to their Git
HEAD blobs and cross-checks the previously supplied source receipt.
A modified checkout that only repins its JSON digests HOLDs. Use Git
read-only builtins only, never source scripts, git filters or hooks.
Missing/unsupported Git/object format, source map or unexpected source
drift HOLD. This does not authenticate a GitHub remote ref, branch rules,
actual runtime oracle execution, or host provider semantics.

A `READY_FOR_ONE_QUALIFICATION` result is advisory **AS SUPPLIED**,
not permission to spend Actions minutes or change merge protection.
It does not authenticate the Git HEAD, compiled oracle execution,
real provider expressions, actual billed costs or release effects.
The host must independently qualify these with explicit owner authority,
retain rollback, and validate exact HEAD in real GitHub Actions.
If preparation remains HOLD, prefer bounded offline falsification over
another expensive full matrix. A necessary, separately scoped corrective delivery may still proceed under
the [outcome-readiness corrective-delivery boundary](components/outcome-readiness.md#refusal-rules-and-beforeafter-evidence), without claiming the original optimization is achieved.

## P0: deliver before/after results proof and case-study evidence

Establish baseline and owner objective before intervention. Deliver the private full report to the consumer even when benefit is unmeasured, unfavorable or cutover incomplete. For a repository-agnostic case-study candidate use the optional fixed-vocabulary export in [results proof](components/results-proof.md); preserve the private full evidence, disclose evidence limits, and obtain separate explicit approval before any external disclosure. No automatic publication.

**A merged CI repair is implementation evidence, not economic proof.** For
substantive CI optimizations, extend OBSERVE/IMPROVE with the
[standalone results-proof method](components/results-proof.md), driven by the
existing [strict run comparator](scripts/compare_ci_runs.py) and optional
[report generator](scripts/ci_results_proof.py). Produce both a versioned
`ci-results-proof.json` and `CI-BEFORE-AFTER.md` with source refs,
event/stage/host/matrix/cache equivalence, before/after metrics, test-obligation
and seeded-failure parity, old workflow retirement, risks and final verdict.

**Never claim savings from jobs removed or PRs merged.** Compare executed
job-minutes, provider-billed runner minutes, longest required dependency path,
observed wall-clock envelope and independently timed earliest failed feedback
as distinct outcomes. Dollars/payback are NOT_MEASURED unless provider pricing
and engineering investment are evidenced; do not infer billing from duration.
For same-source experiments preserve `compare_ci_runs.py` strict matching.
For changed-source production before/after, report only explicitly normalized
directional evidence with confounders, never a hidden relaxation of strict
source equivalence. Release/native/security unique detection must remain
independently satisfied. Missing actual receipts, failed seeded-fault
controls or still-running legacy workflows prevent a completion claim.

The standard-library generator is deliberately offline and does not
authenticate caller-supplied receipts, provider authorization or real
publication. Its `NOT_MEASURED` / `NOT_COMPARABLE` / `NOT_CUT_OVER` /
`REGRESSION` result is distinct from `QUALIFIED` / `NOT_QUALIFIED`
declared assurance parity. Never relabel fixture or caller-declared metrics
as certified `PROVED_IMPROVEMENT`. The consuming host owns actual
provider-verified conclusions and case-study claims.

## P0: cross-workflow execution deduplication

Before designing or implementing any substantive CI optimization, inventory **all paths to
actual terminal verifier commands** across independent workflows, reusable
jobs, nested task runners, `make`/`just` recipes, scripts, composite
actions, release and manual triggers. Normalize the execution by
`event | revision/inputs | OS/toolchain/cache/trust boundary | verifier |
obligation | output/receipts`, not by workflow or status-check names.
A second runner invoking the same recipe through a different alias is not
independent assurance merely because GitHub reports another green check.

**Mandatory before optimization design and cutover:** construct the [cross-workflow
execution ledger](components/cross-workflow-deduplication.md). Mark each
overlap `EXACT_DUPLICATE_CANDIDATE`, `PARTIAL_OVERLAP`,
`JUSTIFIED_REPETITION` or `UNPROVEN` with evidence; assign
`CONSOLIDATE / KEEP / RELOCATE / VERIFY` and disclose remaining candidates.
Do not call an apparent duplicate proven without comparing actual inputs,
execution environment, threat boundary, full failure coverage and negative
controls. Different platforms, isolation, source revisions, retry semantics,
trust authorities or independent release attestations can justify repeated
commands. Missing evidence is `UNPROVEN`, not permission to delete a gate.

If removing a duplicate workflow, trace its event coverage, required checks,
source/spec mandates, releases and publication consumers. Move each unique
obligation to an authoritative qualified execution, migrate governed
dependencies and preserve full native/release proof before disabling the
obsolete trigger. One unqualified green status must not replace real execution.
After cutover, check that **no old unconditional invocation remains**, and
measure real billed runner minutes and longest required path separately.
An optimization is incomplete if known redundant unconditional work is still
running without a documented independent-detection rationale.

**After cutover**, the same offline inspector's strict
`--verify-cutover` mode must fail if the old path still executes,
a required candidate/release terminal or exact-revision success receipt
is absent, a skipped/stale/failed receipt is counted, or draft work
runs expensive checks under the strict default deferral profile. The helper
cannot certify costly approved draft exceptions; preserve its HOLD and use
independent equivalent verification of the actual exception. Disabled old paths require explicit revision-bound
retirement evidence; unknown triggers, conditions, matrices or inventory
completeness are blockers. The strict gate only checks an
analyst-supplied graph. Even a structural PASS does **not** certify
observed GitHub behavior, branch protection, or runner-minute savings.

The [offline overlap inspection reference](scripts/ci_overlap.py) and
[adversarial tests](examples/test_ci_overlap.py) operate only on a manually
expanded trusted invocation graph. They identify candidates; they neither
parse arbitrary workflow code nor prove semantic equivalence, GitHub host
behavior, trust-boundary safety or billed savings.

## Classification-first budget contract

**First compare architecture alternatives** using
[strategy fit](components/strategy-fit.md). Change-impact classification is a
mandatory *decision*, but a maintained transitive graph is one possible
mechanism, not a universal default. A verified always-full obligation set
may rationally need no selective execution or graph maintenance.

**Every generated or materially redesigned CI workflow must classify its
actual change set before dispatching expensive checks**, or document a
verified reason that the same complete checks are necessary for every
change. The classifier may be a deterministic script, trustworthy build
dependency graph or an equivalent provider-native mechanism. Classification
is a **decision**, not a class name printed after a job fails. The
[change/budget component](components/change-classification-and-budget.md)
provides an exact, self-contained algorithm and working GitHub Actions
reference; use it when relevant. A strong model may implement a better
equivalent method, but may not silently skip the decision or assurance floor.

- Bind to exact base/head and include added, removed, moved, generated and
  policy/dependency files. Evaluate direct and transitive impact, not just
  filename suffixes. **No filename, including README.md, is intrinsically
  docs-only.** It may be executable input, model input, release evidence,
  generated output or governance; determine this from the consumer's trusted
  dependency/policy evidence before reducing checks.
- A docs-looking path can be security/build/release input. A directory
  classification must use a real path boundary (`docs/`, not `docs`);
  global `.md` suffixes cannot declare arbitrary files passive. Workflow
  and policy changes, dependency locks, executable docs, generated interface
  contracts, unknown types, and ambiguous or missing diffs demand a broader
  route unless a verified dependency map proves a narrower one is safe.
- Mixed changes take the union of applicable checks. Keep genuinely
  mandatory baseline security, trust and protected-status checks on every
  path; missing evidence defaults to full qualification or a blocked
  classification, never to an invented low-risk result.
- The protected gate must always emit a truthful result. If classification
  fails, a selected job fails, or selected work is skipped unexpectedly,
  the gate **fails**. Do not treat GitHub skipped jobs as assurance or
  path-skip a workflow required by branch protection.
- An untrusted pull request must never execute its modified classifier
  with elevated permissions. Run policy from a trusted revision with
  read-only scope, retain action/source pinning, and validate a seeded
  risky change routes to the relevant checks before trusting the design.

**Legacy category-only classification contract (v1.4):** The bundled classifier
takes exact Git base/head evidence, `--stage draft|candidate|release`,
and a trusted-base `--policy` JSON mapping consumer paths with
`exact`, `prefix` or `suffix` rules into `documentation`,
`executable-code`, `models`, `dependencies`, `governance`,
`workflows`, or `release-assets`. No repository name, language,
toolchain, model type, required check or deployment platform is universal.
Built-in danger categories cannot be downgraded by documentation rules.
Unknown paths, missing trusted policy, nonregular Git modes and incomplete
evidence select full verification or block classification. Rules are inert
matching data, not commands.

The **optional manually invoked** draft analysis route can offer
targeted feedback after explicit host authorization; default draft
workflow dispatch skips it. Separately approved diagnostic workflows may
provide bounded nonqualifying feedback under the placement experiment;
this does not change the bundled default route or authorize dispatch. Within that opt-in classifier, the draft
route provides targeted feedback only for established impact:
ordinary executable/model/dependency changes can defer costly full acceptance
until candidate review, without a merge-ready claim. Workflow, governance,
release/trust or unknown changes remain full even on a draft. Substantial ready-for-merge candidates require complete **exact-HEAD
qualification of the selected transitive obligation closure** and all
independently required checks. A proven graph may still permit narrower
workloads where no unique detection is lost. Releases retain separate
full/native/provenance/production assurance. Only truly passive documentation
may avoid unrelated expensive checks, while its selected docs and mandatory
trust checks still execute. Required status checks, negative controls, proof suites,
native-platform checks, immutable SDK qualifications and trust boundaries
remain in force regardless of stage.

**Artifact reuse is conditional, never a reason to skip acceptance.**
Before sharing build/proof artifacts between CI and publication, bind the
producer gate, exact input closure (source, dependencies, toolchain,
environment/platform), artifact digest, immutable provenance/signature,
trust domain and consuming verifier. The consumer reauthenticates all
identities and confirms exact-revision required acceptance succeeded.
Publication is sequenced *after* acceptance, never in parallel when it
would be able to publish a failing candidate. Missing or mismatched evidence
requires trusted rebuild/requalification or blocks delivery. Do not drop
distinct native, proof or security assurance that the reused artifact lacks.

**Beyond classification and selective execution**, optimize test impact graph selection, cheap
early checks, safe cache/artifact reuse, redundant matrix fanout, canceled
superseded PR runs, bounded infrastructure retries, and build/setup costs.
Always verify that unique failure detection remains and compute **actual**
runner minutes and critical-path savings from comparable observed runs;
show modeled reductions as ESTIMATED. The goal is less irrelevant work,
not fewer safeguards.

## Evidence-led strategy and progress reconciliation

For pathological CI, apply the bundled [evidence-led strategy and continuity](components/evidence-led-strategy.md) before substantial qualification. Keep the existing P0 controls, source/obligation custody and owner thresholds; use the optional economics lenses within their declared boundaries. Reconcile canonical DOD criteria against exact source and receipt tiers after material actions. For empirical optimization use the [governed requirements register](components/evidence-led-strategy.md#governed-empirical-requirements-register-external-trial-861); require independently bound fixed-corpus replay for a fixed historical extract, or equivalent verified evidence with explicit unexecuted-tool status. A caller-supplied green receipt or unaddressed applicable requirement cannot close the objective. An interim repair or deferred experiment never qualifies the overall outcome by itself.

## Decision procedure

**Strategy-choice checkpoint:** before prescribing a dependency graph or a
complex selector, compare at least two relevant designs (including the
incumbent where applicable) and their actual necessary checks, risk
boundaries, test-internal cost and maintenance burden. Reject unsuitable
designs with reasons; only the selected replacement must be viable.
Use the [optional fit evaluator](scripts/ci_strategy_fit.py) for declared
alternatives. Keep the full governed gate until the selected replacement is
source-reconciled, falsified with negative controls, qualified and authorized.
Choosing a simple gate is a legitimate result, not a failed CI audit.

**Self-repair gate:** if a CI optimization is motivated by expensive,
self-triggering or over-fanned-out workflows, run the complete
`CI_SELF_REPAIR` preflight before editing the first expensive
workflow or readying any repair PR. A partial investigation followed
by successive full CI cycles is not an acceptable default. Provide
the predicted event fanout, dominant phase evidence, readiness
checkpoint and a single coordinated repair/cutover plan. HOLD if
required-status/spec mapping, nested-invocation inventory, phase
timing or rollback remains unknown for the overall optimization. For a
separately scoped necessary corrective delivery, document its independent
verification and authority under the outcome-readiness boundary, not a
silent waiver of the optimization or its protected checks.



1. **Freeze the reference point.** Capture repository@revision, workflows,
   effective branch requirements if readable, observed check/runs window,
   code change types and any unavailable sources. A PR run on an older SHA
   is not evidence that the new head passed.
2. **Build the execution inventory before optimizing.** For whole-pipeline or dispatch optimization, expand **every** workflow,
   trigger, job, nested recipe and reusable call to its real terminal commands;
   compare same-revision invocation paths, environment and assurance boundary.
   Record each check's purpose, actual command/coverage, invocation event,
   conditions, required/advisory status, upstream dependencies, median/p90,
   overlap classification and failure patterns if measurable, and what
   release/deploy boundary it contributes to. Document exact
   CONSOLIDATE/KEEP/RELOCATE/VERIFY disposition for each overlap,
   candidate/release required obligation and old unconditional path,
   **before** introducing a classifier or draft-skip optimization.
   Distinguish skipped, neutral,
   canceled, timed out, unavailable, expected and successful.
3. **Simulate before paying for qualification.** For any substantive
   multi-workflow optimization, compare at least two source-pinned
   normalized graph designs against a common positive/negative
   scenario matrix. Check complete event/trigger coverage, source-
   conformance-test agreement, native/release/status obligations,
   producer-skipped paths, independent-lane runtime export guards,
   and unsupported semantics as HOLD. The simulator's outputs are
   conditional *estimates*, not GitHub receipts.
4. **Classify, execute and qualify together.** Inspect exact changed-file
   consumers and the original bootstrap's real unconditional invocations.
   For materially redesigned workflows establish the complete applicable
   obligation set, executable commands and independently recomputed exact-
   revision qualification. Use a trusted-base dependency graph and conditional
   jobs only when selective dependency-aware execution is justified; a proven
   conservative full gate or coarse rule can be simpler. A classifier label alone
   is not an implementation. Test benign docs (real docs check), model
   README, Rust closure and policy/unknown changes, and ensure omitted,
   skipped, canceled or stale obligations fail. Retain all independent
   required controls and record actual selected/skipped work.
5. **Challenge the assurance claim.** For every consequential control, identify
   failure/threat, impact, detection mechanism, a representative positive
   and negative test, bypass/permission risks, overlap with other checks, and
   residual risk if removed. A security-sounding name is not proof; duplicate
   names do not prove equivalent detection. Preserve a uniquely effective
   control even when it is expensive.
6. **Trace delivery friction.** Identify duplicated work, avoidable dependency
   serialization, low-value full matrices on low-risk changes, flaky tests,
   job-name/status drift, required checks that skip, and gates blocking their
   own repair. Prefer the measured critical path over summed runner minutes.
   Record confidence; never invent a baseline or savings percentage.
7. **Choose a disposition per finding.** KEEP, REPAIR, SIMPLIFY, RELOCATE,
   VERIFY or ESCALATE. REPAIR a flaky test instead of silently excluding it.
   A conditionally skipped required check needs a trustworthy always-reporting
   gate or equivalent proven enforcement, not a fake success.
8. **Place checks by risk.** Keep fast change-relevant checks and essential
   security on PRs; evaluate broader main, release candidate, staging,
   production and periodic gates only where the claimed failure boundary
   supports that placement. Change/path-based optimization must account for
   shared workflows, generated outputs and dependency propagation; docs-only
   is not always low risk.
9. **Propose the smallest safe change.** Capture current behavior, precise
   configuration change, expected effect and uncertainty, tests proving the
   control still detects a planted failure, exact acceptance and rollback,
   authority owner and blast radius. Do not turn a CI review into an
   unrelated runtime refactor or a new permanent governance framework.
10. **Execute only when authorized.** Re-read target SHA and required protection
   before changes. Use a bounded PR and an auditable diff, then verify on the
   modified head with a deliberately failing negative control where safely
   possible. Check existing protection and approval constraints. For a
   self-blocking gate, use only an owner-authorized, scoped repair path with
   a known temporary safeguard and restoration criterion; never bypass
   branch protection merely because the change fixes CI.
11. **Verify delivery, not just checks.** Shadow-compare selected
   execution against original full acceptance, including planted failures,
   before migrating branch-required statuses. Verify the old unconditional
   expensive bootstrap really stopped running; do not assume a new
   classifier reduced costs. Measure actual billed runner minutes and
   qualification critical path from comparable observed source-bound runs,
   or mark savings NOT_MEASURED. Separate PROPOSED, IMPLEMENTED,
   LOCALLY_TESTED, INDEPENDENTLY_INTEGRATED, BRANCH_PROTECTED,
   MERGED, DEPLOYED and BENEFIT_MEASURED. A green workflow alone never
   substitutes for actual product/user acceptance.

**For multi-workflow P0:** include `exact source | all workflow
and conformance-oracle paths | terminal obligation inventory |
two candidate normal-form graphs | selected event/path/status scenarios |
scheduled jobs, matrix shards, failures and unmodeled semantics |
estimated job-runtime vs critical path | safe narrow path |
validator-drift findings | planted runtime export escape |
owner-approved single repair plan | current-run receipts or NOT_MEASURED`.
An offline scenario cannot prove a real workflow succeeded.

## Report contract

For a bounded diagnosis or localized correction, a compact result with source,
finding, evidence, affected safeguards, action/verification and remaining unknowns
is sufficient. Use existing evidence directly; do not create a separate report,
manifest, simulator input or case study merely to satisfy the skill. The extended
contracts below apply to their stated substantial or consequential scopes.

For `CI_SELF_REPAIR`, lead with `revision | DISCOVER/PREPARE/PROVE/
CUTOVER/OBSERVE/ROLLBACK | inherited and proposed event fanout |
estimated vs observed source of each number | largest test-internal
p50/p90 phases and environment | unique detector | repeated immutable
setup vs isolation | plan and exact-head readiness | normative specs
and protected check mapping | one-pass candidate edit set | old
unconditional paths | rollback | owner | remaining external receipts`.
A structural forecast is not a measured improvement, and a reduced
runner count is not evidence of lower critical-path latency.



State `repo@sha | CI provider | delivered outcome | inspected/uninspected
sources | existing gate baseline`. For generated or revised workflows report
`base/head | classified change and uncertainty | selected/skipped checks |
always-required checks | reliable required gate | estimated/observed budget
effect | seeded-failure evidence`. Show a check matrix:
`check | trigger/required? | failure detected | detection evidence |
observed result/head | median/p90 or UNKNOWN | unique coverage |
disposition`. For whole-pipeline or dispatch optimization, **first deliver the complete terminal execution graph**:
`obligation | each workflow/event/job/recipe/script/terminal invocation path |
revision/inputs/platform/trust | unique failure boundary | EXACT_DUPLICATE /
PARTIAL_OVERLAP / JUSTIFIED_REPETITION / UNPROVEN | CONSOLIDATE /
KEEP / RELOCATE / VERIFY | retained authoritative execution |
required gate/negative-control evidence | undisposed/ongoing repeats`.
A passing pre-cutover disposition ledger is not a completed optimization;
post-cutover strict source-graph verification and real receipts are distinct.
Summarize the true critical path separately from runner
cost. Prioritize the highest-value changes initially; include additional findings or execute additional authorized work when they materially advance the outcome.

For each proposed change report `evidence | exact edit | benefit/confidence |
risk | negative test | rollback | owner | acceptance`. Conclude with
`KEEP / REPAIR / SIMPLIFY / RELOCATE / VERIFY / ESCALATE` decisions,
explicit residual risk and current lifecycle state
`PROPOSED / IMPLEMENTED / TESTED / MERGED / DEPLOYED / OUTCOME_OBSERVED`.
The proposal must be executable without another generic planning round.
Use ADVANCE for the next authorized engineering action; this is a
recommendation, not delegated permission to mutate.



For full empirical transfer, execute the pinned completion replay in components/outcome-readiness.md after individual controls and outcome collection. A missing or mismatched canonical control, known objective, or cross-control identity HOLDs the full profile; an advisory reconciliation never authorizes cutover or actual completion. Preserve external acceptance gates and the first unresolved action.


For documentation delivery, apply the FR-DOC-1..4 procedure in components/change-classification-and-budget.md. Require complete successful diff production and record framing, independently revalidated qualified anchor lineage, selected real obligations and lifecycle evidence; missing or unsupported evidence HOLDs the affected reduced route. The skill and its bundled optional reference helpers are the deliverable, not a standalone application.
