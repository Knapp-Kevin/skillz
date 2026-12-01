# Accounts receivable and order-to-cash

Output: invoice/credit/receipt allocation proposals, as-of aging,
collection worklist, GL bridge and exceptions.

1. Establish customer terms, invoice and tax policy, cutoff, currency,
   dispute handling and authorized contact policy. Inventory contract,
   delivery/acceptance evidence, invoice, credit, receipt and opening AR.
2. Draft invoices from approved price, quantities, service/delivery,
   billing schedule and applicable tax; separate invoicing from revenue
   recognition. Validate arithmetic, duplicates, numbering and required
   fields. Credits, refunds and write-offs require separate authorization.
3. Match receipts using remittance and invoice identifiers; support
   partial, multi-invoice, overpayment, withholding, discounts,
   chargebacks and FX. Leave unapplied cash visible, never force-match
   equal amounts or treat credits as new receipts.
4. Compute open balance as invoice less approved credits, allocations
   and write-offs as of cutoff. Age by contractual due date, distinguish
   current, overdue, disputed and unknown due dates; do not age future
   invoices or silently net unrelated customers. Define buckets and
   denominator. Reconcile opening AR + invoices - credits - applied
   receipts - write-offs +/- supported adjustments to closing AR and GL.
5. Calculate DSO only with consistent period, sales basis and stated
   formula; unavailable denominator is NOT_APPLICABLE, not zero.
   Separate cash collection forecast assumptions from contracted dates.
   Assess bad-debt allowance using applicable framework, aging and
   other evidence; present proposed adjustments separately.
6. Prioritize collections by overdue exposure, dispute, customer risk
   and owner policy. Draft respectful communications with correct
   amounts, authorized contacts and no private cross-customer disclosure.
   No sending, credit changes, write-offs or debt collection activity
   without specific approval. Verify approved action/readback if executed.

For already evidenced same-party payment allocations, the optional
[arithmetic helper](../references/arithmetic.md) checks residuals and
rejects over-allocation. Keep credits, write-offs, reversals and FX
separately evidenced; do not pass unsupported net balances.
