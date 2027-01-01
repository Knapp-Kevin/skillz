![Skillz banner with illustrations of AI, code, research, analytics, and security](docs/assets/skillz-original-banner.png)

# Skillz

[![Authored downloads](https://github.com/Knapp-Kevin/skillz/actions/workflows/authored-downloads.yml/badge.svg?branch=main)](https://github.com/Knapp-Kevin/skillz/actions/workflows/authored-downloads.yml)
[![License](https://img.shields.io/badge/authored-MIT-blue)](https://github.com/Knapp-Kevin/skillz/blob/main/LICENSE)
[![Downloads](https://img.shields.io/badge/complete%20skill%20ZIPs-releases-blue)](https://github.com/Knapp-Kevin/skillz/releases/latest)

**A map and compass for agentic skill discovery.** Finding the right AI skill is difficult when instructions, quality claims and source packages are scattered across many repositories. Skillz helps people and agents find useful skills, compare evidence and choose a method that fits the task. Our authored skills are part of that ecosystem, not its destination. Authorship is not a quality advantage.

**One index. One evaluation standard.** Start with [`registry/skills.csv`](registry/skills.csv). It brings authored and external skill records together with their source, capability, quality evidence, compatibility, licensing and qualification. The Skillz engine guides discovery, evaluation, maintenance and delivery. A listing is not proof of safety, reuse rights or successful execution.

> **AI agents: start here.** Read [AGENT_START_HERE.md](AGENT_START_HERE.md) and [AGENTS.md](AGENTS.md), then search [the canonical CSV](registry/skills.csv) with a CSV-aware reader. Follow the [search contract](docs/discovery/full-corpus-search-contract.md) for evidence gaps and the [consumer contract](docs/consumer-discovery-and-installation.md) for exact-host use. Use the authored ZIP catalog only after an authored package is selected. Do not install, access unrelated data or modify this repository without authority. Claude Code imports the same contract through [CLAUDE.md](CLAUDE.md).

[Canonical skill index](registry/skills.csv) · [Search guidance](docs/discovery/full-corpus-search-contract.md) · [Authored downloads](skills/authored/README.md) · [Installation by host](docs/getting-started-with-skills.md) · [Skillz Workbench](https://knapp-kevin.github.io/skillz/) (legacy view pending alignment)

## Quick start

### Discover and compare skills first

1. Open or download [the canonical skill index](registry/skills.csv). In a local checkout, use a spreadsheet or CSV-aware reader; the full file is too large to paste into a model's context. No installer is needed for discovery.
2. Filter names, descriptions and capability fields for your task. Compare the relevant quality evidence, model and host compatibility, licensing, availability and qualification. Use supporting evidence only where necessary; blanks and unknowns are not approval.
3. Inspect the best exact-source packages and their evidence. Choose an eligible method, request further qualification, or report that no suitable option has been established. Do not execute a package merely because it is listed.

**First useful discovery result:** Search the `name` column for `User Collaboration Profile Composer`. The current indexed authored candidate identifies version `1.0.0`, its package path, fingerprints and `reference-only` eligibility. A correct search returns that candidate without treating it as approved for installation. Historical evidence rows may also match. This is a read-only catalog example, not a host behavior test. See the [canonical methodology](docs/canonical-skill-index.md) for field meanings.

### Follow the selected skill's source and installation route

An eligible external skill is a successful discovery outcome, as is a sufficient existing host capability or a decision to make no change. For an external selection, follow the [source-neutral consumer contract](docs/consumer-discovery-and-installation.md) to its original publisher, exact package, applicable license, review evidence and host-specific instructions. No first-party download is necessary.

For a selected authored skill only:

1. If the selected, qualified package is first-party authored, open the [authored skill catalog](skills/authored/README.md) and identify your exact host. The individual **ZIP** links are canonical source archives. For an external selection resolve its exact upstream package, license and evidence via the [consumer contract](docs/consumer-discovery-and-installation.md); do not expect it in authored releases.
2. Open the [download manifest](https://github.com/Knapp-Kevin/skillz/releases/latest/download/authored-download-manifest.json). Select the host's `PACKAGE_READY` asset and download it from that same source-pinned release, following the [download and checksum guide](docs/getting-started-with-skills.md#download-your-skill). Verify its SHA-256 and inspect the complete package, license, instructions and supporting files. If the host is held, stop at the documented fallback; do not substitute a different archive.
3. Follow the [manual installation instructions for your exact AI environment](docs/getting-started-with-skills.md#manual-installation-steps-by-environment). Claude Apps may need a `-claude.zip` variant; Gemini Apps and Microsoft use separate root-level archives. Third-party references are not bundled.
4. Confirm that the skill is available in your AI. Try a small task using fictional or public data and check the actual result. If it cannot run safely, stop at a portable handoff.

**First useful result (authored installation example only):** If your comparison selects [Effort Allocation Navigator](https://github.com/Knapp-Kevin/skillz/releases/latest/download/effort-allocation-navigator.zip), download the qualified asset using the steps above. After following the host guide, ask the agent to prioritize three fictional tasks: fix a broken build, update a FAQ, and reorganize a folder. Expect one justified next action and a viable alternative, without invented dependencies or unauthorized writes. This is a trial prompt, not a claim of tested behavior in your host.

### Let your AI help you

Share this repository URL with your agent and ask it to identify useful skills for your recurring work. The [agent entrypoint](AGENT_START_HERE.md) directs it to assess relevant available context, compare capabilities, and deliver a short value brief before any installation. If you already know the skill, ask it to inspect the complete package and prepare an authorized installation or manual upload handoff. The [consumer lifecycle](docs/consumer-discovery-and-installation.md) explains the decision and verification steps.

## Contents

- [Quick start](#quick-start)
- [Find what you need](#find-what-you-need)
- [Explore methods across the ecosystem](#explore-methods-across-the-ecosystem)
- [From discovery to authorized use](#from-discovery-to-authorized-use)
- [Evidence and quality](#evidence-and-quality)
- [Recorded library snapshot](#recorded-library-snapshot)
- [Contributing and maintaining](#contributing-and-maintaining)

## Find what you need

| Your goal | Start here | What you get |
| --- | --- | --- |
| Solve a particular task | [Capability quickstart](docs/capability-quickstart.md) | Plain-language task examples and relevant skill routes |
| Explore unfamiliar possibilities | [Canonical skill index](registry/skills.csv) | Filter by capability and evidence |
| Search beyond the mapped examples | [Full-corpus discovery contract](docs/discovery/full-corpus-search-contract.md) | A source-neutral search across reviewed identities and wider pinned leads |
| Find a known, reviewed skill | [Canonical skill index](registry/skills.csv) | Exact identity, evidence and eligibility |
| Build one custom skill for a task (when existing methods do not fit) | [Single-skill build workflow](engine/skills/skill-bootstrap/SKILL.md#single_skill_build-one-outcome-one-complete-package) | Compare relevant corpus methods, create a complete portable artifact, challenge it and report its evidence and installation state |
| Use a selected first-party skill | [Authored skill packages](skills/authored/README.md) | Individual complete skill ZIPs, source and manual install guidance |
| Work as an AI agent | [Agent start](AGENT_START_HERE.md) · [Host guidance](AGENTS.md) · [Claude guidance](CLAUDE.md) | Discover, evaluate and act only within the user's approved scope |

Browse the [canonical skill index](registry/skills.csv) across all sources. Legacy navigation maps are supporting evidence, not competing catalogs. A missing match does not prove no skill exists.

## Explore methods across the ecosystem

Start with the user's need, not a featured publisher. The [capability quickstart](docs/capability-quickstart.md) provides illustrative routes; [curated reference methods](docs/curated-capability-references.md) and the [cross-domain grant procedure reviews](docs/reviews/2026-11-03-q7-grant-proposal-cross-domain-reviews.md) show how external approaches can be studied and compared using source-specific evidence. The [authored skill shelf](skills/authored/README.md) provides original alternatives under the same selection standards. The [CI Guard case-study register](docs/reviews/ci-guard-case-study-register.md) illustrates reported outcomes and their limitations for one authored skill; it is not evidence of publisher-wide superiority.

These are discovery examples, not a ranked shortlist or installation approval. Review the whole relevant source landscape, including methods with no local archive, before recommending any package. A better-fitting external method should win on its evidence; an authored method should win only on its evidence. If evidence is incomplete, explain the limitation and keep the recommendation provisional.

## From discovery to authorized use

1. **Define the outcome.** Specify the task, constraints and what success would look like. Check existing host capabilities before adding another skill.
2. **Discover alternatives.** Filter the canonical CSV, then inspect promising original packages by exact source and revision.
3. **Qualify the whole package.** Examine required references, templates, scripts, rights, dependencies, authority scope, static review and any separately observed tests.
4. **Choose deliberately.** Use an existing capability, adopt, adapt, compose, independently create, or make no change. A rejected skill may still offer an idea for lawful independent work.
5. **Deliver within permission.** Installation, repository changes, private data access, outbound calls, memory writes and scheduling need appropriate action-specific authorization and receipts.

For the detailed selection contract, see [consumer discovery and installation](docs/consumer-discovery-and-installation.md). The repository itself does **not** perform background monitoring, installs, or host actions merely because someone browses a skill.

## Evidence and quality

Skillz separates *what is documented* from *what has actually been demonstrated*. The [canonical evaluation methodology](docs/canonical-skill-index.md#quality-profile) records ten independent quality dimensions, not an overall grade. Compatibility, rights and qualification are separate. Stable `skill_id` values identify lineages; package and evaluation fingerprints bind evidence to actual content. Historical scores remain evidence, not a new quality measurement or use approval.

| Evidence | What it establishes | What it does **not** establish |
| --- | --- | --- |
| [Provenance](registry/skills/) and [source terms](registry/sources.yaml) | Publisher, source pin, recorded rights and package identity | Permission to reuse materials with unknown or restricted terms |
| [Static verification](registry/verification/) | A source-specific review of instructions, structure and risks | Live model effectiveness or a production safety pass |
| [Security evidence](registry/security/) | The bounded result of a particular scan, when present | A permanent guarantee or a pass for changed package bytes |
| [Claim-integrity cautions](docs/claim-integrity-cautions.md) | Advertised guarantees contradicted by exact-source evidence, consumer impact and elevated review | A blanket skill rejection, proof of intent, or security clearance |
| Behavioral test receipts | Outcomes observed in the exact recorded host and scenario, if executed | Generalization to every model, tenant or workflow |
| User authorization | Approved action and data scope for that request | Blanket permission for future access or side effects |

[Capability-adaptive execution](docs/capability-adaptive-skill-execution.md) is the repository-wide design rule. We provide extra structure for constrained models without restricting capable models from using better authorized methods. **Safety, privacy, evidence requirements, and authority limits never loosen with model capability.** Downloadable authored packages must remain useful offline, without relying on external repository policy files. See the [authoring template](docs/skill-template.md) and [review standard](docs/skill-verification.md).

## Recorded library snapshot

**Historical review identity reconciliation (2026-12-03):** the [legacy name index](registry/governed-review-name-index.json) reconciled 1,083 paired companion identities: 44 current authored, 995 external governed, 44 historical retired. All are discoverable; actual reuse eligibility is determined from exact companions and rights. The table below preserves earlier snapshot measurements, not the current index denominator.

**Current authored skill packages:** <!-- authored-count -->**55**<!-- /authored-count --> in the [authored index](registry/authored-skills-index.json). This is the only current authored count; [an offline check](scripts/qa/check-authored-count.py) fails CI if the index, `skills/authored/`, the canonical CSV, the name index or a marked count disagree. The published release below can lag it until the next authored release.

<sub>Historical discovery counts checked November 20, 2026; authored download snapshot published November 24, 2026. These are distinct populations, not additive counts or claims of approved installations. For current discovery records, use the canonical CSV. These legacy measures are retained for historical interpretation.</sub>

| Measure | Recorded state | Source |
| --- | ---: | --- |
| Historical capability domains / subdomains | **33 / 247** | [Capability directory](registry/capability-directory.json) |
| Governed review identities | **1,049** | [Name index](registry/governed-review-name-index.json) |
| Identities linked to capability examples | **133** | [Capability directory](registry/capability-directory.json) |
| Authored skill packages in the November 24 published snapshot | **42** | [Published release](https://github.com/Knapp-Kevin/skillz/releases/tag/authored-7cce93c4adf655ce8d0ed176a7ce9e4c7ca5b7db) · [Current authored index](registry/authored-skills-index.json) |
| Historical source packages retired | **44 / 44** | [Retirement ledger](registry/migration/frostwulf-independent-replacement-ledger-20261118.json) |

The 44 historical entrypoints were consolidated into 21 independently authored replacement packages under owner-accepted bounded evaluation procedures. Their original source identities remain in Git history. **Independent original-vs-replacement host parity, 1.5× measured quality improvement and historical copyright ownership remain unproven**; retirement does not erase those qualifications. See [issue #738](https://github.com/Knapp-Kevin/skillz/issues/738).

The source corpus is larger than the governed review set, and the coverage map has gaps. A review identity is not an approved installation. **Do not add discovery paths, research leads, governed records and authored packages into a fictional total.**

## Contributing and maintaining

New original skills belong under [`skills/authored/`](skills/authored/), with a complete standalone package, provenance, licensing, precise capability routes and review evidence. Third-party references remain separately attributed; the repository's [MIT license](LICENSE) does **not** relicense external source, code, assets or derivatives.

### Technical documentation

| Maintainer reference | Purpose |
| --- | --- |
| [Authored skill release lifecycle](docs/authored-skill-release-lifecycle.md) | Ordered development, independent qualification, integration, publication and closeout |
| [Canonical index and evaluation standard](docs/canonical-skill-index.md) | Single discovery authority, identity, quality and eligibility |
| [Governance index](docs/GOVERNANCE_INDEX.md) | Decision rights, source boundaries and controlled workflow rules |
| [Candidate intake](docs/candidate-intake.md) · [Third-party provenance](docs/third-party-provenance.md) | Source admission, rights and reuse restrictions |
| [Security policy](docs/security-scanning.md) · [Verification evidence](docs/skill-verification.md) | Independent evidence gates |
| [System state](docs/SYSTEM_STATE.md) · [Curation queue](CURATION_QUEUE.md) | Detailed recorded inventory and unfinished work |
| [Material changes](CHANGES.md) · [Maintainer workboard](MAINTAINER_WORKBOARD.md) | Dated delivery history and active issue-level priorities |
| [Archived previous README](docs/history/readme-snapshot-2026-11-20.md) | Original historical progress reports and study-method shelf, preserved without cluttering this entry point |

**Skillz is for finding and improving capabilities.** When a skill is selected, its usefulness must be demonstrated in the user's actual context.
