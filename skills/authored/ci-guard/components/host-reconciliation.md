# Host-job receipt reconciliation: provider evidence, not assumed graph behavior

## Why this exists

CI Guard's normalized v3 [SIMULATE](scenario-simulation.md) produces
`STRUCTURAL_PASS` from caller-declared graphs. It never establishes that
GitHub actually ran those jobs. A green local simulator may hide missing
hosted jobs, wrong workflow event, a stale revision, a rerun's polluted
job receipts, or a workflow that failed despite apparently successful jobs.

`scripts/ci_host_reconcile.py` is an **optional, read-only, standard-library
evidence adapter** to compare one selected normalized scenario against
specific GitHub Actions workflow **run attempts** and their actual jobs.
It adds a host-observation layer without modifying the canonical scenario
policy engine, static graph, overlap auditor, or cost comparator.

## Offline sample (no network, fictional evidence only)

From the standalone `skills/authored/ci-guard` package root:

```sh
python3 scripts/ci_scenario.py \
  --input examples/ci-scenario-fixture.json \
  --require-pass > /tmp/ci-scenario-output.json

python3 scripts/ci_host_reconcile.py \
  --simulator-results /tmp/ci-scenario-output.json \
  --mapping examples/ci-host-reconcile-map.json \
  --observations examples/ci-host-reconcile-observations.json \
  --require-pass

python3 -m unittest discover -s examples -p 'test_ci_host_reconcile.py' -v
```

The two sample JSON files are **fictional**, not provider or consumer data.
Offline observations always say
`OBSERVED_AS_SUPPLIED_NOT_AUTHENTICATED`, even if they mimic GitHub's API.

## Optional direct GitHub API observation

For an **owner-authorized** public or private repository with appropriate
`actions:read` access, supply a mapping using the exact real run ID,
run attempt, workflow path, full source SHA, expected provider event,
normalized job IDs and their **exact displayed job names**:

```sh
python3 scripts/ci_host_reconcile.py \
  --simulator-results /path/to/ci-scenario-output.json \
  --mapping /path/to/approved-real-run-mapping.json \
  --live --require-pass
```

Export an appropriately scoped `GH_TOKEN` through your shell's secret-manager
integration before invoking the command. The token is read from the environment;
it is never printed. Prefer your
host's secure secret environment injection, **not literal shell history**.
The tool makes only GET requests to bounded fixed
`https://api.github.com/repos/{owner}/{repo}/actions/runs/{id}/attempts/{attempt}` and
`/attempts/{attempt}/jobs?per_page=100&page=N`; it enforces TLS using
the standard trust store and disallows redirects, arbitrary remote hosts,
path traversal, oversized responses, duplicates and unbounded pagination.
No workflow dispatches, check-runs writes, release actions, token mutation
or untrusted repository script execution occur.

The caller, not the skill, authorizes the direct provider reads. The result
`OBSERVED_GITHUB_API_DIRECT` means live run/job API data were fetched and
validated **during the invocation**, not that the output JSON is digitally
signed or that host provider policy/permissions/custody are attested.
Files later supplied through `--observations` revert to the unauthenticated
label, even if they originated from a previous real API read.

## Targeted retry attribution (offline, two complete attempt receipts)

A retry may change provider job row IDs or the displayed `run_attempt`
while re-exposing jobs that succeeded in the previous attempt. **A new API
row is not necessarily new runner execution.** Supply a simulator summary,
one workflow mapping with `attempt: 2` (or any later attempt) and a matching
pair of *complete*, adjacent attempt observations:

```sh
python3 scripts/ci_host_reconcile.py \
  --simulator-results /path/to/synthetic-scenario-output.json \
  --mapping /path/to/approved-one-workflow-attempt-2-map.json \
  --retry-previous-observations /path/to/attempt-1-observations.json \
  --observations /path/to/attempt-2-observations.json \
  --require-pass
```

This mode is deliberately **offline-only**, with no provider authentication
and no authenticated pagination proof. The owner must separately verify that
the original API reads covered every page. The same full source SHA,
workflow path/event, run ID and required job set must appear in both
attempts. The earlier attempt must be a completed failure, the later
attempt a completed success, and the failed job must show a different job
ID and a new non-overlapping execution window. Previously successful jobs
must retain their old execution timestamps and conclusions even when
provider row IDs change. Partial, failed, skipped or unrecognized receipts,
missing/extra jobs, cross-run/source records and inconsistent attempts HOLD.

The result gives `carried_forward_jobs`,
`newly_reexecuted_jobs` and `inferred_new_execution_seconds`.
These values are based on *supplied timestamp equivalence*, not invoice
records or independently verified machine occupancy. Billing stays
`NOT_MEASURED`, all actual release/tag re-triggering stays
`NOT_VERIFIED`, and `end_to_end_ci_qualified` stays false. A final
successful original workflow attempt does not independently authorize
a downstream release workflow that already completed. Supported scope:
**one** workflow's immediately preceding attempt; do not extrapolate
this simple receipt model to arbitrary cross-workflow retries, mixed-source
rebuilds or provider semantics not yet verified.

## Direct GitHub pagination completeness and source custody (v1.6.5)

The documented per-attempt Jobs API reports `total_count` alongside
`jobs` (see [GitHub's official workflow-job REST reference](https://docs.github.com/en/rest/actions/workflow-jobs)). On **owner
authorized** `--live`, the adapter checks the run ID, attempt, event, full
source SHA, workflow path and completed conclusion before requesting jobs.
Every page must declare the same integer `total_count`, with no page
larger than 100, no repeated job IDs and exactly that many rows collected.
Short/empty pages before the declared total, inconsistent counts and totals
beyond the existing 200-job safety cap HOLD, rather than providing a
partial green receipt. The cap is intentional: larger matrices need a
separately audited, expanded adapter instead of an unbounded read.

When a job row exposes `head_sha`, it must match the mapped full source
revision. When `run_attempt` is present it must be a positive attempt
not later than the selected run attempt, since carried-forward success
rows may derive from an earlier attempt. The direct API read remains
a **time-of-read observation**, not cryptographically signed evidence
or proof of effective protection, workflow absence, runner occupancy
or provider billing. Caller-supplied `--observations` never inherit a
verified-pagination label: the JSON does not prove how it was fetched.

## Strict matching and fail-closed conditions

The normalized v3 simulator result must be `STRUCTURAL_PASS` on the
exact mapped `source_revision`, with the specific design/scenario
qualifying as expected. All scheduled jobs require one unique map to a
provider job name and one exact workflow run ID/attempt; every **actually
observed** job must be mapped, not quietly ignored. Exact host event,
full source HEAD, workflow source path, run attempt, completed host workflow,
overall workflow conclusion, mapped job statuses, and durations are checked.
Any unknown or failed comparison is `HOLD` or a nonzero CLI failure with
`--require-pass`.

Workflow run metadata and jobs must be fetched for **the exact same attempt**.
A prior failed run cannot borrow the later successful rerun's overall conclusion.
Use GitHub's explicit `/attempts/{attempt}` run endpoint, never
a latest-attempt overview for historical job evidence.

The normalized `ready` event does **not** automatically turn into a
provider `pull_request` event. The mapping explicitly declares the actual
GitHub API event for the selected scenario; event/workflow/stage provenance
is a caller responsibility, independently corroborated by the API fields.
Partial or mismatched matrix expansion, unmapped native/security/release
jobs, a stale SHA, a failed required verifier, incomplete job timestamps,
a contradictory run-level conclusion or a wrong workflow path must never
pass silently.

Even a `HOST_JOB_RECONCILED` result states:

- `end_to_end_ci_qualified: false` and
  `automatic_cutover_authorized: false`;
- `provider_dispatch_causality: NOT_VERIFIED`: a source/target run pair
  does not prove that the source actually dispatched the target;
- `protected_branch_rules`, `artifact_custody`, `release_side_effects`
  and `old_workflow_absence`: **NOT_VERIFIED**;
- `provider_billed_minutes`: **NOT_MEASURED**;
- only aggregate observed job execution durations and bounded first-to-last
  job wall-clock envelope, **not** a full DAG critical path, invoice, host
  queue/setup/wait breakdown or causal before/after savings.

This is a conservative lower-level observation bridge. It cannot
determine that other, unlisted/obsolete workflows did **not** run, or that
required external branch protection contexts and hosted seeded failures
remain effective. Those require independently authorized checks. Reconcile
real source files and active repository acceptance/conformance tests before
passing the manifest to the adapter.

## Negative controls

The [51 executable planted tests](../examples/test_ci_host_reconcile.py)
reject stale/wrong source, job rerun attempt mix-ups, event/path mismatch,
invalid selected source graph, missing/duplicated/unmapped verifier jobs,
failed or skipped checks, false-green workflow-level conclusion, invalid
timestamps, unauthorized arbitrary paths, and unbounded API job pages.
They also prove offline inputs cannot become a signed provider result.
Tests use a fake getter, never contact GitHub.

Do not use synthetic fixtures, caller-declared observations, nor this
host-job layer as evidence that any consuming repository's CI was
optimized, safely cut over or produced real cost savings. Feed authorized,
provider-verifiable receipts into the [Results Proof](results-proof.md)
method after independently verifying obligations, provider run lineage,
ruleset controls and actual before/after comparability.

## Complete historical allocation and pricing (optional offline lens)

Use `scripts/ci_cost_model.py --observations <normalized-evidence.json>` only
when the question is historical compute allocation or a policy-derived price
model, not scenario qualification. It is a downstream economic lens for the
host-observation toolkit, not a replacement for `ci_host_reconcile.py`, a live
collector, or the strict measured comparator.

The version-1 normalized input is a JSON object with exactly these fields:

- `schema_version`: integer 1; `provider` and `repository`: nonblank identifiers
  defining one provider/repository scope.
- `inventory`: frozen independent list of `{run_id, head, attempt_count}`
  (positive numeric provider IDs, exact full lowercase Git hashes).
- `attempts`: one envelope per enumerated attempt, including zero-job attempts:
  `{run_id, attempt, head, total_count, per_page, pages}`. Each page is
  `{page, total_count, jobs}`. Pages must start at 1, be complete and consecutive,
  and agree on the declared total; an empty attempt requires an explicit empty
  first page.
- Each normalized job contains exactly `id, run_id, head, name, labels,
  runner_id, sku, started_at, completed_at, status, conclusion`. Use a stable,
  lane-qualified job identity for `name` when displayed names repeat; do not
  guess or invent identities. Bind raw provider labels and explicit SKU
  classification to the original receipts outside this tool. `runner_id` is
  a positive integer for allocated work, zero or null for no assignment;
  unallocated jobs have null SKU. Timestamps must include a timezone. This
  schema supports completed success, failure, cancelled, skipped and timed_out
  conclusions; unsupported semantics HOLD.
- `pricing`: null for allocation-only accounting, otherwise
  `{source, retrieved_on, currency, rates_micros_per_minute}`. Rates are
  nonnegative integer millionths of one currency unit per minute, explicitly
  supplied by the caller. An explicitly zero rate is not missing evidence.
  The dated rate source is a caller declaration, not authenticated by this
  tool; verify policy, visibility, SKU, hardware, allowance and period separately.

The lens validates supplied inventory and page consistency, exact run/head,
terminal status, positive numeric identities, and complete SKU coverage when
pricing is requested. Stable execution windows, runner/SKU and canonical label
sets identify retained successes. A retained execution may occur at most once
in each attempt; changed outcome/runner/SKU/labels, conflicting row IDs and
overlapping work for the same normalized job identity HOLD. Distinct
nonoverlapping executions remain charged even when their job names recur.
Unallocated cancelled intervals are reported as a **proxy**, not proven
runner queue time; negative placeholder intervals are counted but not timed.

Output includes exact allocated microseconds, per-SKU counts, modeled
ceiling-per-execution minutes, and optional integer modeled compute
millionths. Convert millionths to currency by dividing by 1,000,000.
Different dated rate scenarios can be evaluated separately on identical
receipts, but modeled prices never become invoices. No actual billed minutes,
invoice, infrastructure TCO, verified queue time or qualification authority
is implied. Pricing excludes allowances, credits, storage and operational
costs unless separately evidenced; do not label it total lifecycle cost.
No network or file writes occur; invalid input exits 2 without an aggregate.

Limits: input file 16 MiB; up to 500 runs, 1,000 attempt envelopes, 20
attempts per run, 2,000 jobs per attempt and 100 jobs per page. The v1
schema is a normalized numeric-ID, minute-ceiling model, not universal
provider billing. The caller must authenticate original pages, independently
freeze inventory and normalize provider-specific identity and rate semantics.
A consistent supplied page inventory does not prove actual collection.

Local synthetic contract tests:

```sh
python3 -B -m unittest discover -s examples -p 'test_ci_cost_model.py' -v
```

## Bounded whole-list recovery and retained receipt integrity

The existing live GET collector retries only transient transport failures or
HTTP 502/503/504 in the attempt job listing. Each restart discards every
previous page and begins at page 1; page sizes 100, 50, 25 bound the work
(200 jobs maximum). No validation, identity, authorization, rate-limit or
malformed-output error is treated as a transient success. Exhaustion HOLD;
never consume a partial page list. No CI retry or provider mutation occurs.

The offline adjacent-attempt reconciler additionally checks exposed job source
hashes, strict positive attempt IDs, cross-job row ID reassignment, and exposed
retained runner ID/label stability (one-sided metadata is incomplete). A carried
success can report its original attempt or the new envelope attempt; a genuinely
new execution must report the new attempt when exposed and begin after the last
prior job completed. Old rows and new metadata IDs do not prove runner billing.
The checker does not establish that a failure was infrastructure-only, that
artifact consumers can reuse prior outputs, or that release effects occurred.
Before authorizing a retry, classify the failure, verify terminal provider state,
downstream dependency and artifact custody, and use the existing scoped owner
budget and fallback gates. Deterministic failures require diagnosis, not blind
retry. No absent metadata is interpreted as authenticated custody.

## Same-source retry preflight and independent archive bytes

The existing host reconciler supports an optional **offline advisory** mode:

```sh
python3 scripts/ci_host_reconcile.py --simulator-results scenario-results.json --mapping prior-mapping.json --observations prior-observations.json --retry-preflight plan.json --artifact-root retained-archives --require-pass
```

Map the exact prior failed attempt, not a future retry. Use one mapped run,
complete terminal job coverage, intended successful scenario, and no release
or other side effects. Unknown/deterministic failures require diagnosis; only
an explicitly evidenced transient-provider classification is eligible for
advisory preparation. An action_required run with no jobs is not success or
an eligible failed-job retry. Do not dispatch again after ambiguous transport.
The owner supplies and separately verifies actual dependency closure, failure
classification, budget, effective permissions and scoped authority.

Plan schema 1: schema_version, repository, source_revision, run_id, attempt,
scope, dependency_inventory_complete, side_effects_excluded, targets,
artifacts. Scope: authority_ref, job_ids, max_attempt (absolute attempt limit),
max_seconds (declared retry budget), used_seconds. Target: job_id,
classification, evidence_ref, estimated_seconds, requires (artifact IDs).
Exact failed-job set must match targets and scoped job IDs, with budget
remaining. No inferred scope, automatic retry or provider mutation.

Artifact record: id, producer_job_id, source_revision, run_id, attempt, path,
producer_sha256, consumer_sha256 (null if not yet observed). ID is a bounded
ASCII safe token; path must be exactly <id>.zip in the explicit artifact root.
Every required retained artifact must be listed with a successful producer
from the exact prior attempt, and no extra records or directory entries.
Matching producer/consumer-reported digests are not independent archive
verification. The tool streams local archive bytes and independently hashes
against the producer digest; does not extract archives. Missing bytes, digest
mismatch, unproven producer identity or missing dependency HOLD. No symlinked
files/ancestors or hardlinked archive files; 2 GiB per archive, 4 GiB total,
128 artifacts maximum. Use a trusted isolated read-only evidence directory;
file-change checks are bounded consistency checks, not filesystem race immunity.

RETRY_PREFLIGHT_READY_AS_SUPPLIED indicates consistency of the declared plan
and checked local bytes, never retry permission, authenticated provider origin,
actual failure causation, complete dependency discovery, or release authority.
Require independent owner/host authorization before any retry. If no archives
are needed, explicitly declare empty dependency lists and no artifacts; omit
the artifact root. HOLD returns 3 with --require-pass; malformed/unsafe input
returns 2. Manual fallback preserves every acceptance predicate and does not
claim a byte rehash without an actual trusted hashing mechanism.



## Runner disk capacity preflight

Use this optional disk-first capacity component when a runner has ENOSPC,
quota/inode errors, or a large build, archive extraction, restore or test
fan-out. First classify actual failure evidence: disk blocks, inode limit,
quota, container writable layer, permission, memory or unrelated error.
Do not infer disk exhaustion from a generic build failure.

Obtain authorized read-only volume, workspace, temp, container/overlay,
cache and output mappings from the actual runner, using native filesystem
and quota tools when available. Resolve shared backing and mount aliases,
effective per-user/container quotas, and inode applicability; do not sum
free bytes across independent filesystems or count aliased backing twice.
Record source, run, attempt, job, collection instant and provenance privately.
A runner label or advertised SSD capacity is not current allocatable space.
Include existing baseline use, sparse/shared files, open-but-deleted files,
extraction amplification, concurrent writers and protected evidence.
Use actual filesystem available space (not apparent file length); apply the
most restrictive known quota. Unknown topology, quota, inode applicability
or peak growth is a HOLD on capacity confidence, not permission to clean.

The existing offline cost helper has a distinct capacity mode:

```sh
python3 scripts/ci_cost_model.py --disk-capacity disk-evidence.json
```

Schema v1: schema_version, source_revision (full SHA), run_id, attempt,
job_id (positive integers), topology_complete (actual boolean), domains,
expected_demands, demands. The host independently freezes the topology and
phase/domain roster before demand estimates. Domain: id, backing_id,
effective_free_bytes (integer or null), reserve_bytes (positive integer),
inode_state (known/not_applicable/unknown), effective_free_inodes and
reserve_inodes (integers when known, otherwise null), quota_known (boolean).
Demand roster: phase, domain. Demand rows: phase, domain, additional_bytes,
additional_inodes (nonnegative integer or null), evidence
(bounded_estimate/observed_upper_bound/unknown). An observed upper bound
requires independent justification; sampled peak alone is not a bound.
Use additional growth from the same baseline, including simultaneous
intermediates and unpacking, not total size already present. No negative
reclaim, time-based overlap discount, or reuse credit is accepted. Shared
backing IDs HOLD until the host resolves them into one effective domain;
multiple quotas sharing a backing pool need a richer independent model.
Inodes not applicable must be explicitly justified. Null is unknown, not zero.
Each phase/domain demand must match the independent roster exactly.

The conservative model adds all incremental upper bounds per domain and
subtracts a positive owner-selected reserve from effective available capacity.
A positive result is CAPACITY_ENVELOPE_FITS_AS_SUPPLIED, not peak measurement,
provider authentication or dispatch permission; HOLD returns 3, invalid
input returns 2. The model may overstate demand when phases do not overlap;
do not silently relax it. Compare a separately authorized partition,
serialized build, artifact streaming, larger runner or scoped cleanup plan
against preserved obligations and lifecycle cost. Protect toolchains,
active jobs, source, signing material, logs, required artifacts and caches
with unknown rebuild cost; no blanket deletion, cache purge, elevated
permission, process killing or vendor image modification. Revalidate exact
identity and ownership before any separately approved host mutation; use
observed pre/post available bytes and inodes, not promised reclaim.
No cleanup, scheduling, provider call or recursive filesystem scan is
implemented by this helper. The optional one-shot raw sampler below is
separate from the offline capacity evaluator. Manual fallback uses the same ledger and HOLD
conditions without claiming execution. Actual peak, failure avoidance,
artifact retention charges, cache charges and compute savings remain separate
unmeasured outcomes until independently evidenced.



### Phase-bound sampled pressure evidence

After separate host authorization, collect a pre-workload baseline and
periodic effective free bytes/inodes for each backing domain, using one
monotonic job clock. Record every phase start/end, including artifact
restore/extraction, compilation, tests, packaging and evidence retention.
Sample at boundaries and an owner-selected maximum interval; missing
samples (including a runner crash) are missing evidence, never success.
Use a bounded collector that does not enumerate file contents or secrets;
keep sample logs small and preserve verifier exit codes. Do not let a
monitor failure, warning or cleanup attempt replace the actual test result.
The host must verify effective quota accounting and actual runner identity.

```sh
python3 scripts/ci_cost_model.py --disk-trace disk-trace.json
```

Trace schema v1: schema_version, capacity (complete disk-capacity v1
document), clock, job_start_ms, job_end_ms, max_gap_ms, phases, samples.
All times are nonnegative integer milliseconds on the same declared clock,
not wall time. Phase rows: phase, domain, start_ms, end_ms; exactly the
independently frozen demand roster. Sample rows: source_revision, run_id,
attempt, job_id, clock, domain, backing_id, at_ms, effective_free_bytes,
effective_free_inodes. Each domain requires a baseline equal to the
preflight, an end sample and samples at every phase boundary; gaps greater
than max_gap_ms HOLD. Null capacity remains unknown. Duplicate domain
instants are invalid; foreign execution/backing/clock evidence HOLD.
At most 4,096 phases and 32,768 samples; trace evaluation itself starts
no sampling process.

The report preserves minimum sampled free bytes/inodes per domain and
phase, and reserve breaches even when later samples recover. A clean
trace is SAMPLED_TRACE_RECONCILED_AS_SUPPLIED, not a continuous peak,
proof of causal failure, or permission to dispatch or clean. A retrospective
trace cannot waive a failed conservative forecast. Phase overlap by itself
does not prove that earlier allocations were released; no temporal discount
is applied. Before forecasting a smaller peak, independently establish
allocation lifetimes, release custody, concurrent writers and storage
domain boundaries. If these are unavailable, retain the conservative
envelope. For manual fallback reconcile the same identity, coverage,
baseline and reserve predicates; do not claim a monitor ran.


### Optional one-shot runner filesystem sampler

```sh
python3 scripts/ci_cost_model.py --disk-sample sample-scope.json
```

The optional Python 3.9+ POSIX sampler reads filesystem counters using
descriptor-bound stat/fstatvfs, never directory contents. It takes one
snapshot of at most 32 explicitly authorized directories, prints JSON
to stdout, and exits. Schema v1: schema_version, source_revision, run_id,
attempt, job_id, clock, domains; each domain has id, backing_id, path
(absolute non-root normalized local POSIX directory), expected_device
(independently obtained numeric st_dev). The host authorizes actual
directory access and verifies the real runner, clock and backing topology.
No environment discovery, network access, workload execution, persistence
or cleanup. Do not point it at network mounts or untrusted filesystems;
native filesystem calls can block, so use a host-enforced execution timeout.
No background or recurring sampling is initiated. The host may invoke it
at separately approved phase boundaries or intervals and must preserve
the actual verifier's exit code independently of sampler exit.

The sampler walks components using directory descriptors and O_NOFOLLOW;
symlinks (including ancestors), dot segments, non-directories, device
mismatch and unresolved same-device/backing aliases HOLD. Native device
identity does not prove independent physical storage (overlay, quotas and
shared pools still require host evidence). Per-domain start/end monotonic
nanoseconds are actual read-window bounds, not simultaneous timestamps.
Declared execution and clock labels are not authenticated. On unsupported
hosts (including Windows), use authorized native counters and the same
manual evidence contract; no shell emulation or automatic install.

RAW_FILESYSTEM_SAMPLE_COLLECTED means raw available blocks multiplied by
fragment size and raw available inode counters were read. Sentinel or
unknown counters HOLD; a zero total inode count does not prove that
inode limits are inapplicable. Effective quota fields remain null even
on success. Do not paste raw filesystem counters into the effective
capacity trace unless independently verified quota/topology rules justify
the conversion; record separate provenance, and do not invent a common
timestamp for sequential reads. The strict trace schema requires boundary
samples, so an imprecise boundary stays HOLD rather than rounding to a
fabricated instant. This helper does not itself assemble a complete trace.
Private paths and OS exception text are omitted from sample reports;
domain aliases must be safe, non-sensitive identifiers. Local receipts
remain private and public feedback stays categorical. HOLD exits 3;
invalid input exits 2. Neither exit is a test or build outcome.


### Reconcile raw samples with independent effective quota bounds

```sh
python3 scripts/ci_cost_model.py --disk-effective effective-evidence.json
```

Schema v1: schema_version, scope, raw_sample (complete one-shot receipt),
quota_evidence. Scope and quota_evidence repeat source_revision, run_id,
attempt, job_id, clock. Scope also has topology_complete and domains:
domain, backing_id, device, expected_constraints (independent list of
applicable quota IDs). Quota evidence includes raw_sha256 (canonical
sorted-key compact ASCII JSON SHA-256 of the full raw receipt) and domains:
domain, backing_id, device, valid_from_ns, valid_until_ns, complete,
constraints. Each constraint: id, byte_state, remaining_bytes_lower_bound,
inode_state, remaining_inodes_lower_bound. States limited/unlimited/unknown;
limited requires a nonnegative integer bound; other states require null.
A zero remaining bound is real exhaustion, not missing data. A complete
empty roster is allowed only when independent host evidence establishes no
applicable quota. Include all user, group, project, container/overlay and
shared-pool constraints that apply; incomplete topology or quota HOLD.
The host must establish conservative remaining-capacity lower bounds over
the entire raw read window, not merely quote a quota limit or point-in-time
usage. A broad asserted validity window is not evidence by itself.

The offline bridge checks execution and backing identities, complete domain
and constraint membership, raw digest, raw authority flags, quota window
containment, and known counters. It takes the minimum raw available counter
and all applicable declared remaining quota lower bounds independently for
bytes and inodes. It never adds capacities, credits cleanup or substitutes
unknown with zero. Shared backing remains unresolved HOLD. Any envelope
HOLD nulls all effective counters; diagnostic read windows remain visible.
A consistent receipt is EFFECTIVE_CAPACITY_RECONCILED_AS_SUPPLIED, not
authenticated quota provenance or measured continuous peak. Preserve
actual monotonic nanosecond read windows and both receipt digests; no
at_ms or simultaneous boundary timestamp is manufactured. Current bridge
requires known raw inode counters; unsupported/inapplicable inode cases
use independent manual evidence, not a fabricated value. Use the separate window-aware trace adapter below to bind these receipts
near phase boundaries; do not round them into the strict instant trace. No native
quota collector, host verification, dispatch or cleanup authority is
provided. HOLD exits 3; malformed input exits 2.


### Window-aware phase trace reconciliation

```sh
python3 scripts/ci_cost_model.py --disk-window-trace window-trace.json
```

Schema v1: schema_version, capacity (full capacity v1 input), scope
(independently frozen effective scope), job_start_ns, job_end_ns,
max_gap_ns, boundary_slack_ns, phases, bundles. Times are nonnegative
integer nanoseconds on the same declared monotonic clock. Slack is positive
and no greater than max_gap_ns; select both independently before observing
results. Phase rows: phase, domain, start_ns, end_ns, matching the complete
capacity demand roster. Bundles are complete raw-to-effective inputs, not
precomputed passes; up to 512 bundles and 1,024 phases. Existing 16 MiB
CLI input limit applies. Recompute each bundle, require identical frozen
scope including devices and constraint IDs, reject duplicate raw digests
and overlapping domain read windows. Do not sum samples across domains.

For each domain require a full read before workload start and after
workload end, both within boundary slack, and the latest baseline must
equal preflight capacity. For each phase require wholly contained reads
near both edges: the start-side read must end within slack of phase start,
the end-side read must start within slack of phase end. A read crossing a
phase boundary does not establish which phase caused the pressure. Require
every consecutive pair of read windows to have worst-case spacing
(next end minus previous start) within max_gap_ns, not midpoint spacing.
One short phase may have one read satisfying both edges. Do not imply
simultaneous sampling across filesystems, exact instant coverage or
continuous peak measurement. Preserve each read window and raw/quota
digest. Low conservative quota-adjusted bounds indicate reserve not
established, not proof of actual exhaustion; later recovery cannot erase
that signal. Missing coverage, scope drift or a HOLD bundle prevents
qualification. A retrospective trace cannot waive preflight HOLD.
The adapter supports known inode counters only, matching the effective
bridge; other platforms use a separately validated manual trace. No
native quota provenance, causal failure, allocation release, billing,
dispatch or cleanup authority is established. HOLD exits 3; malformed
input exits 2. Do not substitute this result for a workload's exit status.


### Conditional allocation lifetime forecasting

```sh
python3 scripts/ci_cost_model.py --disk-lifetimes lifetime-plan.json
```

Schema v1: schema_version, capacity (complete capacity v1), capacity_sha256
(canonical compact sorted-key ASCII JSON SHA-256), horizon_ms, writers_complete,
phases, expected_allocations, allocations. All times are relative integer
milliseconds on a declared forecast horizon, not actual trace timestamps.
Phase rows: phase, domain, earliest_start_ms, latest_end_ms. Freeze the
complete phase/domain roster and include background/concurrent writers;
unknown coverage HOLD. Independently inventory allocation IDs before
bounds: id, phase (producer), domain, consumers (list of every same-domain
phase that may still need the bytes), retention (through_job or
release_candidate). Cross-domain transfers require separate allocations
on both domains, including staging and extraction amplification. Each
allocation row: id, bytes_upper_bound, inodes_upper_bound,
release_latest_ms, release_evidence. Bytes and applicable inodes are
nonnegative integer incremental upper bounds; inapplicable inodes null.
Allocation bounds must sum exactly to each independent phase demand.
No discount for unmodeled allocation classes or same-count substitutions.
At most 4,096 phases/allocations, subject to the existing input byte limit.

Charge each allocation at its producer's earliest possible start. Keep
through_job and unknown-release objects to the end of the horizon.
A release candidate may end earlier only with a paired latest release
time and evidence reference, not before producer and all consumers finish.
Host must separately establish that the release is enforced, applicable,
safe and includes physical reclaim (open handles, hard links, shared
backing, snapshots, leases); an opaque reference alone is not proof.
If uncertain use null for both fields. Same-tick additions precede
releases: no assumption that deletion frees space before allocation.
Compute independent byte and inode maxima per domain; subtract protected
reserve. No credit for deleting baseline data. A structural preflight
HOLD cannot be waived; preserve the original conservative forecast and
numerical reserve violations alongside the conditional result. Incomplete
model evidence nulls conditional headroom. A numerical conservative HOLD
may yield CONDITIONAL_LIFETIME_ENVELOPE_FITS_AS_SUPPLIED only as an
alternative design estimate, not permission to bypass existing readiness,
execute a cleanup or dispatch. The existing conservative preflight and
trace gates remain unchanged. Do not present the difference as measured
reclaim, actual peak or savings. Verify independently controlled release
and actual phase behavior in a separately authorized trial. Manual
fallback applies the same lifetime, consumer and overlap rules. HOLD exits
3; malformed input exits 2.


## Persistent artifact and cache storage exposure

```sh
python3 scripts/ci_cost_model.py --storage-usage storage-history.json
```

Separate retained remote objects from runner-local disk, compute minutes,
logs, Packages and custom images. GitHub's billing documentation
(https://docs.github.com/en/billing/concepts/product-billing/github-actions,
reviewed 2026-11-29) describes hourly storage accrual, shared artifact and
Packages allowance, and per-repository hourly peak cache usage with a
separate included amount. Deletion reduces future accrual, not prior
usage. The cache rules and limits can change; confirm current policy and
account scope before any economic decision. See also
https://docs.github.com/en/actions/reference/workflows-and-actions/dependency-caching.
These public references are optional, not runtime dependencies.

The offline GitHub Actions exposure model accepts schema_version (1),
provider (github-actions), basis (historical_as_supplied or
conditional_scenario), window_start_s, window_end_s, repositories,
inventory, objects, pricing. Use aligned integer UTC epoch seconds,
positive whole-hour window at most 744 hours. Repository rows:
repository, history_complete, cache_allowance_bytes (explicit nonnegative
integer or null). Independently freeze scope and complete object inventory
including objects already present at window start and objects deleted
during the window; a current API listing alone is not historical coverage.
Inventory rows: repository, kind (artifact/cache), id; at most 8,192
unique object identities. Object rows repeat these keys plus stored_bytes,
created_s, removed_s, lifecycle_known. Known lifetimes use fixed stored
size and half-open intervals; null removal with lifecycle_known=true means
independently established retention through the end of the window (or
explicit scenario assumption), not an unknown deletion date. An expiry
setting is not proof of actual historical removal. Unknown bytes or
creation, incomplete history, foreign/missing rows or outside-window
objects HOLD; empty rosters only with independent complete scope.
If size changes, normalize independently into distinct non-overlapping
lifetime segments with auditable IDs; do not count logical duplicates as
physical stored bytes without evidence. Integer-second model cannot
resolve unobserved subsecond overlap or provider meter sampling.

Artifact exposure is continuous byte-seconds clipped to the window,
not an assertion of exact provider hourly metering. Cache exposure is the
sum of per-hour maximum simultaneous retained bytes per repository; same
instant removals/additions follow the half-open convention. If transition
order is unknown, HOLD historical completeness or use an explicit
conservative scenario. Apply each repository's declared cache allowance
to its own hourly peak, never pool allowances. Unknown allowance leaves
excess exposure null. End live bytes exclude objects removed at the
boundary and objects created at or after it; this is not a live API read.
On coverage HOLD, all computed exposure values are null.

Optional pricing: source, retrieved_on (ISO date), currency, bytes_per_gb
(1000000000 or 1073741824 as justified), artifact_micros_per_gb_hour,
cache_micros_per_gb_hour. Null pricing means exposure only. Return exact
numerator/denominator microcurrency sensitivities, not invoice rounding:
artifact gross before any allowances, cache excess above the supplied
allowance. Never infer artifact net billable without the full owner
billing-cycle shared allowance/Packages ledger, or actual cache charges
without configured limits, eligibility, provider usage and billing
receipts. No free-tier, budget, rate or credit assumptions are hardcoded.
A scenario is not measured savings; match same workload, window,
obligations and retention before comparing. Protect audit evidence,
release artifacts and downstream consumers; cache eviction may increase
compute, network, failure rate or latency. No deletion, policy changes,
provider API calls or spending authority. HOLD exits 3; malformed input
exits 2. Manual fallback uses the same byte-time, hourly peak and
evidence rules without claiming execution.


### Matched cache retention versus rebuild trade-off

```sh
python3 scripts/ci_cost_model.py --cache-tradeoff cache-comparison.json
```

Schema v1: schema_version, workload_sha256 (digest of independently
frozen workload and obligations), scope_complete, expected_jobs,
compute_pricing (existing dated per-SKU integer microcurrency/minute
table), baseline, candidate. Freeze all execution units, including
retry/rebuild work, before comparing. Each expected job: id, repository,
sku, fixed_work_seconds, max_latency_seconds, obligations (nonempty
list of required IDs), eligible_cache_ids (independently established
compatible cache object IDs). Each policy: workload_sha256, storage
(complete storage-usage input with conditional_scenario basis), jobs.
Job rows: id, start_s (allocated runner start), outcome (hit/miss/bypass),
cache_id (hit only), restore_seconds, rebuild_seconds, save_seconds,
queue_seconds, transfer_micros (explicit nonnegative incremental
transfer/network charge or null), obligations. All durations integer
seconds; fixed work is charged identically; restore precedes other work.
A miss/bypass must account for rebuild; bypass cannot restore/save.
Use the same independent job roster, source/workload, required outputs,
repository allowances, storage pricing, and observation horizon.
Artifacts and their lifetimes must be identical across policies.
No artifact-retention benefit is attributed to a cache decision.

Recompute both storage models; cache hits must reference a declared
eligible object present in the same repository throughout the restore
interval. This checks consistency, not actual key compatibility,
cache creation causality, successful restore or hit probability.
Independently justify all cache lifecycle and job outcome assumptions,
including creation/upload, invalidation, evictions, concurrent writes,
retries and transfer charges; model the full affected storage scope.
Zero cost is explicit; unknown rates, allowance, transfer or coverage
HOLD, as do changed obligations, exceeded per-job latency budgets,
missing executions or inconsistent scenario scope. Count compute by
ceiling each modeled allocated execution to a minute, plus explicit
transfer charges and exact rational cache above-allowance sensitivity.
Do not add gross artifact sensitivity to this cache-only comparison.
Report both policies, job duration and latency, exact rational baseline
minus candidate microcurrency, and lower modeled exposure (or equal).
HOLD suppresses the cost comparison. Per-job latency is queue plus
allocated duration, not DAG critical path or whole-workflow SLA.
No probability extrapolation, workload verification, actual invoice,
measured savings, retention mutation, deletion or dispatch authority.
Manual fallback uses identical scope, rates and per-job accounting.
HOLD exits 3; malformed input exits 2.


## Fixed-corpus evidence replay and stable lane custody

For pathological repair use the fixed-corpus mode when reconciling a frozen
provider extract. The existing --observations mode remains a legacy
diagnostic with DISPLAY_NAME_CANDIDATE_ONLY, not a stable-lane receipt.
Do not use a display name alone as a portable execution identity.

```sh
python3 scripts/ci_cost_model.py --replay observations.json \
  --lanes independent-lanes.json --expect frozen-expectation.json \
  --expect-sha256 <independently-pinned-expectation-file-sha256>
```

The lane document has schema_version=1, provider, repository,
run_inventory_sha256 (canonical JSON digest of the complete frozen run
roster), origin (independent enumeration reference), rows. Each row has
run_id, attempt, job_id, name, lane. Freeze independently from the measured
job rows, e.g. from a source-bound workflow/matrix/attempt mapping and
independently validated provider identity. Include every row, including
unallocated rows; exact membership and display name must match. Separate
parallel same-name lanes; do not use mutable runner/labels as identity.
A carry is keyed by run, stable lane, UTC instants; runner, SKU, name,
sorted labels and success must match, and each attempt can hold it once.
Unallocated and allocated identical execution keys conflict; nonterminal,
unknown/negative allocated durations and partial malformed timestamps fail.

Expectation fields: schema_version=1, observations_sha256, lanes_sha256,
expected_report_sha256. The first two pin exact UTF-8 input file bytes;
the third pins the entire expected accounting report (canonical sorted
compact ASCII JSON, no NaN), independently derived or previously approved.
Pin the expectation file itself outside the input bundle. Do not calculate
the expected result from the candidate under test merely to make it green.
The script verifies all bytes before use, strict JSON, full attempt/page
membership, explicit dated SKU pricing and exact report digest. Any
mismatch exits 2 with no totals. This reproduces the fixed corpus only;
it does not establish acquisition provenance, authenticity or live billing.
Report enumerated attempts, attempts with job rows and runs without job
rows separately. Corrected results are new receipts: retain the frozen
baseline and show exact delta/cause separately, never overwrite it.


## Four-scope temporal allocation reconciliation

Use a separately pinned envelope to recompute the full stable-lane cost
replay before attributing allocations. Never split or re-round modeled
billable minutes; split only integer allocated microseconds. The complete
original accounting remains unchanged.

```sh
python3 scripts/ci_cost_model.py --temporal-scopes scope-bundle.json \
  --expect-sha256 "$INDEPENDENT_INPUT_SHA256"
python3 scripts/ci_cost_model.py --scope-compare scope-pair.json \
  --expect-sha256 "$INDEPENDENT_PAIR_SHA256"
```

Scope bundle v1: schema_version, observations (complete original cost
input), lanes (complete independent stable lane roster), accounting_sha256
(pinned canonical full accounting report digest), attribution. Attribution:
complete (true only for independently complete lifecycle inventory),
cohort_origin, prs, runs, executions. PR rows: pr_id (positive integer),
match_id (independent matched workload unit), workload_sha256, final_head,
merged_at (timezone-aware), expected_obligations (nonempty independent
obligation roster). Run rows: run_id, pr_id, head, event; every frozen run
belongs to exactly one PR, including empty runs. Execution rows: run_id,
attempt, job_id (the originating allocated execution, not a carried row),
obligations (independent mapped obligation IDs or explicit empty list).
Include failed retries and necessary producer/consumer support in the
obligation attribution where applicable; charge an execution once even if
it serves multiple obligations. Require successful coverage of every
declared obligation; do not infer success or obligation membership from
event, timing, name or commit alone. A complete map requires independent
custody of downstream workflows, exact source and obligation semantics.
A job's successful conclusion is not independently proven detector parity.

Report exact-final-head (all executions on that PR's declared final head),
strictly-premerge (all lifecycle execution intervals clipped at merge),
obligation-complete (all explicitly obligation-mapped executions, including
failed attempts), full-lifecycle (all distinct allocated executions in the
frozen scope). Scopes overlap; never sum them. Also report exact-head pre/post
and full lifecycle pre/post separately. For every execution and PR require
pre+post=original allocation; global full lifecycle equals frozen accounting.
Event labels remain separate. Comparison bundle v1: schema_version,
baseline_scope, candidate_scope, comparable_workload, baseline, candidate
(full scope bundles). Recompute both; same selected scope, same provider
and repository, independent nonoverlapping run IDs and matched unit IDs,
workload digests and obligations required. Comparable_workload is an
independent declaration, including matched host/cache/toolchain/observation
boundaries and assurance, not something digest equality authenticates.
A delta is allocated time as supplied, not causal savings, invoice or
qualification. Any mismatch exits 2 without totals. Pin the complete
bundle bytes independently and preserve the prior baseline. No provider
collection, workflow mutation or publication.


## Frozen allocation correction ledger

For FR-6, preserve the original published report and independently pinned
canonical report SHA-256. Recompute both full temporal-scope inputs and
record a correction beside the original, not as a replacement or saving.

```sh
python3 scripts/ci_cost_model.py --correction-ledger corrections.json \
  --expect-sha256 "$PINNED_LEDGER_BYTES_SHA256" \
  --frozen-sha256 "$ORIGINAL_TEMPORAL_REPORT_SHA256"
```

Schema v1: schema_version, frozen, corrected (complete temporal scope
bundles), scope (one of four), corrections. This narrowly supported
allocation-correction path requires identical frozen PR and workload
identities, merge instants, run/head/event inventory, obligation roster
and pricing. Different cohorts, changed scope boundaries and changed
rates require separate explicitly governed restatement, not this path.
For each changed per-PR figure across all four scopes and pre/post
subtotals, supply pr_id, metric, frozen_micros, corrected_micros,
delta_micros (corrected minus frozen), cause, evidence_sha256. Supported
metrics are the four scope names, postmerge, exact_head_premerge and
exact_head_postmerge. No unchanged or duplicate rows, no hidden deltas.
Recompute both bundles, validate each ledger row and complete changed
figure membership, then output original and corrected totals side by
side. Original evidence and report remain immutable by procedure; the
helper does not write or overwrite files. The evidence digest is a
reference to independently validated cause evidence, not proof that the
cause is true. This mode corrects allocated time only; other accounting
metrics require their own restatement contract. An invalid or no-change
ledger exits 2 without totals. A correction is not causal savings,
provider authentication, qualification or permission to change evidence.


## Four dated compute economics models and accounting restatement

Use --economic-scenarios with --expect-sha256 pinned to the complete
input bytes. Schema v1: schema_version, observations, lanes,
accounting_sha256 (canonical full stable-lane accounting report digest),
models. Exactly four model rows: kind (public-standard, private-standard,
nominal-larger, self-hosted), pricing (existing dated per-SKU rate card),
effective_from/effective_through (inclusive ISO dates), mapping
(observed_sku, modeled_sku), eligibility_evidence, infrastructure_tco.
Require explicit complete mapping and rates for every observed SKU and
same currency across models. Public standard zero rates require independent
current policy/eligibility evidence; no policy or price is hardcoded.
Use the same per-execution rounded minutes, not newly rounded aggregate
hours. Report allocated time, modeled billable-equivalent minutes and
policy-derived compute equivalents separately. Compare observed UTC date
range with the supplied policy period and retrieval date; cross-period
application is explicitly a sensitivity, not historical billing.
Nominal larger-runner mapping is equal-duration only, never hardware
parity or performance forecast. Keep provider platform compute and
self-hosted infrastructure TCO separate. TCO is null unless supplied
as amount_micros, currency, accounting_sha256, evidence_sha256 and
basis=measured-as-supplied for the same scope; platform plus TCO stays
null when TCO is unknown. Independently verify infrastructure cost,
public-runner security/isolation and policy before considering self-hosting.
Actual billed usage remains UNAVAILABLE without a separate billing receipt.
No spend, migration or qualification authority.

Use --accounting-corrections with --expect-sha256 and --frozen-sha256
(original canonical accounting report digest). Schema v1: schema_version,
frozen, corrected (each observations and lanes), mode (same-context or
changed-context-restatement), context_changes, corrections.
Recompute both complete accounting reports and preserve them side by side.
Same provider/repository required. Context is frozen run roster and
pricing; changed context requires an exact change ledger (field inventory
or pricing, frozen_sha256, corrected_sha256, cause, evidence_sha256).
For every changed count, total, per-SKU figure or modeled compute
equivalent, provide metric (list of path segments, e.g. ["totals",
"allocated_micros"]), frozen, corrected, delta (corrected minus frozen
for same-context, null for changed context or unknown price), cause and
evidence_sha256. Explicit absent SKU counts are zero only within complete
replays; unavailable pricing is null. Changed context is a restatement,
not comparable savings. Temporal scopes use the separate allocation
correction ledger above. Preserve original published evidence; this
helper does not overwrite or authenticate the cause references.
Malformed, inconsistent or incomplete input exits 2 without totals.
