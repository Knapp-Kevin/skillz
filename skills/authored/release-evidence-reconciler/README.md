# Release Evidence Reconciler

**"CI passed. But did we ship the thing we tested?"**

This standalone, original first-party MIT skill separates
source/tag identity, exact-head CI, build artifact, distribution,
actual downloaded bytes, provenance validation and real installation
acceptance. It never treats a build badge as product delivery.

The optional, offline Python 3.9+ standard-library script **hashes real
local bytes**. Its synthetic fixture is a 29-byte text payload, not an
installer. It has no network, cloud, credentials, third-party library,
other Skillz dependency, filesystem write or executable side effect.

```sh
python3 scripts/reconcile.py \
  --manifest examples/synthetic-release.json \
  --artifact-root examples/artifacts \
  --require-local-match

python3 -m unittest discover -s tests -p 'test_*.py' -v
```

The strongest report is `LOCAL_BYTE_CHAIN_MATCHED_UNTRUSTED_RECEIPTS`,
**not verified/secure/functional release**. Authenticated origin,
cryptographic attestation verification, actual installation and
user acceptance require separate authorized host evidence.

Read [SKILL.md](SKILL.md) and [synthetic cases](examples/acceptance.md).

## v0.3.0 bounded integrity candidate

Aggregate measured artifact reads are capped at 256 MiB; each occurrence consumes budget even if an attempted comparison later fails. Malformed enum types, deep JSON and oversized actual manifest reads fail closed. Schema 1 reports `target_context_bound: false`; its local byte match cannot establish platform-specific installation coverage. See [private presentation preferences](references/preference-lifecycle.md). Exact qualification pending.

The manifest parser enforces a 64-container nesting limit before decoding; quoted delimiters and escaped quotes do not contribute to depth. This is independent of Python decoder recursion behavior.

## v0.5.0 target-context candidate

Schema 2 adds a separately supplied expected target contract and exact build, provenance and installation-context consistency checks. Distinct installation receipts are required per channel; shared artifact bytes and identical provenance context are permitted. See the two fictional schema 2 JSON examples and `--require-target-context`. Structural agreement is not external authentication. Legacy schema 1 is preserved only for local-byte comparison.

## v0.9.0 full release contract candidate

Manifest schema 3 and separate contract schema 2 add required-check inventory, expected artifact digest, publisher/asset identity, channel-bound acquisition receipts and installation-to-download linkage. `--require-release-contract` refuses older narrower schemas. Actual authority and authenticity remain outside the offline comparison. Legacy fixtures retained. Exact qualification pending.

## v1.0.0 stable reference candidate

The checker and all 101 regression methods are unchanged from qualified v0.9.0. Preferences bind to the new installed identity. Stable admission requires independent whole-package review and exact successor qualification. Structural evidence agreement is not authentication, actual installation, native effectiveness, professional certification or release signoff.
