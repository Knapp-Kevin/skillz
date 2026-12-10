# Repository Health Assessment

**Understand whether a repository is healthy enough to maintain, change and deliver with confidence.**

Repository Health Assessment is a standalone, read-only AI agent skill for assessing authorized software repositories. It examines architecture, governance, delivery, security and maintainability using evidence-bound grades, explicit uncertainty and actionable findings. Unlike a checklist that equates green CI with health, it distinguishes observed results from missing evidence and shows how those gaps affect the grade.

The assessment procedure is independent of the optional deterministic Node.js helper. No third-party runtime dependencies are required by that helper.

**License:** [MIT](LICENSE) · **Rubric:** 0.9.0 · **Optional runtime:** Node.js 18+

## Contents

- [Getting started](#getting-started)
- [Run the synthetic example](#run-the-synthetic-example)
- [Understand the assessment](#understand-the-assessment)
- [Outputs and evidence boundaries](#outputs-and-evidence-boundaries)
- [Package structure](#package-structure)
- [Maintainer verification](#maintainer-verification)
- [Adversarial review](#adversarial-review)
- [Privacy and authority](#privacy-and-authority)
- [License and feedback](#license-and-feedback)

## Getting started

### Use the skill with your agent

Give your AI host the complete reviewed skill directory using its supported skill-loading mechanism. Read [SKILL.md](SKILL.md) and the [input contract](references/input.md); copying the entrypoint alone omits the optional calculation and report resources. A package being available does not prove that a particular host can load or execute it.

Start with a request such as:

> Assess this repository read-only using Repository Health Assessment. Bind the assessment to the authorized repository, exact revision, evidence scope and current provider observations. Report the grade, score bounds, coverage, major risks and prioritized corrective actions. Do not modify files, run CI, publish results or access unrelated repositories.

Provide authorized repository access or a bounded source snapshot. The agent should inspect evidence, identify limitations, classify every applicable control and report unknowns rather than guess. For a narrow CI, security or release question, use the relevant specialist instead of automatically requesting the entire assessment.

### What the first result should contain

The first useful result is a scope-bound assessment with a grade or justified ungraded state, evidence coverage, limitations and concrete remediation priorities. Review the underlying evidence before relying on the grade. Without Node.js, the agent can calculate using the explicit method in [SKILL.md](SKILL.md), disclosing manual verification.

## Run the synthetic example

From this skill's root directory, with Node.js 18+ and a trusted private working location, run the original built-in synthetic example. The commands below use a POSIX shell; use equivalent native commands on other supported hosts. They require no installation or repository credentials.

```sh
work=$(mktemp -d)
node scripts/example.js current > "$work/current.json"
node scripts/example.js history > "$work/history.json"
node scripts/cli.js "$work/current.json" "$work/report" "$work/history.json"
node scripts/cli.js --verify "$work/report"
```

**Expected result:** the fictional example has an overall C grade, determinate within the supplied evidence, approximately 97.7% coverage, one evidenced resolution and one current critical finding. Verification prints `Bundle digests verified`. Open `report.html` or `report.txt` in the new output directory. The manifest holds the evidence and scores. This is a synthetic expected result, not a claim of execution on your host. The output directory must not already exist; keep all working data private.

For your own authorized, validated ledger, use `node scripts/cli.js snapshot.json NEW-output-dir [history.json]`. See the [input contract](references/input.md) for the required schema. The helper calculates supplied evidence; it does not fetch a repository or authenticate observations.

## Understand the assessment

The rubric has 60 controls across twelve domains:

| Domain | What it examines |
| --- | --- |
| Architecture | Contracts, boundaries, decisions, modularity and compatibility |
| Governance | Authority, enforcement, reviews, work intake and audit |
| Hygiene | Inventory, duplication, ancestry, work-in-progress and generated content |
| Implementation | Correctness, maintainability, errors, portability and integrity |
| Verification | Coverage, identity, adversarial checks, repeatability and evidence |
| Security | Access, secrets, vulnerabilities, supply chain and incident readiness |
| CI/CD | Qualification, change routing, reliability, efficiency and delivery safeguards |
| Release | Source and artifact identity, publication, first use and rollback |
| Documentation | Accuracy, onboarding, architecture, operations and freshness |
| Dependencies | Inventory, rights, risk, updates and reproducibility |
| Operations | Observability, recovery, capacity, incidents and outcomes |
| Coordination | Ownership, reviews, handoff, decisions and contributor outcomes |

Each control is PASS, PARTIAL, FAIL, UNKNOWN or justified NA. Unknowns expand the score interval instead of being treated as a pass. Critical deficiencies constrain grade ceilings. A determinate grade reflects the applicable rubric and evidence bounds, not universal certification. The thresholds and weights are experimental policy assumptions, not empirically calibrated universal standards.

Compare historical snapshots only when scope, rubric, profile and revision evidence support comparison. Changes in coverage are not automatically changes in health.

## Outputs and evidence boundaries

| Output | Purpose |
| --- | --- |
| `report.txt` | Readable grade matrix, findings, evidence and timeline |
| `report.html` | Static accessible report from the same manifest |
| `manifest.json` | Machine-readable scoring and evidence record, including supplied history |
| `COMPLETE` | Completion marker with SHA-256 member digests |

Run the verification command before consuming a bundle. A digest match detects bundle inconsistency, not forged source evidence or authority. Missing or interrupted bundles are unusable. PDF is an optional host operation: print the HTML only when supported and verify the actual pagination, links, legibility and grade agreement. The Node helper does not itself generate PDFs.

## Package structure

```text
repository-health-assessment/
├── README.md
├── SKILL.md
├── LICENSE
├── package.json
├── cli.js
├── example.js
├── tests.js
├── references/
│   └── input.md
└── scripts/
    ├── cli.js
    ├── core.js
    ├── report.js
    ├── bundle.js
    ├── io.js
    ├── example.js
    └── tests.js
```

- [SKILL.md](SKILL.md) is the canonical agent procedure.
- [references/input.md](references/input.md) defines the ledger and compatibility contract.
- [scripts/core.js](scripts/core.js) owns the rubric and calculation; [scripts/report.js](scripts/report.js) renders HTML.
- [scripts/cli.js](scripts/cli.js), [scripts/bundle.js](scripts/bundle.js) and [scripts/io.js](scripts/io.js) provide the optional local CLI, output verification and file handling.
- [scripts/example.js](scripts/example.js) supplies original fictional ledgers; [scripts/tests.js](scripts/tests.js) contains the author regressions.

## Maintainer verification

From the package root:

```sh
npm test
```

Or run `node scripts/tests.js` directly. No npm dependency installation is necessary. Run the synthetic example and bundle verification as a separate first-use check. Test success proves only the exercised assertions; native host discovery, independent acceptance and release provenance remain separate.

**Layout migration:** the root-level `node cli.js`, `node example.js` and `node tests.js` commands remain compatible forwarding entrypoints. Prefer the `scripts/` paths above for new usage. `npm test` remains the regression entrypoint. The rubric identity remains 0.9.0.

## Adversarial review

Before delivering a report, the agent challenges its own findings, seeks counterevidence, rechecks grades and applicability, and corrects supported mistakes. It records unresolved objections rather than hiding uncertainty. For consequential decisions, it recommends a genuinely separate authorized review of the exact assessment and evidence. Author-side challenge is not independent acceptance; unavailable review is explicitly marked NOT_RUN. Private evidence is not shared or sent to a reviewer without authorization.

## Privacy and authority

Use only approved read-only sources and trusted local output locations. Do not publish consumer grades, report contents, private evidence, repository identities or credentials as examples or feedback. The skill does not authorize remediation, installation, CI, background monitoring, external disclosure or persistent writes. The optional helper rejects unsafe inputs and refuses to overwrite an output directory, but cannot establish permission or guarantee hostile-filesystem safety.

## License and feedback

Original authored content is distributed under the [MIT License](LICENSE). Optional categorical feedback may be submitted through the [defect form](https://github.com/Knapp-Kevin/skillz/issues/new?template=agent-skill-feedback.yml) or [outcome form](https://github.com/Knapp-Kevin/skillz/issues/new?template=agent-skill-outcome.yml) only with separate explicit posting approval. Do not include private engagement details; the posting account is visible.
