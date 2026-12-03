# Assessment registers and decision rules

Use engagement-local stable IDs, authorized private custody, minimum necessary metadata and explicit scope, dates, evidence references and accountable owners. Do not include secret values or disclose sensitive topology. Keep evidence kind, freshness, contradiction and approval independent. Missing evidence is unknown, not a favorable result. Every referenced ID must resolve; duplicate or ambiguous identities must be reconciled.

| Register | Required fields |
| --- | --- |
| Workflow | Revision, authorized scope, tenant/principal class, intended outcome, approved policy |
| Boundary | Step/handoff ID, untrusted input, action/resource class, destination, state transition, enforcement owner |
| Invariant | Invariant ID, policy version, step, permitted conditions, expected safe result, enforcement evidence |
| Observation | Invariant ID, source/revision, synthetic or observed context, actual result, scope, limitations |
| Disposition | Invariant ID, design/observed status, gap, affected workflow boundary, owner verification request |

## Decision rules

Do not infer enforcement from an instruction or a simulated result. Bind approval to the exact action, resource, recipient and conditions; changed values require a new authorized decision. Preserve delegated effects and uncertain side effects; missing logs do not prove prevention. Distinguish design assertion, configuration and observed behavior. Grant mapping and connector admission remain other decision objects; no live tool invocation or attack payloads.

Use manual tables without a connector or additional skill. Handoffs are evidence records, not permission, execution or automatic invocation. Report limitations and the next accountable verification step.
