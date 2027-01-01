# Internal evidence-integrity review

Use with explicit authority on first-party work. This is a separate governance lens, not proof of BLA adoption or misconduct. Do not weaken valid controls to make investigations easier. Review a pinned revision with existing holds intact; baseline before change.

| Failure class | Benign or accidental analogue | Verification and correction |
|---|---|---|
| Conflicting evidence | stale generated docs, duplicate policy/manifest, inconsistent source/release version | Compare canonical authority and exact revision/hash; retire or label superseded copies, link generated output to source. |
| Synthetic evidence confused with live facts | test fixtures, mocks, simulated telemetry, illustrative benchmarks in production-facing evidence | Trace provenance and label synthetic vs measured; verify actual execution independently. |
| Resource exhaustion | oversized generated data, duplicated logs, recursive graphs, unconstrained tool output | Measure bounded input size, elapsed time and truncation; preserve canonical narrow views, pagination and explicit incomplete statuses. |
| Agent instruction ambiguity | contradictory AGENTS/README policies, stale instructions, embedded third-party prompt directives | Map authority and scope; distinguish instructions from data; isolate untrusted content and never execute it. |
| Misleading runtime observation | stale source maps, mismatched symbols, error suppression, debug-dependent telemetry | Test same revision and supported modes with independent first-party observations; label discrepancies. |
| False assurance | scanner pass interpreted as functional parity, modeled benefit presented as measured, suppressed failures | Require explicit coverage, unknowns, representative tests and reproducible receipts. |

Record target, authoritative source, contradictory evidence locations, reproduction steps restricted to authorized first-party metadata or fixtures, impact, measured baseline, proposed correction and verification gates. Separate observable facts from conclusions. Do not introduce agent-directed decoys or intentionally waste tokens to demonstrate the risk. Propose targeted fixes, and change repositories or governance rules only with appropriate authorization. Track confirmed defects separately from suspected risks.
