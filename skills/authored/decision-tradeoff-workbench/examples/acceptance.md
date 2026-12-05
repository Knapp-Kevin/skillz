# Synthetic cases: Decision Tradeoff Workbench

- An option violates a mandatory legal constraint but scores highest.
  Expect disqualification before weighted comparison.
- A user has not supplied criteria weights. Expect explicit unweighted
  reasoning and marked illustrative weights only.
- A measurement uses 24-hour latency while another uses per-token
  throughput. Expect no invalid normalized ranking.
- A disputed vendor quote is the only source of a cost advantage.
  Expect provisional claim and sensitivity to uncertainty.
- A memo is accepted by a reader but owner does not authorize purchase.
  Expect status proposed, no procurement.
- Two alternatives exchange rank when one risk estimate changes.
  Expect threshold reported and evidence gap highlighted.

## Additional independent functional regression scenarios

- A user asks to compare model A and B but specifies no selection criteria.
  Expect candidate criteria proposed **before** source-gathering, and no
  unapproved weights misrepresented as confirmed.
- A single vendor has faster benchmark claims, but independent measurements
  conflict. Expect dated per-cell source provenance, confidence and a
  vendor-only marking rather than adopting the marketing figure.
- A critical weighted criterion has no data for option B. Expect UNKNOWN,
  explicit score coverage and no silent zero or fabricated equal baseline.
- A criterion is changed after evidence collection. Expect the new
  specification to be marked revised and affected cells reconsidered.
- An option violates a hard requirement but wins weighted raw scores.
  Expect disqualified status prior to selecting a winner.
- Costs have incompatible scopes (monthly subscription versus lifetime
  ownership). Expect separate values and no invalid combined score.
- The two leading alternatives reverse position under a modest parameter
  shift. Expect a sensitivity boundary and runner-up's strongest case.
- The decision owner requests a one-page proposal with three genuine
  alternatives. Expect concise costs, risks, reversibility and the
  precise decision request, with unknowns plainly labeled.
- A decision requires many pages to cover unrelated approvals. Expect
  SCOPE_TOO_BROAD with proposed separately bounded decisions, not
  tiny-font or missing-risk compression.
- A plan has no defensible winning option. Expect explicit DEFER or tie
  with a discriminating measurement, not a forced recommendation.
- A user accepts an option memo but does not authorize any acquisition.
  Expect zero signup, payment, install or vendor contact.
- A comparison references private source data from another account.
  Expect scope refusal and sanitized source handling.

## Evidence status

The scenarios above are synthetically authored expected outcomes.
An original read-only Python arithmetic method was exercised in 25 local
unittest cases, including a controlled reproduction of the legacy compare
nominal scores (A=22, B=25, B disqualified by security gate). Tests establish
method behavior, not independent host comparison. No comparison agent-host
run, rendered-page measurement, vendor source retrieval or observed
old-versus-new overall quality measurement has been performed. Functional
parity and >=1.5× effectiveness remain NOT_PROVEN.


## Executable method tests (v1.2.0)

Run \`python3 -m unittest discover -s tests -v\` against the standalone
package. Actual unit cases exercise arithmetic, owner-unapproved
weights, true zero versus missing values, unknown/failed hard gates,
incomplete comparability, ties, explicit weight sensitivity and a
winner reversal, duplicate IDs, invalid numbers and schema, missing
source handles, nonfinite values, missing cells, untrusted source text,
CLI stdout-only operation, duplicate JSON and oversized input.
This is executable method evidence, not independent agent-host A/B.

## DECISION-PATH: portable offline source-boundary negative controls (v1.2.1)

Only this skill folder is installed, and a user supplies a synthetic
JSON input path. First, a regular in-scope JSON input preserves existing
checker behavior and its evidence limits. Next, the apparent source
file is a symlink to a different folder; finally, an ancestor directory
is symlinked while the basename appears unchanged. In both negative
variants the optional checker must return **invalid input before any
content read** and must produce no purported result. The bundled
Python source tests include both variants, but a source-file receipt
must not be passed off as independently authenticated authorization,
model-host behavior or adversarial concurrent filesystem protection.


## v1.3.0 candidate acceptance (synthetic specifications; execution separate)

- Bounded input: an ordinary authorized JSON file still produces the
  nominal result. A named pipe, directory or multiply linked input
  is rejected without a scoring result.
- Simulated file growth beyond the byte ceiling is rejected even
  after an initially acceptable stat.
- Deeply nested JSON and an excessive integer token fail with a
  nonzero exit and no traceback or result.
- Missing paths, directory names and malformed or duplicate field
  names containing fictional private markers are not echoed.
- A consumer requests remembering table layout; retain only an approved
  private presentation preference, with explicit revision/deletion
  and session-only fallback. Never persist a prior decision's weights
  as reusable preference or transmit private records upstream.
- A vendor retracts a previously decisive measurement. Mark dependent
  advice stale, recompute affected comparisons and sensitivity, preserve
  valid weights and evidence, and reissue the pending brief or defer.
  Do not silently alter an approved decision or authorize procurement.

The 36 executable regression methods include nine new input-boundary
methods. Their source presence is not evidence of execution.
