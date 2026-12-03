# Accounting & Finance 0.5.0 candidate: bounded adversarial refinement

Date: 2026-12-02. Base main 4a524b49c82e05852f4cc4b762d4a769fe992852; historical package 7ce0dc0cbf138f76657cd14f0ed51f833e3857e2; candidate package bcec8aa393411afea3f5b7b99cdaed4b0a995975. The historical first release is 0.1.0; 0.5.0 is a deliberate maturity target, not four historical releases or a production certification.

## Findings and changes

- The baseline already covers accounting routes, context, approvals, cross-component evidence, tax, deterministic arithmetic and private adaptation. Do not duplicate them.
- Gap: specialized-entity instructions require intercompany reconciliation but lacked a dedicated reciprocal-claim arithmetic check. New `intercompany_ties` compares directed entity pairs and individual claim IDs, preserves missing sides as null, rejects duplicates/self-counterparties, and prevents offsetting differences from passing. Scope is one verified common reporting currency/cutoff, nonnegative monetary balances. No automatic matching, FX calculation or elimination.
- Handoff procedure now requires explicit private dependency evidence for material successors; uncertainty blocks the affected outcome rather than allowing stale approval.
- Version metadata and private preference schema/example move together. Existing overlays require the existing consent-bound compatibility/migration procedure; no automatic migration or revocation bypass.

## Evidence and remaining gates

- 32 package files; entrypoint 9,362 characters. Three synthetic CLI test methods cover exact reciprocal ties, reorder invariance, offsetting and missing sides, explicit zero, wrong directions/claims, and invalid rows. Tests are authored, not yet executed in this review environment.
- Exact source contract updated. No native consumer runs, paired A/B trials, professional validation or new independent review claimed. Preserve historical 0.1.0 receipts and optional feedback (#1036). No upstream content incorporated; independent successor originality and exact-head review remain pending. Existing MIT license unchanged.
- Candidate must pass package/source contract checks and arithmetic regression, and exact-head review under repository policy before merge. No new workflow, service, mandatory dependency or real financial data.
