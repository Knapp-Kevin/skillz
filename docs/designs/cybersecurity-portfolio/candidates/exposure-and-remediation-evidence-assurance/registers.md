# Exposure and remediation evidence registers

Use engagement-local pseudonymous typed IDs, explicitly authorized evidence and minimal metadata. No real secret values, exploit payloads, operational attack paths or sensitive topology. Every reference resolves; duplicate or ambiguous identity remains pending. Freeze known condition-instance scope and retain unknown population separately.

| Register | Required fields |
| --- | --- |
| Assessment charter | Tenant/environment, authorization, as-of, owner, known population and limits |
| Original finding | Finding/condition/instance IDs, report origin, criterion/version, affected revision/configuration, local applicability, original evidence refs, original disposition |
| Proposition | Condition-instance ID, proposition kind (presence, applicability, exposure, observed outcome), exact assertion, scope and effective time, evidence refs, supported/contradicted/unknown/disputed |
| Evidence receipt | Receipt ID, source/origin, observation/capture dates, environment/revision, condition and criterion, evidence kind, independent verification basis, scope/limitations |
| Change | Change ID, before/after artifact or configuration identities, effective activation time, deployed/running instance evidence, claimed correction, exceptions |
| Retest | Condition-instance ID, original and current criterion, original evidence ref, post receipt and independent verification ref, exact active revision, scope/method equivalence rationale, actual check execution and usable outcome, omissions |
| Residual | Condition-instance ID, persistent condition, mitigation scope and limits, regression/legitimate behavior receipts, unknowns, owner-approved exception or retirement evidence |
| Disposition | Original finding state, current remediation state, exact scope/as-of, evidence references, unresolved material gaps, accountable owner, verification request |

## Decision axes

A public advisory, severity rating or reported exploitation elsewhere does not prove local applicability or compromise. Treat inventory presence, affected state, actual exposure and observed outcome separately; these are distinct propositions, not mandatory ordered stages. A supported original finding remains historical fact after correction.

Original finding state: SUPPORTED, CONTRADICTED (positive contrary evidence for the original claim), UNVERIFIED, DISPUTED. Current remediation state: VERIFIED_FOR_CONDITION, MITIGATION_SUPPORTED, STILL_PRESENT, RETIRED_SUPPORTED, NOT_VERIFIED, INCONCLUSIVE. These states describe exact conditions and scope, not portfolio-level security. If underlying weakness persists but a bounded mitigation is supported, preserve the persistent weakness proposition separately. Exceptions never establish correction. If retirement removes an instance from service, retain historical condition and distinguish retirement from remediation. No ticket mutation.

For VERIFIED_FOR_CONDITION, establish original condition, exact active post-change identity, actual check execution and usable independent receipt, condition/criterion and scope equivalence, positive evidence that the assessed condition no longer holds, and no unresolved material contrary evidence. An exact version label, CI pass, scanner silence, suppression, skipped check or unexecuted plan is not a retest receipt. Evidence that a check can discriminate the relevant condition matters; review existing receipt descriptions only. If the original state was independently supported by a different method, document the equivalence and limitations; do not automatically require or invent an executed pre-change replay. If equivalence is materially unknown, no verified correction. Independent verification means a distinct qualified reviewer/observation of the underlying evidence, not another rendering of the same claim. Do not equate a validator's identity alone with actual independence.

## Population and outcome

Keep original known condition-instance denominator, including exceptions, retirement, unobserved and disputed cases. A new owner-approved population is distinct; do not silently remove old rows. For unknown overall population report scoped counts, not a percentage of the estate. Report condition verification separately from legitimate behavior and regressions; a correction can be supported for a condition while a regression remains unresolved. No claim of a safe release, general absence of vulnerabilities, risk reduction or control adequacy follows. C1 owns criticality, C3 baseline change, C4 protection criteria, C6 supplier assurance, C7 readiness, C8 workflow invariants, and C2 recovery feasibility. Generic claim adjudication remains a different decision object. Handoffs are records/questions only; no required sibling or runtime.
