# Private local preference boundary

This **public** directory contains only a shareable JSON schema and
neutral rules. Do not place personal overlay values, real task logs,
individual health information, account identifiers or source identity
here. This package does not create, discover, read or mutate a
preference store.

## Current-run settings

The standalone CLI optionally accepts:
- choice_count: **2 by default**; permitted 1, 2 or 3. Showing three
  requires a clear user preference; never force more choices.
- pace: balanced by default; short-sprints may favor eligible tasks
  taking at most 30 minutes but **cannot** change the hard safety or
  owner-confirmed imminent-deadline lane.
- start_window_minutes: an optional current-run **2–10 minute**
  starter (default **5**). Shorter windows help make the first move
  explicit; they do **not** imply a forced timer, realistic completion
  time, higher reward score, ADHD diagnosis or persistent habit.
  A remaining capacity of 1 minute still permits a 1-minute
  orientation microstep without changing the stored preference.

Never infer or persist a diagnosis, attention span, motivation,
"streak" or health information from the user selecting this option.
Return to neutral defaults without criticism whenever the user
changes preferences or the private host has no current permission.

An agent may additionally adapt written explanation length or suggested
first-slice duration **within safe, authorized task acceptance** in the
current conversation. These are preferences, not objectively better
canonical algorithms. A different user may choose differently.

## Optional private lifecycle (host controlled)

Only the three existing current-run slots above may be retained.
The schema has changed from an unbound declaration to the common typed
overlay envelope; old declarations are not evidence of current consent.
Review and reapprove old choices against the exact source; never silently
translate or load them. The existing planner remains read-only and accepts
only the inner validated preference map as current-run input, never the
stored envelope. Require JSON integer values for both numeric slots (no
booleans, floats or numeric strings); JSON Schema alone does not distinguish
an integral float from an integer token. Preserve the 1/2/3 and 2–10
bounds, balanced default and safety/deadline lane. A 1-minute orientation
step is capacity-dependent task behavior, not a persisted preference.
No personal history, diagnosis, task identity or focus task ID is saved.


Use the closed [schema](schema.json) and fictional
[example](example.json). The example's zero tree is not
a valid installed identity; never activate it. Empty preferences use
the declared neutral defaults. Do not retain source or task content.

## Activation and precedence

Verify host policy, applicable rules, canonical obligations and mandatory
organization policy first; policy is separately verified operating context,
not a preference or grant of authority. HOLD conflicting mandatory policy.
Current permitted requests supersede older personal choices; override
organizational defaults only where permitted. Before any private lookup,
verify permission, trusted installed skill/version and exact canonical
package tree (or trusted source binding for an adapted download), actual
principal and tenant, and host-private isolation. Do not guess identities
or derive permission from an overlay. Separate user and organization
namespaces; organization access/write requires its authorized role/owner.
Reject duplicate JSON keys before schema validation; reject the entire
overlay on unknown keys, values, scope, stale version/tree or invalid data.
If the host cannot establish the binding, isolation or consent, use
only safe current-run choices/defaults. Requested persistence is NOT_SAVED.

## Closeout, change and revocation

Separate CANONICAL_CANDIDATE (shared evidence-backed defect),
LOCAL_PREFERENCE (allowed consumer choice), MIXED (two proposals),
NO_ACTION and HOLD. An unsafe override is never a local preference.
Propose only allowlisted values with reason and benefit. Shared changes
require separate maintainer review, regression and rights checks.
No inferred consent. Show the exact private diff and obtain approval
before saving. Recheck scope, version/tree and record revision; use a
conditional write or equivalent transaction if concurrent writes are
possible. Without safe custody or concurrency, offer a private draft
NOT_SAVED. Never write live values into canonical source or a shared
checkout. Read back and validate the saved record and revision; uncertain
results are UNKNOWN, inspect before retrying. Permit inspection, revision
and authorized revocation even if the old record is invalid; verify
absence, invalidate stale reads and never resurrect revoked values.
On upgrade, revalidate compatibility and get renewed approval before
migration. A schema grants no permission. No mandatory runtime, service,
automatic persistence, telemetry or background reporting.

Existing host-specific preference managers may be used only when their
identity, allowed choices, schema, custody and consent semantics match
this exact package. Otherwise use a suitable authorized host-native
store or NOT_SAVED; do not silently translate incompatible records.
