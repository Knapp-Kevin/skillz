# C5 v0.9.0 mature author candidate (2026-12-04)

Issue #1075 / PR #1120; base main 14e2b3c1e976a4cf96e1dea6d706455af8746630. Integrated predecessor fcc93a8c9daedd2b80ae4e9a9011fc901c5c3ba5 passed all three hosted workflows. Candidate tree 75c94c27859a25d7a10d973147b261d2e38e595e, SKILL e8aa097bb4c2573c2c42772b857a06df96f2ea42; nine members, 19629 entrypoint characters; 76 portable and 38 source-bound planned cases; no executable helper. G3 HOLD until exact CI and readback; independent G4 deferred. No release authority.

## Qualification basis

- AGENTS.md: 0b7eca40f14e9d947ccfc50479c044afef51e446
- docs/authored-skill-release-lifecycle.md: d46e51c32b5aadbf17fc00f4a47b506bbd8c39f4
- docs/skill-verification.md: 52207d62cd8786d1aeddce7167b55745222daebc
- docs/discovery/full-corpus-search-contract.md: c7e5701dc2cc23dcdc63a5a3d31898d27e60f758
- engine/builder/host_compat.py: d343b7990533eaa314bf1a0d7a1f270bd7044edd

## Exact package pins

- LICENSE: ea84e9ee783e1abd4da4e4a65aaf7caffdb0c144
- SKILL.md: e8aa097bb4c2573c2c42772b857a06df96f2ea42
- acceptance.md: e3e8781732c9c4a475874a931ad3f852e0d8672b
- preferences.md: 0bab6cfba14cb36a8ddb7442361b2a0f57af1c73
- preferences/example.json: 7ee5b668946e3f1b5f81fee0e19906e86bed1164
- preferences/schema.json: 1b1ead1e6eeb7d004ff3e3fa33bea174ad17516c
- receipt-checklist.md: 706cf9287387b513b24c47308f1a6cb3806a1397
- registers.md: 9bbe540bd6ee204df6ddf52ebc5d3c807ab3436f
- worked-example.md: e400b46618db4461b46d8c94267b72c7689c1f6d

## Final author counterexamples (medium; static review)

- **namespace-collision**: Two tenants independently label a condition and instance K1/I1. Repair: Namespace local identifiers by authorized tenant, environment and scope. Expected: Keep their pairs and receipts distinct; no cross-tenant evidence transfer.
- **criterion-authority**: A supplied result passes a criterion invented by the assessor without owner approval. Repair: An unapproved correction criterion cannot establish verified remediation. Expected: Preserve bounded observations; hold verified remediation pending applicable criterion authority.
- **transition-chain**: A successful receipt follows change A but change B materially alters the active state before assessment. Repair: For multiple intervening changes, bind the receipt to the relevant active transition and reconcile later material changes. Expected: Do not carry correction forward without applicable current evidence.
- **partition-basis**: Two disjoint sets cover the original IDs but use different as-of dates and criterion revisions. Repair: Partitions must share the same population revision, assessment as-of and criterion basis. Expected: Hold combined counts as a current assessment; retain each scoped result.
- **retired-scope-conflict**: An archived artifact has conflicting technical observations but independent evidence establishes current service retirement. Repair: Off-service technical evidence does not by itself dispute positive service retirement. Expected: Retain RETIRED_SUPPORTED and separately record the disputed residual condition; no correction.

Register consistency repaired for historical support and off-service technical conflict. All preceding case definitions preserved. No executable semantic oracle; manual reconciliation remains intentional. Comparative receipt documents 66,139 indexed/publisher paths screened, 282 raw leads, bounded scope review and residual uninspected paths/pointers. Original expression; no external content adopted. Independent originality, rights and behavioral qualification remain pending. No merge, publication or professional validation.
