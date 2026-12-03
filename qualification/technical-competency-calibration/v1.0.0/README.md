# v1.0.0 final-version candidate — stable portable reference only

Issue #1086. Independent v0.9.0 ACCEPT_SCOPE: https://github.com/Knapp-Kevin/skillz/issues/1086#issuecomment-7392711718. Both optional LOW advisories are addressed. This is not an admitted or published release. Prior approval and compatibility evidence are exact-version historical evidence, not v1.0.0 evidence.

## Exact package

- Candidate SHA-256: 48d29c5472ae90388b8d9340855146148e967143a7702563fac80ec843ab6015
- Candidate ZIP Git blob: 540bbc1b3aae751dae59b1034bb354b245143a1c
- Extracted package Git tree (11 files, regular mode 100644): 49a65f6f8e47f31165a1c3908451f54e542ee01d
- SKILL.md Git blob: 647e46fcc8019a53386a34e6e685baa1ffa19e26
- Exact checker Git blob: 2c18d682c6f3b8c31fcef9daeb28b191bde6e69d; matches author read of current main.
- Candidate receipt contains each member's SHA-256 and Git blob identity; independently verify all.

## Changes since independently accepted v0.9.0

Seven modified, four unchanged, zero added or removed. Version metadata and safe fallback in SKILL.md; inline same-topic/new-context guards in calibration and compiler A rows; closed optional version-2 preferences schema with skill ID, base version and package tree identity, fictional example and explicit independently verified installed identity/legacy migration/atomic consent rules; six defined acceptance scenarios A10-01..06. The seven allowed presentation values are unchanged. Do not mistake valid schema shape for identity verification, use fictional example as a live overlay, invent a tree hash or silently migrate. No runtime dependency added; unknown identity disables stored overlays, not the skill.

## Execution

Inspect runner and tests first. In a restricted isolated tempdir run the exact staged `python3 -I -B run_compat.py --checker /absolute/path/to/pinned/host_compat.py --out /absolute/path/to/new/compatibility-result.json`. Reconcile checker pin with current main; do not silently substitute.

For the final static tests, copy contract-tests.py to a tempdir and copy:
- ../v0.9.0/candidate.zip to technical-competency-calibration-v0.9.0.zip
- candidate.zip to technical-competency-calibration-v1.0.0.zip
- candidate-receipt.json to technical-competency-calibration-v1.0.0-receipt.json

Use Python 3, Git and available jsonschema (Draft202012Validator). Run `python3 -I -B contract-tests.py`; author observed 9/9 PASS. These are maintenance-only tools, not shipped runtime dependencies. If dependencies unavailable, report explicitly; no fabricated test results.

Recompute the package tree and inspect seven changed files against v0.9.0, check preservation of unchanged members and all prior material invariants. Pay special attention to independent expected identity, legacy/mismatched overlay rejection, valid-shape wrong-tree rejection, no identity self-reference, no guessing hash, safe current-session fallback, exact proposal and atomic conditional mutation, and inline/new-context export guards. Verify current governance and any required rubric record; do not invent a score for uninspected material. Report exact-version compatibility results, independent delta adjudication, and ACCEPT_SCOPE / REMEDIATE / HOLD to issue #1086.

Behavioral and comparative pilot, native execution, professional validation, consumer acceptance and psychometric claims remain NOT_RUN/NOT_ESTABLISHED. No modifications, registry edits, PR, merge or publication by reviewer; author retains integration/delivery.
