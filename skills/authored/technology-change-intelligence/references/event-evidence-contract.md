# Technology change event and source evidence contract

A **change event** is not a link or a headline. It is a falsifiable
observation about a versioned artifact, policy, dataset, protocol or
published research finding.

Fields for each event:
- `profile_id` and `change_kind`: model, API, SDK, research, repo,
  vulnerability, license, policy, pricing, runtime or integration.
- `canonical_origin`: provider-native release/artifact or originating
  legal/standards record with a safe locator; avoid bearer tokens.
- `source_role`: publisher evidence, independent observation,
  secondary interpretation, or unverified lead.
- `source_revision`: tag, version, document revision or UNKNOWN.
- `published_at`, `effective_at`, `event_at`, `checked_at`: independent,
  not mutually substitutable timestamps.
- `scope`: affected product, endpoint, model, region, account tier or
  runtime; license and user entitlements must be confirmed independently.
- `statement`: narrow testable claim with linked original support.
- `confidence_reason`: high/medium/low plus what missing evidence caps it.
- `decision_impact`: migration, security, budget, experiment,
  informational or NOT_ESTABLISHED.
- `source_access`: consulted, unavailable, prohibited or not checked.

Deduplication uses a stable provider artifact or regulation identifier and
revision, plus the actual change. Syndicated accounts of the same announcement
do not count as independent corroboration. A later correction is related
to but does not silently overwrite the earlier claim. Multiple providers
calling different metrics "accuracy" do not create directly comparable
measures.

For security advisories, distinguish reported, fixed, released and actually
deployed. For new model versions, distinguish checkpoint distribution from
API route activation and end-user entitlement. For regulatory material,
distinguish proposal, adoption, effective date and scope. For GitHub
repositories, distinguish stars, code presence, actual behavior and
independent security/quality verification.

Evidence is sufficient only for the claim it actually supports.
An unreachable source is not negative evidence, and a marketing claim
is not proof of reproduced performance. Do not assert freshness without
live or exact as-of evidence from the stated interval.

## Revision, time and applicability reconciliation

- Qualify identity by origin namespace, exact product/interface, artifact version or immutable digest, actual change and affected scope. A mutable alias or unpinned artifact has unresolved identity; never infer immutable source from a tag alone. Distinguish source publication, correction, occurrence, effective date, first observation and retrieval cutoff. Unknown dates stay unknown. A corrected record references its prior claim; only explicitly superseded scope changes, and conflicting claims remain visible with their evidence.
- Specify which date predicate admits an event into the report. For example, a release published before the window but effective inside it is an effective-date event, not a new publication. A correction inside the window can update a prior event without counting its original release twice. Future-effective records are labeled as such; do not use retrieval time for publication. Relative dates use a verified local clock/timezone; an unknown clock limits current claims.
- Keep artifact availability, compatibility, staged rollout, user entitlement, license applicability and verified deployment separate. Match exact version ranges under the actual ecosystem's rules, including prerelease boundaries and platform-specific builds; do not apply numeric ordering or lexical ordering indiscriminately. Distinguish affected, fixed, backported and actually installed revisions. A fix in one release line does not prove every line fixed. A hosted alias may change independently of the downloadable artifact. Mark unknown rollout or target as UNKNOWN, not unsupported or universally available.
- Record source role and dependency on a primary root or shared dataset. Independent commentary on the same announcement is not independent measurement; independent testing may still share a dataset, implementation or evaluation protocol. Distinguish direct source inspection from a snippet, excerpt or inaccessible full source. Document completeness limits, unresolved contradiction, and applicability evidence for each material claim. Do not treat absence in a partial search as evidence of absence.
