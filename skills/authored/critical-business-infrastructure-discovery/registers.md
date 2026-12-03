# Discovery registers and decision rules

Use stable engagement-local IDs. Keep authoritative records in approved private custody; give each audience only its necessary view. Exclude credentials, exact network coordinates, raw sensitive records and exploitable topology from shared outputs. These are blank contracts, not a prescribed architecture.

| Register | Required fields |
| --- | --- |
| Charter | Scope ID, purpose, sponsor, decision roles, units/services, allowed sources, exclusions, audience, as-of date, policy identity, coverage boundary |
| Service/process | Service ID, outcome, beneficiaries, owner, operating periods, minimum service if known, inputs/outputs, impact of loss, evidence IDs, approval status |
| Component | Component ID, kind, owner or unknown, lifecycle state, service links or direct obligation, evidence IDs, as-of, evidence kind, freshness, dispute state |
| Relationship | Edge ID, source ID, destination ID, relationship type, mandatory/optional/alternative/unknown, conditions, alternative group if relevant, evidence IDs, observed date, evidence kind, freshness, dispute state |
| Evidence | Evidence ID, approved source reference, scope, date, claim, evidence kind, freshness, contradiction IDs, access restriction |
| Criticality | Decision ID, service/component ID, protection dimension, consequence, time condition, dependency or direct obligation, approved criterion, evidence IDs, decision role, decision date, approval scope, receipt/status |
| Coverage | Population ID, unit of count, expected denominator or UNKNOWN, included, excluded, reviewed, unknown/unmapped, evidence limitations |
| Gap | Gap ID, affected IDs, missing or conflicting claim, materiality, accountable role, next verification, state |
| Handoff | Portable record defined below, baseline ID/version, affected service/component/edge or protection decision, scoped status and owner receipt, material gaps, downstream question and owner, revalidation condition |

A requires B means A depends on B for a stated outcome. A provides data to B is a different relationship; direction is not reversible. A has approved access to B differs from observed use. A restoration-prerequisite edge records an existing claim, not a proposed recovery sequence. Unknown relationships never disappear during aggregation. Traverse only relevant edge kinds; track visited IDs to terminate cycles and retain cyclic records for review. Evidence for one edge does not authenticate adjacent edges.

An alternative group is a claim about alternatives, not a finding of redundancy. Capture shared prerequisites and unverified independence separately. Do not reduce required protection because an alternative is merely documented.

Count distinct records once per named population. An inventory denominator is not an enterprise denominator. An unknown material denominator blocks acceptance for that population. A narrower accepted scope must be explicitly authorized and have its own known boundary and denominator. A sample never implies complete coverage; identify its frame, selection and blind spots. Preserve unclassified data, unconfirmed owners and stale evidence separately. Direct confidentiality or integrity obligations may require protection without an availability-critical service link. Apply current organization-authorized criteria, not universal criticality tiers or vendor thresholds.

Use DRAFT when scope or authority is provisional; PARTIAL when a bounded result exists but material evidence or approval is missing; BASELINE_ACCEPTED only for explicitly approved scope with material claims resolved and required approvals evidenced. Check unique IDs and resolved foreign keys; count evidence type, freshness, dispute and approval independently and disclose overlapping counts. A disputed claim cannot become accepted through averaging or tool success. Report limits even for an accepted baseline.

Render these registers manually as tables if needed; no script, connector, service or graph platform is required. Preserve evidence IDs and decision state across exports. No production instructions, risk-reduction, compliance, control-effectiveness or recovery-readiness certification.

## Portable handoff (evidence only, version 1)

Use this local contract or equivalent authorized records. One handoff identifies one source decision or claim; multiple records may share receipts. Required fields (explicit UNKNOWN when unavailable): record ID and contract version; source skill/package revision or other source identity; source decision type, ID/version and original disposition; scope ID/version, affected object IDs/revisions and conditions, as-of and relevant observation period; approved criterion and authority receipt or unresolved authority; minimized evidence references, kinds, provenance, freshness and conflicting/unknown limitations; known population and exclusions where material; requested downstream decision and accountable owner; authorized audience and revalidation conditions. Keep source approval separate from evidence quality. Do not copy secret values, restricted payloads or sensitive topology. A reference does not authorize access to its target.

For an incoming handoff, reconcile actual source identity, scope, time, criterion, receipt and authority against this skill's own decision. Do not translate status labels automatically. Treat incompatible, missing or disputed evidence as unresolved; retain independently supported claims. A source verdict may be context but cannot satisfy a different decision's criteria without independent applicable evidence. No sibling installation, invocation, automatic forwarding or authority transfer.

Record the receiver disposition, accepted evidence references, unresolved differences, accountable owner and next verification as a distinct decision record; do not overwrite the source record. Namespace original dispositions by source decision type and version. Revalidate before relying on changed scope, time, criterion, authority or evidence; no handoff closes an issue, changes a policy or grants operational authority.

C1 example (fictional): record H1, source C1 revision A, baseline decision B1/v1 BASELINE_ACCEPTED, service S1/v1, scope E1/v1, as-of 2026-01-15, approved minimum-service target T1/v1 and owner receipt O1; evidence references V1/V2 (owner-approved target and documented dependency), actual recovery performance unknown; known single-service scope, no enterprise inference. Next request: assess feasibility against T1, accountable continuity owner, private authorized audience; revalidate if service, target or dependencies change. The receiver may use the approved target, but must independently assess actual recovery; baseline acceptance is not evidence of feasible recovery. No action follows from this record.
