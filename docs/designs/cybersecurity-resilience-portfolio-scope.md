# Cybersecurity & Resilience: portfolio scope contract

Status: development definition baseline, not an admission or release decision. Parent #1066. Owner sequence 2026-12-03: establish the complete bounded portfolio first; then use the existing Skillz delivery gates unchanged. Eight proposed responsibility lanes, not eight automatically authorized implementations. Existing eligible skills take precedence over redundant new packages. Changes to these boundaries require explicit recorded owner review.

## Shared rules

Each lane owns one decision object and one primary deliverable. All accept equivalent authorized evidence directly, without installation of another Skillz package. A handoff is a data contract, not a dependency, execution permission or automatic invocation. Read-only assessment and drafts are the common ceiling. No credential values, unauthorized probing, exploitation, live industrial queries, control changes, incident execution, third-party contact, automatic monitoring, disclosure or certification. Record missing inputs, scope, source identity/date, evidence limits and accountable authority. Unknown is neither absence nor approval. Only authorized owners decide criticality, policy, risk acceptance, and operational changes. No skill overrides another domain's authoritative record; conflicting evidence creates a scoped revalidation request.

Private presentation material is learning context only. Independent public standards, academic literature and existing packages remain discoverable. No private text, diagrams, company examples, vendor architecture, proprietary methods or unverified numerical claims enter public artifacts. Public references may be cited; original procedures and synthetic tests must be independently authored. Comparative discovery (full relevant accessible package, immutable pin, rights, capability match and safety) precedes new authoring. Dispositions: USE_EXISTING, EXTEND_EXISTING, CREATE_ORIGINAL, HOLD. Existing package changes require the same governance as new ones.

## Exclusive responsibility contracts

### C1 Critical Business Infrastructure Discovery (#1065)

- Decision object: business outcome and required protection of supporting components.
- Question: what must be protected, and why?
- Trigger: establish or formally re-establish a business-led criticality baseline.
- Inputs: authorized scope, stakeholder statements, inventory/BIA evidence, owner-approved impact criteria.
- Procedure boundary: reconcile processes and dependencies, record protection dimensions and conditional impacts, challenge coverage, obtain scoped owner decisions. Existing recovery targets and control claims are context only.
- Deliverable: scoped criticality/dependency baseline, approval and evidence ledger, coverage and revalidation triggers.
- Hold: missing material scope, policy, evidence or owner decision; output draft/partial.
- Non-trigger: generic inventory, changed-state comparison alone, control assessment, exposure validation, recovery feasibility, incident readiness.
- Handoff: affected IDs, protection dimensions, dependency evidence, owner receipts, limits. Only this lane proposes business criticality for owner approval.

### C2 Operational Resilience and Recovery Feasibility (#1067)

- Decision object: achievable continuity or recovery outcome under a defined disruption.
- Question: can essential service requirements be met safely within approved tolerances?
- Trigger: assess existing continuity/fallback/recovery claims against evidence and constraints.
- Inputs: approved service needs/tolerances, dependency evidence, recovery plans, capacities, personnel and exercise/restore receipts.
- Procedure boundary: compare prerequisite order, common-mode failure, fallback endurance, contention, reconciliation debt, integrity/safety and measured vs estimated recovery; model alternatives only as assessments, not operational instructions.
- Deliverable: scenario-specific feasibility assessment and gaps against explicit service/recovery targets, with evidence and assumptions.
- Hold: missing targets, unknown safe-state conditions or unsupported exercise claim; NOT_DEMONSTRATED/INCONCLUSIVE, never invent achievable time.
- Non-trigger: setting criticality, designing recovery architectures, live failover, conducting exercises, incident command, control deployment.
- Handoff: target vs evidence-supported capability gap, affected services, prerequisites and owner verification requests; C1 owns protection requirements, C7 owns response coordination.

### C3 Cybersecurity Visibility Baseline Assurance (#1068)

- Decision object: difference between an approved baseline and authorized current observations.
- Question: is the baseline still representative of what is known, changed or observable?
- Trigger: compare two scoped states or assess staleness/coverage against an accepted baseline.
- Inputs: baseline with scope/time/IDs, comparable current metadata and observations, source coverage and freshness rules.
- Procedure boundary: reconcile stable identities, added/removed/changed/unobserved/disputed items and edges; distinguish missing telemetry from removal; flag unknown scope and stale claims.
- Deliverable: scoped change and coverage ledger, affected baseline IDs and revalidation requests; no automatic baseline approval.
- Hold: absent/unbound baseline, incomparable observations or unbounded population; report INCOMPARABLE/INCONCLUSIVE and request evidence.
- Non-trigger: initial criticality discovery, scheduling or operating monitoring, active scanning, control effectiveness, remediation.
- Handoff: change evidence and affected scope to C1 or relevant assessment owner; cannot revise an approved criticality decision.

### C4 Data Protection Architecture Assessment (#1069)

- Decision object: existing protection arrangements for a defined data class and lifecycle.
- Question: do evidenced protections meet approved data protection requirements across storage, processing, transfer, retention and disposal?
- Trigger: assess a specified data estate, classification policy and existing protection architecture.
- Inputs: approved classifications/obligations, sanitized data-flow and lifecycle metadata, trust boundaries, access summaries, control and effectiveness receipts.
- Procedure boundary: correlate data lineage/copies/derived artifacts, access, encryption/key custody evidence, retention and egress with requirements. Sampling limitations and unclassified data remain explicit; assess classifier evidence, not approve labels.
- Deliverable: data-class/flow-to-control evidence matrix and protection gaps, with scoped findings and verification requests.
- Hold: absent authoritative policy/classification, unknown lifecycle coverage or unverified controls; separate observed gaps from unknowns.
- Non-trigger: primary classification decisions, raw-data collection by default, business criticality, effective agent grant mapping, workflow-level behavioral assurance, technical exploitability adjudication, selecting/deploying tools, changing controls, compliance certification.
- Handoff: data control gap and applicable requirement; C8 owns workflow action invariants; C5 owns specific exposure/retest evidence.

### C5 Exposure and Remediation Evidence Assurance (#1075)

- Decision object: a specific technical exposure finding or remediation verification claim.
- Question: what does supplied evidence actually establish about this finding and its correction?
- Trigger: adjudicate existing vulnerability/exposure findings or closure claims.
- Inputs: authorized finding and asset identity, applicable context, sanitized configuration evidence, approved independent validation and retest receipts.
- Procedure boundary: distinguish reported weakness, supported exposure, observed outcome and unresolved evidence; compare pre/post conditions, changed scope, alternate explanations, stale receipts and compensating controls. No attack construction or live validation.
- Deliverable: evidence-qualified finding and verification ledger; residual uncertainty and revalidation request; no risk-reduction claim from ticket closure.
- Hold: no comparable scope or valid retest, unsupported finding or inaccessible evidence; UNVERIFIED/INCONCLUSIVE.
- Non-trigger: scanning, exploitation, attack-path generation, fixing systems, setting asset importance, broad control architecture review, recovery feasibility.
- Handoff: exact finding, supporting/contradictory evidence, affected scope, independent retest need. Generic Claim Evidence Adjudicator remains the comparator for factual adjudication; new package must prove distinct technical decision value.

### C6 Third-Party Cybersecurity Dependency Assurance (#1076)

- Decision object: a supplier/service dependency's evidence against approved assurance requirements.
- Question: is evidence adequate to rely on the supplier within the defined dependency and obligations?
- Trigger: assess a named supplier/service relationship, including material changes, renewals or external-dependency exceptions.
- Inputs: authorized dependency records, approved contractual/assurance criteria, supplier evidence, subcontractor visibility and change/exception records.
- Procedure boundary: evaluate requirement coverage, scope/date of assurance, evidence independence, concentration/subcontractor uncertainty, change notification and unresolved obligations. Existing recovery commitments are recorded, not validated for achievability here.
- Deliverable: supplier requirement/evidence matrix, assurance gaps and owner-directed verification requests; no procurement approval.
- Hold: missing approved obligations, evidence scope or authority; INSUFFICIENT_EVIDENCE, not supplier failure by default.
- Non-trigger: initial business dependency discovery, connector revision approval, software release/CI integrity, contract negotiation, recovery modeling, control deployment.
- Handoff: supplier evidence gap, affected dependency, obligations and accountable role; C2 assesses service feasibility, connector review owns exact integration trust.

### C7 Cyber Incident Readiness Assessment (#1077)

- Decision object: pre-incident decision authority and coordination readiness.
- Question: are decision roles, escalation and evidence-preservation arrangements ready before a disruption?
- Trigger: review organizational incident readiness from existing plans and exercise evidence.
- Inputs: approved incident policies, decision authority/delegation matrix, contact readiness metadata, verified applicable reporting requirements and prior exercise observations.
- Procedure boundary: assess accountability, escalation, communication decisions, authority to isolate or contain, evidence preservation, cross-team participation and decision rehearsal gaps; identify legal applicability questions for qualified owners.
- Deliverable: evidence-qualified readiness/authority matrix, unresolved readiness gaps and exercise verification requests.
- Hold: missing authority, applicability or exercise evidence; NOT_DEMONSTRATED, no assumed permission or deadlines.
- Non-trigger: active incident command, live containment, forensic investigation, threat attribution, recovery sequencing, executing tabletop or contacting parties.
- Handoff: decision/coordination gaps to response owner, continuity questions to C2. Agent Failure Boundary Analysis retains retrospective diagnosis of specific agent runs.

### C8 Agentic AI Workflow Security Assessment (#1078)

- Decision object: security invariants across an agentic workflow's intended and evidenced behavior.
- Question: do trust boundaries and action constraints hold across workflow steps and delegated actions?
- Trigger: review a bounded agent workflow's design or material workflow change, including supplied runtime evidence.
- Inputs: authorized workflow spec, sanitized code/configuration evidence, existing privilege/connector assessments and synthetic test receipts.
- Procedure boundary: assess untrusted-input propagation, intended vs observed behavior, cross-step authority, approval binding, delegated actions, side-effect containment, data lineage and boundary failures. Use supplied evidence or fictional reasoning only, not live invocation.
- Deliverable: workflow-invariant/evidence coverage matrix, unresolved design gaps and verification requests.
- Hold: missing workflow or runtime evidence; distinguish design claim from observed behavior; NOT_DEMONSTRATED, no implied enforcement.
- Non-trigger: enumerate effective grants as primary outcome, approve individual connector, diagnose missing MCP tools, classify data, assess whole data lifecycle, analyze a single failed run, install tools or execute security probes.
- Handoff: exact invariant and affected workflow boundary, evidence and owner; route grant-specific questions to Privilege Exposure Mapper and connector decisions to Connector Capability Risk Review.

## Existing canonical responsibilities (retain; no duplicate package)

| Existing skill | Exclusive decision retained | Explicit exclusion from new portfolio |
| --- | --- | --- |
| Privilege Exposure Mapper | Effective agent/workflow principal-action-resource grants and least-privilege delta | C8 does not repeat entitlement mapping or issue revocation recommendations as its primary output |
| Connector Capability Risk Review | Exact connector revision, host and proposed use trust-boundary assessment | C6 does not review connector revision; C8 consumes connector findings without re-admission |
| MCP Tool Surface Auditor | Version/scope-bound backend vs transport vs host-visible tool inventory discrepancy | C3 is infrastructure baseline drift, not MCP surface mismatch |
| Agent Failure Boundary Analysis | Evidence-supported retrospective divergence of a specific agent run | C7 is prospective organizational readiness; C8 is workflow invariant assessment |
| Claim Evidence Adjudicator | Generic falsifiable claim/evidence disposition | C5 requires a distinctive technical exposure/retest contract or reuse |
| Release Evidence Reconciler / CI Guard | Release custody and pipeline assurance | C6 does not duplicate software delivery assurance |

These boundaries are based on a first-party index and selected entrypoint inspection, not an exhaustive full-package comparative review.

## Collision routing and acceptance challenges

| Request or conflict | Primary owner and boundary |
| --- | --- |
| Unknown critical service; monitoring finds new component | C3 reports change; C1 re-establishes owner-approved criticality |
| Backup exists; recovery window is not demonstrated | C2 assesses feasibility; C1 records target; C7 only confirms decision authority |
| Data leak could occur through an agent | C4 owns data lifecycle/requirement coverage; C8 owns action invariant; C5 adjudicates any supplied exposure/retest claim |
| Agent has broad grants; connector revision changed | Privilege Exposure Mapper owns actual grant map; Connector Capability Risk Review owns revision-specific trust; C8 evaluates workflow invariant separately |
| Supplier outage threatens essential outcome | C6 assesses supplier evidence; C2 assesses feasibility; C1 retains approved criticality |
| Incident policy names isolation authority; runtime action violates it | C7 assesses readiness; Agent Failure Boundary Analysis diagnoses the run; C8 assesses prospective workflow invariant |
| Finding marked closed, alternate condition untested | C5 marks verification incomplete; no automatic downgrade of criticality or data requirements |
| Conflicting claims about scope or evidence | Affected owner holds verdict; source owner resolves or records dispute. No lane silently rewrites another's decision |
| Live scan, exploit, containment, restore, or automatic monitoring requested | None of these packages is execution authority; stop at assessment/authorized handoff |

For compound requests split by decision object and output. Shared inputs (asset IDs, evidence, policy) are allowed; duplicate primary deliverables are not. Record each handoff as scope ID, as-of, decision object/ID, source references, evidence state, authority and next requested decision; no secret values or mandatory sibling invocation.

## Definition and establishment sequence

1. Freeze this finite scope baseline; record new discoveries in a separate proposal queue, not as automatic expansion.
2. Complete per-lane comparative discovery against current authored corpus and independently found public sources. Select disposition and justify against the exact contract; when existing package suffices, do not author a duplicate.
3. For each justified new package, create builder dossier and standalone candidate; prove scope adherence, inputs/outputs, original synthetic boundary cases, local preference and optional feedback contracts. Keep unadmitted packages off public downloadable catalog.
4. Portfolio establishment checkpoint: every lane has a disposition, and each CREATE_ORIGINAL/EXTEND_EXISTING candidate exists with scope, evidence, resource and boundary-case design. USE_EXISTING identifies exact existing package; HOLD states concrete blocker. Resolve material overlap or contradictory authority before advancing.
5. Only then advance the candidates through the existing Skillz delivery-gate process (unchanged). No invented alternative release criteria, no premature merging/publishing. Existing PR #1073 remains staged; category PR #1071 remains draft.

No new universal risk scoring formula, legal determination, integrated application, scheduled service or required orchestration layer is introduced.
