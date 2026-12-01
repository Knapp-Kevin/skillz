# Accounting & Finance: adversarial completeness review

Date 2026-12-01; issue #1031, draft PR #1032. Reviewed candidate
package tree `434283241d327754ad12811e10473dd4327e2736`, entrypoint `883d149db6287a9a6b9eda6cb5d72d2415645a29`.
This is a same-author source challenge and arithmetic test, not independent
professional, legal, security or native-host approval.

## Corrections delivered

| Challenge | Previous defect or insufficiency | Remediation |
|---|---|---|
| Multi-stage work | Individual module instructions lacked end-to-end witness | Explicit order-to-cash, procure-to-pay, payroll-to-close, record-to-report, forecast, tax, grant and consolidation handoff contracts |
| False completion | Manifest allowed a bounded HOLD as completion | HOLD remains incomplete; material dependency blocks overall requested outcome |
| Revenue and forecast | Generic recognition and integrated model guidance | Contract/billing/earned/cash separation, budget versions, variance attribution and integrated cash/statement bridges |
| Policy versus operation | Risk of equating a control's documented design with observed operation | Independent population, evidence, procedure and exception records |
| Banking authority | Absolute ban in review text conflicted with separately approved execution | Explicit review-only restriction; separate approval and actual provider authority remain mandatory |
| Payroll correction | Off-cycle, reversal and termination procedure too shallow | Effective dates, reversal lineage, negative pay, wage-base and correction checks |
| Cost and assets | No deterministic residual-unit allocation or straight-line full-life schedule | Two bounded arithmetic operations, explicit policies and boundary tests |
| Authority metadata | generate-only understated optional approval-gated external effects | Classify external-side-effect as maximum potential reach, not authority grant |

## Coverage challenge (source-level, not executed engagement)

| Entity/outcome | Evidence path challenged | Disposition |
|---|---|---|
| Solo cash-based bookkeeping | Direct scoped transaction route, owner drawings and no forced payroll | Procedure present; native outcome untested |
| Retail/SMB AR/AP and close | Matching, allocation, processor/bank, inventory, unpaid obligations and cutoff | Procedure present; inventory valuation method computation not bundled |
| Service/subscription business | Contract recognition, deferred amounts, AR and revenue bridge | Procedure expanded; standard-specific recognition review outstanding |
| Manufacturing and project costs | Inventory quantities, costing pools, rounding conservation, fixed assets | Cost-pool and full-period book depreciation tested; inventory costing, leases, impairment, complex methods need verified external computations |
| Nonprofit/grants | Independent exemption status, donor restriction, expense allocation, fund tie, unrelated activity | Procedure present; expert and statutory qualification outstanding |
| Enterprise/group | Multiple books, currency, reciprocal balances, eliminations and reporting | Procedure present; group ERP, translation/consolidation arithmetic not independently demonstrated |
| Payroll and tax | Approved payrun, separate wage bases, corrections, tax rule and source/line mapping | Workflow present; no jurisdiction-specific statutory computation qualified |
| International/regulated/public-sector/fiduciary | Context, actual local authority, distinct bases and specialist route | Routing and workpapers only; no claim of exhaustive sector/country or statutory support |
| Filing and payments | Separate authority, payload identity, stale approval, ambiguous retry and official acknowledgment | Procedure present; live provider/channel and regulatory acceptance NOT_RUN |
| Financial planning/treasury | Actual/forecast basis, restricted cash, obligations, scenarios and dependencies | Basic cash rollforward tested; integrated model outcome and risk/covenant verification untested |

## Arithmetic evidence and adversarial probes

Exact source blob 47f05c57113f6c4f177c8ce2b10a4db47198611a and test
blob 7d9ced9eac498a3e5d3d9890bbe447046ec21884 matched via git hash-object
after reconstructing connector-read source (direct download unavailable,
DNS failure). First full attempt had an extra blank line in reconstructed
test runner; discarded as exact-test evidence. Corrected reconstruction,
hash verified. Second full attempt timed out after ten passing methods;
remaining five independently ran and exited 0 (12.824s). Interactive
streaming execution unavailable. No uninterrupted suite pass claimed.

Independent seeded probe: Python Random(1032), Decimal precision 40,
500 allocation cases (scale 0–4, pool 0 to 10^12 minor units, 1–19 weights
0–999999, at least one positive) against Fraction quotas, integer floors,
descending remainder and stable ID tie order. Assert exact conservation,
zero-driver behavior, same result under input permutation and exact
allocation oracle equality. 500 depreciation cases (scale 0–4, cost
0 to 10^12 minor units, residual between zero and cost, 1–150 periods).
Assert nonnegative charges, max-minus-min <= one minor unit, charge sum
equals depreciable amount, each closing equals cost less cumulative
charges, final residual. Both cohorts passed. Direct evaluate import
tests only; CLI parsing not covered by these additional probes.
Ordinary CLI tests separately check invalid fields, duplicates, limits,
negative values and ties.

## Release holds and next bounded work

- Whole package: run canonical pack and all assessed host checks, exact
  source contract tests, authored registry/catalog/download integration.
  No host installation or live accounting observed.
- Originality: prior bounded 14-pair screening is historical. New methods
  generated independently from accounting requirements; no imported code
  or standards text. Independent whole-package rights/expressive similarity
  review required, including all successor bytes. MIT unchanged.
- Semantic/consumer completeness: execute matched, independently adjudicated
  synthetic full engagement cases with positive and planted-negative
  controls (sole proprietor, accrual SMB, nonprofit grant, multi-entity,
  payroll and tax), including tool unavailable and stale evidence.
  Compare against existing standalone workflow or no-skill baseline,
  record scope, accuracy, coverage, time/tokens and authority nonregression.
  No user data or live financial action needed for initial trials.
- Specific calculation limits: the helper does not validate input
  provenance or tax jurisdiction, match transactions automatically,
  compute tax/payroll, perform inventory valuation, build an entire
  integrated financial model or certify statements. Use verified
  specialized calculators/adapters where appropriate, with explicit
  unsupported-result holds. No general-purpose tax engine or ERP build
  within this skill-package scope.
- Qualified accounting/tax review of selected jurisdiction and entity
  routes; real provider use only with separate explicit authorization.
  Do not conflate reference coverage with statutory readiness.

Disposition: REFINED_CANDIDATE_HOLD_FOR_QUALIFICATION. Retain issue #1031
and draft PR #1032; no universal completeness, professional acceptance
or publication claim.
