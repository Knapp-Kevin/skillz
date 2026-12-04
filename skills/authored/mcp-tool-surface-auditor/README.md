# MCP Tool Surface Auditor

**Where did the tools disappear?** Compare three separately
claimed inventories: backend registration, complete MCP `tools/list`,
and one host's visible tools. Investigate differences without
claiming the host or server caused them.

This **standalone nine-file** first-party MIT skill includes an
optional Python 3.9+ read-only offline script, 107 specified
positive/negative tests and a completely fictional **18 upstream
tools / 12 host-visible tools** case.

```sh
python3 scripts/audit.py --input examples/synthetic-18-versus-12.json
python3 -m unittest discover -s tests -p 'test_*.py' -v
```

The example reports six visibility differences specifically at
the MCP-to-host boundary, but **no real host or endpoint was
observed**. The demo is not a credentialed integration test.
Read [SKILL.md](SKILL.md) and
[the adversarial acceptance cases](examples/acceptance.md).

Local normalized input limits are one MiB, 64 JSON containers, 64 pages and 256 tools per inventory. Only null terminates a normalized cursor chain; empty opaque cursors remain valid. Incomplete or mixed-scope capture is inconclusive, not a host defect. Lexical file preflight is not race-proof; use a host-enforced stable snapshot for mutable untrusted trees. No persistent preference keys are supported.

The timestamp grammar is explicit across Python versions. Invalid calendar or UTC-conversion values are held, including extreme offsets; a missing or null stage is unobserved. Cache-hint and identifier restrictions are local normalized-capture constraints, not wire-protocol certification.

## v0.3.0 host schema coverage

Normalized schema 2 supports complete host name inventories with explicitly unavailable full schemas. Mark each host record with boolean `schema_observed`; false permits only a name and the flag. Matching names alone are inconclusive; proven name or available-schema differences remain localized, with explicit coverage counts and limitations. All original capture-integrity gates and schema 1 behavior remain unchanged. No native or live host observation is implied.

## v0.4.0 observation binding

Schema 3 accepts a separately declared expected surface, stage observer tags and as-of/maximum-age window, including capture times for every MCP page. Mismatched observation identities, stale/future captures, reversed page time or inconsistent completion time suppress all findings. Structural binding flags are not authentication or proof of current time. Schemas 1 and 2 remain compatible.

## v0.5.0 diagnostic guidance

Schema 3 reports deduplicated categorical evidence checks in deterministic priority order. Reasons, advisories and observed differences remain distinct; suggestions contain no tool names or caller tags and cannot authorize an action. Schema 1 and 2 remain compatible.

## v0.6.0 practical scoped capture and automation gate

Use the existing `--require-parity` for backward-compatible structural parity; use the stronger `--require-scoped-parity` when schema 3 scope and age evidence is mandatory. The latter rejects otherwise matching legacy bundles with exit 3 and retains the actual audit report. Neither gate authenticates the supplied scope or timestamps.

```sh
python3 scripts/audit.py --input examples/synthetic-scoped-mixed-coverage.json --require-scoped-parity
```

This invented example intentionally exits 3: it contains 3/3/2 tools, one missing downstream name and one unavailable host schema. Inspect the two categorical evidence checks; the example does not call a live host or validate any connection.

## v0.7.0 separately selected expected binding

For automated checks, select a binding independently of the candidate capture, from the approved plan. Supply `--expected-binding` with a schema-1 binding file containing the protocol, revision, context and schema-3 expected_scope. This implicitly requires scoped structural parity. A valid coherent capture with different binding or a legacy schema exits 3; a malformed binding exits 2. The report describes the capture, not the gate result; inspect the exit status and categorical stderr. No file authenticates actual provenance or time.

```sh
python3 scripts/audit.py --input examples/synthetic-scoped-mixed-coverage.json --expected-binding examples/synthetic-expected-binding.json
```

The matching fictional binding still exits 3 because the example has an observed difference. Never copy untrusted capture values into an approved binding merely to pass.

## v1.0.0 stable-reference candidate

The three independent-review advisory gaps are covered by new regression methods for unknown capture and binding schema versions and missing page timestamps at the direct API boundary. The comparator and fictional fixtures are unchanged. Stable-reference qualification does not establish actual host behavior. On older Python versions, parsing very large integer literals can differ from newer interpreter defaults; do not treat the tested compatibility matrix as proof of identical acceptance of every adversarial numeric input.
