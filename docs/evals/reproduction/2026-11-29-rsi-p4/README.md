# RSI P4 bounded live pilot — cleared synthetic reproduction materials

**Date:** 2026-11-29 · **Pilot:** `rsi-p4-bounded-adversarial-live-pilot` (revision 2) · **Tracking:** [#833](https://github.com/Knapp-Kevin/skillz/issues/833)

## What this is — and what it is NOT

This directory is **external-host reproduction evidence**, attached at the maintainer's request on PR #1019. It is **not repository-owned runtime**: nothing here is imported by the repository, by any authored skill, or by CI, and no `skillz` code path invokes it. It runs only when an authorized external host runs it by hand, on public-synthetic fixtures, consistent with the revision-0.4 passive-library boundary. The repository's own components are **reused unmodified** from their pinned blobs (see the receipt); the harness only drives them.

## Contents

- `harness/trialbox.py` — the isolated trial box (mount+net+pid namespaces, masked stores, scrubbed env, rlimits, process-group timeout kill, per-trial reset).
- `harness/qualify_trialbox.py` — the 10-check adversarial isolation qualifier (bounded scope, raw negative evidence).
- `harness/pilot_cases.py` — the two task families' original synthetic artifacts, distinct per split (`v1` development / `v2` held-out), with repair (`correct`) targets and out-of-box oracles.
- `harness/run_pilot.py` — the orchestrator: isolation gate → fake-adapter comparison → real repair transitions → real-execution traces → frozen Phase-3 policy-lab adjudications A/B/C/D.
- The machine receipt lives at `../receipts/2026-11-29-rsi-p4-bounded-live-pilot.json` (exact decisions, deltas, repair transitions, budget consumption, harness and fixture digests, authenticity flags).

## How to reproduce

On a Linux host with usable mount/net/PID namespaces (the pilot ran as root-in-container; non-root needs working unprivileged user namespaces), with the pinned repository components importable at the paths in `run_pilot.py`:

```
python3 harness/qualify_trialbox.py      # -> ISOLATION_QUALIFIED_FOR_DECLARED_SCOPE, 10/10
python3 harness/run_pilot.py             # -> full JSON; A=PROPOSE, B/D=HOLD, C=REJECT (deterministic)
```

Decisions and per-case failure-detection deltas are deterministic across runs; wall times are real and vary.

## Scope and honesty boundary

- **Real:** OS containment within the declared scope, in-box artifact executions, out-of-box oracle judgments, defect→repair transitions (originally-failing oracle flips FAIL→PASS), hash-chained traces/receipts, measured wall times and budget consumption.
- **NOT real / NOT claimed:** any model or agent was run; the candidate "policy" is a deterministic verification-order procedure; the planted defects and probes are self-authored; the manifest-A advantage is strawman- and construction-dependent and vanishes against a faithful incumbent (manifest D); `#955` native model/agent comparison remains `NOT_RUN`; no general filesystem/credential isolation beyond the masked set + env scrub; no promotion is authorized.
