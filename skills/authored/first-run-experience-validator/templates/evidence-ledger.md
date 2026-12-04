# First-run journey evidence ledger

Copy for one bounded platform + persona + version. Leave missing values
as `UNKNOWN` / `NOT_RUN`; never infer a pass from an empty cell.

| Field | Recorded value |
| --- | --- |
| Journey ID and contract revision; mandatory/optional rationale; promise and first task | |
| Attempt ID, predecessor receipt; first-attempt or retry-tolerant policy | |
| Ordered attempt dispositions; controlling journey verdict and recovery rationale | |
| Nonwaivable first-run floor (fresh baseline, actor, exact identity, oracle) and additional required axes | |
| Attempt slots consumed, prior actor exposure, novice eligibility and recovery actor | |
| Every attempt's residual effects and required cleanup, evidence of no-effect exclusion | |
| Independent acceptance role, separation, authority and exact receipt review | |
| Optional risk STOP, evidence of isolation or shared/unknown impact | |
| Re-scope authorization, original promise/verdict and disclosed failed scope | |
| Required evidence class; actual evidence class and receipt | |
| Public entry/distribution route and documented alternatives | |
| Target persona and prior-experience assumptions | |
| Published entry URL/path + exact doc revision/as-of | |
| Artifact version, channel, digest and provenance status | |
| OS/version/arch; GUI/headless; supported environment | |
| Fresh environment/reset method and independent proof | |
| User/host authorization; execution, network, account, cost limits | |
| Actor (maintainer/non-maintainer/user/agent), consent and intervention | |
| Evidence grade (desk/author/fresh-host/novice/user-outcome) | |
| Result (PASS_BOUNDED/FAIL_OBSERVED/HOLD_INCOMPLETE/NOT_RUN) | |
| Predeclared oracle: input, expected result, method, variation, failure condition | |
| Actual first-value output and corroborated oracle receipt | |
| Identity: claim/inspected/corroborated; installed identity receipt | |
| Independent baseline and actor evidence | |
| Required recovery/cleanup state and receipt; observed failure vs unknown vs outside scope | |
| Failing-boundary identity, baseline admissibility and downstream NOT_RUN steps | |
| Invalid attempt or allowed recovery; actual state changes and policy receipt | |
| Criterion disposition: SATISFIED/CONTRADICTED/UNKNOWN/NOT_APPLICABLE + evidence | |
| Conflicting/stale/claimed receipt and resolution status | |
| Undocumented intervention or state change | |
| Unassessed dimensions and source links | |

## Steps (repeat a row per published step)

| # | Published step/source anchor | Required/optional/applicability | Prerequisite + expected observable | Actual observation, actor, time and sanitized receipt | Documented alternative / unexpected help | Verdict / blocker |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | | UNKNOWN | | NOT_RUN | | |

## Coverage matrix (one row per promised journey)

| Journey ID | Exact doc/artifact and baseline | Required evidence | Actual evidence + receipt | First value | Required recovery/cleanup | Mandatory? | Decision/gap |
| --- | --- | --- | --- | --- | --- | --- | --- |
| | UNKNOWN | UNKNOWN | NOT_RUN | NOT_RUN | NOT_RUN | UNKNOWN | HOLD |

Do not average across journeys. Preserve bounded successes separately from mandatory holds.
Apply the [decision and receipt contract](../references/decision-contract.md).
An empty or unknown mandatory set is EVIDENCE_HOLD, not eligibility.

## Decision

For the consumer-facing decision and action queue, use the
[report and handoff pattern](../references/report-handoff.md).

- **Failing boundary and smallest reproducible negative case:**
- **Is the issue in docs, packaging, setup, credentials, permissions, UX, platform, or still unknown?**
- **Required fix and owner, exact source/artifact revision:**
- **Before/after receipt IDs; changed controlling fields; unchanged-evidence rationale:**
- **Reset procedure + whole-journey preservation retest:**
- **Actual time/resources/interventions, only when measured:**
- **Cleanup/rollback executed or NOT_RUN:**
- **Decision:** NO_GO / EVIDENCE_HOLD / ELIGIBLE_FOR_SIGNOFF (owner retains authority)
- **What is *not* established by the above:**

This is a recording template, not an installer, test runner, approval,
or proof of any action. If using a real person or real logs, minimize
personal data; do not publish raw traces or customer identifiers.
