# Visibility evidence registers

Keep engagement-local typed identities, source-native references, authorized private custody and minimum necessary metadata. Never include secret values or unrestricted topology. Unique IDs and valid cross-references are required; unresolved matches are not silently merged.

| Register | Required fields |
| --- | --- |
| Comparison charter | Baseline ID/version, approval receipt, owner, as-of, namespace/tenant/environment, included claim kinds, boundaries, exclusions, observation window, source authorization, comparison basis |
| Source evidence | Source ID/revision, scope and filters, effective event/observation time, capture/ingestion time, completeness/pagination, permission/error limits, evidence kind, freshness, contradiction, evidence reference |
| Identity crosswalk | Canonical typed ID, native namespace and ID, effective interval, alias or successor relation, match evidence, ambiguity/dispute |
| Claim | Claim ID, subject ID, attribute/predicate or typed directed relationship, normalized value and units/context, original value, scope, evidence IDs |
| Difference | Claim ID, prior/current value and evidence, comparability, effective time, state, limitations, owner |
| Coverage | Population ID/version, claim kind, scope/window, denominator basis and eligible IDs or UNKNOWN, original frozen population and authorized comparison subset, observed/fresh/resolved/fresh-resolved distinct eligible counts, outside population count, unobserved count, stale versus freshness-unknown counts, exceptions |
| Revalidation | Baseline/claim IDs, change or uncertainty, evidence, accountable owner, requested verification, scope and as-of |

## Change states

UNCHANGED means comparable observed predicate and value, not absence of change evidence. CHANGED means supported difference for the same claim. ADDED and REMOVED require positive lifecycle/state-transition evidence; otherwise use NEWLY_OBSERVED or UNOBSERVED. INCOMPARABLE means identity, meaning, scope or time cannot be aligned; DISPUTED means relevant evidence conflicts. Keep evidence kind, freshness, conflict and approval separate. A stale observation can support a historical state but not necessarily a current state. A component and each attribute or directed edge have separate claim identities. A successor is not necessarily an alias.

## Coverage arithmetic

Use distinct comparable observed claim IDs intersected with an explicitly known eligible population. Fresh coverage uses the subset adjudicated fresh under approved criteria, and fresh resolved coverage counts claims that are both fresh and resolved. A disputed but fresh observation contributes to fresh observation coverage, not fresh resolved coverage. The helper does not classify freshness unknown versus stale; report those separately from source evidence. A positive absence observation for an eligible existence claim can resolve that claim as removed; it cannot establish the state of former attributes or unrelated relationships. Freeze the approved baseline denominator; retirement or source loss does not remove IDs from it. A separately approved scope revision or a bounded intersection uses a distinct population ID, with exclusions disclosed and original coverage retained when computable. Preserve outside-population observations and investigate scope drift rather than adding them to the numerator. Never average source ratios or sum overlapping source counts. Union only equivalent claims within the same population and window after resolving identity; preserve source provenance. Report coverage for the known baseline population separately from current-estate completeness. Zero eligible count means not applicable to that population; unknown count means not computable. Neither is 100%. A ratio of 1 is not proof of completeness of the real estate, quality of evidence or baseline acceptance.

Optional local Python 3 standard-library checker: python3 coverage_check.py with a bounded sanitized JSON object on stdin, for example:
```json
{"population_id":"claims-1","eligible_ids":["a","b","c"],"observed_ids":["a","b","x"],"fresh_ids":["a","x"],"resolved_ids":["b","x"]}
```
Expected eligible observed 2/3; fresh 1/3; resolved 1/3; fresh resolved 0; one outside and one unobserved. The fresh eligible observation a is not resolved. Eligible IDs null indicates unknown denominator, [] indicates known empty population. Each list contains at most 4096 unique case-sensitive pseudonymous ASCII tokens (1–80 characters, letters/digits plus dot, underscore, colon, hyphen; first character alphanumeric). Fresh and resolved IDs must each be subsets of observed IDs. The fresh-resolved intersection is computed, never supplied as a separate claim. Deduplicate evidence upstream only after explicit identity review; duplicates supplied to this checker are rejected. One population per invocation; no identity matching, timestamp interpretation, evidence authentication, change classification or security judgment in the helper. Output ratios are exact rational strings; null for zero/unknown denominator. Return code 2 means malformed/unsupported input; use manual arithmetic or bounded partitions with documented disjointness. The checker never accepts a baseline.

## Freshness and final report

Use approved freshness rules at claim/source granularity, explicit time zones and a fixed assessment as-of. Uncertain effective time or policy means UNKNOWN. Do not convert newer capture time into newer observation. Record source outages and filter changes as evidence limitations, not actual state changes. COMPARED_FOR_SCOPE requires adequate as-of evidence and resolution for all material claims within the bound comparable population; a stale, freshness-unknown, unobserved or disputed material claim yields PARTIAL even when observation coverage is 100%. INCOMPARABLE applies when the comparison basis itself is absent. These characterize report scope and evidence availability, not security or owner approval. Report individual disputes and known changes independently. No operational action, no mandatory sibling dependency.
