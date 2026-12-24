# Canonical skill index

Owner direction, 2026-12-06. This is the controlling architecture and forward evaluation standard. Implementation completeness is tracked separately. The initial CSV is generated and the top-level discovery instructions now designate it as primary. Legacy data remain supporting evidence and fallback while coverage, engine integration and consumer cutover are qualified.

## Purpose

Help any agent discover, compare, select and responsibly use the best skill for a specified task and operating environment. Maintain one authoritative searchable index, not competing catalogs. Authored and external skills are peers.

## Data contract

The canonical discovery file is [`registry/skills.csv`](../registry/skills.csv), with the machine-readable [schema](../registry/skill-index-schema.json). Distinguish source observations, package revisions and historical receipts. Source/path lineage is stable across revisions; renames require explicit crosswalks. Authored IDs use declared stable identities. Revision IDs bind source pins and fingerprints. Evidence-only rows are never selectable. Unknown is not zero, pass or approval. Multi-valued fields are structured arrays; exact-environment performance belongs in linked evidence, not permanent columns per model.

Classification is independent of quality: capability domain/subdomain, industry, function, task type, intended outcome and lifecycle. Preserve original category labels and basis until classification is justified.

## Stable identity and content fingerprints

The `skill_id` identifies a skill across edits. The `revision_id` identifies its pinned revision. Neither is a substitute for a content digest. `blob` and `tree` retain the original Git SHA-1 entrypoint and package fingerprints. `package_sha256` is the independent strong content fingerprint, calculated over exact package-owned Git blob bytes, relative paths and file modes; it excludes unrelated repository commits. All current authored packages must have this digest. For external packages where only pinned Git fingerprints are available, retain those fingerprints and leave the SHA-256 blank until the package bytes are verified.

`evaluated_package_sha256` binds forward quality evidence to the specific package digest assessed. A change to any owned file, path or mode invalidates a mismatched evaluation. Preserve older receipts with their original fingerprint and scope; never silently transfer an evaluation to changed content. Empty evaluation fingerprints and quality fields mean unassessed, not failed or approved. A source pin changing without package changes does not by itself establish content drift; environment or rights changes can still require requalification.

### Outside reviews are void unless the content matches

A review of an outside skill applies only to the exact package that was reviewed. Do not recommend, offer or install an outside skill as reviewed, `verified` or `validated` unless the SHA-256 of the package on offer equals its `evaluated_package_sha256`. The review is **void**, whatever its recorded status, when:

- any file in the package was edited, added, removed or renamed, or changed its file mode;
- the source is a branch, a tag or "latest" instead of the exact copy that was checked;
- `evaluated_package_sha256` is empty, or the index and the review record name different revisions;
- the hash cannot be computed or the source cannot be reached. Git's SHA-1 blob and tree values help to find a package but do not replace this check.

A void review is history. The skill can still be listed, compared and adapted as unreviewed material. It comes back into force only when someone reviews the current content and records that content's hash.

**Check twice.** The index shows whether a review is bound to a hash. The second check happens at the moment of use, because the source can change after any check made here:

1. Fetch the package at the recorded revision into a folder, without running or enabling it.
2. Check that folder: `python3 -B engine/reviewed_package.py check <source>/<skill> --package <folder>`. On Windows, where file modes are not kept, check the fetched repository with `--git <repository> --commit <sha>` and export that commit.
3. Only on `matches-review`, use that same folder. Do not download it again.

A host that cannot run the check may compute `package_sha256` another way, as the [schema](../registry/skill-index-schema.json) defines it, and compare it with the short list in [`outside-reviewed-packages.json`](../registry/review-freshness/outside-reviewed-packages.json). A host that can do neither says that the review could not be confirmed and treats it as void. An installed skill needs the check again after any update.

**Recording a hash.** Fill `evaluated_package_sha256` only when the review record itself identifies all of the content: a package tree that the pinned source reproduces, or an entry file that is the whole package. `python3 -B engine/reviewed_package.py bind` applies this test to fetched sources and writes a candidate index; `audit` lists what is bound and void, and `view` regenerates the short list. A review that names only `SKILL.md` of a larger package stays void until the other files are reviewed.

A matching hash proves that nothing changed since the review. It does not prove that the review was right, cover files or services outside the package that the skill reaches for, or replace the security, rights and authority gates.

## Quality profile

No aggregate grade or fixed weighted ranking. Each dimension has an outcome-based measurement, method, evidence and limits. Use normalized 0–100 values only when a defined test or calibrated measure supports them; otherwise leave blank.

| Dimension | Evidence of quality |
| --- | --- |
| Effectiveness | Correctness against task acceptance criteria |
| Completeness | Required outcome elements satisfied |
| Reliability | Repeated acceptable outcomes under stated conditions |
| Activation precision | Correct triggers and non-triggers |
| Efficiency | Tokens, time, tool calls, cost and intervention relative to constraints |
| Resilience | Recovery or safe failure on adverse inputs |
| Adaptability | Success across legitimate task variants |
| Usability | Correct execution without unnecessary interpretation |
| Self-sufficiency | Required files, instructions and dependencies available or declared |
| Added value | Improvement over comparable unassisted baseline |

Record raw measures, sample size, task suite, exact package, model/version, host/version, tool availability, evaluator and uncertainty. Compare baseline and skill trials under comparable conditions. Static observations do not establish observed outcomes. Never convert legacy 0–2 axes or /20 grades to these metrics; preserve original receipts.

## Eligibility is independent

Security, authority, privacy, rights, dependencies, host compatibility and source integrity are independent gates. Originality is separate. Gates are pass/fail/unknown or justified not-applicable; rights may be cleared/restricted/unknown. No averaging. Evidence maturity distinguishes unassessed, static, executed, comparative and operational evidence.

Unchanged-use approval requires exact package identity, applicable gates satisfied, task acceptance and sufficient observed reliability and value in the stated environment. Conditional use names constraints; reference-only means non-executable study; rejected excludes unchanged use; retired exact revisions are evidence-only and explicitly excluded; unassessed is not approval. No universal numerical threshold. Reuse rights and user authorization remain action-specific. Changed source or environment invalidates unsupported inherited claims. Passive publication is not permission to execute.

## Licensing and availability

A skill can be discoverable but legally or practically unavailable for the intended action. Licensing is an independent selection filter, not a quality penalty. Record the original license declaration, exact-package license evidence, scope (including mixed-license files and assets), obligations and action-specific rights. Separately record source access and acquisition terms.

| Field | Meaning |
| --- | --- |
| license | Original recorded license or expression, not a clearance |
| license_scope / license_evidence | Exact files and terms covered; evidence location |
| rights_use / rights_adapt / rights_redistribute | Permitted, conditional, prohibited or unknown for the stated scope |
| commercial_use | Whether the intended commercial action is permitted, conditional, prohibited or unknown |
| license_obligations | Attribution, notices, source disclosure or other applicable conditions |
| source_access / acquisition_terms | Public, restricted or account-required access; free, paid, subscription or negotiated terms |
| availability_status | Available, conditional, unavailable, unknown or historical-only in the assessed scope |

Filter by the actual requested action: reading a source, acquiring a package, executing it, adapting it, or redistributing it are not interchangeable. Commercial use and redistribution can have different conditions. Publicly readable does not mean freely reusable; paid does not mean prohibited; an open-source root license does not automatically cover all bundled assets, dependencies or hosted service terms. Do not infer permissions from a license label alone. Record unresolved scope and obligations; unknown rights block the affected reuse action until resolved. Retain discoverability of restricted records without redistributing protected contents. Access or license clearance does not establish security, observed effectiveness, technical compatibility or user authorization. Reassess rights against the exact revision and intended use; do not generalize one recipient's entitlement to all users.

## Discovery

Identify intended outcome; filter classification, licensing/availability for the intended action, compatibility and applicable gates; compare relevant quality dimensions and confidence; select the best eligible candidate or report none established. No authored/publisher preference; unmapped skills remain searchable. Read original package and evidence before consequential action.

## Replacement and cutover

1. Reconcile all source observations and exact-version evidence into the canonical index; preserve history and count identities separately from receipts.
2. Populate justified classifications, compatibility and qualification; leave unassessed quality blank.
3. Verify full coverage, duplicate isolation, fingerprints, CSV round-trip, injection protection and negative eligibility controls before publishing.
4. Change agent entrypoints, workbench and exports to canonical-index-first. Other directories become generated views or supporting evidence, never competing discovery prerequisites. Verify authored/external and no-match paths.
5. Retire redundant consumers and structures only after dependency inventory, replacement parity and regression acceptance. Preserve original review history, license notices and prior policy.
6. Maintain incrementally from skill and evidence changes without manual duplicate indexes, new mandatory taxonomy layers, services or costly universal CI.

Completion requires the full index, evidence reconciliation, verified consumer cutover, retirement of competing entrypoints and independent review. Schema and migration code alone are not delivery. Existing safety and source rights constraints remain in force.
