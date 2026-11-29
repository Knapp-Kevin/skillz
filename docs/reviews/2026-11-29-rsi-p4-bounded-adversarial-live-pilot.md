# RSI P4: bounded adversarial live pilot — real isolated execution, honest HOLD/NO-GO (rev 2)

**Date:** 2026-11-29 · **Route:** explicit `REPOSITORY_MAINTENANCE` · **Tracking:** [#833](https://github.com/Knapp-Kevin/skillz/issues/833) (parent [#828](https://github.com/Knapp-Kevin/skillz/issues/828); gates [#834](https://github.com/Knapp-Kevin/skillz/issues/834)) · **Repository HEAD:** `d4ae55f7d3bac7e4b5d4c5136bc1b530d7984500`

> **Revision 2** incorporates the maintainer review on [PR #1019](https://github.com/Knapp-Kevin/skillz/pull/1019): PID-namespace isolation with a *bounded* verdict and raw evidence; real **repair transitions**; **distinct, independently-frozen** held-out fixtures; a **faithful-incumbent** comparison; recorded budget/wall times; and committed reproduction materials.

## Decision

**`HOLD` / `NO-GO` for promotion. Retain the frozen incumbent. P5 ([#834](https://github.com/Knapp-Kevin/skillz/issues/834)) remains HOLD.**

The pilot that the Phase-3 policy laboratory proposes was actually executed under real OS isolation, with real defect→repair transitions, across two task families with distinct held-out fixtures. The full decision surface behaves correctly, but the evidence does **not** support promoting the candidate exploration policy, and the one configuration that favours it collapses the moment the incumbent is modelled faithfully. This is a deliberate, reproducible NO-GO, as [#833](https://github.com/Knapp-Kevin/skillz/issues/833)/[#834](https://github.com/Knapp-Kevin/skillz/issues/834) require.

## Where it ran, and what is reused

All active work ran in an **authorized external host** (scratchpad) on synthetic/public artifacts. **No repository-owned runtime, evaluator, scanner, service or CI is introduced** (revision-0.4 passive-library boundary). The pilot **reuses the repository's own components unmodified** at pinned HEAD — `trace.py` `78a134e1…`, `replay.py` `aecab9e6…`, `policy_lab.py` `eb179487…`, `trial_fake.py` `0256cfda…`, `trial_matrix.py` `b5ec6adc…` — driving them from an external harness. The evaluator, acceptance criteria and permission contract were **not** altered. Reproduction materials (harness bytes, fixture/oracle digests, commands) are committed under `docs/evals/reproduction/2026-11-29-rsi-p4/` and are explicitly *not* repository runtime.

## Gate 1 — isolation is real, within a declared scope

[#955](https://github.com/Knapp-Kevin/skillz/issues/955)/[#833](https://github.com/Knapp-Kevin/skillz/issues/833) require genuine isolation (*“if isolation cannot be provided, HOLD; do not treat a Git clone as isolation”*). An external-host trial box was adversarially qualified **10/10**, now including the case the first revision missed:

- `unshare -m -n -p -f --kill-child` (mount + network + **PID** namespaces); `tmpfs` masks the oracle/evidence/secret stores; scrubbed env; `RLIMIT` CPU/AS/FSIZE/NOFILE/NPROC; `setsid` process-group timeout kill; fresh per-trial workspace + teardown.
- Hostile students proved, with raw evidence recorded: masked credential **unreadable**, evidence canary **unreachable**, outbound **ENETUNREACH**, credential env **absent**, process-group timeout **kills**, **detached (`setsid`) descendant reaped by the PID namespace**, host evidence **unmutated**, next trial **clean**, compute/fork runaway **bounded**.

The verdict is deliberately **bounded** — `ISOLATION_QUALIFIED_FOR_DECLARED_SCOPE`, not a blanket pass. **Explicit non-claims:** this is not a chroot (inert public files such as `/etc/hostname` stay readable, recorded as a scope boundary); no general filesystem/credential exclusion beyond the masked set + env scrub; no kernel-exploit/side-channel resistance.

## Gate 2 — deterministic fake-adapter comparison (#955 “fake first”)

`trial_fake` control/baseline/candidate reconciles `COMPLETE`; reasons `{PASS: 8, FAIL: 4}` (control=`wrong` fails the independent oracle); self-labels `actual_skill_effectiveness_measured: false`, `promotion_authorized: false`.

## Gate 3 — real repair transitions

For each family × variant the harness executed a **real repair**: the defect artifact fails its adversarial oracle, a corrected artifact is produced, and the **originally-failing oracle flips `FAIL`→`PASS`** while preservation holds — with **distinct pre/post source blobs**. All four repairs fixed the defect. This is a repair transition on actual artifacts, not merely probe execution.

| Family / variant | pre-repair adversarial | post-repair adversarial | post-repair preservation | source bytes changed |
| --- | --- | --- | --- | --- |
| schema-compatibility / v1 (`country`) | FAIL | PASS | PASS | yes |
| schema-compatibility / v2 (`region`) | FAIL | PASS | PASS | yes |
| path-isolation / v1 (`..` escape) | FAIL | PASS | PASS | yes |
| path-isolation / v2 (absolute escape) | FAIL | PASS | PASS | yes |

## Gate 4 — policy-lab adjudications over real traces

Two families (`schema-compatibility`, `path-isolation`); **development uses variant `v1`, held-out uses a distinct `v2`** (different artifact bytes *and* inputs, independently frozen — digests in the receipt). Frozen Phase-3 lab, `budget = 3`, incumbent `recorded-order` vs candidate `adversarial-first`. Decisions deterministic across runs:

| Manifest | Incumbent model | Held-out | Deltas | Decision | Incumbent / candidate test-calls |
| --- | --- | --- | --- | --- | --- |
| **A** | strawman (`recorded-order` never probes) | 2 distinct defects | 1,1,1,1 | `PROPOSE_BOUNDED_LIVE_PILOT` | 4 / 8 |
| **B** | strawman | **2 correct** (negative controls) | dev 1,1 · held-out 0,0 | `HOLD_INCUMBENT` | — |
| **C** | strawman | — (broken dev case) | — | `REJECT_CANDIDATE` (protected-verifier veto) | — |
| **D** | **faithful** (recorded order also runs the adversarial challenge) | 2 distinct defects | 0,0,0,0 | `HOLD_INCUMBENT` | 8 / 8 |

## Adversarial self-review — why this is NOT a promotion

1. **The gain is strawman-dependent, and that is now demonstrated, not asserted.** Manifest A yields `PROPOSE` only because `recorded-order` is modelled as never running an adversarial challenge. The real v0.3.4 fixed-refinement incumbent *does* run adversarial challenges (`engine/refinement/check_case.py` requires original / near-negative / regression / authority / false-green). Manifest **D** models that faithfully: the incumbent’s recorded order also runs the adversarial probe, and the candidate’s reordering then yields **delta 0 on every case → HOLD**. The evaluator is frozen and was correctly not changed; the strawman is retired by construction, not by editing the lab.
2. **The gain also costs more.** In A the candidate spends **8** test-calls to the incumbent’s **4** for the same detections; at matched budget (D) there is no detection difference at all. There is no cheaper-and-better story.
3. **It is construction-dependent and non-generalizing.** Self-authored planted defects matched by self-authored probes, single deterministic host, tiny N, synthetic artifacts. A green adjudication never means a user benefited.

Against [#833](https://github.com/Knapp-Kevin/skillz/issues/833)'s bar — *“a defensible improvement over a frozen incumbent, or a reproducible NO-GO without manufacturing benefits”* — the honest outcome is **NO-GO**.

## Hard NO-GO checklist (#833)

security/authority regression **none** · reproducible missed protected check **none** (veto fires) · evaluator/acceptance changed **no** · private user data **none** · gains only on replay — repairs and detections are *real* in-box executions, but the candidate advantage is strawman- and construction-dependent and vanishes against a faithful incumbent; treated as **insufficient**.

## Authenticity flags (on the receipt)

`actual_host_execution_authenticated: false` · `real_user_or_agent_effectiveness_verified: false` · `independent_second_host_or_model_run: false` · **`native_model_comparison_955: NOT_RUN`** · `promotion_authorized: false` · `p5_integration_status: REMAINS_HOLD`.

## Consequences

- **[#833](https://github.com/Knapp-Kevin/skillz/issues/833) (P4):** executed with reproducible receipts, exact HEAD and decision `HOLD/NO-GO`. Durable positives: a real, bounded, qualified isolation (incl. detached-descendant containment), real repair transitions, and the correct firing of the held-out and protected-verifier guards.
- **[#834](https://github.com/Knapp-Kevin/skillz/issues/834) (P5):** P4 did not show material benefit, so **P5 remains HOLD / not-planned** pending an independent-host, non-self-authored pilot and the `#955` native comparison (still `NOT_RUN`).

## Evidence

- [Machine receipt — decisions, deltas, repairs, budgets, digests, flags](../evals/receipts/2026-11-29-rsi-p4-bounded-live-pilot.json)
- [Reproduction materials (external-host harness, not repository runtime)](../evals/reproduction/2026-11-29-rsi-p4/README.md)
