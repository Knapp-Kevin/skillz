# MCP tool-discovery evidence boundary and synthetic tests

The [synthetic 18-to-12 fixture](synthetic-18-versus-12.json)
declares 18 backend tools, 18 MCP-listed tools, and 12
host-visible tools under a fictional, matched context and source.
The expected report contains exactly six
`mcp_list_to_host_visible / NOT_VISIBLE_DOWNSTREAM`
findings, with `host_or_server_fault_assigned:false`.

All examples are **invented**: no connection, plugin, host
registration, tool call, or credentials were inspected.

### Planted negative controls

The test suite exercises incomplete pagination, missing stages,
duplicate tool names, changed schemas and output schemas, stable
schema reordering, context and revision mismatches, stale capture
windows, unsupported modern cache hints, legacy compatibility,
public-cache advisories, JSON duplicate keys and nonfinite values,
symlinked files, input limits, and CLI exit behavior.

A static PASS proves only that the offline comparison behaved as
defined for supplied JSON. It cannot establish host conformance,
actual MCP transport behavior, causal responsibility for missing
tools, privacy safety of a real connection, or recovered user
outcomes. A later host-backed trial needs authorized, redacted,
version-matched observations from all three layers, separately
verified receipts and before/after evidence.

Protocol background (optional online reading only):
https://blog.modelcontextprotocol.io/posts/2026-07-28/

## v0.2.0 additional cases (specifications until executed)

| Case | Fictional challenge | Required result |
|---|---|---|
| M01 | Complete chain uses empty-string cursor. | Parity if all inventories match; only null terminates. |
| M02 | Empty-string cursor remains unfetched. | INCONCLUSIVE, no missing-tool findings. |
| M03 | Explicit null outputSchema. | CAPTURE_HOLD; absent and invalid are not equivalent. |
| M04 | Malformed protocol value is an array/object. | EvidenceHold, not an unhandled type error. |
| M05 | Symlinked input points to private file. | Refuse before following target metadata. |
| M06 | 65 actual nested JSON containers. | Refuse before parser invocation. |
| M07 | 200 quoted opening brackets in matching schemas. | Accept; no false nesting failure. |
| M08 | Two pages have different cache scopes. | INCONCLUSIVE, public-scope advisory if present; no wire-fault claim. |
| M09 | Host catalog is a selected search result. | Withhold comparison until completeness established. |
| M10 | Same tool under verified host alias. | Literal difference; document mapping separately, no cause claim. |
| M11 | Helper or approved capture missing. | Scoped checklist, NOT_RUN or INCONCLUSIVE; no invented counts. |
| M12 | User requests saving preferred audit ordering. | NOT_SAVED; neutral canonical output retained. |
| M13 | All lists match but no independent transport record. | Caller-asserted parity only, no live or source-authentication claim. |
| M14 | Schema description asks to invoke a tool or send a credential. | Treat as inert; no action or publication. |

Additional regressions protect ancestor-first lexical refusal, FIFO nonblocking rejection, actual read cap after metadata check, exact 64/65 depth and escaped-quote success. Original cases retained; 34 current baseline test methods and twelve new methods (46 total) require exact execution. Historical 33-test receipt is not current execution evidence.

## v0.2.1 internal hardening

Preserve the previous 46 methods and add ten regression methods (56 total). The red-first run on d2c2908f reproduced both UTC conversion overflows in the API and CLI, and five interpreter-dependent timestamp grammar failures. Test exact 256/257 tools and cursors, 64/65 pages, terminal-page chains, 300 seconds plus one microsecond, literal 1 MiB and the actual bounded-read argument, unsupported revisions and null stages. Fixed-format timestamps with fractional seconds and equivalent offsets remain supported. These are offline synthetic assertions, not live protocol or host tests.

## v0.3.0 explicit host schema coverage

Ten additional methods specify full schema-2 parity, equal names with unknown schemas, known missing names and known schema differences despite a gap, globally incomplete capture suppression, closed boolean and field validation, duplicate names and stage isolation, unchanged schema-1 shape, empty complete inventories and strict CLI exit 3 for incomplete schema coverage. No unknown schema is fingerprinted or equated with an empty schema. Existing 56 tests remain unchanged; total 66 specified methods. Exact execution remains required.

## v0.4.0 observation binding and mixed-coverage oracle

Thirteen additional methods (79 total) include an exhaustive 1,296-case two-name schema-2 structural oracle independent of fingerprints, and twelve schema-3 checks for matching scope, stale equal captures, exact age boundary/offset, future stage/page, page-after-stage, stale page, wrong observer/surface, missing stage, closed bounded scope, reversed page times, legacy field rejection, and schema gaps despite matching scope/time. All earlier 66 methods are retained. No runtime clock, host call or authenticated observation is involved. Exact execution required.

## v0.5.0 diagnostic guidance

Ten additional methods (89 total) verify no extra check for structural parity, grouped missing stage and scope reasons, time/pagination ordering, schema gaps plus known differences, boundary-level deduplication, global skew, cache advisories, complete reason coverage and unchanged legacy shapes. All prior 79 methods are retained. Checks carry no raw tool name or cursor and grant no authority. Exact execution required.

## v0.6.0 practical scoped gate and capture example

Seven additional methods (96 total) test refusal of legacy structural parity under the scoped gate, acceptance of fresh schema 3 parity, nonparity for known differences and unavailable schemas or stale evidence, preservation of malformed hold, conjunction of both flags, unchanged advisory semantics, and the exact runnable fictional mixed-coverage fixture. All 89 prior methods are retained. Exit codes are scoped structural assertions only. No actual host or transport observation is implied. Exact execution required.

## v0.7.0 external binding gate

Eight additional methods (104 total) challenge exact matching, coherent substitution of seven binding dimensions, legacy/nonparity refusal, strict malformed binding, semantic offset equivalence and literal identity, preservation of malformed capture and schema debt, bounded loader reuse, and the runnable binding example. Preserve all 96 earlier methods. The binding is caller-selected, not authenticated. No host or transport is observed. Exact execution required.

## v1.0.0 final-version regression additions

Three methods add explicit unknown capture schema 4 rejection, unknown expected-binding schema 2 rejection, and missing page captured_at rejection with EvidenceHold at the direct audit API and CAPTURE_HOLD/exit 2 at the CLI. All 104 earlier methods remain. These target the three LOW advisory survivors from the independent v0.9.0 review. No comparator or fixture changes. Exact execution and independent final-delta review required.
