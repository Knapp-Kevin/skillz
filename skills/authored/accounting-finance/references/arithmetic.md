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
decimal places, absolute value <= 10^12. No rounding is performed;
values requiring rounding are rejected. Use the entity's actual
currency/approved precision, not a default assumption.

- journal: lines array of objects {journal_id, account, debit, credit}.
  Each row has exactly one positive side; groups by journal_id. All
  rows belong to one entity/book/currency scoped outside the helper.
  Output per-journal debit, credit and difference; balanced only if
  each zero. Input completeness/classification still require evidence.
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

Examples:
```json
{"operation":"journal","currency":"USD","scale":2,"lines":[{"journal_id":"J1","account":"cash","debit":"100.00","credit":"0"},{"journal_id":"J1","account":"revenue","debit":"0","credit":"100.00"}]}
```

Run by passing that JSON through stdin to python3 scripts/accounting_checks.py.
Exit 0 means arithmetic operation completed, not professional acceptance.
Exit 2 means invalid input or failed journal/reconciliation/rollforward tie (inspect
result; no success claim). An unavailable tool is NOT_COMPUTED; use an
equivalent verified host calculator instead if available. Keep personal
identifiers out of data and output. No financial or legal reliance solely
on helper result.

Maintainer regression command (synthetic data only):
`python3 -B tests/test_accounting_checks.py`. Run in the package root.
A passing result is arithmetic test evidence, not native host behavior.
