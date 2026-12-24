# Skill Curation Policy

**Review currency:** [Static content review and changed-version lifecycle](static-review-and-freshness.md) is authoritative as of 2026-11-05. External scanners and observed host behavior are optional independent evidence, not universal preconditions to reviewing or publishing passive text. A scan is [required for outside packages that can run something](security-scanning.md#when-a-scan-is-required) before unchanged use.

`skillz` is a library and reference corpus, not a dump and not a popularity contest.

The repository deliberately separates **availability**, **provenance**, **individual characterization**, **semantic verification**, **package-security evidence**, **representative external behavioral/adversarial validation**, and **source context**. Those concepts must never collapse into one vague word such as "curated."

## The two external corpus layers

### Reference and discovery corpus

Pinned/tracked sources may be available for:

- discovery;
- comparison;
- component/pattern extraction;
- adaptation research;
- future individual curation.

Physical presence in `skills/sources/`, an official publisher, a source pin, stars, maintenance activity, or source-level vetting does **not** make every upstream skill trusted inventory.

An upstream skill with no individual exact-version record defaults to **reference/design evidence only**.

### Governed individual skill surface

A skill is part of the governed individual surface only when the available evidence establishes, as applicable:

1. exact provenance and canonical source path;
2. source snapshot/version identity;
3. license/attribution state;
4. dependency/package characterization, including required supporting components;
5. authority and portability characterization;
6. controlled metadata tags;
7. exact content fingerprint when establishable;
8. an individual structured semantic review with a decisive quality state;
9. truthful disclosure of any exact-version scanner evidence and all known material content/authority findings.

These requirements apply to existing and future governed user-facing skills. First-party authorship does not waive provenance; it changes what truthful provenance looks like.

Only current exact-package `verified` or `validated` records without unresolved material safety findings are eligible for unchanged third-party consideration. Scanner execution is [required for outside packages that can run something](security-scanning.md#when-a-scan-is-required) and optional otherwise. Licensing, dependencies, user/host authority and operational fit still decide suitability; consideration is never permission to execute.

This separation lets the repository remain broad without falsely asserting that hundreds of pinned upstream files have been individually proven.

## Separate curation questions

1. **Available/referenceable:** Can the repository or host find the skill/source?
2. **Provenance:** Where did it come from, under what terms, and what exact source version was inspected?
3. **Characterized:** What does it do, what assumptions does it carry, and what controlled tags describe it?
4. **Verified:** Did this exact identity pass the structured semantic gate?
5. **Content security:** Did a reviewer inspect the exact text and supporting files for dangerous instructions and unresolved risks? Record independent scanner evidence separately, if any.
6. **Validated:** Did an authorized external host actually exercise representative trigger, non-trigger, and adversarial scenarios, preserve observations, and resolve material failures? Static readings alone remain semantic verification.
7. **Source context:** What objective, dated evidence exists about source maintenance or visibility?

The normative exact-version quality rules are in [`skill-verification.md`](skill-verification.md). Package-security rules are in [`security-scanning.md`](security-scanning.md). Companion-field rules are in [`companion-metadata.md`](companion-metadata.md). New discovery intake is governed by [`candidate-intake.md`](candidate-intake.md). The living source/evaluation frontier is [`../CURATION_QUEUE.md`](../CURATION_QUEUE.md).

## Source and quality defaults

Source identity does not establish individual skill quality.

Material discrepancies between published assurances and implementation are recorded separately in the [claim-integrity caution index](../registry/security/claim-integrity-cautions.json). Retain capability discovery and lawful adaptation potential; surface claim versus reality and consumer impact, elevate review on source-confirmed material contradictions, and apply existing eligibility gates independently. See [claim-integrity policy](claim-integrity-cautions.md).

- missing provenance companion -> incomplete governed record; not companion-complete or statically complete;
- missing individual verification record -> reference/design evidence only;
- `unverified` -> design evidence only;
- legacy `trusted-baseline` -> design evidence only until individual structured review;
- `verified` -> semantic quality eligible for consideration, but exact current identity, licensing, known risks, authority and operational fit still govern; scanner status remains separately visible;
- `validated` -> verified exact material plus actual representative external behavioral/adversarial evidence; static scenario inspection alone is not behavioral validation, and package-security state remains separate;
- `stale`, `rejected`, `retired` -> excluded from normal unchanged selection.

A changed fingerprint invalidates the ability to rely silently on prior exact-version evidence until refreshed.

Source-level popularity/activity lives separately in `registry/source-signals.yaml`. It may help discovery or tie-breaking but can never promote an individual skill.

## Provenance companion

Every governed user-facing skill **must** have a provenance record under:

```text
registry/skills/<source-id>/<skill-name>.yaml
```

It records, when establishable:

- source repository/path/class;
- source snapshot and skill-specific revision/date;
- license and relationship;
- availability/local path;
- permission/authority tier;
- portability;
- dependencies/package state;
- import eligibility;
- rationale and review state.

Unknown facts are recorded as unknown or omitted. They are not reverse-engineered from optimism.

`upstream_last_updated_at` means the most recent upstream change to the relevant skill content, not general repository activity.

Missing provenance is a **blocking corpus-completeness defect**. Legacy presence, an existing score, catalog inclusion, or first-party status does not grandfather a skill past this requirement.

## Verification companion

Every governed user-facing skill must also have:

```text
registry/verification/<source-id>/<skill-name>.yaml
```

That record owns:

- canonical fingerprint or exact identity;
- quality state and basis;
- independent quality evidence and qualification disposition;
- controlled tags;
- explicit behavioral-validation state (`not-run` unless actually exercised externally) and exact-version evidence references;
- material review limitations.

If the canonical fingerprint changes, treat the prior assessment as operationally stale until the relevant semantic review is refreshed.

## Security evidence

Optional scanner evidence remains governed by [security scanning](security-scanning.md) and persisted under `registry/security/`. Never relabel `not-run`, `incomplete` or stale previous-tree results. A missing scanner is not a blanket passive content-review blocker; credible known unsafe findings still bar unchanged-use recommendations until resolved.

## Candidate admission standard

Newly discovered third-party candidates are evaluated issue-first under [`candidate-intake.md`](candidate-intake.md). The issue is the pre-admission evidence workspace; final repository companions are persisted only after a decisive admission result.

This does not weaken the metadata standard. It means:

- before admission, evidence lives on the candidate issue;
- after admission, the exact admitted identity must have finalized provenance and exact-version static review, with truthful separate scanner/behavior fields;
- rejected/reference-only candidates remain outside governed inventory unless the decision explicitly requires passive metadata for reference tracking.

## Component reuse and adaptation

A rejected, stale, unverified, or otherwise non-eligible skill may still expose a valuable **idea or mechanism**. That does not grant permission to copy it blindly.

Before materially carrying a component into a user-facing artifact, check:

1. provenance and applicable license/attribution obligations;
2. whether the component depends on omitted scripts, templates, references, services, or package context;
3. whether the original rejection/staleness reason affects the component;
4. authority, privacy, cost, and side-effect assumptions;
5. host/environment assumptions;
6. whether a clean independently expressed implementation is safer than copying source-specific text or ceremony.

Useful principles can inform a clean custom design. Material copied or adapted from third-party work must preserve applicable provenance and license obligations.

## Substrate boundary

Host-environment substrates are not skills. A substrate is machinery an environment provides as infrastructure — for example Continuum, the memory layer of the Zo computer environment, or any runtime supplying persistence, scheduling, or recall as a service. This repository never admits, implements, ports, or mirrors a substrate.

What is allowed:

- **Lessons may be derived.** A substrate's proven discipline (for example, a write–recall–guidance–evaluate–reinforce–decay cycle, or an evidence-gated trust model) may inform skill content under the same conditions as third-party mechanisms in [Component reuse and adaptation](#component-reuse-and-adaptation).
- **The derived skill must be substrate-agnostic.** It expresses a portable procedure that runs in any comparable agent environment: doc-only by default, with no references to substrate-private paths, IPC tokens, hosts, schemas, or infrastructure, and no assumption that the substrate itself is present.
- **Provenance states the boundary.** A first-party skill derived from substrate lessons records in its companion rationale both the derivation source and that the skill expresses the lesson, not the substrate.

Defining line: a skill teaches an agent a procedure; a substrate is machinery the environment provides. If removing the host environment would leave the artifact useless, it is a substrate integration, not a skill.

Current instance: the memory-continuity lane (issue #71) is closed with no admissible wild prior art. Any future first-party derivation there is a substrate-agnostic continuity procedure — never an implementation of Continuum.

## Physical availability

A source/skill may be:

- `pinned-reference`: retained as an intact exact-revision upstream source under `skills/sources/<source-id>/`;
- `imported`: deliberately copied into the first-party library with required obligations preserved;
- `external` / tracked: kept upstream and referenced through source/companion records;
- dynamic discovery: used to find candidates but not treated as governed inventory.

Do not copy a standalone `SKILL.md` when required references, scripts, assets, templates, hooks, or package context are missing. Supporting components are part of the skill package, not repository runtime simply because they happen to be executable.

## Licensing

The repository's root MIT license covers first-party `skillz` material only.

Third-party material retains upstream obligations. Preserve required copyright, attribution, NOTICE, and license terms. Follow [`third-party-provenance.md`](third-party-provenance.md) for copied/adapted relationships.

Unclear or incompatible terms keep material reference-only.

## Update rule

Upstream change is evidence, not an automatic upgrade.

When intentionally refreshing a reviewed skill:

1. inspect the skill-specific delta;
2. update source/provenance revision and dates when appropriate;
3. update canonical identity/fingerprint;
4. invalidate prior exact-version evidence when material content changed;
5. re-check dependencies, licensing, scope, authority, and portability;
6. repeat structured semantic verification when required;
7. re-review changed package content and relevant supporting files, retaining prior scanner evidence for its exact original tree; rerun the scanner where a scan is [required](security-scanning.md#when-a-scan-is-required), or if risk justifies it;
8. refresh static scenario/adversarial semantic inspection as needed, and repeat actual external behavioral/adversarial evaluation before carrying forward a previous `validated` claim;
9. update controlled tags when behavior changed;
10. preserve prior history through Git.

No registered source is auto-upgraded merely because a newer commit exists.

## Selection priority

Use this order:

**user fit -> exact-version quality and content safety -> operational authority/rights fit -> freshness -> provenance/source context -> optional scanner/behavior evidence**

For unchanged third-party reuse, `verified` and `validated` are the eligible current semantic quality states, subject to known-risk remediation, rights and permission boundaries. A scanner PASS is not a blanket prerequisite for static content review.

Popularity and official branding are discovery/provenance signals, not competence certificates.

## Ongoing evidence

[`../CURATION_QUEUE.md`](../CURATION_QUEUE.md) is the living public ledger for source denominators, completed review depth, reconciliation work, admitted-source evaluation, discovery candidates, and corpus-completeness defects. Keep it current when meaningful curation work lands.
