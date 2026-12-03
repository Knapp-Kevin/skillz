# v0.9.0 release candidate — stable portable reference scope only
Issue #1086. Owner responded "proceed" after the explicit reference-only scope proposal. Comparative pilot remains NOT_RUN and is excluded from acceptance; no claims of psychometric validity, native behavior, comparative effectiveness, consumer acceptance or professional validation.

Exact candidate SHA-256: e1694a3fc2b84b04415b46a412274d6e65914642de961defda5eee73dd20f802
SKILL.md SHA-256: 05cbd4e3ea97b0137d8317a9d600f4fd260ca2cf6555793b069e3c425017c63f
Baseline v0.8.0: 8e70c9cf52cdaa1c4b10134d124af6ee0a40304d0d731f6f12d8d63a6557b1c8 (official static checker PASS; does not transfer to v0.9.0).
Checker Git blob: 2c18d682c6f3b8c31fcef9daeb28b191bde6e69d (author verified main again).
Candidate receipt provides all 11 member hashes. Compare exact archive members against baseline. Only three members changed: SKILL.md, references/instruction-generation.md and references/acceptance-cases.md. F08-01 residual guard is now explicit for equivalent skip-basics wording and compressed handoffs; four new defined cases.

Run staged run_compat.py with --checker /absolute/path/to/pinned/host_compat.py --out /absolute/path/to/new/result.json in isolated environment. Preserve actual all-host results and no native claims.

To reproduce six author-side static successor tests, in an isolated temporary directory copy contract-tests.py, copy ../v0.8.0/candidate.zip to technical-competency-calibration-v0.8.0.zip, copy candidate.zip to technical-competency-calibration-v0.9.0.zip, copy candidate-receipt.json to technical-competency-calibration-v0.9.0-receipt.json. Run python3 -I -B contract-tests.py. These tests do not establish behavior.

Then independently inspect every package file, exact current governance, originality/differentiation, assessment and compiler edge cases, consent, preference lifecycle, portability, feedback, authority boundaries and F08-01 remediation. Do not infer independent review acceptance from static checker PASS. Post ACCEPT_SCOPE / REMEDIATE / HOLD with concrete findings and exact identities to issue #1086. No edits, PR, merge, registry, publication, promotion or release authorized. Candidate is not admitted; no pilot role cards or reviewer oracles staged.
