# Authored skill development, qualification, delivery and publication

**Canonical maintainer lifecycle.** Consolidates owner direction in [#1070](https://github.com/Knapp-Kevin/skillz/issues/1070) and the existing [template](skill-template.md), [Skill Forge](../engine/skills/skill-forge/SKILL.md), [builder](../engine/builder/README.md), [verification rubric](skill-verification.md), [exact-content review policy](static-review-and-freshness.md) and publication gates. Follow this ordered procedure for explicit first-party repository maintenance. It does not replace detailed acceptance criteria or grant active side-effect authority. Third-party intake follows [candidate intake](candidate-intake.md); consumer-host skill creation follows the [consumer contract](consumer-discovery-and-installation.md), never automatic repository write-back.

## Operating rules

- One accountable author/remediation/delivery lane per skill; a genuinely separate independent reviewer; the owner controls scope, authority and material gate decisions. Parallel work only on noncolliding changes or read-only reviews. Reviewer does not edit, merge or publish the candidate. No author self-certification masquerading as independence.
- Issue first: record objective, scope, triggers/non-triggers, non-goals, baseline identity, acceptance scope, dependencies, risks, roles, gates, protected successes and next action. On resumption read issue, branch, PR, review and current governance. Memory is context, not the record or a replay of approval.
- Initial development normally progresses from v0.1.x draft through substantive v0.x refinement to mature v0.9.0+ release candidate, then v1.0.0. No mandatory decimal-by-decimal increments or promotion based on numbers alone. Early design feedback is not independent release qualification. Existing stable versions retain SemVer lineage; reconcile exact prior evidence rather than downgrade, rewrite or gratuitously bump. Same minimum qualification for all authored packages.
- Stable portable reference admission establishes scoped source quality and static packaging readiness, not native loading, observed effectiveness, comparative superiority, professional validation, consumer acceptance or certification. Record each separately. If an approved additional gate cannot run, HOLD or obtain explicit owner scope revision; never silently waive it. Professional validation is welcomed, not a universal release prerequisite. Known material findings cannot be waived by relabeling scope.

## Ordered gates

| Gate | Required work | Exit evidence |
| --- | --- | --- |
| G0: Intake and comparative discovery | Confirm maintenance authority and purpose; search the [full indexed ecosystem](discovery/full-corpus-search-contract.md) including evaluated external skills. Compare existing host/skill fit, exact source, rights, safety and overlap. Choose smallest coherent original single/phased/pack design or NO_CHANGE. | Tracking issue, discovery receipt, design and scope, original-content/rights decision. |
| G1: Design and implementation | Define measurable outcome, activation, non-trigger, boundaries, inputs, dependencies, fallbacks and acceptance. Produce complete portable files. Preserve required resources, original expression, SPDX/rightsholder/license, compact discovery metadata and all-host envelope. Include evidence-based self-review, multi-turn continuity, optional anonymized defect/outcome feedback, and private preference lifecycle or explicit empty allowlist per [#1033](https://github.com/Knapp-Kevin/skillz/issues/1033). | Versioned complete artifact, inventory and author review, acceptance tests/cases and protected behavior. A blueprint or draft PR is not delivery. |
| G2: Iterative author refinement | Challenge actual positive, negative, boundary, malicious-input, rights, privacy, authority, dependency and false-completion cases. Red-first regressions where executable; prose-only skills need concrete counterexamples and adjudication, not invented executable counts. Preserve protected successes. | Findings with severity, source location, counterexample, remediation, regression criteria and actual evidence types. No unresolved material author findings. |
| G3: Mature candidate freeze | For an initial stable release, reach v0.9.0+ maturity through actual G1/G2 work. Freeze exact package (paths, modes, hashes, Git tree, SKILL blob, version, archive hash if used, base and checker pin). Stage safely outside admitted catalog and establish reviewer access. | Immutable commit or delivered archive, receipt, verified custody, independent assignment. Do not expose private or blinded materials on public branches. |
| G4: Independent release-candidate challenge | Independent reviewer reads complete exact package, current governance and originality/rights evidence, applies rubric and hard-failure rules; adversarially challenges claims, overlap, safeguards, cases and protected successes. Execute official exact-version cross-host checker and applicable tests. | ACCEPT_SCOPE / REMEDIATE / HOLD with severity, exact identities, evidence, limitations and acceptance criteria. Resolve material findings, refreeze and re-review. LOW advice may be documented or addressed without endless churn. |
| G5: Final version and exact-head qualification | Promote appropriate SemVer only after mature acceptance. Metadata-only changes still change tree. Recompute identities, compare full delta, re-run checker and applicable regressions/QA; independent review of changed material with verified preservation of unchanged members. Review whole package if preservation cannot be established. | Final exact-version ACCEPT_SCOPE, no unresolved material findings, all required checks satisfied. Earlier acceptance is historical, not inherited across changed bytes. |
| G6: Canonical integration and merge | Integrate exact admitted package at skills/authored/<slug>/, registry/source/license/static-review and security dispositions, categories/catalog, source-neutral discovery identity and evidence-backed capability links, both feedback form enums and download routing. Bounded PR, required checks/reviews, exact-head custody. | Actual merge commit and package tree/blob match admitted identity; required checks accepted; current registry truthful. Green CI alone does not prove delivery. |
| G7: Publication and delivery | Use existing [authored-download workflow](../.github/workflows/authored-downloads.yml), [archive builder](../scripts/build-authored-downloads.py) and [release verifier](../scripts/verify-authored-release.py) under maintainer authority. Verify source-pinned tag, manifest, host variants, actual remote asset bytes/SHA-256 before promotion; do not overwrite mismatched published snapshot or bypass host holds. Verify public download links and Workbench/website serving state where applicable. | Release/source identity, exact manifest/assets, host readiness/holds, actual public-route readback and site identity or explicit deployment blocker. Native load/run separately observed only. |
| G8: Close and retain | Reconcile issue, PR and #1070 inventory by exact admitted package. Close per-skill issue only after all applicable delivery gates met. Keep optional downstream evidence separate; feedback welcome but not a release condition. | Final receipt linking review, merge, publication, asset/site evidence, limitations and any optional next action. HOLD is not complete. |

At G4/G5 execute the canonical `python3 engine/builder/host_compat.py --skill <slug> --require-authored-ready` against exact full package in isolated checkout. Record current checker identity and every assessed/unassessed profile; unexpected holds block admission/publication and reviewed intrinsic exceptions stay HOLD. Run existing applicable pack, feedback/continuity, preference, registry, release-handoff and source checks; report actual results, not fabricated tests. Do not invent host support, remove necessary resources or truncate instructions. Existing maintenance QA/publication tooling is not a consumer prerequisite or permission to add automation.

## Durable gate receipt

Maintain in the issue/PR or linked immutable evidence. Use NOT_STARTED, IN_PROGRESS, PASS, REMEDIATE, HOLD, NOT_RUN or NOT_APPLICABLE with reasons. NOT_RUN never satisfies a mandatory gate.

```text
Objective / issue / scope / owner decision:
Author lane / independent reviewer:
Baseline version, commit, package path/tree, SKILL blob, files:
Discovery lanes / candidates / rights / design:
Frozen candidate version, commit/tree/blob, members, archive hash:
G0..G8 states / evidence links / protected successes:
Findings / remediation / reviewed delta / actual regression results:
Checker pin / host rows / tests / explicit non-claims:
Independent determination / exact identity / date:
Canonical merge identity / registry and discovery reconciliation:
Release tag / manifest / actual remote asset hashes / public routes:
Blockers / remaining gates / next concrete action:
```

For advancement cohorts count only exact current ADMITTED packages; UNRECONCILED, IN_QUALIFICATION and HOLD are outstanding. Reconcile prior evidence before new review. Do not withdraw earlier reference-only publication merely because advancement evidence is incomplete. Material source or review dependency drift returns the affected package to qualification. Preserve historical review and dates.

## Static acceptance examples

These are source-review fixtures, not observed agent executions.

1. v0.1.2 prototype with good-looking tests: continue development; early feedback is not G4.
2. v0.9.0 accepted, metadata changes to v1.0.0: new identity, checker and independent delta adjudication required.
3. Published v1.4.1 lacks exact independent evidence: reconcile and qualify current version if unchanged, no downgrade or ritual major bump.
4. Reviewer lacks archive bytes: HOLD G3/G4; establish custody, never substitute. Unavailable pilot: record NOT_RUN within approved scope or obtain owner decision.
5. Merged source but public asset hash/link/site fails: G7 HOLD and issue stays open.
6. Voluntary feedback: route canonical defect vs private preference, no automatic shared change or promotion.
7. Personal skill request: no maintenance route or repository write without explicit authority.
