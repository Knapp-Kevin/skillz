# Optional deterministic arithmetic helper

Python 3.9+ standard library; execute only the exact reviewed script
with explicitly authorized, minimized data. It reads at most 256 KiB
from stdin, emits one JSON object to stdout, no filesystem/network or
system writes. It validates exact decimal strings (not floats),
bounded list sizes, one explicit currency and decimal scale. It does
not discover financial data, infer classifications, compute taxes,
payroll, FX rates, filing obligations or certify completeness.

Input is one JSON object, with operation and currency (three uppercase
letters) and scale (0–4). All amounts strings, exact scale or fewer
decimal places, absolute value <= 10^12. Input amounts requiring rounding are rejected. Only the explicitly
named output allocation policies below perform rounding. Use the entity's actual
currency/approved precision, not a default assumption.

Default `precision_basis` is `iso_minor_unit`: the supplied scale must
match the bundled numeric ISO 4217 minor-unit exponent. No guessing for
unlisted or N.A. codes. Receipts report scale, precision_basis,
iso_minor_unit (null when unavailable) and iso_minor_unit_snapshot.
For verified entity/book/period precision that differs from the ISO
minor unit, explicitly supply `precision_basis: "caller_declared_book"`.
This is an arithmetic-only declaration, not proof of policy approval,
current currency validity, or settlement precision. Never switch modes
automatically after rejection; verify the applicable precision and record
its authority outside the helper. XTS and XXX are not accepted in either
mode. The same amount bounds and precision checks apply in both.
The embedded numeric facts cover 165 codes with numeric exponents from
SIX List One dated 2026-09-17; no live freshness is implied. Verify the
applicable historical/current list for the actual engagement. Source:
https://www.six-group.com/en/products-services/financial-information/market-reference-data/data-standards.html
Pinned source snapshot read from
https://github.com/unitsml/iso4217/blob/397e056924921e48e7d9cab56b4bbad1158adf5d/raw/list-one.xml
(blob 1b8df1bec436592b955286d4e39c72518be9e444); only numeric code/exponent
facts extracted, no upstream program or explanatory text incorporated.

All identifier fields require pre-mapped opaque IDs of 1–80 ASCII
characters from `[A-Za-z0-9_.:-]`. Map real account labels such as
`1000 Cash` or `4000/Revenue` to stable, unique IDs (e.g. `acct:1000`)
in the authorized workpaper before invoking the helper. Preserve the
private mapping and source identity; never strip characters or merge
accounts in a way that creates collisions.

- journal: lines array of objects {journal_id, account, debit, credit}.
  Each row has exactly one positive side; groups by journal_id. All
  rows belong to one entity/book/currency scoped outside the helper.
  Output per-journal debit, credit and difference; balanced only if
  each zero and there are no unresolved repeated-line candidates. Identical
  (journal_id, account, numeric debit, numeric credit) tuples are flagged
  as duplicate-line candidates, including equivalent decimal spellings.
  The optional duplicate_line_candidates array reports journal_id and
  repeated_rows (occurrences beyond the first). A balanced journal set
  with candidates returns HOLD (exit 2); an unbalanced set remains
  NOT_RECONCILED, with the same flags. Totals include every supplied row.
  Equal tuples may represent legitimate distinct transactions; reconcile
  their independent source line/transaction identities before acceptance.
  Never silently deduplicate, discard rows, or infer confirmed duplicate
  posting from a tuple match. This check cannot detect renamed journal
  IDs or omitted balanced events. Input completeness/classification still
  require independent evidence.
- reconciliation: statement_open, statement_close, statement_activity
  (list of signed amounts), book_open, book_close, book_activity,
  statement_adjustments, book_adjustments (signed amount lists).
  Checks each opening+activity tie and both adjusted closing totals;
  all three differences must be zero. Signs are supplied from approved
  source semantics; all timing items must be independently justified.
- aging: as_of (ISO date), items [{id, due_date (ISO date or null),
  open_amount}]. Amounts are nonnegative after verified allocations;
  credits/unapplied cash must be separately reported by the caller.
  Reject duplicates and empty item sets (no exposure established). Buckets CURRENT, 1_30, 31_60, 61_90, OVER_90,
  UNKNOWN_DUE. Future due/current includes due today. An unknown date
  retains the amount but is not assigned a known bucket.
- cash_forecast: opening, periods [{id,inflow,outflow}], positive or
  zero flow amounts; opening may be negative. Ordered periods are
  supplied and validated for distinct IDs; output rollforward and
  shortfalls. No dates or collection likelihood inferred.

- payment_allocation: documents and payments are nonempty arrays of
  {id, party, amount}; allocations are {id, document, payment, amount}.
  All amounts positive. Use verified net open principal and unallocated
  payments for one entity, currency and cutoff. IDs are opaque aliases.
  Same-party references only; rejects duplicate IDs, unknown references,
  over-allocation and negative/zero amounts. Returns each residual and
  aggregate allocated, open and unapplied amounts. It validates proposed
  allocations, never chooses matching, posts, or approves a transaction.
- balance_rollforward: accounts [{id, opening, increases, decreases,
  reported_closing}]. Opening and reported closing can be signed; increases
  and decreases are lists of nonnegative amounts, using the caller's
  documented sign convention and cutoff. Checks each independent account,
  never masks offsetting mismatches. It does not establish source coverage.

- cost_allocation: pool (nonnegative amount), weights [{id, weight}],
  rounding_policy = largest_remainder_id_order. Nonnegative integer
  weights up to 10^12, positive total, one documented common weight unit.
  Allocate exact minor units; assign residual units by greatest fractional
  remainder, then stable ascending opaque ID. Reject duplicate/zero-total
  drivers. No selection of cost pools, eligibility or accounting policy.
- straight_line_book: cost, residual (nonnegative amounts), periods
  (1–2000 equal full periods), rounding_policy = cumulative_floor.
  Residual cannot exceed cost; compute cumulative floor of depreciable
  minor units each period, charge difference from prior cumulative, and
  carrying amount. End exactly at residual. This is only a full-life,
  equal-period straight-line book schedule under an explicitly approved
  policy; no tax depreciation, partial-period conventions, impairments,
  changes of estimate or disposal. Use a verified alternative for those.

- budget_variance: items [{id, actual, budget}], percent_policy =
  absolute_budget_half_even_2. Signed amounts on the same basis, currency
  and period. Variance = actual - budget; percent = variance / abs(budget)
  times 100, rounded half-even to two percent decimals using integers.
  A zero budget produces null percent and NOT_APPLICABLE, not zero.
  No favorable/unfavorable judgment, aggregation or driver inference.
- statement_ties: opening and closing {assets, liabilities, equity, cash},
  income and expenses (signed lists in normal-positive conventions),
  reported_profit, other_equity_movements (signed list excluding profit),
  cash_flows {operating, investing, financing, other} (signed amount lists),
  cash_statement_open and cash_statement_close. One period, one reconciled
  reporting boundary and currency; equity includes all applicable net
  assets, profit is total change from income/expense only, cash definition
  must match across statements. The seven independent differences check
  both accounting equations, income calculation, equity bridge, cash
  opening/closing cross-statement ties and cash rollforward. Separate
  other movements require actual evidence (including OCI, owner flows and
  FX as applicable); never plug an unexplained difference. This operation
  is not statement construction or a completeness/recognition audit.

- intercompany_ties: balances [{claim, entity, counterparty, side, amount}].
  One verified common reporting currency, book mapping and cutoff per call;
  use opaque aliases, one independently sourced nonnegative amount per side
  (receivable or payable) per directed creditor/debtor and claim. Aggregate
  source rows only with documented lineage before use. Match reciprocal sides
  by directed pair and claim, not by equal amount. Missing side remains null
  and MISSING_SIDE even when the other side is explicitly zero; reject
  duplicates and self-counterparties. Every pair/claim must tie independently;
  equal and opposite differences cannot offset. ARITHMETIC_ONLY: not proof
  of source completeness, FX, recognition, elimination eligibility, or approval.
  Use verified alternative procedures for nonmonetary, signed or unmapped claims.

- discounted_cash_flows: initial (signed nonpositive amount at period zero),
  flows (1–120 signed end-of-period amounts, including explicit zeros for
  empty periods), rate_bps (integer -9000 to 100000 per equal period),
  rounding_policy = total_half_even. Uses exact rational minor-unit arithmetic
  and rounds the final NPV once to the supplied scale; rejects rounded NPV
  magnitude above 10^12. Returns NPV and undiscounted signed total including
  initial outlay. The caller must verify timing, currency, rate, completeness,
  alternatives and tax assumptions. No rate selection, IRR, uneven-date
  discounting, lease classification, fair value or investment recommendation.
- population_ties: source and target arrays [{id, amount}]. One independently
  evidenced mapped population, one entity/book/currency/cutoff and comparable
  amount definition per call. IDs must uniquely identify the same item
  across both sides; no fuzzy matching. Both empty is invalid; one empty
  yields missing rows. Signed amounts allowed; absent is null, even if the
  other side is zero. Each item must tie; totals alone never pass. Check
  counts, amounts, mapping and independent extract completeness; the helper
  cannot detect an item omitted by both inputs or establish cutover approval.

- periodic_fifo: layers [{id, date, quantity, unit_cost}], issued_quantity,
  reported_quantity and reported_value. One homogeneous item and one
  period, verified earliest-first opening/receipt layers (same-day order
  supplied by caller), positive integer units per layer, exact nonnegative
  unit cost at selected monetary scale. Quantities <= 10^9 per input.
  Consume oldest layers, calculate issue cost and remaining quantity/value,
  then compare both to independently reported closing values. Reject
  duplicate/unordered layers and issues exceeding available units. No
  event-level chronology, fractional units, returns, losses, landed-cost
  allocation, impairments, WIP, tax valuation or alternative cost methods;
  do not use for those cases. No assertion of count completeness.

Examples:
```json
{"operation":"journal","currency":"USD","scale":2,"lines":[{"journal_id":"J1","account":"cash","debit":"100.00","credit":"0"},{"journal_id":"J1","account":"revenue","debit":"0","credit":"100.00"}]}
```

Run by passing that JSON through stdin to python3 scripts/accounting_checks.py.
Exit 0 means arithmetic operation completed, not professional acceptance.
Exit 2 means invalid input, an unresolved HOLD (including journal duplicate-line candidates), or failed journal/reconciliation/rollforward/statement/intercompany/population/inventory tie (inspect
result; no success claim). An unavailable tool is NOT_COMPUTED; use an
equivalent verified host calculator instead if available. Keep personal
identifiers out of data and output. No financial or legal reliance solely
on helper result.

Maintainer regression command (synthetic data only):
`python3 -B tests/test_accounting_checks.py`. Run in the package root.
A passing result is arithmetic test evidence, not native host behavior.

## Optional dependency graph check

`dependency_status` uses a separate nonmonetary input shape (no currency
or scale): {"operation":"dependency_status","nodes":[...]}.
Each node is {id, recorded_revision, current_revision, coverage_complete,
usable, dependencies}. The id and revisions are opaque aliases within
one authorized engagement; current_revision may be null if unobserved.
The other two flags are actual booleans. coverage_complete means the
caller has independently established the full material dependency list.
usable means the caller has verified the evidence remains usable,
including any prior HOLD, revocation, expiry or disputed state; do not
set true merely because revisions match. dependencies is an array of
{id, revision} pairs identifying the exact upstream revision relied on.

Supply 1–2000 nodes, at most 8000 total edges, and the existing 256 KiB
input limit. Reject duplicate IDs, duplicate edges, self-edges and
known-node cycles. Missing referenced nodes are blockers, not inferred
roots. For each node report own changed/unknown revision, unknown
coverage or unusable evidence; missing, changed, unknown and held
upstream IDs separately. HOLD propagates through all known successors.
Independent unaffected nodes remain GRAPH_CONSISTENT only within the
supplied graph. Output sorted by node ID; exit 2 on HOLD or invalid input,
0 on GRAPH_CONSISTENT. Evidence is DEPENDENCY_GRAPH_ONLY, not arithmetic,
graph completeness, scope authentication, approval, persistence or
permission to act. No filesystem or network operations. Never send
private identifiers or store the dependency graph in the canonical
package or public feedback. Verify actual scope and full graph
coverage externally before reuse, and keep revoked or previously held
artifacts unusable until independently rebuilt and reviewed.


## Optional preference consent comparison

`preference_preflight` is a nonmonetary operation. Input exactly
{operation, observed, request, approved, now}; no currency or scale.
now and expires_at are trusted-host-supplied integer UTC epoch seconds.
Both request and approved (or null for unestablished consent) have
{binding, expected_generation, target_version, target_tree, action,
preferences, expires_at}. Binding is {principal, tenant, namespace, scope}
with opaque aliases and scope user-local or organization-local.
Generation is an opaque nonreusable host-issued identifier, not ABSENT;
target_version and target_tree identify the exact installed package.
Action set/migrate requires an allowlisted complete preferences object;
revoke requires null. The helper compares the validated JSON values,
not a signature or raw byte identity. The host must bind the exact
reviewed payload and authentic consent separately.

observed is null when trusted private state is unavailable, otherwise
{binding, generation, installed_version, installed_tree, state,
overlay_version, overlay_tree}. state is ABSENT, PRESENT or INVALID.
Only PRESENT has a verified overlay version and tree; other states use
null for both. A set cannot overwrite a stale or invalid overlay.
Migration requires a present prior identity different from the installed
identity, plus independently established compatibility and renewed consent.
Revocation does not require applying prior values.

Returns only status, reason codes and CONSENT_COMPARISON_ONLY evidence;
no private aliases or preference values echoed. Exit 0 means supplied
fields are PREFLIGHT_CONSISTENT, not approved, persisted or verified
against the host; exit 2 means HOLD or INVALID_INPUT. The host must
establish the authentic observations, principal and role authorization,
clock, nonreusable generations including absent state, actual compatibility,
atomic compare-and-set and independent readback. If these cannot be
established, no persistent mutation; NOT_SAVED or UNKNOWN as appropriate.
No filesystem, network or state mutation; no authorization by flags.
