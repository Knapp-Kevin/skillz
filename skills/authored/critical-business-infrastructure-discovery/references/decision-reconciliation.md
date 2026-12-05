# Decision reconciliation worksheet

This local resource supplements the discovery registers. It is a manual method; no external source, script or sibling skill is needed. All example identifiers and records are invented, not a real system, professional validation or executed host result.

## 1. Bind decisions before adjudication

Use a distinct decision key: scope ID/version, service or component ID/revision, protection dimension, operating condition, approved criterion/version and decision ID/version. Record the required deciding roles and approval limits. Preserve independently: consequence evidence, criterion applicability, role authority, actual approval receipt, current validity and material conflicts. A receipt that matches only a service name or one dimension is not a current approval of all claims. Prior valid decisions remain historical when criteria, objects or conditions change; create a new decision and request revalidation. If the required criterion or authority is missing, retain the supported consequence without an accepted criticality classification. Review confidentiality, integrity, availability and safety applicability explicitly for each material target and condition. A documented authorized nonapplicability rationale differs from an unanswered question. An operator can provide excellent evidence without authority to approve the decision. Record the exact delegation, role, scope and period; invalid or unknown delegation cannot satisfy approval. Material missing applicability or approval holds the affected baseline.

## 2. Reconcile conditional relationships

For each scoped service and relevant dimension, list the operating condition and evidence-backed dependency edges. Trace only operational reliance for operational necessity; do not compose a data flow, approved access, or documented restoration claim as though it were reliance. Confirm the applicability and compatible conditions of every traversed edge. Track visited state by service, dimension, node and condition, rather than globally suppressing a later condition. If compatibility is unknown, record an unresolved path, not a proved dependency. Preserve cycles and shared prerequisites; do not invent dependency order, capacity or recovery feasibility.

Intersect operating conditions over the complete path. Pairwise compatibility does not imply a shared condition for all edges: conditions {A,B}, {B,C}, {A,C} overlap pairwise but have no common state. Keep each supported edge; the full path is not proved. Propagate necessity only through applicable mandatory edges; optional or unknown segments cannot become mandatory because the first service is essential. An independently supported mandatory path can still establish reliance; retain its own conditions and evidence.

An alternative group can be essential while its individual members are conditional. Identify the group requirement, members, applicable conditions and shared prerequisites. Do not claim a member is mandatory in every condition or that alternatives provide independent redundancy without evidence. Document direct protection obligations separately; a confidentiality or integrity requirement can apply to an object outside an essential operational path.

## 3. Reconcile a named population

Freeze known member IDs and unit of count before evaluation. Keep included and authorized excluded sets disjoint; if expected membership is unknown, record UNKNOWN rather than a percentage. For the included known set, partition reviewed and unreviewed members; unresolved material claims can occur in either. Coverage counts reviewed records, not successful decisions. Evidence type, freshness, dispute and approval remain separate, potentially overlapping axes. Never remove a material unknown from the denominator to make the result complete. A separate narrower scope must be explicitly authorized, bounded by its own member list and applicable claims, and retain the parent scope's unresolved status.

## 4. Identity and evidence reconciliation

Build a crosswalk from each authorized source namespace and record ID to the candidate component ID and revision. Matching names alone never establish identity. Confirm same entity, alias, separate copy or replacement using applicable evidence; when ambiguous retain the unresolved relationship and both source records, but do not count them as two confirmed unique components or merge them into one. If the ambiguity prevents a reliable denominator, report UNKNOWN for that population. A confirmed replacement can preserve service function while creating a distinct component revision requiring new applicability review.

Record observation time, ingestion time and derivation source separately. Two exports of a single inventory are one evidence lineage, not independent corroboration. A recent publication of an older observation does not make that observation current. Compare assertions about the same object revision, relation, condition, observation period and meaning; a day-only reliance and a night-only non-reliance can both be supported. If their applicability overlaps and the claims disagree, record the conflict; if comparability cannot be established, record that limitation instead. Lack of an edge in an incomplete or restricted export is not evidence of its absence.

The frozen population is a revisioned accounting boundary, not a prohibition on discovery. If evidence establishes another in-scope member, create a corrected version with old/new member lists, rationale and required approval/revalidation; retain the prior assessment and report current incompleteness until applicable decisions are supported. Do not silently remove an unresolved member or silently rewrite historical counts.

## 5. Fictional worked reconciliation

Scope E1/v1 covers services S1 (day dispatch) and S2 (overnight reconciliation), population P1/v1 = {S1,S2}, as-of 2026-01-15. The approved policy K1/v1 requires owner confirmation of availability needs, and K2/v1 requires data-owner confirmation of direct confidentiality obligations. Fictional source receipts below are stipulated for the example only; no source was accessed.

| ID | Evidence or approved claim | Limit |
| --- | --- | --- |
| V1 | S1/v1 requires X/v1 during day condition D | Does not establish night operation |
| V2 | X/v1 relies on Y/v1 during night condition N | D and N are mutually exclusive |
| V3 | S2/v1 needs group G1 with alternatives U/v1 and W/v1 | Both alternatives share prerequisite Q/v1; independent operation unverified |
| V4 | Retained record Z/v1 has a direct confidentiality obligation under K2/v1 | Not a dispatch dependency |
| O1 | Authorized service owner approved S1/v1 availability decision D1/v1 for condition D under K1/v1, scope E1/v1 | Does not approve integrity, S2 or revised components |
| O2 | Authorized data owner approved Z/v1 confidentiality decision D2/v1 under K2/v1, scope E1/v1 | Does not approve availability or imply operational reliance |

The two operational edges V1 and V2 remain supported within their own conditions. They cannot be composed into a daytime path S1 → X → Y. S2's group obligation remains distinct from the necessity of either member, with shared Q and independence unknown. Z requires protection independently of availability. O1 and O2 support only their exact decisions; a new S1/v2 integrity decision has no applicable approval. Preserve that missing approval if the new claim is material.

P1 contains two known included services, one reviewed (S1) and one not yet reviewed (S2). One reviewed service does not imply one validated complete service: the group independence question and any material unreviewed condition remain visible. E1/v1 is PARTIAL, not BASELINE_ACCEPTED. No coverage percentage for the wider organization follows. An explicitly approved separate E2/v1 covering only the fully evidenced S1/v1 day-availability claim can be accepted if its exact criteria, member list, required owner receipt and all material scope claims are independently reconciled; O1 is scoped to E1 and cannot simply be reused as E2 approval. Until an exact E2 approval exists it remains DRAFT if scope or engagement authority is provisional, otherwise PARTIAL. Keep E1's history and unresolved findings.

Report next verification: S2 accountable owner to validate the night-condition dependency and group claim, authorized service owner to verify any new S1 decision, and the scope authority to decide whether a genuinely separate E2 is warranted. No execution, access, collection, recovery design, vulnerability or compliance result follows.

## 6. Minimal single-service skeleton (fictional, DRAFT)

| Register | Example record (other contract fields explicitly UNKNOWN or justified nonapplicable) |
| --- | --- |
| Charter | E3/v1, S3 only, sponsor R1, as-of 2026-01-15, authorized sponsor statement only, criterion K3; cross-service role UNKNOWN, no evidenced shared service. |
| Stakeholder/authority | R1 service owner claimed; verification PENDING_VERIFICATION, delegation and independence UNKNOWN. |
| Protection applicability | S3 availability applicable; confidentiality, integrity and safety UNKNOWN pending owner review. |
| Service/process | S3 dispatch, owner R1, condition day, V3. |
| Component | X3 identity service, revision UNKNOWN, S3 link V3, owner UNKNOWN. |
| Relationship | L3 S3 requires X3, day, V3 attestation only. |
| Evidence | V3 sponsor statement, current observation period UNKNOWN, lineage R1, currency UNKNOWN, attestation-only yes. |
| Criticality | D3/v1 S3 availability, K3, proposed consequence, receipt PENDING_VERIFICATION, shared-impact applicability UNKNOWN. |
| Coverage | P3/v1 sponsor asserts {S3}, 1 reviewed of 1 asserted, independent frame UNKNOWN; G1 HOLD. |
| Gap | Q3 G1/G2/G3/G4/G5/G6: missing independent evidence, authority, currency, applicability and required corroboration; R1 to obtain approved verification. |
| Handoff | H3 E3/v1 DRAFT, no accepted tier, unresolved authority/evidence, owner-directed verification only. |

Brief: E3/v1 DRAFT; G1–G6 HOLD because the material verification and applicability fields remain unresolved (G6 mandatory completion gate is HOLD despite all register names being present). One attestation-only claim category; no detail beyond authorized audience. No independently reconciled coverage percentage. No baseline acceptance, operational permission or recovery assertion. This is a populated draft example, not an observed result.
