# Accounting & Finance 0.6.1 specialty depth challenge

Date: 2026-12-02. Parent #1043. Baseline 0f87c7f28dd9f7e3fdcbd2673a2b903328680ef6, package 6869a025ebc71cad32a060e68488e13ea37d4e51; candidate 1d66c194303d38fa8493eb7cb222bbbedc3ff281.

The 0.6.0 expansion is merged (#1044), all three PR workflows and Codex exact-head review passed. All fourteen scoped specialty families have workpaper routes; procedure presence does not prove depth. This bounded follow-up targets two concrete gaps in A05, A10 and A13: agent-dependent project discounting and aggregate-only reconciliation of independent item populations.

- discounted_cash_flows: bounded equal end-period signed cash flows, exact rational minor-unit calculation, caller-verified integer basis-point rate, final half-even rounding once, explicit output magnitude bound. No rate selection, irregular-date discounting, IRR or valuation certification. Synthetic nominal, signed, zero/negative-rate, rounding and input-limit regressions authored.
- population_ties: independent mapped IDs and signed amounts, deterministic order, missing-side null even when present amount is zero, duplicate rejection, per-item differences even when totals offset. No fuzzy matching, completeness proof, cutover approval or distribution authority. Synthetic nominal, offset/missing and invalid cases authored.

Existing arithmetic and controls preserved; 36 files, unchanged entrypoint length, version and overlay binding synchronized. 5 added CLI test methods and 4 added source cases; execution pending. No external dependencies, data, upstream code or standards text. Independent review pending, no native/paired/professional validation. #1043 remains open until depth and finite disposition review is complete. Do not advance to v0.7.0 merely on source-anchor checks.
