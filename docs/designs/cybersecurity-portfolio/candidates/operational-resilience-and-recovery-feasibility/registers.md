# Assessment registers and decision rules

Use engagement-local stable IDs, authorized private custody, minimum necessary metadata and explicit scope, dates, evidence references and accountable owners. Do not include secret values or disclose sensitive topology. Keep evidence kind, freshness, contradiction and approval independent. Missing evidence is unknown, not a favorable result. Every referenced ID must resolve; duplicate or ambiguous identities must be reconciled.

| Register | Required fields |
| --- | --- |
| Scenario | Scenario ID, service ID, approved minimum service, RTO, RPO, disruption scope, time basis, safety authority, target receipt |
| Prerequisite | Prerequisite ID, resource class, dependency IDs, applicable conditions, availability evidence, common-mode group, unresolved constraint |
| Capacity | Interval, demand and sustained service in identical units, staffing/consumables, evidenced duration, backlog, assumptions, safe-state evidence |
| Recovery evidence | Exercise ID, type, scenario, size/load, observed start/end, restored service, data point, integrity/reconciliation receipt, limitations |
| Determination | Scenario/target ID, observed or estimated metric, comparator, evidence ID, state, shortfall, accountable owner |

## Decision rules

Do not sum parallel task durations or assume parallelism without evidence. For compatible units and bounded intervals, backlog next = max(0, backlog prior + arrivals - processed); service throughput cannot exceed available capacity or arrivals plus prior backlog. Track capacity and safety separately. Zero backlog does not prove safe operation. RTO measures the defined service restoration outcome, not merely one component. RPO compares disruption reference time with last evidenced acceptable recoverable point; uncertain integrity prevents a demonstrated result. Missing timing, units or prerequisites means unknown, not zero. No estimate is an observed exercise.

Use manual tables without a connector or additional skill. Handoffs are evidence records, not permission, execution or automatic invocation. Report limitations and the next accountable verification step.
