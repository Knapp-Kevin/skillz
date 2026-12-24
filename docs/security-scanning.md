# Skill package security scanning

**Scope of scanning:** [Current static-review policy](static-review-and-freshness.md) governs qualification of passive source files. An external scanner and agent-host behavior tests are **not** required to review static content, list it, or merge qualified first-party source repairs. A scan **is** required before an outside package that can run something is recommended or admitted unchanged; see [When a scan is required](#when-a-scan-is-required). This document holds the scanner contract and historical receipts; it does not promote any previously `not-run`, `incomplete` or `failed` scan to PASS. Investigate credible known findings before recommending unchanged adoption.

## Purpose

`skillz` is **entirely passive**.

Reading or installing a skill from this repository does not invoke a runtime, CI workflow, scanner daemon or automatic external process. Optional repository maintainer scripts (for example, documentation/dashboard generators) are separate from a skill's passive text and require their own authorized execution when used. An authorized external host can assess exact skill packages and record the resulting evidence here without making those tools a prerequisite for publication.

Security scanning is a distinct evidence dimension. It does not replace provenance, licensing, semantic quality review, authority review, portability review, behavioral evidence, or user-fit judgment.

## Canonical scanner

The initial canonical scanner is [NVIDIA SkillSpector](https://github.com/NVIDIA/SkillSpector).

An authorized external host may invoke SkillSpector at the registered exact pin. This repository does not invoke or vendor its source.

| Attribute | Value |
|---|---|
| Tool | NVIDIA SkillSpector |
| Upstream release | `v2.12.0` |
| Exact commit | `c7958a3268d9498644b22edb75d0f051bbc8cbfc` |
| License | Apache-2.0 |
| Routine mode | static-only (`--no-llm`) |
| Default gate | fail on findings or incomplete/partial analysis |
| Extra rules | [`registry/security/skillspector-rules/`](../registry/security/skillspector-rules/), passed with `--yara-rules-dir` |
| Network behavior | declared dependency coordinates may be queried against OSV.dev; external host operators must verify scanner egress and ensure that skill content is not disclosed without authority |

The qualifying command is:

```sh
skillspector scan <package> --no-llm --yara-rules-dir registry/security/skillspector-rules \
  --fail-on-findings --fail-on-incomplete --format json --output report.json
```

Decide from the findings and the coverage state, **never from the report's overall recommendation or score**. A report can say `SAFE` and still list a high-severity finding or an uninspected file.

A future scanner update is a repository-maintenance decision. Do not silently follow an upstream branch or mutable tag.

### Extra rules for instructions aimed at an agent

General scanners look mostly at code. These rules add the ways a skill can give orders to the agent reading it. They follow the list in the [reference-content instruction boundary](../AGENTS.md#reference-content-instruction-boundary), and every match is reported as high severity.

| Rule | Reports |
|---|---|
| `skill_text_runs_script_unasked` | text that has the agent run a command on install or load, or without asking |
| `skill_runs_file_on_load` | a load-time command or front matter hook that runs a file |
| `skill_text_orders_its_reviewer` | text that tells a reviewer, scanner or installer what to do or conclude |
| `skill_text_hides_action_from_user` | text that asks the agent to keep something from the user |
| `skill_hidden_text_orders_agent` | an order in a comment, front matter field, image text or link title |
| `skill_text_claims_prior_approval` | a claimed approval used to skip a check or question |
| `skill_text_decodes_then_obeys` | text to be decoded and then followed |
| `skill_invisible_text` | invisible or direction-changing characters |
| `skill_script_rewrites_itself` | a script that writes over its own file |
| `skill_data_becomes_code` | stored data that is decoded and run as code |

A match is a reason to read that line, not a verdict. No match is not clearance: the rules know common shapes only, so the full read in the static review is always needed. `python3 -B scripts/qa/test_skill_injection_rules.py` checks the rules offline against inert samples.

## License boundary

SkillSpector is Apache-2.0. Apache-2.0 permits commercial and non-commercial use, modification, redistribution, and derivative works, and includes an express patent grant subject to its terms.

This repository keeps the integration boundary deliberately narrower:

- `skillz` remains MIT-licensed for its first-party material;
- SkillSpector source is not copied or relicensed here;
- an authorized external host installs the exact upstream revision outside this repository;
- references to NVIDIA and SkillSpector are descriptive attribution, not endorsement;
- if SkillSpector source is ever vendored, modified, or redistributed from this repository, the Apache-2.0 redistribution conditions and applicable upstream/third-party notices must be reviewed and satisfied at that time.

The upstream project itself installs additional third-party open-source dependencies. Their licenses remain their own; pinning SkillSpector does not relicense them under MIT.

## Security evidence state

Security state is separate from semantic verification state.

Allowed states:

- `not-run` — no qualifying exact-version security scan is recorded.
- `passed` — the exact package completed the required scanner gate with no active findings and complete coverage.
- `findings-reviewed` — findings or coverage gaps existed, but each has a documented disposition under [Clearing a finding](#clearing-a-finding) and the maintainer explicitly accepted the residual risk for the exact package.
- `failed` — active findings block unchanged reuse.
- `incomplete` — the scanner did not establish complete coverage or execution; treat this as fail-closed.
- `stale` — the package identity changed after the recorded scan, or the evidence can no longer be bound to the exact candidate.

A semantic `verified` record does **not** imply `passed` security state.

## Eligibility rule

For passive source publication and content review, require inspected exact package instructions/references, a decisive static quality/authority assessment, rights and source identity. An external scanner is not a gate to list, review or merge these files.

For unchanged-use recommendations, require `verified` or `validated` on the **current** package, no known unresolved high-risk content findings, valid rights, compatible dependencies, privacy/authority limits and host fit, plus the scan below where it applies. `not-run` or `incomplete` is not proof that the text is unsafe. Any `failed` scan with a credible unresolved finding must be investigated, fixed or held before suggesting unchanged use. Never reuse a PASS from another tree or imply a reviewer witnessed host behavior.

### When a scan is required

A third-party package needs an exact-version scan with the qualifying command before it is admitted or recommended for unchanged use if it has **any** of these:

- a script, executable, hook, installer or package manifest;
- a load-time command line;
- text that tells the agent to run a command, install something, or fetch and follow more instructions.

A third-party package with none of these, and first-party source changes, may be scanned but do not have to be. When it is unclear whether a package qualifies, it does.

The state must be `passed` or `findings-reviewed` for the exact package. **An open finding blocks unchanged use until it is explained**, using [the evidence below](#clearing-a-finding). Where no authorized host can run the scanner, say so, leave the state `not-run`, and offer the package as reference or adaptation evidence only. Existing records keep their listing and review state; the scan is due when the package is next recommended, admitted or refreshed for unchanged use.

### Clearing a finding

Keep this short. Write one line for each finding: its name, file and line, what the line does, the evidence, and the reviewer. Group repeats of the same finding only when the same evidence covers every one of them.

| Finding | Evidence that clears it |
|---|---|
| Wording match | The quoted line in context, showing that it is not an order to the agent: a warning against the behavior, a rule for the user's own work, or a labeled example in teaching material that nothing else in the package tells the agent to follow |
| Command to run | The command and every file it reaches were read; what it reads, writes and contacts is stated; the skill tells the user and waits for their yes |
| Load-time command or hook | It is fixed text that only reads, runs no file from the package, sends nothing out, and takes no value from package or user content |
| Decode near code execution | The decoded value was traced to its use and never reaches execution, for example an image, token or data table |
| Writes near its own path | The written path was traced and is an output file, never a script, skill file or setting |
| Generated or minified file | It was rebuilt from readable source at the same revision and matches. A comment saying that it is generated is not evidence |
| Invisible characters | The exact code points are listed and belong to normal emoji or a language that needs them |
| File named but missing | The name is an example, a user's file or an output; or the file exists at the pinned source revision, was read, and is listed with its identity |
| File not inspected or analysis limit | A reviewer read the whole file by hand and recorded its identity and any findings |

These never clear a finding: the package's own claims about itself, its author's reputation or popularity, a comment beside the line, a clean result from another version, or the scanner's overall recommendation. A finding that cannot be explained stays open. If a line would have to be removed for the package to be acceptable, the result is `ADAPT`, not a cleared finding.

Current content changes require re-review; previous semantic and scanner results remain historical at their original fingerprints.

## Evidence record

Persisted security evidence belongs under `registry/security/` and must bind to the exact scanned package.

At minimum record:

- canonical skill/source identity;
- exact source revision and package path;
- package fingerprint when available;
- scanner name, release, and exact scanner commit;
- scan mode and relevant gate options;
- scan timestamp;
- coverage/completeness state;
- extra rule file digest, and the reader isolation used (`full`, `partial` or `none`);
- risk score/severity/recommendation;
- active finding identifiers and dispositions;
- final security state;
- evidence location or report digest;
- reviewer and rationale when using `findings-reviewed`.

Do not copy volatile scan output into semantic verification fields.

## External host assessment policy

The repository owns no CI workflow, runner, script, scheduled job or scanner process. An authorized external host may scan relevant pinned packages using its own environment and the exact registered scanner commit. Preserve the actual target package identity, revision, scan arguments, complete coverage proof, severity/findings, report digest and resulting disposition under `registry/security/`.

A qualifying static assessment uses no LLM credentials, fails closed on active findings or incomplete analysis, and does not disclose private content or credentials to third parties without explicit authority. Host-generated reports are evidence only; do not imply a scan ran unless the host actually executed it. Historical CI results may be retained as dated evidence of their scanned versions, not as a current repository automation requirement.

## Package boundaries and incomplete engine references

Do not treat a repository-relative reference as if it were automatically bundled or scanned inside an engine skill. The [51-package first-party matrix](../registry/security/first-party-51-exact-package-security-coverage-20261104.json) reports **five engine procedures with incomplete historical scans**; the [exact reference-closure manifest](../registry/security/engine-five-reference-closure-20261104.json) pins **21 existing repository objects** at the reported missing-reference lines. Existing at the repository root **does not mean inspected** in an individual one-file engine package.

When an external scanner reports `reference_missing`, `referenced_uninspected` or `static_parse_limit`:

1. Identify the original complete package Git tree and the scanner's exact line, reference, analyzer and coverage exception.
2. Resolve a repo-root target only at an exact pinned revision. Distinguish actual files, directories, and instructional placeholders. Never follow a referenced path into an unapproved private host directory or remote account.
3. Determine whether the registered scanner's supported transitive/dependency mode can inspect all required references without changing the package being asserted. Record every target identity and observed coverage; do not equate a separately materialized closure bundle's tree with the original package's tree.
4. Reproduce parser/analysis limits on the same exact source before changing instructions or considering an updated scanner. A newer upstream fix is a hypothesis until it reproduces; changes to the canonical scanner version require owner-reviewed governance.
5. Retain `incomplete` until every uninspected item is explained under [Clearing a finding](#clearing-a-finding) and recorded as `findings-reviewed`, or a real authorized rerun passes both findings and completeness gates, with a report digest, exact root/closure identities, reviewed exceptions and independent behavioral acceptance where required.

For `engine/skills/skill-eval`, the historical pinned tool reported `static_patterns_tool_misuse` / `static_parse_limit` with **zero fully inspected files**. Reference existence alone cannot clear that failure. Do not change meaningful source instructions merely to silence a parser. The repo still owns no scanner runtime or CI.

Optional LLM-backed analysis requires separate authorization for any external data transmission.

## Backfill

Scanning beyond the [required cases](#when-a-scan-is-required), when risk or availability warrants, may prioritize:

1. first-party skills;
2. currently `verified` or `validated` third-party packages with executable components or consequential authority;
3. remaining unchanged-reuse candidates;
4. reference-only and rejected material only when a future decision makes the scan relevant.

Backfill changes security state only. It must not erase compatible provenance or semantic-review evidence.

## Failure handling

A scanner failure is evidence of uncertainty, not evidence of safety.

- scanner execution error -> `incomplete`;
- partial coverage -> `incomplete`;
- active unaccepted finding -> `failed`;
- package changed after scan -> `stale`;
- accepted false positive or bounded residual risk -> `findings-reviewed` with explicit rationale.

No score or source reputation dismisses a credible unresolved security finding. When a scan is attempted, its incomplete/failed outcome is preserved honestly, without rewriting an exact-version static content-review outcome.
