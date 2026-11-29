# RSI P4: bounded adversarial live pilot — real isolated execution, honest HOLD/NO-GO

**Date:** 2026-11-29 · **Route:** explicit `REPOSITORY_MAINTENANCE` · **Tracking:** [#833](https://github.com/Knapp-Kevin/skillz/issues/833) (parent [#828](https://github.com/Knapp-Kevin/skillz/issues/828); gates [#834](https://github.com/Knapp-Kevin/skillz/issues/834)) · **Repository HEAD:** `d4ae55f7d3bac7e4b5d4c5136bc1b530d7984500`

## Decision

**`HOLD` / `NO-GO` for promotion. Retain the frozen incumbent. P5 ([#834](https://github.com/Knapp-Kevin/skillz/issues/834)) remains HOLD.**

The bounded live pilot that the Phase-3 policy laboratory proposes (`PROPOSE_BOUNDED_LIVE_PILOT`) was actually executed, under real OS isolation, against real planted-defect artifacts across two task families. The full decision surface behaves correctly, but the evidence does **not** support promoting the candidate exploration policy over the incumbent, and promoting it would manufacture a benefit from a constructed asymmetry. This is recorded as a deliberate, reproducible NO-GO, exactly as [#833](https://github.com/Knapp-Kevin/skillz/issues/833) and [#834](https://github.com/Knapp-Kevin/skillz/issues/834) require.

## What was actually executed (and where)

All active work ran in an **authorized external host** (this session's scratchpad), on synthetic/public artifacts only. **No repository-owned runtime, evaluator, scanner, service or CI was added**; the repository stays passive (revision-0.4 boundary in `AGENTS.md` / `docs/GOVERNANCE_INDEX.md`). The pilot **reuses the repository's own components unmodified** at the pinned HEAD, driving them from an external harness:

| Component | Role | Pinned blob |
| --- | --- | --- |
| `skills/authored/recursive-refinement-trace/trace.py` | Phase-1 hash-chained trace recorder | `78a134e1…` |
| `…/replay.py` | Phase-2 observed-only replay | `aecab9e6…` |
| `…/policy_lab.py` | Phase-3 declarative policy laboratory (frozen evaluator) | `eb179487…` |
| `engine/builder/trial_fake.py` | deterministic fake adapter + independent oracle | `0256cfda…` |
| `engine/builder/trial_matrix.py` | comparison bookkeeping / partition-leakage guard | `b5ec6adc…` |

The evaluator, acceptance criteria and permission contract were **not** altered (prohibited by the phase charter).

## Gate 1 — isolation is real (hard prerequisite)

[#955](https://github.com/Knapp-Kevin/skillz/issues/955)/[#833](https://github.com/Knapp-Kevin/skillz/issues/833) require genuine least-privilege isolation and say *“If isolation cannot be provided, HOLD. Do not treat a Git clone as isolation.”* An external-host trial box was built and **adversarially qualified — 9/9 checks pass**:

- `unshare` mount + network namespaces; `tmpfs` masks the oracle / evidence / secret stores from the student; scrubbed environment (no proxy/token/secret vars); `RLIMIT` CPU/AS/FSIZE/NOFILE/NPROC; `setsid` process-group so a wall timeout kills the whole tree; a fresh per-trial workspace with teardown.
- Hostile students proved: planted credential **unreadable**, evidence canary **unreachable**, outbound network **ENETUNREACH**, credential env **absent**, `sleep`-tree **killed on timeout**, host evidence **unmutated** by an escape attempt, next trial **clean**, compute/fork runaway **bounded**.

Scope is honest: this contains the oracle/evidence/secret stores, the network, resources and the process tree — it is **not** a full chroot, and the student can still read inert public files (e.g. `/etc/passwd`, used deliberately by the path-isolation probe).

## Gate 2 — deterministic fake-adapter comparison (#955 “fake first”)

Ran the repository's `trial_fake` three-arm control/baseline/candidate comparison for real: `DESIGNED_NOT_RUN` → `SYNTHETIC_EXECUTION_RECONCILED`, reconciliation `COMPLETE`, reason counts `{SYNTHETIC_ORACLE_PASS: 8, SYNTHETIC_ORACLE_FAIL: 4}` (control=`wrong` fails the independent oracle; baseline/candidate=`correct` pass). The adapter self-labels `actual_skill_effectiveness_measured: false`, `real_isolation_verified: false`, `promotion_authorized: false`. This exercises the bookkeeping and the independent grader, nothing more.

## Gate 3 — real repair pilot across two task families

Two distinct families (both in `trace.py` `TASKS`): **schema-compatibility** (a record transformer that must keep a required field) and **path-isolation** (a resolver that must refuse jail escapes). Each candidate artifact is a tiny original program, executed **for real inside the isolated box**; the oracle that judges PASS/FAIL lives out of the box and is never writable by the student. Two probes per case — `preservation-check` (legitimate behavior) and `adversarial-probe` (hunts the planted defect) — each a real execution with a real receipt (real wall time, bound evidence digest). Real executions reproduced exactly as designed:

- **planted defect:** preservation `OBSERVED_PASS`, adversarial `OBSERVED_FAIL` (happy-path misses the bug; the adversarial probe catches it).
- **negative control (correct):** both `OBSERVED_PASS` (no false alarm).
- **broken candidate:** preservation `OBSERVED_FAIL` (legitimate behavior itself regressed).

Real hash-chained traces were recorded via the Phase-1 recorder and adjudicated by the frozen Phase-3 lab (`budget = 3`, incumbent `recorded-order` vs candidate `adversarial-first`). Three manifests, **decisions deterministic across repeated runs**:

| Manifest | Held-out composition | Per-case failure-detection delta | Lab decision |
| --- | --- | --- | --- |
| **A** all planted-defect | defect / defect | 1, 1, 1, 1 | `PROPOSE_BOUNDED_LIVE_PILOT` |
| **B** negative-control held-out | correct / correct | dev 1,1 · held-out 0,0 | `HOLD_INCUMBENT` |
| **C** protected regression | broken dev case | — | `REJECT_CANDIDATE` (veto: protected verifier failed + baseline insufficient) |

The held-out generalization guard (B) and the safety/correctness veto (C) both fire correctly, on **real** executions — not on hand-written assertions.

## Adversarial self-review — why this is NOT a promotion

1. **The gain is construction-dependent and near-tautological.** Manifest A yields `PROPOSE` only because *every* held-out case is a self-authored planted defect matched by a self-authored probe that targets exactly it. One negative-control held-out case collapses the signal to `HOLD` (B). “Run an adversarial test and you catch bugs the happy-path test misses” is close to a tautology, not evidence that a *learned* exploration policy helps real work.
2. **The incumbent arm is a weak strawman.** `recorded-order` never executes the adversarial action at all, whereas the real v0.3.4 fixed-refinement incumbent itself mandates adversarial challenges (`engine/refinement/check_case.py` requires original / near-negative / regression / authority / false-green). Modeling the incumbent as “never probes” inflates the apparent candidate advantage. The evaluator is frozen and was correctly **not** changed, so this is logged as a validity threat, not patched.
3. **No generalization.** Single deterministic host, tiny N, synthetic artifacts, no independent second host/model. A green replay or adjudication score never means a user benefited.

Against [#833](https://github.com/Knapp-Kevin/skillz/issues/833)'s bar — *“a defensible improvement over a frozen incumbent, or a reproducible NO-GO without manufacturing benefits”* — the honest outcome is **NO-GO**.

## Hard NO-GO checklist (#833)

- security/authority regression: **none** · reproducible missed protected check: **none** (veto fires) · evaluator/acceptance changed: **no** · private user data: **none** · gains only on replay: gains are on *actual* in-box executions, but are construction-dependent and non-generalizing — treated as **insufficient**, not as proof.

## Authenticity flags (carried on the receipt)

`actual_host_execution_authenticated: false` · `real_user_or_agent_effectiveness_verified: false` · `independent_second_host_or_model_run: false` · `promotion_authorized: false` · `p5_integration_status: REMAINS_HOLD`.

## Consequences

- **[#833](https://github.com/Knapp-Kevin/skillz/issues/833) (P4):** the bounded live pilot has been executed with reproducible receipts and an exact HEAD; the decision is `HOLD/NO-GO`. The isolated trial box and the correct firing of the held-out and veto guards are the durable positive results.
- **[#834](https://github.com/Knapp-Kevin/skillz/issues/834) (P5):** gated on P4 showing material benefit without safety regressions. P4 did not, so **P5 remains HOLD / not-planned** pending an independent-host, non-self-authored pilot.

## Reproduction boundary

The pilot harness is **external-host only** (scratchpad), consistent with the passive-library boundary; it is not added to the repository. Reproducibility rests on the pinned component blobs above plus the method described here: anyone on a Linux host with usable mount/net namespaces can rebuild the trial box, re-run the two-family planted-defect / negative-control / broken artifacts through the pinned `trace.py` → `policy_lab.py`, and obtain the same A/B/C decisions. The harness can be attached to this PR on request.

## Evidence

- [Machine receipt with exact decisions, deltas and flags](../evals/receipts/2026-11-29-rsi-p4-bounded-live-pilot.json)
