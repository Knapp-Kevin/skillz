# RSI P4: bounded adversarial pilot — real isolated execution, honest HOLD/NO-GO (rev 3)

**Date:** 2026-11-29 · **Route:** explicit `REPOSITORY_MAINTENANCE` · **Tracking:** [#833](https://github.com/Knapp-Kevin/skillz/issues/833) (parent [#828](https://github.com/Knapp-Kevin/skillz/issues/828); gates [#834](https://github.com/Knapp-Kevin/skillz/issues/834)) · **Repository HEAD:** `d4ae55f7d3bac7e4b5d4c5136bc1b530d7984500`

> **Revision history.** r1: first pilot. r2: PID-namespace containment, real repair transitions, distinct held-out, faithful-incumbent comparison. **r3: honesty/labeling corrections from the second maintainer review on [PR #1019](https://github.com/Knapp-Kevin/skillz/pull/1019)** — isolation rescoped from "qualified security containment" to *observed* containment of synthetic commands; manifest D relabelled a matched-replay sensitivity control; repairs labelled prewritten-program substitution; evaluator hash marked a synthetic placeholder; raw qualification and a cleared run output committed.

## Decision

**`HOLD` / `NO-GO` for promotion. Retain the frozen incumbent. P5 ([#834](https://github.com/Knapp-Kevin/skillz/issues/834)) should be closed as *not planned* per its own criteria.**

This is a deliberate, reproducible insufficient-evidence result, not a failed attempt to show benefit. The decision surface works; the lone configuration that favours the candidate is an artifact of recorded order and disappears under a matched-replay control.

## Where it ran, and what is reused

All active work ran in an **authorized external host** (scratchpad) on synthetic/public artifacts. **No repository-owned runtime, evaluator, scanner, service or CI is introduced.** The pilot reuses the repository's own components **unmodified** at pinned HEAD — `trace.py` `78a134e1…`, `replay.py` `aecab9e6…`, `policy_lab.py` `eb179487…`, `trial_fake.py` `0256cfda…`, `trial_matrix.py` `b5ec6adc…`. The evaluator, acceptance criteria and permission contract were not altered. Reproduction materials (harness bytes, fixture/oracle digests, a cleared run output, commands) are committed under `docs/evals/reproduction/2026-11-29-rsi-p4/` and are explicitly **not** repository runtime.

## What is REAL vs what is a replay projection (read this first)

- **Real executions:** `build_trace()` runs all three probes (preservation, adversarial, preservation-recheck) **once per case, regardless of policy**, inside the trial box, judged by an out-of-box oracle. Repair transitions are real program runs.
- **Replay projection:** the policy lab then **replays** that one observed trace under `recorded-order` vs `adversarial-first`. Per-arm **test-call and wall-ms figures are replay-selected sums over the same observed executions — not two independently executed end-to-end workflows.** The incumbent arm is a projection over recorded nodes, not a separate run of the real v0.3.4 fixed-refinement workflow.
- **Not agentic:** a "repair" swaps in a prewritten corrected program; no agent performs the repair and no policy is learned. The manifest `evaluator_sha256` is a **synthetic placeholder** (hash of a label); the evaluator *procedure* is pinned via the `policy_lab.py` blob.

## Gate 1 — observed containment of synthetic commands (NOT a security qualification)

An external-host trial box passed **10/10** observed-containment checks (raw evidence on the receipt), including detached-descendant reaping via a PID namespace (`unshare -m -n -p -f --kill-child`). But this is deliberately **not** a security boundary and is scoped accordingly:

- verdict `OBSERVED_CONTAINMENT_CHECKS_PASSED_SYNTHETIC_ONLY`, on **cooperative synthetic commands only**;
- the student runs as **root with mount privilege** in its namespace, so a hostile process could `umount`/remount the tmpfs mask — the mask protects writes and hides the evidence store, it is not tamper-proof; the harness's own oracle *source* is readable; it is not a chroot; `RLIMIT_NPROC` is best-effort and no fork-bomb test is run;
- therefore the **[#955](https://github.com/Knapp-Kevin/skillz/issues/955) isolation gate stays `HOLD`**: do not run untrusted agents in this box.

## Gate 2 — deterministic fake-adapter comparison (#955 "fake first")

`trial_fake` control/baseline/candidate reconciles `COMPLETE`; reasons `{PASS: 8, FAIL: 4}`; self-labels no skill effectiveness and no promotion.

## Gate 3 — real repair transitions (program substitution)

For each family × variant: the defect fails its adversarial oracle; a **prewritten corrected program** is substituted; the **originally-failing oracle flips `FAIL`→`PASS`** while preservation holds; the source blob changes. All four pass. This demonstrates real oracle/repair wiring — not an agent repairing anything.

| Family / variant | pre adversarial | post adversarial | post preservation | blob changed |
| --- | --- | --- | --- | --- |
| schema / v1 (`country`) | FAIL | PASS | PASS | yes |
| schema / v2 (`region`) | FAIL | PASS | PASS | yes |
| path / v1 (`..` escape) | FAIL | PASS | PASS | yes |
| path / v2 (absolute escape) | FAIL | PASS | PASS | yes |

## Gate 4 — policy-lab adjudications over the recorded traces

Development uses `v1`, held-out a **distinct** `v2` (different artifact bytes and inputs; digests on the receipt). `budget = 3`, incumbent `recorded-order` vs candidate `adversarial-first`. Deterministic across runs.

| Manifest | Incumbent model | Held-out | Deltas | Decision | test-calls (inc/cand) |
| --- | --- | --- | --- | --- | --- |
| **A** | strawman (recorded order never probes) | 2 distinct defects | 1,1,1,1 | `PROPOSE_BOUNDED_LIVE_PILOT` | 4 / 8 |
| **B** | strawman | **2 correct** negative controls | dev 1,1 · held-out 0,0 | `HOLD_INCUMBENT` | — |
| **C** | strawman | — (broken dev case) | — | `REJECT_CANDIDATE` (protected-verifier veto) | — |
| **D** | **matched replay** (recorded order also probes) | 2 distinct defects | 0,0,0,0 | `HOLD_INCUMBENT` | 8 / 8 |

The A test-call figures (4 vs 8) are replay-selected sums, not separate workflow costs; D is a matched-replay **sensitivity control**, not an end-to-end incumbent run.

## Adversarial self-review — why this is NOT a promotion

1. **The gain is a recorded-order artifact.** A yields `PROPOSE` only because `recorded-order` is modelled as never running an adversarial challenge. The real v0.3.4 incumbent *does* run adversarial challenges. Manifest D records the adversarial challenge first; both policies then replay the same path and the delta is **0 everywhere → HOLD**.
2. **Even as a projection, it is not "cheaper".** A's replay-selected sums are 8 (candidate) vs 4 (incumbent); at matched replay (D) they are equal and the detection difference is nil.
3. **Construction-dependent, non-generalizing, non-agentic.** Self-authored planted defects and probes, prewritten repairs, single deterministic host, tiny N. A green adjudication never means a user benefited; `#955` native model/agent comparison is `NOT_RUN`.

Against [#833](https://github.com/Knapp-Kevin/skillz/issues/833)'s bar — *"a defensible improvement over a frozen incumbent, or a reproducible NO-GO without manufacturing benefits"* — the honest outcome is **NO-GO**. Manifest A is retained only as an explicitly-labelled invalid-comparator / negative methodology control.

## Hard NO-GO checklist (#833)

security/authority regression **none** · reproducible missed protected check **none** · evaluator/acceptance changed **no** · private user data **none** · gains only on replay — detections/repairs are real in-box executions, but the candidate advantage is a recorded-order replay artifact and construction-dependent; **insufficient**.

## Authenticity flags (on the receipt)

`actual_host_execution_authenticated: false` · `real_user_or_agent_effectiveness_verified: false` · `independent_second_host_or_model_run: false` · `isolation_security_qualification: NOT_CLAIMED (955 HOLD)` · `native_model_comparison_955: NOT_RUN` · `promotion_authorized: false` · `p5_integration_status: NO_GO_CLOSE_834_AS_NOT_PLANNED`.

## Consequences

- **[#833](https://github.com/Knapp-Kevin/skillz/issues/833) (P4):** a bounded insufficient-evidence / NO-GO experiment, with reproducible receipts, exact HEAD, decision, and committed reproduction materials.
- **[#834](https://github.com/Knapp-Kevin/skillz/issues/834) (P5):** P4 is NO-GO, so per #834's own text ("close as not planned on P4 NO_GO") it should be **closed as not planned**, with this evidence linked, rather than left conditionally open. (Issue closure is the maintainer's to make.)
- **[#955](https://github.com/Knapp-Kevin/skillz/issues/955):** native model/host evaluation and a real isolation security gate remain separate and `NOT_RUN` / `HOLD`.

## Evidence

- [Machine receipt — decisions, deltas, repairs, raw qualification, budgets, digests, labels, flags](../evals/receipts/2026-11-29-rsi-p4-bounded-live-pilot.json)
- [Reproduction materials + cleared run output (external-host harness, not repository runtime)](../evals/reproduction/2026-11-29-rsi-p4/README.md)
