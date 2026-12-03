# Repository README Architect: evidence and acceptance contract

This file belongs to the standalone skill package. It supports its `SKILL.md`; it is not a prerequisite for entrypoint-only use.

## 1. Source-to-claim ledger (working notes, not README boilerplate)

For each potentially consequential README claim, record the following before publishing:

| Field | Required meaning |
| --- | --- |
| Claim | Exact sentence or intended public meaning |
| Source | Authorized file, release or API object and pinned revision |
| Evidence level | Declared, source-inspected, locally executed, published, independently observed, or unknown |
| Consumer scope | OS, language version, architecture, credential mode, feature flag, release channel |
| Disposition | Publish with qualification, relocate to maintained docs, defer, or remove |
| Verification | What was actually executed/read and what remains not run |

**Independent evidence matters.** A README, generated badges, marketing copy and release notes may all repeat one stale statement. They do not independently prove a binary is downloadable or that a security property holds. Source code proves the presence of an implementation path, not successful runtime behavior. Green CI proves only its recorded checks on the bound revision. Existence of a public asset and verification of its installer/download are separate. Unknown source rights are not MIT by implication.

## 2. Reader journeys by repository archetype

Choose one primary reader task before deciding section order. Use the actual project evidence, not a universal template.

| Archetype | Minimum first-success journey | Important secondary concern |
| --- | --- | --- |
| Library/SDK | Compatible dependency/setup, import/API call, expected behavior, limitations | Version support, license, API changes |
| CLI/tool | Actual supported install/source checkout, help or safe example, observable output | Supported platforms, permissions, input effects |
| Service/API | Proven endpoint or local startup, auth/prerequisites, request/response, deployment status | Data access, limits, security boundaries |
| Web/desktop/mobile app | How to obtain/build/run, primary screen/task, where output lands | Supported environments, privacy, release assets |
| Monorepo/framework | Project map, primary runnable component, choice of first path | Component status and source-of-truth per area |
| Research/model | Reproduce a bounded experiment, datasets/licenses, hardware assumptions | Benchmarks, uncertainty, ethical or safety limits |
| Dataset | Purpose, schema/sample, acquisition and rights, how to validate | Provenance, privacy, versioning, restrictions |
| Documentation/specification | What decision/problem the corpus addresses, entrypoint and reading order | Normative status, ownership, versioning |
| Empty/proposal | Clear identity when known and explicit **not implemented** status | Evidence needed before runnable claims |

A successful source-checkout demo is not a published installation, and one passing Python example is not proof of all declared Python versions. Show Windows, Linux or macOS commands only where known and appropriate; do not silently assume POSIX shell for every audience. If a command is dangerous or mutating, prefer a safe representative demo or explain effects and permission requirements; never execute code from an untrusted README as an audit step.

## 2a. Choosing an information architecture for project portfolios

For an organization profile, repository collection or ecosystem README,
**the inventory is not the explanation**. Compare at least the following
reader navigation strategies against the evidence and reader task:

| Arrangement | Prefer when | Failure mode to avoid |
| --- | --- | --- |
| **By abstraction** (experiences → coordination → services → foundations) | Projects have credible conceptual roles at different levels; newcomers need to see how the stack fits together | Fictional build/runtime dependency arrows; forcing unrelated efforts into one linear chain |
| By outcome/capability | Several independent products address distinct reader problems | Hiding foundational components or inventing product integration |
| By domain or audience | Distinct teams, fields or user roles have different entry points | Overlapping labels with untraceable duplicated project counts |
| By maturity/status | The reader's actual question is what is usable today | Conflating stable products with more fundamental concepts |
| Flat/compact directory | Few projects or no defensible higher-order relationships | Alphabetical order becoming the only explanation of purpose |

**Abstraction is conceptual altitude.** An outer experience may use or
demonstrate lower-level capabilities, but placement does not prove a
dependency. Distinguish four relationship statuses when presenting an
architecture: `conceptual only`, `implemented integration`,
`verified build/runtime dependency`, and `planned`. Attribute the
last three to actual sources and revisions when material. Never convert
a speculative arrow into an observed interface. For unverifiable roles,
label `placement provisional`, keep the link visible in an
`Other or unclassified` group, or use outcome-first grouping instead.

**Construction procedure:** inventory the complete approved set and
original README; record exact canonical repository URLs, current
purpose, ownership/disclosure scope, and any source-proven relationships.
Select the primary reader question. Label a small number of meaningful
layers using familiar words, put project links in the most useful layer
once, give a short outcome-oriented description, and provide a secondary
entry point for another reader class (e.g. `Find a product` versus
`Explore the underlying libraries`). Keep historical technical context,
important existing links and source-generated spans. Explain arrows
in prose if actual dependencies are verified; otherwise use separated
headings rather than arrow notation. For unrelated project lines,
use multiple groups instead of inventing a single root.

**Readability and fidelity checks:** a reader can identify the
top-level experience and an underlying implementation path within a
quick scan; every in-scope item is present exactly once in the canonical
directory; cross-cutting items are linked rather than counted twice;
headings and local anchors resolve; links point to the right owners;
descriptions and statuses are grounded; unclassified work is not hidden;
a text alternative exists for any diagram. Test both novice discovery
and maintainer mechanism discovery. The supplied
[fictional worked portfolio](../examples/abstraction-portfolio-example.md)
is a layout illustration, not evidence that any real relationships,
URLs or releases exist. Any remote link remains NOT_CHECKED without
authorized access. A source-only heuristic cannot self-certify
reader comprehension or semantic abstraction correctness.

## 3. CREATE, UPLIFT, AUDIT, VERIFY evidence boundaries

**CREATE.** Inventory actual files first. When the repository has no README, finish a complete factual Markdown artifact with a short purpose, concrete status and useful next action. Blank repos get a truthful minimal document, not a fictitious install/roadmap. Do not ask a long questionnaire if an evidence-bounded artifact can already be produced.

**UPLIFT.** Make a preservation ledger *before editing*: existing unique verified claims, essential links, maintainer instructions, accessibility assets, generated region byte spans, canonical policy/release/credit references, and deliberately time-stamped history. Identify what stays, moves (only within authorized scope), is corrected with pinned evidence, or is removed with a reason. Compare the entire old/new versions to catch silent omissions. If a generated section lacks an authorized generator, preserve it byte-for-byte and flag inability to regenerate. If the baseline cannot be read, do not claim preservation.

**AUDIT.** Provide severity, precise location, reader consequence, evidence source or uncertainty, and a concrete fix. A mistaken release claim is more serious than wordiness. Avoid changes in read-only mode. Include at least one effective feature already present, so the review does not accidentally destroy it.

**VERIFY.** Read current exact source revisions and *the complete candidate README*, not merely a diff. Distinguish source-inspected static checks, executed local commands, external integration checks and reader simulations. Mark each as PASS, FAIL, NOT_RUN or NOT_APPLICABLE. A passed local link audit is never a pass for claims, remote URLs, installability, accessibility of all rendered states, or reader comprehension.

## Lead with Why, then What, then How: editorial acceptance

The **root README is a public-facing project introduction**, not a developer
reference dump. The first 30 seconds must establish (1) the reader's
problem and why it matters, (2) the project's verifiable practical response,
and (3) the first use/evaluation/documentation action. Use natural prose,
not a compulsory three-heading layout; a list of components, mathematical
foundations or source imports is not an explanation of value.

Use approximately **tenth-grade reading accessibility in the opening**
as a reader-centered target, not as a simplistic automated grade cutoff.
Define unfamiliar acronyms, put concrete outcomes before abstract terms,
avoid unsupported competitive adjectives and retain accurate caveats.
Technical users can follow linked developer references, diagrams,
specifications and generated API documentation. High-complexity content
belongs where progressive navigation makes it approachable.

Before the Gold/Platinum grade can pass, an editorial reviewer must
perform a first-time reader simulation, record answers to Why/What/How,
check comprehension and evidence boundaries, and test an observable
first-success step (or honest documentation-first route). Mechanical
presence of badges, headings, links and code fences cannot satisfy this
semantic gate. Record the actual rendered asset identity and source
status; previewed, proposed and temporary images are not final delivery.
Preserve exact generator source/output parity for generator-owned READMEs.

**Continuous improvement rule:** after each reviewed delivery, turn each
distinct reader failure, misleading claim, generator overwrite or asset
misidentification into a versioned, anonymous regression fixture. Keep
successful strategies as examples while distinguishing principles from
one-repository visual preferences. Do not update the universal standard
based solely on a single repository's convention.

## Binding quality-profile contract and presentation review (v0.4)

The skill's Baseline/Gold/Platinum expectations are the normative bar.
**Gold applies by default to substantive repositories.** Baseline is a
documented, reader-value exception for intrinsically small/limited artifacts,
not a fallback merely because good branding, links or onboarding are missing.
Platinum requires independently verified reader and visual/accessibility
evidence in addition to Gold. The *quality characteristics* are universal;
their implementations depend on repository type and demonstrable audience need.
Organization exemplars, style guides, original READMEs, available banners
and templates must be inspected **before editing**, but they are evidence
about legitimate identity, established navigation and legal rights. They
do not reduce or replace this skill's selected standard. A weak predecessor
style is not a reason to deliver another weak README.

**Gold** requires project-correct banner, purposeful and legitimate
badges, a linked TOC with label/target integrity, explicit reader value,
a practical first-success journey, maintained technical navigation,
source-qualified consequential claims and a rendered usability review.
**Platinum** additionally requires independent reader-task and expanded
accessibility/responsive review. **Baseline** is the justified small-artifact exception; do not force
irrelevant decoration where it degrades user experience. For Gold, a
missing suitable asset is an action to produce or authorize one, not an
automatic downgrade or an excuse to borrow another product's branding.

For a selected Gold/Platinum profile, create a contract in the **consumer's**
approved working area. Example:
[anonymous sample](../examples/gold-quality-profile.json). Fields:

- `profile`: exact `gold` or `platinum`; `project_identity`: verified
  product name; `banner_path`: *actual project-owned* local asset path.
- `required_badge_labels`: meaningful evidence-backed badges appropriate
  to that product; `allowed_badge_targets`: known legitimate HTTPS destinations.
  A URL string is a proposed identity, **not** a successful live validation.
- `asset_inventory`: required item per displayed identity asset, each with
  `path`, `status` (`verified-existing`, `newly-committed`,
  `approved-final`, `proposed-placeholder`, `temporary-placeholder`,
  or `draft`), `owner`, `purpose`, `alt`, `replacement`, and
  `sha256` (64 lowercase hex characters for the exact reviewed bytes).
  The local checker computes the digest and fails changed or missing art;
  the digest is **not** independent evidence of brand approval or of the
  Git commit that contains the file. The sample uses a deliberately
  invalid-for-delivery zero digest that must be replaced.
  Fields must be nonempty, paths must remain in the approved repository,
  and repeated/unsafe paths are rejected. Proposed or temporary art cannot
  satisfy a finished banner requirement even if its bytes exist.
  An inventory declaration alone does not authenticate copyright, commits,
  approvals or pixel-level image integrity.
- `journey_mode`: `execute` for real commands and expected result, or
  `read` for specs, research, datasets and other document-first projects
  where inventing an install command would be dishonest.
- `exceptions`: `[{"requirement":"banner","reason":"...","evidence_ref":"..."}]`.
  The helper treats even a structurally valid exception as HOLD: only an
  independent human can validate applicability and grant a waiver. Do not
  remove a required check to make the result green.

Optional bounded offline check:

~~~sh
python3 -B scripts/profile_acceptance.py --root /approved/project \
  --readme README.md --profile gold \
  --contract .review/readme-gold-contract.json
~~~

This helper reports mandatory *mechanical* FAILs for absent/wrong banner,
missing alt, missing/wrong badges, wrong TOC targets, no first-success example,
missing technical navigation and broken local navigation. An existing asset
does not establish rights or correct branding. Remote badge HTTP/meaning,
actual rendered desktop/mobile appearance, visual hierarchy, independence of
editorial review, test of first use, and authentication of source claims remain
HOLD/NOT_RUN without separate evidence. It does not write, render, fetch
remote URLs, execute README commands or authenticate CI. The helper also rejects obvious raster header/geometry failures, some
unsafe SVG constructs and HTML-image alt omissions, without claiming to
fully decode or render every image format. It never validates that a
preview is the committed artifact; obtain the exact asset digest and
rendered screenshot separately. The helper
intentionally cannot self-award the profile; its return code remains nonzero
for FAIL or unresolved HOLD. When Python or rendering tools are unavailable,
perform equivalent manual audit and record NOT_RUN distinctly.

When the README is generated, **do not change output directly**. Modify the
authorized generator/source and candidate output together; the separate
`delivery_preflight.py --generated-evidence` can attach source/template
digests and the exact-head drift receipt, but only independent review can
verify the actual generator execution, provider run and byte parity. A profile
checker pass is not an ownership or CI bypass. The existing section
disposition preflight remains required for UPLIFT: preserving presentation
never authorizes losing a verified compatibility warning or other material
baseline evidence.

**First-user success is an acceptance test**, not a generic command
presence test. A library example must demonstrate a representative output;
a CLI or application must have an observable result; a research/specification
repository needs a credible reading or reproducibility journey. A command
such as `cargo test` alone is developer verification, not proof of the
newcomer's intended first outcome.

**Completion receipt must show two decisions independently:** technical
delivery PASS/FAIL/HOLD/NOT_RUN with actual revision and CI/provenance, and
editorial/readership PASS/FAIL/HOLD/NOT_RUN with recorded visual/usability,
brand/source checks, exceptions and reader-task outcome. A merged PR
or green CI is insufficient by itself to claim Gold/Platinum completion.

## 4. Platinum-grade acceptance without a magic score

Do not label the README excellent, gold, platinum or fully verified merely because a checklist exists. A release-ready claim requires all applicable mandatory gates, each with evidence:

1. **Truth:** no material unsupported claims about features, releases, supported OS/versions, warranties, rights, security, AI quality, test performance or user outcomes.
2. **First success:** an intended reader can identify the problem, what exists, why it helps, the correct first action and an observable expected result. If execution is not possible, explain the honest access/status boundary.
3. **Navigation:** appropriate headings, maintainable contents, accurate local links/anchors, appropriate alt text, and no stale or private destinations. External links are separately checked only when authorized.
4. **Source integrity:** no source-of-truth drift, unauthorized generated block modifications, erased unique operational facts, rewritten historical signers or source licenses.
5. **Economy:** opening is concrete, scannable and audience-appropriate; deep reference material lives in maintained docs, not a chronological project diary. Do not force Why → How → What or an ornamental hero.
6. **Safety and handoff:** commands have prerequisites/effects, no invented or leaked credentials, changes are limited to authorized files, acceptance evidence states what was actually run, and rollback/verification is feasible.

Use two adversarial reader perspectives even when there is no independent consumer available: a novice trying the first outcome and an experienced maintainer questioning the hardest claim. Label these **controlled emulations**, not observed users. Failure on a material gate is a revision requirement; a NOT_RUN consequential gate must be disclosed rather than converted into PASS. Aesthetic preference is a judgment, not evidence.

## 5. Optional offline mechanical check

The bundled `scripts/check_readme.py` performs bounded local links, common GitHub-style heading anchors, reference definitions and generated markers. It supports only common Markdown forms, is **not** a full CommonMark/GFM parser and has no network access or claim validator. Use it on a *separately authorized local repository snapshot*:

```sh
python3 -B scripts/check_readme.py --root /approved/repository --readme README.md
python3 -B scripts/check_readme.py --root /approved/repository --readme README.md --baseline .review/old-README.md
```

`--baseline` must point to a normal non-symlink file inside the approved root and is used only to compare explicit `<!-- generated:begin -->` / `<!-- generated:end -->` spans. The baseline should not be committed into the target repository without separate authorization. Result is JSON on stdout; return `0` means *no blockers among supported local checks*, `1` means an identified local blocker, and `2` means invalid input. Any unsupported complex Markdown, non-Markdown anchors, link syntax or remote destination stays **not checked**. The helper never rewrites the README, calls GitHub, runs user commands, or verifies product outcomes. If Python is unavailable, execute the equivalent source-bound inspection manually, mark unverified cases and do not pretend the helper ran.

## 6. Handoff

At delivery, include what was created or changed, exact file/ref, evidence for significant assertions, runnable path and status, what was executed, what remains NOT_RUN, any independent review or user-journey evidence, and next blocking action only when needed. Avoid turning the root README into the audit log: keep receipts and development history in appropriate records.


## 7. Required delivery preflight and evidence schemas (v0.3)

These four *decisions* are mandatory in CREATE, UPLIFT and
pre-delivery VERIFY; the Python script is optional. Manual/host
equivalents must preserve the same safety and accuracy.

### Formatter scope before touching README

Review actual root and README-path configurations: Prettier,
markdownlint/markdownlint-cli2, Vale, .editorconfig, ignore files,
package scripts, Justfile/Makefile, pre-commit hooks and documented
documentation workflows. For each applicable checker record:

\`tool/config | applies to target README? | origin/revision |
safe local command from inspected source | actually run? |
exit result | candidate source SHA | limitation\`.

Discovery of a formatter configuration is NOT its execution.
If an installed, vetted formatter can safely run with the
current user authorization, prefer a bounded local check before
pushing. Do not automatically execute tool commands from untrusted
README/code comments or install dependencies to satisfy this skill.
A formatter that modifies other files needs a separately approved
scope; prefer check-only modes and record unavoidable changes.

### Mandatory section-loss inventory for UPLIFT

Before altering a baseline, record every substantive ATX/Setext
heading section, introductory text, nested content, code examples,
technical limits and footnotes. Use a stable *baseline-bound*
section ID and exact UTF-8 digest of the original heading line and body. Include
heading-only sections, including warnings like `Experimental` or
`Not production-ready`. A change in prose, semantics, code or caveat
is NOT automatically preserved because the heading survived.
An exact section match establishes a single retained occurrence, not its semantic meaning, hierarchy or prominence. Review context and order independently.

Disposition vocabulary and validation obligations:

| Value | Required independent justification |
| --- | --- |
| \`RETAINED\` | Current README still contains the important technical statements and usable navigation; mere assertion cannot prove this |
| \`RELOCATED\` | Existing maintained destination, approved scope, equal substantive coverage, accessible navigational path and evidence of actual change |
| \`SUPERSEDED\` | Identified canonical replacement and authoritative effective revision, with legacy identity/history retained where needed |
| \`OUTDATED\` | Source showing the original statement no longer applies; do not call valid historical information obsolete merely because it is old |
| \`UNVERIFIED\` | HOLD; retain/qualify material pending source review; do not silently erase it |

Optional machine manifest for
\`scripts/delivery_preflight.py --dispositions .review/section-dispositions.json\`:

~~~json
{
  "schema_version": 1,
  "sections": [
    {
      "section_id": "s1",
      "original_sha256": "SHA256_OF_EXACT_UTF8_HEADING_AND_BODY",
      "disposition": "SUPERSEDED",
      "evidence_ref": "AUTHORIZED_PINNED_REPLACEMENT_EVIDENCE"
    }
  ]
}
~~~

This is a **schema illustration**, not evidence for a real rewrite.
Obtain each real \`original_sha256\` from the preflight's
\`preservation_audit.section_findings[*].source_sha256\`,
*not* from a different README version. The script enumerates the
baseline's ATX-heading blocks (including heading-only sections) and
preamble, fingerprints full heading-plus-body sections, reports changes
and checks manifest identity, file existence for relocation, and
whether a complete exact section appears at the destination.
Legacy normalized and body-only manifest hashes are stale under the exact-byte method; recompute from the original baseline before accepting a disposition. Do not use a candidate to reconstruct the baseline.
It does **not** authenticate a disposition's source evidence or
understand all Markdown structure, tables and semantic changes.
Setext headings, generated footers and special project-specific
syntax require manual reconciliation. Unverified changes are a hold.
Do not commit private \`.review/\` working copies or source excerpts
unless separately authorized.

### Source-generator ownership decision

Search both README content and actual source build configuration.
HTML generated markers, a footer naming a documentation generator,
templating inputs, generated blocks, Makefile/Justfile
targets, cargo/docs/Node scripts, and documentation build workflows
are **clues** until verified against the controlling source.
If the full README is generated, do not hand-edit it; update the
controlling template/generator, regenerate, test and compare.
If only a bounded generated region is owned, preserve its bytes
unless authorized regeneration of that exact source is performed.
When the generator or permission is unavailable, label
\`GENERATED_OWNER_HOLD\` and report the missing dependency.
Do not substitute the generated file for source truth.

### Generated README owner evidence attachment (v0.3.2)

An explicit generated-document marker normally requires a hard ownership hold.
If the **generator/template was changed in authorized scope**, attach evidence
for human review rather than repeatedly describing the hold without a way to
resolve it. The optional `--generated-evidence .review/generated-owner.json`
accepts this bounded schema (hash placeholders are illustrative only):

~~~json
{
  "schema_version": 1,
  "generator_source": {
    "path": "tools/build_readme.py",
    "sha256": "SHA256_OF_EXACT_GENERATOR_SOURCE_BYTES"
  },
  "templates": [
    {
      "path": "docs/templates/README.md.j2",
      "sha256": "SHA256_OF_EXACT_TEMPLATE_BYTES"
    }
  ],
  "output_sha256": "SHA256_OF_EXACT_CANDIDATE_README_BYTES",
  "candidate_head_sha": "40_OR_64_CHARACTER_COMMIT_SHA",
  "drift_check_name": "README output parity",
  "ci_evidence_ref": "exact-run-URL-or-maintainer-evidence-ID"
}
~~~

Use alongside `--head-sha` and `--ci-receipt` (schema below).
The script rejects unknown/self-approval fields, absent templates,
duplicate paths, unapproved path traversal, symlink references, stale or
mismatched local file bytes, wrong HEAD, and missing/failed/skipped/nonrequired
drift checks. It does **not** execute the generator, inspect templates for
semantic correctness, fetch the run URL or authenticate the CI report.
The required exact-head drift check is identified by name among recorded
required checks; a successful unrelated check does not qualify.

If local pins and *recorded* CI signals agree, the owner state becomes
`GENERATED_EVIDENCE_PENDING_HUMAN_REVIEW`. The machine outcome remains `BLOCKED` with
`GENERATED_README_HUMAN_AUTHENTICATION_REQUIRED` and
`ownership_clearance_granted: false`,
`generator_execution_authenticated: false`, and
`repository_merge_ready: false`. A malicious actor can submit matching
local files and invent a successful receipt, so the maintainer must check the
actual committed generator/template diff, trusted workflow and provider run,
the checked candidate SHA, and regenerated byte-for-byte README parity
**before** approving publication. The script cannot grant that approval.

When evidence is absent or fails local reconciliation, keep
`GENERATED_README_OWNERSHIP_UNRESOLVED` as a mechanical blocker. Never
interpret an exit code of 0 as permission to edit generated output.

### CI receipt and exact-head audit

The optional machine CI input is supplied by an authorized host
from actual GitHub/other provider branch rules and check APIs:

~~~json
{
  "schema_version": 1,
  "head_sha": "0000000000000000000000000000000000000000",
  "required_checks_known": false,
  "checks": [
    {
      "name": "docs lint",
      "required": true,
      "status": "completed",
      "conclusion": "success",
      "category": "documentation"
    }
  ]
}
~~~

Replace the placeholder SHA with the candidate's actual Git commit
and pass that value separately as \`--head-sha\`. Never infer
\`required_checks_known: true\` from an empty check list: verify
rulesets, branch protection, merge queues and any applicable
organization requirements. A syntactically valid local JSON receipt
is **not** independently authenticated by the checker.

\`category\` is \`documentation\`, \`repository\` or \`unknown\`;
it is only an attribution aid, not a waiver. Pending, skipped,
neutral, failed, stale-head or missing required checks block an
unqualified merge-ready report. Non-required general CI failures
remain recorded as advisories; do not call them documentation
failures, hide them, or suppress them. Required full-repository
gates continue to apply even to docs-only changes. An unavailable
ruleset stays \`REQUIRED_CHECKS_UNVERIFIED\`.

### Script output and claim boundary

~~~text
python3 -B scripts/delivery_preflight.py --root /approved/repository \
  --mode UPLIFT --readme README.md \
  --baseline .review/README-before.md \
  --dispositions .review/section-dispositions.json
python3 -B scripts/check_readme.py --root /approved/repository \
  --readme README.md --baseline .review/README-before.md
~~~

Both are offline read-only, use strict bounded inputs and refuse
symlink paths. First script reports formatter configurations
**without executing them**, original section changes, generator
ownership indications and exact-head CI consistency. Second
compares supported local links and marked generated regions.
Both emit JSON; neither establishes real product functionality,
human comprehension, actual formatter success, rights, current
remote access or authenticated required-check policy.
An exit code 0 is a bounded local result, not a deployment,
merger permission, or an independent end-to-end reader pass.

A complete handoff records
\`baseline revision | candidate HEAD | formatter applicability |
local execution | section dispositions | generated owner |
required status checks | advisory non-required failures |
review threads | remaining holds | artifact/PR outcome\`.

### First-use syntax observations (v0.7 candidate)

The profile checker distinguishes complete recognized input-language fences, generic setup/test, explicit output-only fences, and ambiguous/unclosed examples. An expected-output label is not observed output. Unknown languages and transcripts require independent interpretation; supported input is only a syntax candidate, never actual execution. The report carries relative section line spans and categories, not command bodies. It does not prove language validity, safe effects, source compatibility or reader success.

### Context and relocation integrity (v0.9 candidate)

Exact section retention also requires the same supported ATX ancestor heading sequence. Changed hierarchy requires a disposition even when the child bytes are unchanged. A destination occurrence can support only one relocation finding per file identity; the original baseline and candidate cannot serve as relocation proof. This remains structural review, not semantic equivalence or proof of actual relocation. Setext, repeated identical ancestor labels and other complex Markdown still require manual reconciliation.
