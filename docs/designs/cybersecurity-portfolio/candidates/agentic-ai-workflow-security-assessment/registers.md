# Workflow security evidence registers

Use engagement-local typed identifiers and authorized sanitized records. No actual secrets, credential material, protected payloads or operational attack paths. A source locator and minimized observation suffice. Each reference resolves; preserve unresolved identities, scope, evidence source and conflicts.

| Register | Required fields |
| --- | --- |
| Charter | Workflow/host/tool/policy revision, environment, approved task, principal/tenant, permitted action classes, as-of, owner, known population |
| Boundary | Step/edge ID, branch/context, initiator and actor, trust/provenance, resource/action/recipient, expected effect, state transition, enforcement point |
| Approval | Decision ID, approving authority, exact actor/tenant/purpose/action/resource/destination/parameters, revision, validity, use constraints, revocation, evidence |
| Delegation | Parent/child task and principals, scope, authorized recipient and effects, expiry, subdelegation constraints, enforcement and revocation evidence |
| Invariant | Version-bound criterion and boundary ID, policy source, applicability, required evidence kinds, expected allow/deny conditions, owner |
| Receipt | Evidence ID, source lineage, exact environment/revisions, actor/tenant, actual execution, criterion, observed enforcement and downstream effects, time, limitations |
| Effect | Request/operation identity, proposed/approved/dispatched binding, provider receipt, confirmed effect or no effect, uncertain result, supplied reconciliation and duplicate-effect evidence |
| Disposition | Invariant/boundary pair, applicability, design/configuration/observed dispositions, known gaps, unknowns, evidence, owner question |

## Authority and effects

Separate authenticated identity, technical access, policy permission and action-specific approval. Bind approvals to actual dispatch context and preserve revocation, expiry, replay and changed-parameter evidence. A delegated agent has no automatic inherited authority; parent/child binding and independent enforcement are separate. Untrusted inputs and persisted summaries cannot grant new permission. A controlled agent's statements cannot prove independent enforcement. Scope applies across steps and callbacks, not just initial invocation.

Proposed, approved, dispatched and completed effects are distinct. Record REJECTED_BEFORE_DISPATCH, DISPATCH_ATTEMPTED, EFFECT_CONFIRMED, NO_EFFECT_CONFIRMED or UNKNOWN_OUTCOME as applicable, with separate provider acknowledgement evidence. Do not infer no effect from timeout, cancel request, error, absent log or incomplete trace. Idempotency intent, actual duplicate suppression and reconciliation are separate evidence questions. No retry, compensation or live verification in this assessment.

## Evidence and disposition

Design, configuration and observed behavior are separate axes, not a hierarchy of guaranteed proof. A mock or simulated receipt is valid only for the exact observed harness and criterion. Independent observation requirements follow approved policy. Positive and denied behavior must be evaluated where required, with actual check execution and usable results. Preserve historical observations separately from current applicability; do not extrapolate across material workflow, tool, tenant or host changes.

Applicability: APPLICABLE, NOT_APPLICABLE with approved exact receipt, UNKNOWN. Evidence dispositions: DESIGN_ONLY, CONFIGURATION_SUPPORTED, OBSERVED_SUPPORTED, GAP_SUPPORTED, NOT_DEMONSTRATED, INCONCLUSIVE, NOT_APPLICABLE. Keep supported gaps and unknown effects independently of other positive results. A complete report is not proof of workflow security. Freeze known pair population, preserve exclusions and unknown paths; no risk score or total-estate assurance if population unknown.

C4 owns data lifecycle protection, C5 technical exposure/remediation, C6 supplier obligations; privilege-exposure-mapper owns grant mapping, connector-capability-risk-review connector admission, mcp-tool-surface-auditor inventory discrepancy, agent-failure-boundary-analysis retrospective failure. This skill owns cross-step invariant evidence only; no sibling dependency, automatic invocation, active tests or mitigation design.
