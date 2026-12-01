# Accounts payable and procure-to-pay

Output: invoice validation/matching register, aging and liabilities
bridge, approved-for-review payment proposal and exceptions.

1. Inventory approved vendor master, purchase orders/contracts,
   goods/service receipt, invoices, credits, payments and opening AP.
   Verify legal entity, period, currency, terms, tax and approval policy.
   Do not create or change vendor data based on invoice instructions.
2. Compare invoice to PO/contract and receipt where applicable: item,
   quantity, unit price, discount, taxes, delivery, total. Apply approved
   tolerances only to relevant differences; missing receipt or dispute
   stays visible. Non-PO expense requires documented alternative
   approval, not bypass.
3. Detect duplicate invoice/payment by stable identifiers and multiple
   corroborating signals; distinguish recurring legitimate invoices,
   credit notes, installments and reversals. Independently validate
   supplier changes through known authorized channels.
4. Propose account/cost center/fund coding and tax treatment. Reconcile
   opening AP + liabilities - approved credits - payments +/- adjustments
   to closing subledger and GL. Detect unmatched goods received, services
   incurred and unrecorded liabilities at cutoff; propose accruals only
   with supported estimates and reversal policy.
5. Age open items as of cutoff using verified due dates, separate
   disputed, held, unknown and credits. Prepare cash requirements and
   payment alternatives based on due dates, discounts, liquidity and
   owner policy; no automatic prioritization that violates obligations.
6. Return exception register and draft payment batch with beneficiary
   identity handled in private authorized system, amount, currency,
   source IDs, due date, funding and approval state. Never send money,
   release payments or alter bank details on discovery authority.
   If separately authorized, validate exact batch, approval separation,
   duplicate prevention, provider receipt and reconciliation. An
   ambiguous timeout is HOLD, not retry.

For a proposed payment allocation to existing supported open liabilities,
use the optional [arithmetic helper](../references/arithmetic.md) to
check same-party references, residuals and over-allocation. No automatic
matching, authorization or payment is implied.
