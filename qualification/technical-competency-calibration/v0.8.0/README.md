# Technical Competency Calibration v0.8.0 — compatibility-only custody

Issue #1086. This is non-admitted development evidence, not an authored catalog entry, installation source, release, or promotion. No behavioral qualification or acceptance is implied.

The candidate archive and three supporting files are exact bytes from the original local qualification kit. Full-kit SHA-256: ebcdd010d48a49ea04f036cdc14cdfa238724888ac9149035411c80d9b2dfaba. The complete kit is NOT staged here: assignment keys, oracles, persona cards and other pilot materials are intentionally withheld to preserve blinding. Verify only the four staged files against the original receipt (the receipt lists other deliberately omitted files). Do not claim full-kit verification on this branch.

| File | SHA-256 |
| --- | --- |
| candidate.zip | 8e70c9cf52cdaa1c4b10134d124af6ee0a40304d0d731f6f12d8d63a6557b1c8 |
| run_compat.py | 798b868974dce43fcec5846a084f5685f3da837fc70d01da27710734df65dd37 |
| candidate-receipt.json | 8ced310dd4b024481fba2e0bf94ca42e5f828a77e1c710f2a0fff6f98fdd07af |
| gate-preparation-receipt.json | fb8433a1f479f3babf0b2bcb7088139910b7c5e93bf75226eaa81d9d62f34444 |

Use the pinned checker Git blob 2c18d682c6f3b8c31fcef9daeb28b191bde6e69d. It was independently retrieved by Claude (reported) and confirmed at the branch base by the author via GitHub. Recompute its Git blob hash on the execution host. If current canonical checker differs, reconcile and separately qualify any required successor; never substitute silently. Inspect source before running; no credentials or network needed for the checker.

From this directory, run in a restricted isolated checkout:

```sh
python3 run_compat.py --checker /absolute/path/to/pinned/host_compat.py --out /absolute/path/to/new/compatibility-result.json
```

Return complete checker report, exit status, all host rows and limitations to #1086. Verify exact input hashes before and after. No candidate edits, admission, publication, registry edits, or version promotion. Comparative pilot remains NOT_RUN; native host and comparative claims remain unverified.
