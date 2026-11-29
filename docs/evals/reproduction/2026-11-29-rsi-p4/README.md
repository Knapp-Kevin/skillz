# RSI P4 bounded live pilot — cleared synthetic reproduction materials

**Date:** 2026-11-29 · **Pilot:** `rsi-p4-bounded-adversarial-live-pilot` (revision 3) · **Tracking:** [#833](https://github.com/Knapp-Kevin/skillz/issues/833)

## What this is — and what it is NOT

External-host reproduction evidence attached at the maintainer's request on PR #1019. It is **not repository runtime**: nothing in `skillz` or its CI imports or invokes it. It runs only when an authorized external host runs it by hand, on public-synthetic fixtures, consistent with the revision-0.4 passive-library boundary. The repository's own components are reused **unmodified** from their pinned blobs; the harness only drives them.

## Contents

- `harness/trialbox.py` — the external-host trial box (mount+net+pid namespaces, masked stores, scrubbed env, rlimits, process-group timeout kill, per-trial reset). **Observed containment of cooperative synthetic commands only — NOT a security boundary; do not run untrusted code in it.**
- `harness/qualify_trialbox.py` — the 10 observed-containment checks with raw evidence, a bounded verdict, and explicit non-claims.
- `harness/pilot_cases.py` — the two families' original synthetic artifacts, distinct per split (`v1` development / `v2` held-out), repair (`correct`) targets, and out-of-box oracles.
- `harness/run_pilot.py` — the orchestrator (isolation checks → fake-adapter comparison → real repair transitions → real-execution traces → policy-lab adjudications A/B/C/D).
- `cleared-run-output.json` — the full cleared JSON from one run (what the receipt summarizes). The raw per-node hash-chained trace JSONL is **ephemeral** (written to a private mode-0700 trace root torn down after each run) and regenerable from the harness; it is not retained and not invented.
- Machine receipt: `../../receipts/2026-11-29-rsi-p4-bounded-live-pilot.json`.

## How to reproduce

The harness imports the pinned repository components by relative path (see the two `sys.path.insert` lines at the top of `run_pilot.py`). To reproduce:

1. Check out `skillz` at the pinned commit into a working directory `W`:
   `git -C W clone <skillz> . && git -C W checkout d4ae55f7d3bac7e4b5d4c5136bc1b530d7984500`
2. Place this `harness/` directory at `W/tools/` **or** edit the two `sys.path.insert` lines in `run_pilot.py` so they point at, respectively, `…/skills/authored/recursive-refinement-trace` and `…/engine/builder` inside your checkout `W`. (In the original run the checkout lived at a sibling `main-wt/` beside the harness; adjust to your layout.)
3. On a Linux host with usable mount/net/PID namespaces (the original run was root-in-container; a non-root reproducer needs working unprivileged user namespaces):

```
python3 harness/qualify_trialbox.py   # -> OBSERVED_CONTAINMENT_CHECKS_PASSED_SYNTHETIC_ONLY, 10/10
python3 harness/run_pilot.py          # -> full JSON; A=PROPOSE, B/D=HOLD, C=REJECT (deterministic)
```

Decisions and per-case failure-detection deltas are deterministic across runs; wall times are real and vary.

## Scope and honesty boundary

- **Real:** observed containment of cooperative synthetic commands within the declared scope; in-box artifact executions; out-of-box oracle judgments; defect→repair transitions (originally-failing oracle flips FAIL→PASS, distinct blobs); hash-chained traces/receipts; measured wall times and budget consumption.
- **NOT real / NOT claimed:** any model or agent was run; the candidate "policy" is a deterministic verification-order procedure; a "repair" is a prewritten-program swap (not agent repair or policy learning); per-arm budget/wall figures are replay-selected sums over one observed trace, not independent workflow runs; manifest D is a matched-replay sensitivity control, not an end-to-end incumbent run; the evaluator hash is a synthetic placeholder; the trial box is **not** a security boundary and the `#955` isolation gate stays HOLD; `#955` native model comparison remains `NOT_RUN`; no promotion is authorized.
