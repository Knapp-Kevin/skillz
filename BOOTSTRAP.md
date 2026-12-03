# Make Your AI Better at Helping You

You do not need to understand skills, write code, clone repositories, or browse hundreds of files.

**Give your AI the GitHub link to this repository. That is enough to start discovery, not permission to install or execute anything.** See the [consumer discovery and installation contract](docs/consumer-discovery-and-installation.md) and [full-corpus discovery contract](docs/discovery/full-corpus-search-contract.md). Search all relevant evaluated authored and external identities and wider indexed sources before ranking; the authored download shelf is not the discovery universe.

`skillz` is entirely passive for normal users **and repository maintenance**. The host agent reads the repository, reasons over legitimately available context, and creates or hands off a fitted skill system using capabilities it already has.

There is no repository-owned CI, runtime, test harness, scanner, or executable proof prerequisite. During explicitly authorized maintenance, an **external host** may run a pinned security assessment or representative behavioral exercise in its own environment and deposit exact-version evidence here. Such work never introduces repository-owned execution machinery.

## Where generated skills go

Normal use of `skillz` does **not** add newly derived skills back into this repository.

When the host agent decides to `CREATE`, `ADAPT`, `COMPOSE`, or `REFINE` a skill for the user, the result belongs in the user's active AI/agent environment or in a portable package the user can install elsewhere. The repository remains a read-only knowledge and reference source during that work.

The repository's own `skills/` directory is maintained corpus material, not the output folder for every skill a connected agent generates. Repository mutation happens only when the user explicitly requests `skillz` maintenance/curation and that work follows the repository's maintainer governance.

## First contact: determine value before suggesting installation

If the user provides only the repository link or says “take a look,” use [agent value discovery](docs/agent-value-discovery.md). **Consult the consuming agent's own available memory and relevant prior user requests using normal host facilities.** Identify repeated work, corrections, friction and durable needs, then compare them to capability areas, including one evidence-labeled adjacent opportunity. The passive repository does not run or store the memory evaluation, but it should explicitly invite the host to perform it. The user need not repeat history that the host can legitimately access. If memory/history is unavailable, mark personalized hypotheses provisional. Do not automatically access unrelated external accounts, install skills, or create a fitted system on this vague request.

## First visit: build a fitted system when requested

If the user explicitly requests a fitted skill system and no existing system is being reviewed, begin first-visit bootstrap.

Read [`AGENT_START_HERE.md`](AGENT_START_HERE.md), [`engine/skills/skill-bootstrap/SKILL.md`](engine/skills/skill-bootstrap/SKILL.md), and [`AGENTS.md`](AGENTS.md).

Then:

1. inspect the minimum relevant, appropriately authorized evidence needed to identify durable working patterns: recurring user requests, meaningful corrections, repeated workflows, operational constraints and existing skills, not just frequently mentioned topics;
2. distinguish observed needs, supported inferences and provisional adjacent opportunities; translate stable workflows and consequential gaps into capability requirements before searching by skill name;
3. start from the capability directory, then compare existing user/project skills, governed third-party records, pinned and tracked external references, discovery leads, and first-party records without source priority. The directory is sparse; expand by capability search when unassessed;
4. inspect both whole-skill fit and reusable components, including required scripts, templates, references, fixtures, or other package material;
5. gate unchanged third-party reuse on exact-version semantic quality, applicable package-security evidence, provenance, licensing, dependencies, authority, portability, identity confidence, and user fit;
6. choose explicitly among reuse, refinement, adaptation, supplementation, composition, custom creation, helper/checklist, dynamic handling, or no skill;
7. compose the smallest coherent system;
8. adapt artifacts to the actual host instead of assuming one product's format;
9. adversarially review important instructions for likely misinterpretation, overreach, hidden assumptions, or unnecessary ceremony;
10. resolve actual package-specific copying/adaptation/redistribution rights and notices, then install only when the user authorizes that specific action and the host supports it; otherwise provide a complete portable handoff. Verify the installed package and safe trigger behavior where possible; do not equate selection or drafting with installation.

**Continuation after a fitted decision:** Do not restart orientation or re-ask which of the previously inspected candidates to adapt. `EXPLORE` alone ends with per-candidate read-only findings; a subsequent instruction to **implement those decisions** should produce full user-host skills for the selected `ADAPT` items (or portable, ready-to-use artifacts when host writes lack authorization), preserve `NO CHANGE`, and report `NOT INSTALLED` honestly. Actual install/persistence and external side effects still require the appropriate approval.

## Returning visit

Do not rebuild from zero.

1. inventory the existing fitted system and the jobs its pieces perform;
2. identify only material drift, overlap, conflict, changed need, or missing capability;
3. preserve custom behavior and skill-owned supporting components that still fit;
4. re-evaluate only affected capabilities;
5. make the smallest justified change;
6. review changed instructions semantically again;
7. update the installation/handoff state.

**`NO CHANGE NEEDED` is a correct result.**

## Reference corpus and governed selection

`skills/sources/<source-id>/` contains intact pinned upstream reference corpora. Other sources may remain tracked upstream through `registry/sources.yaml`.

Both are prior-art and discovery surfaces. **Availability does not create blanket trust.** A reference can be valuable for comparison, component extraction, or adaptation even when it has not earned unchanged-reuse eligibility.

An unchanged third-party skill is eligible for consideration only when its current exact-version semantic state is `verified` or `validated`, there are no unresolved material content-safety findings, and provenance, licensing, dependencies, authority, portability, identity, and user/host fit are acceptable. External scanner PASS is optional supplementary evidence, not a universal passive-content gate; no acceptance authorizes active tool use.

- `unverified`: reference/design evidence only;
- `trusted-baseline`: legacy characterization only;
- `stale`: do not inherit prior review silently;
- `rejected` / `retired`: exclude from normal unchanged selection.

A blocked whole skill may still contain a useful idea. Component reuse does not bypass the reason the source material was limited or rejected.

## Semantic quality

The quality model is defined in [`docs/skill-verification.md`](docs/skill-verification.md).

- `verified` means the exact skill/package version passed structured semantic review.
- `validated` requires representative external behavioral/adversarial execution evidence for the exact skill version, not merely a static scenario design or semantic review. When no such execution occurred, record behavioral validation as `not-run`.

These semantic states do not imply a package-security pass. Security state is governed separately by [`docs/security-scanning.md`](docs/security-scanning.md).

These are best-effort judgments about instruction and package quality. They are not guarantees about the capability or compliance of any particular model.

## Curation state

Core bootstrap functionality is complete. Skill discovery and evaluation continue as ongoing enrichment.

See [`CURATION_QUEUE.md`](CURATION_QUEUE.md) for the living evidence ledger showing completed source-level review depth, current per-skill companions, reconciliation work, admitted sources still under evaluation, and future discovery candidates.

## The result

A good result may adopt an existing skill, refine one, adapt one, supplement one, compose several, create something new, use a smaller helper, keep behavior dynamic, retire something unnecessary, or conclude that no durable skill change is warranted.

The goal is the **smallest dependable skill system that matches the user's actual workflow and environment**.

Finish with complete artifacts or a complete portable package for the user's environment and an explicit handoff state such as `INSTALLED`, `READY TO UPLOAD`, `USER ACTION REQUIRED`, or a specific compatibility blocker.
