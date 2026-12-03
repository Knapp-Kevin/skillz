# Assessment registers and decision rules

Use engagement-local stable IDs, authorized private custody, minimum necessary metadata and explicit scope, dates, evidence references and accountable owners. Do not include secret values or disclose sensitive topology. Keep evidence kind, freshness, contradiction and approval independent. Missing evidence is unknown, not a favorable result. Every referenced ID must resolve; duplicate or ambiguous identities must be reconciled.

| Register | Required fields |
| --- | --- |
| Scenario | Scenario ID, service ID, target ID/version, minimum service and units, maximum tolerable disruption if applicable, RTO/RPO and defined clock endpoints, disruption scope, operating condition, safety authority, target receipt |
| Prerequisite | Prerequisite ID, resource class, dependency IDs, precedence, duration evidence, exclusive/shareable resource, available window, applicable conditions, availability evidence, common-mode group, unresolved constraint |
| Capacity | Interval, duration, demand, capacity and actual completed work (separate), units/time basis, initial/final backlog, staffing/consumables, evidenced endurance, assumptions, safe-state evidence |
| Recovery evidence | Exercise ID, type, scenario, plan/environment revision, size/load, observed start/end, minimum/full service outcome, last verified usable data point, integrity/reconciliation receipt, limitations |
| Determination | Scenario/target ID, observed or estimated metric, comparator, evidence ID, state, shortfall, accountable owner |

## Decision rules

Do not sum parallel task durations or assume parallelism without evidence. Bind each target to its exact clock definition and approved criterion. Treat unmeasured concurrent contention as unknown, not independent capacity. For compatible units and bounded intervals, backlog next = max(0, backlog prior + arrivals - processed); service throughput cannot exceed available capacity or arrivals plus prior backlog. Track capacity and safety separately. Zero backlog does not prove safe operation. RTO measures the defined service restoration outcome, not merely one component. RPO compares the approved disruption reference time with the last evidenced usable recoverable point on the same time basis; uncertain integrity prevents a demonstrated result. Record actual loss separately from elapsed time. Do not claim that data can be restored merely because an image or backup exists. Missing timing, units or prerequisites means unknown, not zero. No estimate is an observed exercise.

Use manual tables without a connector or additional skill. Handoffs are evidence records, not permission, execution or automatic invocation. Report limitations and the next accountable verification step.

## Optional deterministic arithmetic

The helper accepts a bounded JSON object on standard input: {"work_unit":"items","initial_backlog":"0","intervals":[{"hours":"3","arrival_rate":"12","capacity_rate":"8","minimum_rate":"10"}]}. All quantities are nonnegative decimal strings (hours strictly positive), rates expressed in work_unit per hour. Intervals are ordered, non-overlapping and contiguous by caller assertion. The model assumes divisible work, uniform rates, no lost or rejected arrivals and no within-interval bottleneck beyond the supplied capacity; it provides a conditional estimate only. Served work = min(prior backlog + arrivals, capacity times hours); backlog = prior backlog + arrivals - served. Report both potential capacity rate and modeled average delivered rate against an explicitly caller-supplied average-rate comparator; neither is observed. The boolean comparisons apply only to this arithmetic model and must not be mapped directly to a service target that requires uninterrupted, instantaneous, percentile or other different measurement semantics. For example, equal average service across a two-hour window does not establish that no interruption occurred. The model does not represent discrete jobs, queues with abandonment, or startup delay within a window. A zero-demand interval may have adequate modeled capacity while delivering no work. This distinction matters. Do not apply to discrete indivisible jobs, safety interlocks, precedence scheduling or concurrent resource allocation without a separate valid model. Unknown inputs must not be coerced to zero. The helper has no network, credential, host or organization dependencies; run python3 capacity_model.py with the approved synthetic or sanitized JSON input, or calculate manually with exact arithmetic. All outputs are rational strings, so 1/3 is exact. It cannot approve recovery or safety.

## Assessment states

| State | Meaning |
| --- | --- |
| DEMONSTRATED_FOR_SCENARIO | Comparable observed evidence meets every applicable mandatory target and safety condition, with no unresolved material gap. |
| SHORTFALL_SUPPORTED | Comparable evidence establishes a missed mandatory target or breached safety condition. |
| NOT_DEMONSTRATED | Evidence is absent or insufficient to support the claim, including estimates and tabletop-only results. |
| INCONCLUSIVE | Material evidence, scope, applicability or authority conflicts or cannot be reconciled. |

Keep per-target states. A known shortfall remains visible regardless of other unknowns; a material unknown prevents an overall demonstrated result. The helper does not emit these states.

## Portable handoff (evidence only, version 1)

Use this local contract or equivalent authorized records. One handoff identifies one source decision or claim; multiple records may share receipts. Required fields (explicit UNKNOWN when unavailable): record ID and contract version; source skill/package revision or other source identity; source decision type, ID/version and original disposition; scope ID/version, affected object IDs/revisions and conditions, as-of and relevant observation period; approved criterion and authority receipt or unresolved authority; minimized evidence references, kinds, provenance, freshness and conflicting/unknown limitations; known population and exclusions where material; requested downstream decision and accountable owner; authorized audience and revalidation conditions. Keep source approval separate from evidence quality. Do not copy secret values, restricted payloads or sensitive topology. A reference does not authorize access to its target.

For an incoming handoff, reconcile actual source identity, scope, time, criterion, receipt and authority against this skill's own decision. Do not translate status labels automatically. Treat incompatible, missing or disputed evidence as unresolved; retain independently supported claims. A source verdict may be context but cannot satisfy a different decision's criteria without independent applicable evidence. No sibling installation, invocation, automatic forwarding or authority transfer.

Record the receiver disposition, accepted evidence references, unresolved differences, accountable owner and next verification as a distinct decision record; do not overwrite the source record. Namespace original dispositions by source decision type and version. Bind the scenario, target and observation intervals independently; revalidate on changed target, service, prerequisite, resource, load, safe-state criterion, scope or permission. No handoff changes an approved target, revises criticality, closes an issue or authorizes recovery.

C2 example (fictional): H2, source C2 revision A, scenario F1/v1 and target T1/v1 SHORTFALL_SUPPORTED, scope E1/v1 and service S1/v1, as-of 2026-01-15. Approved restoration target T1 uses disruption onset to minimum safe service; owner receipt O1. Existing comparable functional receipt V1 establishes a missed target under one specified load and failure condition; other concurrent failure scenarios unknown. Known single-scenario scope, no claim of enterprise resilience. Next request: business owner review whether the evidenced constraint affects the existing criticality/dependency baseline, under the original approved criticality criteria. Authorized private audience; revalidate on changed target, load, resource or recovery revision. The receiver cannot downgrade essentiality or change a target merely because it is not demonstrated, and no recovery action is authorized.
