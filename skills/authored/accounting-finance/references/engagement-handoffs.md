# End-to-end engagement and handoff contracts

Use this reference for multi-stage tasks only; a narrow task can complete
independently. Establish requested terminal outcome, authorized scope,
selected route, and necessary upstream evidence. A handoff is a workpaper
with entity, book/basis, period, currency, source revision, amounts and
coverage, open exceptions, reviewer/approval status and downstream
dependencies. Do not assume a module completed merely because its name
appears in a plan.

| Engagement | Required evidence path | Completion witness |
|---|---|---|
| Order-to-cash | Contract/delivery -> billing -> receipt allocation -> AR and GL -> bank/processor tie | Invoice and receipt residuals, unapplied cash, recognition and exceptions reconciled |
| Procure-to-pay | Approved request/vendor -> PO or approved alternative -> receipt -> invoice -> AP and GL -> separately approved payment/reconciliation | Match result, payable bridge, unresolved accruals and actual payment state |
| Payroll-to-close | Approved roster/time -> payroll calculation -> approval -> register/liabilities -> GL/bank -> employment reporting | Distinct gross/net and wage-base ties, liability balance and filing state |
| Record-to-report | Source inventory -> balanced proposed postings -> subledger and account reconciliations -> adjustments -> trial balance -> statements and notes | Source coverage, supported balances, independent tie-outs and actual close/review state |
| Plan-to-forecast | Reconciled opening actuals -> versioned budget/drivers -> scenario schedules -> integrated cash and statements | Actuals/forecast separation, linked cash rollforward, assumptions, sensitivities and gaps |
| Books-to-tax | Approved books or justified direct-source route -> tax obligations -> rule register -> source/line map -> verified calculation -> review -> authorized filing channel | Supported draft/approved return state plus separately observed submission/acceptance/payment |
| Grant/fund reporting | Award/donor terms -> restricted activity and cost allocations -> fund/GL tie -> required reports and tax obligations | Restricted balances and allocation basis, reporting exceptions, no unsupported exemption |
| Multi-entity consolidation | Entity trial balances -> mapping and translations -> counterparty reconciliation -> elimination proposals -> group balances/disclosures | Per-entity bridge, translation evidence, unresolved reciprocal items, reviewed consolidation |

## Cross-stage invalidation

Bind each handoff to its actual inputs and approved policy revision. When
a new transaction, corrected source, changed rate, revised policy, reopened
period or changed ownership alters an upstream material fact, identify all
affected downstream workpapers and approvals. Preserve unaffected results;
recompute and re-review affected results, never silently carry old approval
forward. A failed downstream handoff must not be treated as complete simply
because the individual preceding component passed. Record which evidence
is missing, stale or in conflict and the exact next step. Where the host
cannot retrieve or verify a necessary artifact, issue a bounded HOLD and
complete independent supported work. No autonomous posting, scheduling,
filing, payment, or external disclosure.

For material downstream artifacts, record a private dependency list with
opaque input ID, exact source/policy revision, affected entity/book/period,
coverage and observed state. Trace changes through dependent artifacts until
no affected successor remains; if dependency coverage is uncertain, HOLD
that downstream outcome until rebuilt. A reconciled amount from an old
revision is not transferable approval. Preserve independent unaffected
artifacts with evidence of why they are unaffected. Do not disclose the
private dependency list via canonical feedback.

## Coverage and adaptability

When the user asks for comprehensive service, enumerate the material
processes and obligations for that entity, jurisdiction and period; record
each as APPLICABLE, NOT_APPLICABLE_WITH_BASIS or UNKNOWN. Distinguish
supported procedure, supported computation, actual observed execution,
professional review and regulatory acceptance. Never equate route coverage
to complete statutory or production coverage. Do not default to US rules,
a corporate chart, an enterprise approval hierarchy, or a cash/accrual
basis just because a profile resembles another customer. Use an alternative
authorized process when it preserves the applicable controls and evidence.

## Integrated close acceptance witness

For a material cross-domain close, create a private source-to-output bridge
with an independently established population and control totals, journal
identities, account rollforwards and separately sourced subledger balances.
Reconcile the trial balance to statement totals and cash activity; trace
each economic event into every affected schedule once, keeping cash,
recognition and tax bases distinct. Compare derived balances to independent
evidence, not another copy of the same derived totals.

Use separate checks for population completeness, each journal, each account,
each independently mapped subledger item, and cross-statement ties. A
balanced statement can coexist with offsetting account or population errors;
a passing check cannot compensate for a failed independent check. Record
the failed check, affected artifacts and actual evidence revision. HOLD the
requested close when any material dependency fails; retain independently
supported outputs. Do not infer professional, regulatory or posting approval
from arithmetic results. For no calculator, provide the proposed check
specifications and mark unperformed calculations NOT_COMPUTED.

The bundled synthetic CLI regression includes an integrated trade, inventory,
payroll and fixed-asset close with a nominal independent oracle and planted
offsetting, omission and cross-statement faults. These tests exercise
arithmetic composition only, not autonomous agent accounting judgment.

A second synthetic witness separates gross wages, employee withholding,
employer contribution, net payment, remittance and financing; an offset
between independently identified payroll obligations must fail even if
aggregate liabilities and statements tie. The arithmetic regressions also
challenge selected false-green implementations using temporary mutated
copies of the helper. A mutation caught by a test is evidence of that
specific test's discrimination, not a claim of exhaustive mutation coverage.

## Interrupted engagement recovery

Recover only from the authorized private workspace and actual observed
host state. Re-establish the current principal, entity/book/period,
purpose and permitted actions; if these cannot be verified, do not
load prior private records. Use the current requested outcome and an
evidence-bound checkpoint listing artifact aliases, exact recorded
revisions, dependencies, outstanding holds and the last observed action
receipt. A checkpoint is a proposed record until private persistence
and readback are verified. If storage or the prior record is unavailable,
reconstruct from authorized evidence or mark affected work HOLD; do not
invent a prior approval.

For each required artifact compare the recorded reviewed revision with
the current observed revision and independently check whether its
dependency coverage is known and its evidence remains usable. Include
revoked, previously held, expired or disputed evidence as unusable;
unchanged bytes do not revive approval. Traverse all affected
downstream dependencies, including multi-parent paths, before
reusing a result. When the graph is incomplete, mark the affected
coverage unknown rather than declaring a smaller graph complete.
Use the optional [dependency_status](arithmetic.md) operation for
this read-only graph check. A graph-consistent result permits further
review only; it never establishes authorization or professional
acceptance. If the helper is unavailable, apply the same conservative
checks manually and HOLD any unverified dependency.

For interrupted external actions, separately verify the provider's
actual status and exact request identity. A timeout, missing receipt,
changed payload, expired authorization or revoked approval never
authorizes replay. Reconcile observed completed actions; obtain fresh
approval where required before any new action. No automatic resume,
write, filing or payment. Rebuild stale workpapers in dependency
order, obtain required review and record newly verified evidence
rather than editing stale revision fields to make checks pass.
