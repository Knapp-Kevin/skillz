# Repository Investigation Preflight: independent challenge remediation

Issue #1242, v0.9.0 remains unreleased. Parent candidate commit
6a2eff6e9cb0842dc410cc5d8eec12ad796c5b35, package tree
bc680a2ae73ebf5221049f77bc4cb9c5c10ecdc5 and preliminary independent
REMEDIATE (issue comment 8287505379). Historical receipts are retained.

Successor package tree e84688cc2024a6d92e21de849460fb41f83856fa;
SKILL blob ad05bccc35af1145241e2b0a27ca2fabcfbb12f1.

- Red first: independently identified empty/malformed manifests,
  binary-only release, unattested empty inventory, HTML-comment or
  tilde-fence illustrations, over-count metadata, malformed coverage
  and skipped/symlinked local inputs reproduced 10 test failures.
- Remediated scanner: strict required coverage booleans; explicit
  empty inventory attestation; release text/provenance requirement;
  schema checks, no comment/fence-based exclusions; bounded selected
  file count and aggregate bytes, lazy traversal, no symlink ancestry
  or special input files. Manual fallback and contract restate holds.
  Additional positive/boundary cases preserve expected review,
  exclude and qualified source proceed; release completeness is a
  collector attestation, not an authenticated execution claim.
- Feedback exact GitHub account disclosure and privacy/continuity
  strengthened without changing optional submission or authority.
- All 11 unittest groups pass twice, including 36 original metadata
  subcases plus independent regressions, snapshot symlink and aggregate
  budget cases. Pinned canonical host checker 10/10 static readiness,
  zero unexpected holds. Focused canonical footer/account-disclosure
  and continuity checks PASS. Full corpus, registry and feedback
  enums, native behavior and package scanner still NOT_RUN.
- Retain G0 HOLD (49,687,288-byte canonical CSV unavailable in this
  host); successor re-review requested before any future admission.
  No main changes, publication, CI, external target execution, or
  unsupported independence claim.
