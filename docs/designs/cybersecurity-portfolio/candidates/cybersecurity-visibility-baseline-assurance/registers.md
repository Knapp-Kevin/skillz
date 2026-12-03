# Assessment registers and decision rules

Use engagement-local stable IDs, authorized private custody, minimum necessary metadata and explicit scope, dates, evidence references and accountable owners. Do not include secret values or disclose sensitive topology. Keep evidence kind, freshness, contradiction and approval independent. Missing evidence is unknown, not a favorable result. Every referenced ID must resolve; duplicate or ambiguous identities must be reconciled.

| Register | Required fields |
| --- | --- |
| Comparison | Baseline ID/version/approval, current source window, population, scope, freshness policy, owner |
| Identity | Baseline ID, current ID, alias/replacement evidence, collision status |
| Difference | ID or relationship ID, prior/current values, comparison scope, evidence IDs, disposition |
| Coverage | Source, eligible population, distinct observed count, unknown/unobserved, exclusions, freshness rule |
| Revalidation | Affected baseline ID, evidence, change/uncertainty, owner, requested verification |

## Decision rules

Added and removed require positive evidence for the specific state transition; otherwise use newly observed or unobserved. Unchanged requires comparable observed attributes. Identity matches require evidence; do not collapse reused names. Coverage = distinct comparable observed population / known matching eligible population, with denominator and exclusions; if zero or unknown, do not compute a percentage. Evidence freshness and approval status are separate. Never approve revised criticality.

Use manual tables without a connector or additional skill. Handoffs are evidence records, not permission, execution or automatic invocation. Report limitations and the next accountable verification step.
