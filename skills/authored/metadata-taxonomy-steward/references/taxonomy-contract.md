# Metadata taxonomy contract

This reference is a **logical proposal**, not a provider schema or a
working database. Current source permissions must be established before
any record, category, usage count or alias is shared.

## Canonical term fields

| Field | Meaning |
|---|---|
| `taxonomy_version` | Explicit version, not file modified date |
| `term_id` | Namespace-qualified stable ID, not just display label |
| `preferred_label` | Human-readable label and language |
| `definition` | Inclusion/exclusion meaning and example when permitted |
| `parent_term_id` | Hierarchy; must be acyclic |
| `aliases` | Explicit language/source namespace and direction |
| `owner` / `decision_state` | Accountable authority and PROPOSED/ACCEPTED/REJECTED/HOLD |
| `source_crosswalk` | Native source, observed raw term, proposed key, source revision, evidence |
| `sensitivity` | Source permission and disclosure bounds, not a deduced personal trait |
| `revision_receipt` | Before/after semantics, compatibility concerns and rollback limits |

Synthetic example; no provider record has actually been read:

```json
{
  "taxonomy_version": "1.0-proposed",
  "term_id": "work:project-plan",
  "preferred_label": {"en": "Project plan"},
  "definition": "Future-oriented work-plan documentation, not a retrospective",
  "parent_term_id": "work:planning",
  "aliases": [
    {"namespace": "drive-A", "raw_term": "proj plan", "relation": "EXACT_SYNONYM", "state": "proposed"}
  ],
  "owner": "authorized-taxonomy-owner-needed",
  "decision_state": "PROPOSED",
  "source_crosswalk": [
    {"source_id": "drive-A", "native_term": "proj plan", "native_revision": "unknown", "mapping_confidence": "provisional"}
  ],
  "privacy": {"audience": "current-viewer", "cross_viewer_share_approved": false},
  "changes": {"provider_write": "NOT RUN", "index_refresh": "NOT RUN"}
}
```

## Transformation and compatibility

- `EXACT_SYNONYM` can be one-way proposed normalization without
  assuming source write. Ambiguous aliases must be `HOLD`.
- Distinguish `display_label`, `canonical_key`, `native_source_label`
  and `term_id`; changes to display text need not change stable ID.
- Detect two incompatible canonical keys sharing the same alias and
  a single source label mapping to two incompatible definitions.
- Parent/child edges form a DAG; detect cycles and reject as a proposed
  normalized taxonomy.
- Version semantic changes, deprecations and compatibility changes
  separately. Preserve retired IDs and source-native values for audit.
- For multilingual sources, preserve language/locale and original script;
  transliteration or translation cannot be assumed equivalent.
- A materialized translation table/index is a separately approved write.
  Never claim a taxonomy was migrated from a plan alone.

## Failure categories

`NO_SCOPE`, `NOT_READ`, `MISSING_DEFINITION`, `AMBIGUOUS_SYNONYM`,
`ALIAS_CYCLE`, `PARENT_CYCLE`, `SENSITIVE_LABEL`,
`SOURCE_PERMISSION_UNKNOWN`, `CONSUMER_BREAKAGE_RISK`,
`MIGRATION_NOT_AUTHORIZED`, `REVISION_CHANGED`.

Explicitly keep unresolved terms and blocked sources in the output.

## Scope, identity and resolution gates

A canonical term belongs to a taxonomy namespace and version; its stable ID is never reassigned to a different concept. Keep accepted versions and retired IDs distinct from proposed successors. A display-only rename may retain its ID when definitions and applicability are unchanged. Material semantic change, merge or split needs explicit owner-approved successor mapping, effective version and affected consumers. Record inclusion/exclusion definitions and policy owner; exact synonymy requires semantic evidence in applicable context. Normalization is a collision screen, not semantic proof.

A source alias is scoped by provider/tenant or bound source namespace, vocabulary revision, field/category, language and contextual applicability, with the raw original and native identity retained. A mapping that is exact in one field or revision may be ambiguous elsewhere. If multiple eligible targets remain, mark HOLD. Resolve aliases to one accepted, eligible terminal term in the applicable graph; missing or retired targets without accepted successors, duplicate IDs, self-loops and cycles block acceptance. Validate alias and parent graphs separately and report partial coverage. Unknown definitions, hidden nodes and missing segments cannot support global validity.

## Impact and authority receipts

Keep the viewer-visible graph and all derived counts independent of hidden nodes, mappings and evidence. Filter before resolution, grouping, search/facets and counts; never expose hidden intermediates or identifying coverage errors. Distinguish observed terms, assignments and unique scoped objects. A sample or bounded query is not a full inventory. Record unknown usage and dependent consumers as unknown, not zero.

For each proposed migration retain before/after vocabulary identities, exact mapping, source principal/root and intended audience, affected scoped object IDs and revisions, operation and destination, expected effects, preconditions, protected assignments, rollback evidence and coverage. Approval binds these values; a semantic decision alone grants no retag permission. A merge destroys distinctions unless original assignments are preserved in an authorized recoverable mapping. A split requires individual classification evidence; no blanket fan-out. Test reversibility against the exact mapping and preserved originals, and report unresolved consumer dependencies. Do not promise rollback or successful writes from a plan. Actual migration, persistent crosswalk storage and rollback are outside this read-only procedure.
