# Component: change classification and budget-aware CI generation

**Use when:** generating or materially redesigning a CI workflow, selecting
relevant suites, addressing runner cost, or reducing waste from unrelated
checks. The main [CI Guard entrypoint](../SKILL.md) carries the mandatory
contract; this file is bundled technical guidance, not a central dependency.

## Draft PR dispatch: default is no expensive jobs

The reference and the default generated qualification path **skip classifier,
bootstrap, verifier and matrix jobs on drafts before checkout**. This
includes unknown files, workflow policy edits and all `always()` jobs.
A lightweight stable `CI policy gate` may run solely to preserve a
branch-required status; its draft path emits
`DRAFT_DEFERRED_NOT_QUALIFIED`, does not checkout source or inspect the
plan, and establishes **no** passed obligations. Never path-filter an
entire required workflow, rely on a skipped job as successful work,
or claim a draft defer qualifies the eventual merge.

On `ready_for_review`, restart complete exact-HEAD classification
and execute every selected obligation with fresh receipts. Preserve
`synchronize`, `reopened` and `converted_to_draft` event handling,
and cancellation of superseded expensive jobs. **Consumer enforcement
must be checked:** a green draft-only gate on the same SHA is not a
valid ready-state receipt. HOLD required-check migration when branch
rules cannot enforce fresh ready-state checks, or use an independently
protected ready-only gate. Draft-mandatory legal/security checks require
a separate explicit owner exception and actual enforced dispatch.
Other consuming workflows with unconditional bootstrap can erase these
savings; audit them independently. CLI `--stage draft` is optional
manual diagnostic feedback and not this workflow's default. A separately
approved diagnostic workflow may provide bounded, nonqualifying early
feedback under the [placement experiment](placement-and-experiment.md).
Do not weaken protected ready checks, trust isolation or receipt freshness.
The default-profile strict helpers cannot certify costly draft exceptions.

## Non-negotiable design gate for GENERATED workflows

**Classify the actual changed artifacts before selecting expensive CI work.**
This must be an explicit decision step in generated workflows, whether a
trusted deterministic classifier, proven dependency graph or an equivalent
provider-native mechanism. Do not confuse job-name labels or post-failure
triage with change classification. A generated workflow without any
pre-dispatch impact classification needs a documented exceptional reason:
e.g., every change has verified identical mandatory checks and a classifier
would add cost without reducing work. Do not silently omit it.

1. **Resolve change set:** compare the exact trusted base and proposed head
   revision. Include deleted/renamed paths, source-generated files, shared
   packages, manifests, migrations, security/identity controls, workflows
   themselves, build tooling and release assets. Check the actual dependency
   graph when available. Missing refs, incomplete diff, unsupported path
   semantics or unknown dependency propagation -> **FULL / BLOCK** according
   to the site's existing policy, never `docs-only` by assumption.
2. **Classify impact, not suffix alone:** identify documentation-only,
   isolated code or tests, shared-library/lockfile, workflow/policy, release,
   security, build infrastructure, generated output and cross-component risk.
   A README can be a language/model build input; a security heading,
   release note, executable document, generated interface contract,
   workflow policy or Markdown symlink can be consequential. **Neither
   filename nor extension alone proves documentation-only impact.** A mixed change inherits
   **the union of required checks**. Disclose uncertain impact.
3. **Bind to the required assurance floor:** classify which **additional**
   checks are safely conditional. Keep the actual branch-protected required
   signals, trust-boundary/security checks, signature/provenance requirements
   and any mandatory policy checks independent of workload class. A
   `docs-only` decision cannot suppress a control it has not proved
   irrelevant. Record the reason a check may be skipped and its substitute
   assurance if any.
4. **Dispatch selectively:** doc/link/format checks on docs changes;
   focused affected-suite checks for verified code dependency boundaries;
   broader integration, native OS, package, release and security checks where
   needed. Revalidate classification if a PR head changes. For unmodeled
   languages or monorepo packages, choose FULL until an impact graph is proven.
5. **Use a dependable required gate:** a short, always-emitted aggregation job
   must fail when classification fails, any **selected** job fails, or a
   selected job was unexpectedly skipped. GitHub's skipped job can report
   SUCCESS, while path-skipped required *workflows* can remain pending.
   Keep the required workflow trigger broad and condition *jobs*, not the
   workflow itself, where branch protection depends on a stable status.
   Never rename an existing protected status without updating its protection.
6. **Keep privileged logic trusted:** an untrusted PR is **data**. Run dispatch
   policy/classifier from a trusted base commit, with read-only permissions and
   no secrets. For GitHub Actions prefer `pull_request`, not privileged
   `pull_request_target` that executes fork code. Path input and job outputs
   cannot be treated as commands. The final gate is independent of PR-edited
   policy. A changed classifier/policy itself triggers the full suite.

The bundled [offline classifier](../scripts/classify_change.py) is
**repository-neutral**: it recognizes universal danger categories without
assuming a project's primary language, repository name, model format or
documentation semantics. The [anonymous policy fixture](../examples/impact-policy.json)
illustrates inert JSON rules. A real consumer MUST author its own trusted
impact policy by auditing exact build, model, governance, dependency and
release inputs. An absent policy means FULL, including for Markdown.
The generic classifier is not a dependency graph. It cannot independently
prove that `README.md` is passive or that a suite may be skipped.

Policy schema: a JSON object with `"schema_version": 1` and `"rules"`
array. Each rule has exactly `match` (`exact`, `prefix` or `suffix`),
`pattern` (a path or extension) and `category` (`documentation`,
`executable-code`, `models`, `dependencies`, `governance`,
`workflows`, `release-assets`). Multiple matching rules union their
categories, and built-in critical classes cannot be overridden.
Only explicitly verified passive paths should use `documentation`.
A **prefix selector must end in `/` and designate a directory**;
`{"match":"prefix","pattern":"docs"}` is invalid, because it also
matches `docsecrets/` and `docs-private/`. Use `docs/` only after
inspecting all relevant descendant inputs. **Documentation cannot be
assigned by a global suffix rule** such as `{"match":"suffix",
"pattern":".md","category":"documentation"}`: a Markdown file may
be model input, generated build material, executable documentation,
governance or release evidence. Use bounded exact file or directory
prefix rules for established passive content. Other suffix categories
remain permitted when they select conservatively.
An unlisted path is `unknown` and FULL. Structural validation refuses
unsafe/unsupported selectors. The JSON must be copied to and run from the
**trusted base revision**, not the candidate PR revision.

**Legacy classifier versus executable plan:** `classify_change.py`
only identifies generic impact categories and draft/candidate routing. It
cannot itself prove that any expensive work was skipped or any obligation
was executed. **Do not use it as the final reference** when the objective is
an operational selective workflow.

The [current GitHub Actions reference](../examples/classified-github-pr.yml)
uses unprivileged PR events, an exact trusted-base [graph policy](../examples/impact-graph.json)
and [command manifest](../examples/exec-policy.json), and the
[plan/execute/qualify tool](../scripts/ci_plan.py). Every classified
obligation must reach one real executable command in its group.
The `docs`, `rust`, `model` and `trust` jobs are conditionally
selected by the dependency closure and **all four** are checked by an
always-emitted qualification gate. Missing, skipped, failed, stale or
misrouted docs verification fails the gate. The executable commands in the
sample manifest reference **consumer-owned real verifier scripts** under
`../trusted/ci/verify_*.sh` relative to the candidate `work/` directory.
The command runs **from the candidate checkout**, with `.` as the candidate
argument, rather than accidentally checking the runner's parent directory.
Those scripts must be authored/checked by each
consumer and fetched from the trusted base; missing commands fail closed.
All release/provenance and independently branch-required checks continue
until migration is separately authorized and proved. Pin third-party
actions; do not install a reference workflow without owner authorization.

The full [dependency-closure and evidence contract](dependency-graph-and-qualification.md)
and [bootstrap cost / branch-governance migration](modular-bootstrap-and-migration.md)
are bundled and normative when redesigning a workflow. A classifier whose
labels do not alter real selected execution, or a monolithic bootstrap that
keeps running for all paths, is a **failed optimization**.

**Stage and evidence requirements:** Default workflow dispatch skips all
expensive draft qualification checks, irrespective of impact. Separately
approved manual or automated diagnostics may choose targeted checks (or
full checks only with specifically justified cost and scope), but cannot
qualify merging. The bundled default workflow and strict deferral checks
remain unchanged. Ready candidates must run the required
full/transitive closure, including trust/governance and unknown-impact work. Final consequential candidates and releases
must pass the complete applicable suites on their exact commit, including
negative controls, platform-specific tests, proof/model verification, signed
input identity and immutable SDK boundaries where relevant. Ordinary
hand-authored documentation receives reduced work only after the consumer
explicitly proves it is not an input to those contracts.

**Pages, deployment and build reuse:** Before removing any repeated build,
verify that producing/consuming jobs use identical content-addressed input
closure, exact source SHA, toolchain/SDK pins, platform assumptions, artifact
digest and provenance. The consumer must authenticate signatures and release
eligibility, not trust a cache key, filename, self-reported fingerprint or an
untrusted artifact from a fork. Sequence publication after all required
acceptance has succeeded on the exact subject revision. Reuse the qualified
artifact only where it preserves both content and assurance. Otherwise,
retain a separate build and investigate future safe composition. Measure
wall time and billed minutes from comparable real runs, never from YAML
job counts alone.

## Other high-value, independent budget levers

**A. Affected-test selection with evidence.** Build a mapping from changed
modules to tests and reverse dependencies. Recompute mapping on build-graph,
fixture, compiler flags, generated code, package manager, shared library or
test infrastructure changes. Missing mapping -> broader testing. Keep a
scheduled/release full regression route when the product actually requires it,
not as a substitute for necessary pre-merge failures.

**B. Fast feedback first.** Run cheap format/syntax/static checks early;
parallelize independent, consequential checks only when the cost/latency
tradeoff justifies it. If the early gate fails, avoid launching expensive
downstream jobs unnecessarily. Never serialize unrelated checks merely to
create a more elaborate plan.

**C. Reuse computation safely.** Prefer reproducible caches (lockfile,
toolchain, OS and trust boundary in key), content-addressed build outputs and
signed provenance. Track both the **bytes** and the **acceptance verdict**
that qualified those bytes. A consumer of a CI/Pages/release artifact must
validate its producer, immutable input closure, digest, trust domain and
exact-revision required-gate success. Never accept untrusted fork caches or
artifacts into signing/release without explicit isolation and verification.
A cache hit alone is not a security or correctness pass.

**D. Matrix and environment coverage.** Drop redundant combinations only
with evidence they exercise the same behavior. Keep platform-specific/native
qualification for affected code. Where release-specific coverage can move
later, check whether the failure would already be irreversible at merge.
Do not reduce native Windows/macOS/security checks just because Linux is
cheaper.

**E. Cancel stale work.** Use safe per-PR concurrency cancellation for
superseded revisions, but avoid canceling a production deploy, release,
required audit, or the only evidence-generating job on which delivery
depends. Distinguish aborted from failed/passed runs.

**F. Retry discipline.** Treat a reproducibly flaky step as a defect to
repair; use scoped retries only for transient infrastructure errors with
bounded retry budget and a visible failure record. Do not relabel a
consistently failing assertion as intermittent.

**G. Lower overhead where it actually pays.** Compare runner-image startup,
container pull time, dependency install, fanout overhead, artifact transfer
and true critical path. Share setup artifacts only when freshness/security
invariants survive. Beware a cheap classifier that adds 90 seconds to every
8-second docs PR; measure its fixed overhead too.

## Before/after experiment

Report *observed* baseline and candidate, on comparable revision classes:
`change class | sample count | selected/skipped jobs | seeded fault detection |
p50/p90 latency | runner minutes | retries | cost rate and cache assumptions |
required-status outcome | savings confidence | rollback`.

Candidate value must include the classifier, trusted checkout, setup, final
gate, and any reruns caused by false low-risk decisions. Count action
executions only when observed; modeled savings are ESTIMATES. Keep **false
negative risk** explicit: suppressing a check that would have blocked a real
regression is unacceptable regardless of the runner-minute savings.

**Completion:** The generated workflow demonstrates classification
**controlling real dispatch**, every selected transitive obligation mapping
to actual executable commands and receipts, and an exact-source final gate
verifying both selected and intentionally skipped work. Show negative tests
for omitted/failed docs, model-consumed README, Rust dependencies, policy
changes, stale/altered plans and canceled jobs. Shadow-run against original
full acceptance, migrate the protected status under owner authority, confirm
the old unconditional expensive bootstrap stopped, and measure actual
runner-minutes and critical-path change before claiming optimization achieved.
Do not confuse YAML parsing, a simulated plan or local unit tests with an
independently observed consumer CI execution.


## Case-study transfer: low-latency documentation delivery (FR-DOC-1 through FR-DOC-4)

This is a skill procedure, not an installed application or universal SLA.
The bundled planner and classifier are optional reference helpers. Use
the existing dependency graph and consumer's trusted verifier commands
(or equivalent native tools). Before permitting a reduced route:

1. Freeze the independently qualified exact baseline/tree and prospective
   candidate/tree, audited path/type/mode and consumer inventory, real
   required contexts, and unaffected obligation rationale. Compare the
   complete trusted diff. Require producer exit zero and complete NUL
   framing, including both sides of additions, deletions and renames;
   refuse failed/empty/truncated/duplicate/unsafe inventories. Never use
   shell process substitution that hides producer failure. Do not trust
   candidate-edited classification or verifier policy.
2. Distinguish ordinary descriptive docs, packaged README, linked assets,
   normative specifications, generated projections, release/changelog
   inputs, site/config/generator/dependency inputs and mixed changes.
   Independently audit consumers, links and both old/new references.
   Exact audited doc/asset additions/deletions/renames may use the graph
   planner with required link/asset checks. The narrow known-README
   readiness probe remains deliberately conservative for these changes;
   it does not establish general coverage. Mixed paths require the union;
   unknown/ambiguous input requires full or HOLD.
3. Map applicable checks to actual deterministic verifier commands:
   structure, relative links/assets (including a planted broken link),
   claims/contracts, package/attribution and generated freshness where
   applicable. Parallelize independent work. Suppress unrelated native,
   compiler, proof or regeneration only after qualified baseline and
   audited impact establish unaffected obligations. Selected skipped,
   absent, stale, canceled or forged receipts cannot qualify. Independently
   verify effective provider protection and final verdict.
4. Revalidate the cumulative exact diff from the independently retained
   qualified anchor for consecutive doc landings. Do not select an older
   receipt merely by bounded ancestor search or trust an unqualified
   intermediate docs receipt as full. Keep anchor lineage (full receipt,
   exact tree, verified ancestry, selective receipt chain, audited impact
   and expiry/renewal criteria) in the private evidence record. If the
   anchor is unavailable, ambiguous, expired or the cumulative obligations
   changed, HOLD/full and obtain a new qualified anchor. No fixed count
   of doc landings proves or invalidates a baseline. The bundled helper
   accepts explicit refs; lineage authentication/renewal is a host action,
   not a new scheduler.
5. Replay real PR, independent reproducibility, postmerge, forward,
   dispatch and cut/release paths with the existing readiness/closure
   procedure. Keep normative full release gates and exact-tree custody.
   Verify actual dispatch and provider cancellations. Record observed
   scheduled/executed/skipped jobs and unique obligations/verdict, queue
   wait (or explicitly unavailable proxy), critical-path elapsed time,
   allocated runner minutes, retries and downstream lifecycle cost.
   Compare matched scope and assurance; target useful docs verdict in
   single-digit minutes when capacity permits, not an observed universal
   guarantee. One README probe is not general documentation acceptance.

Required host conformance controls before claiming consumer coverage:
ordinary docs, packaged README, linked asset update/broken reference,
added/deleted/renamed docs with audited consumers, symlink/mode/type and
adversarial paths, generated/source divergence, normative spec, mixed
code/config/dependency/CI, unavailable baseline/provider, self-modifying
classifier, skipped/forged final receipt, missing branch protection,
downstream regeneration leak, full release cut, partial/nonzero diff,
truncated/empty inventory and a long consecutive-doc lineage. Assert
expected selected obligations as well as route. Bundled synthetic tests
exercise the parser and planner; actual claim oracles, exact receipt
lineage, provider semantics and before/after speed require consumer
evidence. Record NOT_RUN/HOLD where unavailable. Do not invent a new
application to compensate for missing host authority.
