# Incident readiness assessment registers

Use engagement-local typed IDs and minimized authorized records. Keep actual contact details, credentials, protected incident content and sensitive operational topology out of the report unless separately authorized and strictly necessary; prefer role identifiers and source locators. This skill does not obtain or preserve actual incident evidence, send notifications, execute drills or grant authority. Every reference resolves; unresolved identities and conflicts remain visible.

| Register | Required fields |
| --- | --- |
| Charter | Organization/site/environment, plan/policy versions, as-of, scenario set, approved audience, evidence permissions, owner, original population and exclusions |
| Readiness criterion | Version-bound scenario/requirement ID, approved source and applicability receipt, mandatory/optional status, exact objective, required evidence kinds, success criteria and owner |
| Decision authority | Decision ID, role and current assignment, recommend/approve/execute/record distinction, grant and issuer, effective interval and revocation/supersession, scope, prerequisites, concurrence/quorum and distinct role-holder requirements, safety limits, alternate activation and escalation |
| Coordination | Scenario/requirement ID, approved sender/recipient role, channel/dependency, fallback, access to plans, dispatch/receipt/acknowledgement/accepted handoff, contact currency and actual prior reachability evidence |
| Notification readiness | Owner-verified obligation/source/version, applicability, trigger/clock definition, responsible deciding role, authorized recipient and handoff, prior readiness receipt |
| Preservation readiness | Approved custodian, authorization and custody responsibilities, integrity/access/retention or hold arrangements, decision conflicts, existing rehearsal evidence |
| Exercise | Exercise ID/type, exact plan/authority revision, scenario, objective and criterion, participant/substitute roles, actual observations, assistance, clock basis, aborted attempts, exclusions, evaluator independence requirement and receipt origin |
| Follow-up | Gap/action ID, owner, claimed change, actual revalidation receipt and applicable revision, unresolved scope |
| Disposition | Unique scenario/requirement pair, applicability, evidence state and kind, exact scope/as-of, supported shortfalls, unknowns, evidence refs, owner and verification request |

## Authority and coordination

Record the authority chain for each consequential decision, not a generic list of roles. Recommendation, approval, execution and documentation are different responsibilities. Current assignment and decision-specific authorization must both be established. Delegation scope, conditions, effective period, safety constraints, required concurrence and alternate activation are independent; a role title or technical permission does not imply authority. Preserve unresolved conflicts and circular escalation. Check each required distinct approver against actual role-holder identity, not a count of role labels. Apply only approved quorum, veto, exception and escalation rules. Bind emergency exceptions to their trigger, scope, validity and oversight; do not assume activation. A conditional grant remains conditional. Current approval cannot be assembled from expired or revoked grants. An exercise's simulated authorization is not actual operational permission.

Distinguish contact record presence, freshness, successful prior contact and observed acknowledged handoff. A secondary route is not independent if it depends on the same unavailable service. Document whether required plans and communication routes were available under the approved scenario, without accessing or testing them. Notification obligations must be owner-verified for scope, source/version and triggering clock; no generic legal deadline or live notification. Dispatch, receipt, acknowledgement and accepted responsibility are distinct observations. Hypothetical reporting rehearsal does not establish actual submission or trigger a real reporting clock. Preserve separate decision roles for separate obligations. Evidence preservation readiness assesses approved custody, access, integrity and retention responsibilities and prior evidence only, not forensic procedure or collection.

## Exercise evidence

Record evidence kinds as documented design, stated/attested readiness, observed simulated decision, observed coordination performance or supplied functional execution evidence. These are distinct kinds, not automatic proof of each other. A tabletop may establish a scoped decision objective where the approved criterion accepts that kind of evidence. Attendance, a discussion, facilitator assistance and an independently completed decision are not equivalent. Record prompts, substitutes, paused clocks, omitted scenarios, interruptions and actual observed outcomes. Compare elapsed time only with compatible approved clock definitions; exercise time is not necessarily real elapsed time. Freeze criteria and evidence kinds before evaluation; do not retroactively substitute easier criteria, omit aborted attempts or count a repeated summary as independent evidence. Record site/shift/role changes and establish equivalence before transferring results. Documented design can satisfy a design-only criterion but not an observed behavior criterion. Prior functional restoration evidence belongs to recovery feasibility for its separate decision. A closed follow-up ticket does not establish improved readiness; bind comparable existing revalidation to current authority and plan.

## Disposition and scope

Applicability: APPLICABLE, NOT_APPLICABLE (authorized exact receipt), UNKNOWN. Evidence disposition: SUPPORTED_FOR_SCOPE, GAP_SUPPORTED, NOT_DEMONSTRATED, INCONCLUSIVE, NOT_APPLICABLE. Support requires current applicable authority, criterion and adequate comparable evidence at the required kind, including mandatory prerequisites. GAP_SUPPORTED needs positive evidence of an unmet criterion; a missing record alone is not proof of failure unless authorized evidence establishes a required record is absent. NOT_DEMONSTRATED means insufficient evidence; INCONCLUSIVE means material conflict or comparability cannot be resolved. Keep known gaps even when other claims remain unknown. No numerical readiness score or all-clear.

Freeze known scenario/requirement population, retain unknown/excluded pairs and disclose unknown total. A complete report is not demonstrated organizational readiness. C2 owns service restoration feasibility, C6 supplier evidence, C4 information protection, C8 workflow security invariants; C7 owns pre-incident decision and coordination readiness. No live incident management, exercise execution, automatic handoff or required sibling. Manual review is sufficient.

## Portable handoff (evidence only, version 1)

Use this local contract or equivalent authorized records. One handoff identifies one source decision or claim; multiple records may share receipts. Required fields (explicit UNKNOWN when unavailable): record ID and contract version; source skill/package revision or other source identity; source decision type, ID/version and original disposition; scope ID/version, affected object IDs/revisions and conditions, as-of and relevant observation period; approved criterion and authority receipt or unresolved authority; minimized evidence references, kinds, provenance, freshness and conflicting/unknown limitations; known population and exclusions where material; requested downstream decision and accountable owner; authorized audience and revalidation conditions. Keep source approval separate from evidence quality. Do not copy secret values, restricted payloads or sensitive topology. A reference does not authorize access to its target.

For an incoming handoff, reconcile actual source identity, scope, time, criterion, receipt and authority against this skill's own decision. Do not translate status labels automatically. Treat incompatible, missing or disputed evidence as unresolved; retain independently supported claims. A source verdict may be context but cannot satisfy a different decision's criteria without independent applicable evidence. No sibling installation, invocation, automatic forwarding or authority transfer.

Record the receiver disposition, accepted evidence references, unresolved differences, accountable owner and next verification separately; do not overwrite the source record. Namespace original dispositions by decision type/version. Preserve the version-bound scenario/requirement pair, plan and delegation revisions, actual versus simulated role-holder/authority, independent concurrence requirements, effective conditions, exercise evidence kind, observation period, assistance and clock limitations. Distinguish dispatch, delivery, acknowledgement, accepted responsibility and actual custody transfer; a pointer or integrity claim does not establish custody. Revalidate on changed plan, role, delegation, trigger, site, shift, channel, custody route, evidence freshness or permission. An agent enforcement receipt may support an applicable technical prerequisite but cannot establish the organizational decision or execution authority. Preserve any supported gap independently. No handoff grants authority to declare or respond to an incident, contact parties, obtain restricted evidence or execute a drill.

C7 example (fictional): H7, source C7 revision A, scenario S1/v1 and decision-readiness criterion K1/v1 GAP_SUPPORTED, scope E1/v1, as-of 2026-01-15; tabletop observation 2026-01-14. Approved plan P1/v1 and authority receipt O1 require independent concurrence before a simulated consequential action; minimized evaluator receipt V1 establishes that the alternate concurrence route was unavailable during that scenario. Known one-pair population, other branches excluded; actual agent mediation, real event, notification and evidence custody UNKNOWN. Request: workflow security owner assess the applicable agent execution-boundary invariant using its own approved criterion and supplied enforcement/effect evidence. Authorized private audience; revalidate on plan, delegation, scenario, channel or workflow change. The receiving assessor cannot infer a runtime bypass or grant authority from the rehearsal. Conversely observed agent denial cannot establish that humans recognize, acknowledge or can perform the approved alternate decision role.

## Additional reconciliation boundaries

- Verify each material delegation link against its issuer's approved authority to delegate that decision; unresolved issuer authority cannot establish a valid grant.
- Where approved conditions require concurrent duties, reconcile actual role-holder capacity, incompatible assignments and overlapping conditions; isolated successes cannot prove simultaneous readiness.
- Bind handoff acceptance, effective transfer and continuity to the approved timing and role conditions; acknowledgement alone cannot bridge an unsupported authority interval.
- Preserve clock provenance, synchronization limits and uncertainty; do not assert a timing pass or miss when the uncertainty crosses the approved boundary.
- Hold only the disputed proposition when comparable receipts conflict; independently evidenced applicable shortfalls remain visible.
- Do not retroactively narrow the frozen required population; any authorized revised assessment remains separate from the original omissions and results.

- Require a noncircular delegation chain terminating in an independently evidenced root grant.
- Reuse a receipt only for each explicitly evidenced criterion and condition set.
- Separate authority at observation time from authority at assessment time.
- An overall exercise pass cannot override an individual mandatory objective miss.
- Distinguish established receipt provenance from unsupported authenticity assertions.
- Bind each mandatory external prerequisite to evidence for the exact scenario conditions.

## Comparative quality checks

- Derive audience views from the same findings; never omit material gaps or uncertainty.
- Assess authorization, criterion fit, timing and communication separately.
- Trace every frozen objective to its decision, evidence, disposition and revalidation request.

For executive summaries retain material gaps, scope limits and unresolved authority; use minimized role identifiers and link to authorized detailed findings. In the assessor matrix, retain per-dimension evidence and criterion references; do not average them into a readiness score. Record each missing trace as unresolved rather than silently excluding it.
