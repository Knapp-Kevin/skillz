# Data protection assessment registers

Use engagement-local stable typed identifiers, approved evidence and minimum necessary metadata. Do not include actual protected payloads, credentials, key values, unrestricted topology or production extracts. Keep source-native identity, scope, revision, evidence tier, freshness, dispute and approval independent. Every cross-reference resolves within its declared register; ambiguous or duplicate IDs remain pending. A control is not a finding.

| Register | Required fields |
| --- | --- |
| Assessment charter | Scope/tenant/environment, owner, as-of, allowed evidence/audience, policy and class versions, known population, exclusions, unresolved boundaries |
| Requirement | Requirement ID/version, criterion, authority and applicability receipt, approved class/purpose, required lifecycle stage and evidence tier, mandatory/recommended status |
| Information object | Object ID, logical data set/copy/derived artifact, parent lineage, scope, environment, custody, approved classes or UNKNOWN, purpose, lifecycle and retention state, evidence |
| Flow/transform | Edge ID, typed endpoints, operation or transformation, direction, source/destination purpose and trust boundary, processors, observed/declared/inferred state, evidence |
| Control | Control ID/revision, intended protection dimension, deployment scope, dependencies, documented configuration, exceptions |
| Evidence | Evidence ID, object/requirement/control references, source, provenance, effective observation and capture times, scope and revision, kind/tier, freshness, dispute, limitations |
| Exception | Exception ID, affected requirement/object, approving role, scope, version, reason, start/expiry and current validity evidence; not a new permission |
| Finding | Unique version-bound criterion-object pair, requirement ID/version, criterion, applicability and receipt, required/available evidence kinds, finding state, gap or unknown reason, evidence IDs, exception reference, accountable owner, verification request |
| Coverage | Population ID/version, unit (objects, flows or requirement-object pairs), known denominator or UNKNOWN, assessed/unknown/excluded counts, material omissions |

## Decision boundaries

Assess only the approved requirement and criterion for a specific object, flow or boundary. If a control is shared, bind evidence separately to each covered pair. Evidence tiers are DESIGN (intent), CONFIGURATION (deployed state), OBSERVATION (supplied behavior evidence); they are not an automatic ordinal proof of one another. Required evidence may include multiple types; never infer a required kind from another kind. A criterion is the smallest independently decidable mandatory or recommended condition; use a new version-bound identifier when criterion or object scope changes. Independently record attestation/observation/inference, source authenticity limitations, effective time and scope, freshness and dispute. A report on a provider, one deployment or a test environment is not proof of another service or production.

Applicability: APPLICABLE, NOT_APPLICABLE (authorized receipt), UNKNOWN. Finding: SUPPORTED_FOR_SCOPE, GAP_SUPPORTED, UNKNOWN, NOT_APPLICABLE. Where applicability is unknown, hold the affected finding. Positive evidence of a missed applicable criterion is GAP_SUPPORTED; a missing receipt alone is UNKNOWN unless the approved requirement is itself receipt availability. Record actual approved exceptions separately with expiry and scope; preserve underlying gap. No unverified legal requirement, automatic classification, downgrade or risk acceptance. Do not infer classification of derived data merely from transformation names. Labels, masking, tokenization and encryption do not establish anonymity, access restriction or disposal.

## Lifecycle coverage

For every known in-scope object and each applicable requirement, record a finding or explicit unknown/pending. Include flows and transformations when the requirement is a transfer, use or transformation condition. Freeze known population, record unresolved destinations or population uncertainty; do not silently drop difficult rows. Counts by distinct object and counts by distinct pair are separate and must not be combined; use explicit denominator or UNKNOWN. A sample supports only that sample and documented inference limits. A known exception does not remove an applicable pair from the denominator. Freeze all candidate pairs, including unknown-applicability and NOT_APPLICABLE rows. Report original and justified applicable subset separately; a new authorized boundary is a distinct population. A valid alternative criterion requires a separately approved decision; a tolerated gap is still a gap. Record NOT_YET_DUE as a temporal qualifier and do not claim eventual disposal is supported. Overall report can be complete as a bounded artifact while adequacy is unknown or has gaps. Material unknown population or unresolved requirements yield PARTIAL, not a whole-estate pass.

## Control evidence lenses

- Access/use: effective subject class, action, resource scope, purpose, enforcement evidence, inherited/temporary access, external processor or tenant boundary. Do not enumerate all agent grants as a separate task.
- Confidentiality: coverage at rest/transit/in use as applicable, access to plaintext, key custody and permitted decryption metadata, no key material.
- Integrity: provenance and change authorization receipts; distinguish accepted content integrity from availability or encryption.
- Derived information: lineage across parent copies, transformation and policy applicability decision; pseudonymized, aggregated, indexed or embedded data is not automatically public or anonymous.
- Retention/disposal: approved clock basis, hold/exception decision, active copy state, backup/replica/export coverage, required removal criterion and evidence. Deletion request, logical inaccessibility and verified disposal are separate. Check reintroduction from backup/replay using supplied receipts only.
- AI-enabled processing: explicit possible prompt/context, retrieval, index/embedding, logs, outputs, memory, tools, model-provider custody/retention/use. Identify evidence for actual surfaces; no assumption that any provider trains on the data. Workflow-level authorization invariants belong to a separate assessment.
- Availability: assess existing protection evidence against approved requirement; route actual continuity and recovery feasibility separately.

Use manual tables. No mandatory runtime or sibling package. Handoffs are records and owner questions, not automatic invocation, permission or action. No live scanning, test execution, data disclosure or control changes.

## Optional structural checker

Run python3 matrix_check.py on sanitized fictional or authorized pseudonymous JSON via standard input. Use one frozen population per invocation, for example:
```json
{"population_id":"matrix-1","expected_pairs":[["R1-v1-access","P-v1"],["R2-v1-disposal","P-v1"]],"findings":[{"pair":["R1-v1-access","P-v1"],"applicability":"APPLICABLE","finding":"UNKNOWN"}]}
```
A pair is two unique-in-context tokens: version-bound criterion ID and version-bound object/flow/boundary ID. IDs are case-sensitive ASCII letters/digits followed by up to 79 letters/digits/dot/underscore/colon/hyphen. Lists are limited to 4096 rows and CLI input to 262144 bytes; duplicate pairs/fields, unknown fields and incompatible applicability/finding states are rejected. Expected pairs null means unknown population; [] means known empty population. Counts are for matched expected pairs (all supplied rows only if expected population unknown). Unexpected rows remain separately counted, and require reconciliation rather than silent inclusion. Missing rows are not inferred unknown or compliant; the assessor must explicitly record them. Structural pair equality can be true even for empty or all-UNKNOWN rows; it is never evidence of protection or applicability, does not verify reference authenticity, approval, freshness, scope, completeness of the declared population, or semantic correctness. Output is `SUPPLIED_MATRIX_STRUCTURE_ONLY`; error code 2 is HOLD on unsupported input. No network, mutation, or external dependencies. Manual comparison remains supported. Larger scopes require a documented disjoint partition, not a truncated input.
