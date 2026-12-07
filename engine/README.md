# skillz Engine

This directory contains passive Markdown procedures that explain how to use or maintain `skillz`.

**Nothing under `engine/` counts as user-facing skill-library inventory.**

## Canonical normal user flow

For SINGLE_SKILL_BUILD, FIRST_VISIT and RETURNING_USER work, use:

- [`skills/skill-bootstrap/SKILL.md`](skills/skill-bootstrap/SKILL.md)

No other engine procedure is required for normal bootstrap.

A single-skill creation request follows the focused route inside this same
orchestrator. It does not require a whole fitted-system interview or call
repository-maintenance Forge.

## Optional deterministic builder

[Skill builder](builder/README.md) accepts an agent-authored original-content
blueprint and emits one standalone skill, an internally phased skill or a
[Skill Pack](packs/README.md). Its optional Python-standard-library compiler
has a read-only planning default, an explicit non-overwriting write mode
and truthful draft/evidence receipts. It **does not invent task instructions**,
authorize host actions, certify rights, install packages or qualify
consumer behavior. Any host without Python may follow the same template
contract manually; Bootstrap remains the one normal orchestrator.

The [optional design preflight](builder/design-contract.md) checks author-supplied
evidence IDs, task obligations, proposed adversarial probes and their
mapping to an original-content blueprint before invoking that same
compiler. No inference or actual task execution is claimed.

The [source-blind feedback boundary](refinement/feedback-boundary.md)
provides an optional enum-only offline guard against identity-bearing
consumer feedback becoming canonical instructions. It does not collect
telemetry, authenticate evidence or authorize a change.

## Required host compatibility guard

The builder and design gate enforce the same static package preflight
before any destination write. Authors identify the actual target surface
and capability constraints before drafting, pass explicit `--host` targets
or use the all-configured-profiles baseline when unknown, and resolve known
blockers before handoff. Existing or manually authored custom packages
can use `host_compat.py --package`; hosts without Python apply the same
rules manually. For repository maintenance, the all-assessed-profile
admission gate is mandatory for generated and manual packages, including
publication; `--require-authored-ready` rejects unexpected holds. New skills
should meet the strictest applicable profile by design (including a
200-character discovery description), with complete resources and explicit
runtime/fallback requirements. Unknown profiles stay visible as HOLD.
Package readiness does not prove native loading,
runtime functionality or user acceptance.

## Shared refinement mechanism

[Engine refinement handoff](refinement/README.md) is the common procedure
used by Bootstrap, Forge and Eval for outcome-based, evidence-labeled,
bounded refinement. It carries an optional fictional portable case
receipt, not background work or mandatory telemetry. **No additional
user-facing skill or runtime service is introduced.**

## Optional Skill Pack composition

The [Skill Pack architecture and manifest](packs/README.md) lets one
capability be a self-contained skill, an internally phased skill, or
a pack containing independently meaningful subskills, phases and
components. Its [feedback decision tree](packs/feedback-decision-tree.md)
separates canonical corrections from private, opt-in consumer preferences.
It reuses Bootstrap, Forge, Eval and the refinement handoff, **not** a
second engine, automatic updater, hosted runtime or new release cadence.

## Canonical index freshness (maintainer-only)

The [canonical skill index](../registry/skills.csv) is the discovery authority. From a trusted repository checkout, an authorized maintainer can run:

```sh
python3 -B engine/index_freshness.py --root .
```

The read-only JSON report binds the exact checked-out commit (not uncommitted files), CSV SHA-256, and current authored package identities. It detects new, removed, changed and metadata-drifted authored records (including capability routes and review-evidence references), stale authored source-index pins, and mismatched or unbound evaluation fingerprints. Matching Git trees avoid recalculating unchanged content hashes. The command never writes a CSV, installs or executes a skill, or grants approval. Add `--check` for exit 3 when reconciliation is required; exit 2 indicates invalid/unavailable input. Unassessed quality alone is not content drift. Changes within an unchanged companion path and external source freshness remain not assessed; a local audit cannot establish current upstream bytes. This report is an incremental maintenance input, not a second catalog, scheduled process, or automatic update service.

### Controlled authored reconciliation

After an authorized maintainer reconciles the authored source index's exact tree/blob pins, use `python3 -B engine/index_freshness.py --root . --candidate /approved/new/skills.csv` to generate a **new, non-overwriting** candidate CSV from committed inputs. Do not target the canonical file directly. Review the input/candidate hashes and delta before adopting it in a governed PR. Unchanged records retain their original serialized text; removed and superseded authored records become nonselectable evidence-only rows, with immutable prior CSV/row references. New or substantively changed packages get no inherited quality or positive qualification; only pure discovery metadata changes with matching digest and recorded quality evidence may retain existing claims, without new approval. Same-content stronger negative dispositions persist across all prior authored revisions, including reverts and removal/re-addition. The audit resolves matching historical restrictions from their immutable pre-archive CSV references; missing, mismatched or unavailable history blocks affected reconciliation. Retired content cannot be automatically revived. Stale authored source-index pins block generation. A no-change candidate is byte-identical. This is not external-source synchronization or approval, and no automatic write to the canonical index occurs.

## Repository-maintenance procedures

Other procedures support occasional curation or maintenance, such as:

- `skill-forge`: create a new first-party skill in this repository when explicitly requested;
- `skill-audit`: semantically review repository clarity and metadata consistency;
- `skill-eval`: structure semantic evaluation evidence;
- `skill-sync`: describe an explicitly requested host-mediated export/copy;
- `skills-pulse`: perform an on-demand external skill discovery pass;
- `source-vetting`: assess an external source before admission.

They are instructions for the host agent, not executable services, scripts, CI gates, or a runtime.

## Critical boundary

During normal user work:

- do not write the user's custom skills into this repository by default;
- do not require shell, Git, Node/Bun, CI, submodules, or local scripts;
- do not invoke repository-maintenance procedures merely because they are visible;
- create/package artifacts for the user's actual host or provide a portable handoff.

## Quality boundary

The repository owns the quality of its instructions, metadata, provenance, and best-effort semantic review. It does not guarantee that any particular model is capable of following them.

See [`../docs/skill-verification.md`](../docs/skill-verification.md) and [`../docs/evals/share-ready-semantic-review.md`](../docs/evals/share-ready-semantic-review.md).
