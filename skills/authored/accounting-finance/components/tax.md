# Tax obligation, preparation and review

Output: obligation inventory, source-indexed draft workpapers/returns,
calculation evidence, elections/uncertainties and readiness status.

## Jurisdiction and time gate

Establish taxpayer/entity legal and tax classification, residence,
operating locations, fiscal/tax year, original/amended status, elections,
registrations, relevant reporting basis, prior-year accepted returns
and carryforwards. Distinguish tax year, filing season, form revision,
effective date and due date. Resolve material ambiguity before using
rules. Never treat a prior-year rate, generic tax template or model
memory as current authority. Verify official form, instructions,
statute/regulator guidance, applicable state/local rules and effective
revision; record citations and actual verification date. When official
sources are unavailable, produce only supported workpapers and mark
TAX_RULES_NOT_ESTABLISHED. Do not apply US rules to another jurisdiction.

## Route and compute

Before preparing a return, read [workpaper contract](../references/tax-workpaper-contract.md).
Select only relevant references: [US individual and owner-operated](../references/tax-us-individual.md),
[US entity, exempt and fiduciary](../references/tax-us-entities.md), or
[employment, information and indirect tax](../references/tax-payroll-indirect.md).
For other jurisdictions apply the common contract with verified local rules;
mark unsupported forms explicitly. These are workpaper procedures, not a
claim of ready-to-file computation for every listed form.

1. Determine obligations per entity and jurisdiction, not merely
   the requested form. US example routes (verify actual applicability):
   individual 1040/NR and schedules; self-employment C/SE, rental E,
   farm F; partnership 1065/K-1; corporate 1120/1120-S; trusts/estates
   1041, nonprofit 990 family and unrelated business income where
   applicable; payroll 940/941 and W-2, information returns 1099;
   state/local income/franchise, sales/use tax; estimated payments,
   extensions, amendments, elections and international information
   reporting. Outside US, assess local income, corporate, VAT/GST,
   withholding, payroll/social contributions and cross-border
   obligations using local authorities. This list is a routing aid,
   not a claim of complete form implementation.
2. For business returns reconcile tax inputs to closed/reconciled books,
   retain book-to-tax bridge, permanent/temporary differences, basis,
   depreciation, inventory, loss/credit carryforwards, allocations and
   supporting schedules. For individual/direct-source returns tie
   official income statements, deductions, credits, payments and
   prior-year basis/carryforwards to authoritative requirements instead
   of inventing a business ledger. Incomplete books produce a limited
   draft, not filing readiness.
3. Map every material field to source ID, amount, treatment, form
   line/schedule and rule citation. Identify missing sources, elections,
   related-party, multi-state, international, exemption/restriction
   and uncertain positions. Do not guess tax residency, deductions,
   credits, exemptions, entity elections or amounts.
4. Use an authorized verified tax engine, official worksheet or
   equivalent independently checked computation; record version,
   rule sources and exact tax year/jurisdiction/rounding. Generic
   arithmetic checks are not tax engines. Compare totals, phaseouts,
   payments, carryforward and cross-form dependencies; handle zero/
   negative and boundary cases. If no appropriate verified mechanism,
   provide input workpaper only and mark NOT_COMPUTED. Do not output
   numerical liability derived from unverified model reasoning.
5. Compare prior year with current changes and obligations; independent
   review checks missing forms first, then source completeness, line
   tie-outs, current-rule validity, carryforwards and signatures.
   Separate tax planning scenarios from actual return positions.
6. Prepare a draft or specialist handoff with obligation/period,
   required forms, evidence mapping, assumptions, citations, exceptions
   and review status. Complex positions or material uncertainty require
   qualified professional review. No claim of legal/tax compliance,
   professional signoff or filing acceptance from a draft or engine pass.
   Use [filing](filing.md) for any request to file or amend.

Official sources to resolve as needed, not bundled rates:
https://www.irs.gov/forms-instructions-and-publications (US federal);
the relevant state/local revenue agencies or applicable national tax
authority. Verify document revision rather than relying on a mutable URL.
