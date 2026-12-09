# File Lifecycle Curator

**Organize your files so you can find the right information again, without losing control of the originals.** A collection that is tidy today can become difficult to search tomorrow. Repeatedly asking an agent to start from scratch wastes work, and unapproved cleanup can cause irreversible damage.

File Lifecycle Curator is an MIT-licensed, standalone agent skill that guides an AI agent through authorized file inventory, organization, source-grounded summaries, searchable metadata, duplicate review, reversible change proposals and ongoing maintenance. It is a workflow your agent follows, not an application that independently runs in the background.

## Contents

- [Getting started](#getting-started)
- [What happens after setup](#what-happens-after-setup)
- [Ongoing maintenance](#ongoing-maintenance)
- [Finding and recalling information](#finding-and-recalling-information)
- [Approving changes to your files](#approving-changes-to-your-files)
- [How the skill improves over time](#how-the-skill-improves-over-time)
- [Voluntary feedback](#voluntary-feedback)
- [Technical reference and qualification](#technical-reference-and-qualification)

## Getting started

### 1. Point your agent to the complete skill

Give your agent access to the complete skill directory, including [SKILL.md](SKILL.md), references, scripts, examples and license. Use a source or download you have inspected and the installation method supported by your actual AI host. Do not copy only the entrypoint.

For a continuing collection, you can start with:

> Use File Lifecycle Curator to organize and maintain my authorized file collection. Help me install the complete skill, agree on the collection boundaries and private index, and set up recurring maintenance if my host supports it. Begin useful read-only work now. Do not move, delete, upload or change access to original files without my separate approval.

For a single summary, search or small organization task, say so. One-time use does not require persistent state, installation or a scheduled task; your agent can work from supplied content and the instructions.

### 2. Review one understandable setup proposal

For full-library or ongoing work, expect your agent to discover its actual capabilities and propose the following setup choices together, **before the initial library is finished**:

| Setup choice | What you control |
| --- | --- |
| Collection scope | Exact approved roots or supplied files, account/principal, audience, exclusions and depth/file limits |
| Skill installation | Complete reviewed package and host-supported private installation location; confirm the host actually discovers it |
| Private working state | Whether an index, metadata cards, checkpoints and recovery pointer may be saved; approved location, audience and retention |
| Maintenance | One-time or recurring; cadence, timezone, delivery destination, run limits, expiry and pause/revocation |
| Original-file changes | Separate decisions for any moves, renames, archive creation, deletion or changes to access |

You can accept or decline individual choices. The agent should not request a new approval for every internal phase once the relevant setup is approved. New scope, increased cost or a distinct operation may still require consent. Unknown capabilities or missing access must be reported, not assumed.

### 3. Install, establish continuity and configure maintenance

For approved continuing work, expect the agent to:

1. Verify the complete package, actual installation and discovery in the selected host; reuse an identical installation when appropriate.
2. Establish and read back the approved private recovery state, including setup identity, scope, current authority and accepted progress.
3. Offer recurring maintenance early. If approved, verify that the scheduler's execution identity can actually reach the approved sources and private state without the current conversation. Reconcile existing jobs before registering one native task.
4. Read back the real job identity, enabled state and agreed configuration before calling it **configured**. Begin available bounded work now rather than waiting for a full baseline.

If installation, storage or scheduling is unavailable, the agent should explain the exact limitation and use an authorized on-demand alternative. A chat schedule does not prove access to your local disk. No recurring job is created without approval, and job registration is not proof of an executed run.

See the [bootstrap and continuity contract](references/bootstrap-continuity.md) and [recurring curation contract](references/recurring-curation-and-retrieval.md) for the full setup and recovery rules.

## What happens after setup

For a complete library, expect the following sequence. Your agent should perform only the steps needed for the requested outcome, in bounded units, without making you repeatedly instruct it to advance the phases.

| Step | What the agent does | What you can expect |
| --- | --- | --- |
| 1. Bound | Confirm approved scope, exclusions and audience | Explicit coverage boundary |
| 2. Inventory | Identify accessible records and stable source identities | Inventory and unvisited or inaccessible coverage |
| 3. Extract and classify | Read permitted material; categorize by meaning and assign controlled tags | Grounded categories, tags and extraction limits |
| 4. Summarize | Create useful summaries and metadata cards tied to source evidence | Searchable descriptions with source locators where supported |
| 5. Index | Build or use an authorized search index; preserve coverage and freshness | Retrieval-ready records and explicit NOT INDEXED items |
| 6. Review organization | Identify duplicate candidates and propose reversible folder changes | Proposed mapping, collisions, risks and approval needs |
| 7. Review archives | Distinguish retention, archive, recovery and disposal decisions | Recommendations and unresolved retention or recovery holds |
| 8. Verify and report | Check evidence, coverage, source identities, exceptions and retrieval | Concise results, actual progress and remaining work |

A large collection may take multiple approved invocations. The agent should retain accepted work, resume unfinished units and avoid restarting the entire collection when safe continuation is available. It should independently settle exceptions, preserve useful partial results and report exact limitations if coverage is incomplete. A completed historical baseline does not establish current collection-wide coverage.

For a safe first exercise, give the agent the fictional inputs in [the synthetic collection](examples/synthetic-corpus-and-cases.md) and ask:

> Inventory these supplied excerpts, suggest categories and tags, and identify possible duplicates. Return a metadata card and coverage limits. Do not access additional files, persist results, move or delete anything.

**Expected first result:** grounded categories and a metadata card, a possible rather than exact duplicate when full bytes are unavailable, an unreadable item marked not indexed, and no file operations. Compare with the worked interpretation. This is a document-first exercise, not an observed new-user trial.

## Ongoing maintenance

If you approve a recurring task and your host supports it, choose a cadence appropriate to the collection:

| Cadence | Suitable for |
| --- | --- |
| Weekly | Low-churn collections; proposed default when change rate is unknown |
| Daily | Active collections with frequent additions and revisions |
| Hourly | High-churn collections only when observed need and approved resource limits justify it |
| On demand | No scheduler, declined recurring work or occasional maintenance |

Agree on the exact recurrence slot, timezone, file/depth/time/cost limits, expiry, no-change reporting, retry boundaries and private delivery. You can pause or revoke the grant through the actual host; the agent must verify and respect that action.

Each authorized run should resume unfinished initial work first, then compare fresh observations with the accepted checkpoint. It should re-extract or re-index changed evidence, handle additions or relocations using stable identities, retain accepted work where valid, and suppress stale or inaccessible results. Absence alone is not proof a file was deleted. Unchanged items should not require unnecessary re-extraction.

Expect a brief report of what was actually processed, changed, held or not covered; any delivery failure; and the next safe action. No-change means a genuine observation, not an unavailable source. The agent must distinguish a scheduled task being configured, a run being observed, work actually completed and results actually delivered.

See [incremental maintenance](references/incremental-maintenance.md), [private checkpoints](references/durable-state.md), and the [scheduled maintenance template](examples/scheduled-maintenance-template.md).

## Finding and recalling information

You should be able to ask about the meaning of a document without remembering its filename or folder, for example:

> Find the document that discusses our onboarding milestones, show me where it is, and explain what the available source evidence says.

When the approved host has usable search and recovery, your agent should recover the current scope and approved index or native search, including in a fresh session without the original transcript. It must check current per-item access, source revision, locator and extraction coverage before disclosing a result.

Expect a relevant source locator, current source identity or revision, available summary/citation and coverage limits. If the source is changed, denied, unknown or stale, suppress unsupported cached content; never expose hidden titles, snippets or counts. No currently disclosable result does not mean the library has no matching file. Retrieval is read-only and does not require an active schedule.

Prefer the host's capable native search; optional bundled helpers support private, bounded indexing and recovery where approved. They do not authenticate permissions or guarantee exhaustive search. See [retrieval](references/recurring-curation-and-retrieval.md) and [host handoff](references/host-handoff.md).

## Approving changes to your files

Organization recommendations are not file operations. You should expect a preview and approval opportunity before an agent implements a proposed move, rename, archive or other mutation.

The proposal should identify the affected sources and destinations, collisions, permissions and owner impact, data-loss risk, recovery/rollback limits, costs or external transfers and what read-back verification will establish. For duplicates, exact matches require trustworthy full-byte evidence; similar names or excerpts alone are not enough.

You may authorize a precise batch, ask for a revised plan, keep the results as a report, or decline implementation. No generic cleanup request or recurring grant permits moving, renaming, deleting, exporting, uploading, sharing or changing original-file access. Approval to create an archive is not approval to delete its originals. A successful copy is not proof of recoverability.

See the [operation and archive rules](references/operation-and-archive-rules.md) and [visual progress contract](references/visual-progress-contract.md). Visual proposals and verified results are different states.

## How the skill improves over time

Improvement is evidence-driven, not automatic self-modification. Your agent should isolate three different things:

| Type | Example | Expected handling |
| --- | --- | --- |
| Shared skill defect or opportunity | A reproducible retrieval or recovery failure affects any user | Classify as CANONICAL_CANDIDATE; propose a bounded correction and regression evidence for maintainer review |
| Individual preference | You prefer shorter summaries or a particular presentation format | Classify as LOCAL_PREFERENCE; honor eligible current-run instructions without changing the shared skill |
| Verified workspace lesson | A particular recovery method repeatedly failed and a corrected method passed a check | If separately approved, retain a private evidence-linked lesson for similar authorized work |

Mixed findings must be split. A general correction needs reproducible failure evidence, a verified improvement and protection of existing successful behavior. The agent must not silently rewrite the canonical skill or weaken governance; maintainer review and independent reproduction are required. A private lesson must remain tied to current supporting evidence and approval, and be suppressed when evidence changes, access is revoked or it is superseded. The agent may recover eligible lessons before similar work and apply the smallest sufficient correction.

**Version 1.2.0 has an empty persistent preference allowlist.** Your agent can honor presentation choices for the current run, but this version does not authorize durable personal or organizational preference overlays. Operational approvals for scope, storage, scheduling, retention and budget are not preferences. Requests to save unsupported preference keys are NOT_SAVED; private preferences and workspace lessons must never be exported upstream. A future persistent preference schema would require ordinary skill qualification.

See the [experiential lessons and preference boundary](references/bootstrap-continuity.md) for the exact evidence and privacy rules.

## Voluntary feedback

You can help improve File Lifecycle Curator and other Skillz packages. Feedback is **always optional**, never a condition of installation, successful work or continued use. Your agent may offer a draft when it observes a generalizable defect, a useful improvement, a successful outcome or a relevant professional observation.

The agent can facilitate a GitHub issue using the appropriate first-party form:

- [Report a skill defect or general improvement](https://github.com/Knapp-Kevin/skillz/issues/new?template=agent-skill-feedback.yml)
- [Share an optional successful outcome](https://github.com/Knapp-Kevin/skillz/issues/new?template=agent-skill-outcome.yml)

It must show you the exact categorical draft and obtain explicit permission before public submission, including disclosure of the posting account. The form uses fixed titles and limited categorical fields such as skill slug, layer, scenario, expected/observed outcome and claimed evidence tier. No automatic telemetry, unsolicited reporting or background network activity occurs.

**Anonymized content is not anonymous account submission.** GitHub displays the posting account. Do not send private files, filenames, paths, names, prompts, conversations, preferences, identifiers, links, logs, screenshots, credentials, metrics, timestamps, attachments, free text or exploit details. Keep any fictional reproducer private. If account exposure or residual reidentification risk is unacceptable, do not submit; your agent can provide a local draft or skip reporting. Reports are evidence for maintainer assessment, not automatic validation or permission to edit the shared skill.

## Technical reference and qualification

| Purpose | Package reference |
| --- | --- |
| Agent entrypoint and route selection | [SKILL.md](SKILL.md) |
| Full curation procedure | [Workflow protocol](workflow-protocol.md) |
| Index cards and classification | [Metadata contract](references/metadata-contract.md) |
| Proposed vs. verified folder views | [Visual example](examples/structure-visual-review.md) |
| Continuing maintenance | [Maintenance protocol](maintenance-protocol.md) |
| Optional cross-source intake | [Federated intake](references/federated-intake.md) |
| Controlled regression model | [Endurance qualification](references/endurance-qualification.md) |

The basic text-based method requires no Python, connector, scheduler or external service. Optional standard-library Python helpers were exercised on Python 3.11 and 3.13 in the independently reviewed 45-file predecessor containing the same executable files. Python 3.9 and 3.10 remain unverified; use numeric UTC offsets rather than a trailing `Z` for portable timestamp input.

From the complete package directory, the offline synthetic regression suite can be run with:

```sh
python3 -B -m unittest discover -s tests -p 'test_*.py' -v
```

Tests use fictional inputs and temporary stores, not your account or real file library. The portable source reference is not proof of native installation, scheduler execution, actual novice first success, production migration, collection-wide currentness or measured comparative effectiveness. Host-dependent outcomes require actual authorized observation.

## License

[MIT](LICENSE). Original first-party Skillz package.
