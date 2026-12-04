# First-run decision and receipt contract

This reference elaborates SKILL.md. It is a portable recording and reasoning
procedure, not an installer, executable verifier, approval authority or an
assertion of real product behavior. Use fictional identifiers in examples.

## 1. Bind before testing

Use a local journey ID and contract revision. Record controlling dimensions:
promise, required/optional designation and justification, persona and prior
knowledge, platform/architecture/profile, public entry route, document
revision, authentic artifact and expected installed identity, prerequisites,
permitted effects, budget, first-value oracle, required evidence classes and
axes, required cleanup/recovery and retry policy.

Do not silently substitute an optional route for a mandatory one. A genuine
novice, fresh baseline and real user outcome are independent requirements
when specified; labels do not form a numeric ladder. Required evidence is
a conjunction of the declared axes, not the highest available label.

A receipt binds local receipt ID, journey/contract revision, attempt ID,
applicable step, actor/environment, evidence location, observed facts, time
or unknown time, authority and relevant identity. Minimize private evidence.
A reference is not authentication: inspect the authorized source or record
unverified status. Do not require private identity, raw logs or credentials
merely to complete a record.

Record each criterion as SATISFIED (adequate scoped evidence), CONTRADICTED
(adequate scoped evidence establishes failure), UNKNOWN (missing, unverified,
stale, conflicting or insufficient evidence), or NOT_APPLICABLE (documented
exclusion consistent with the fixed contract).

A claimed pass or failure is UNKNOWN until corroborated at the needed level.
Conflicting receipts for the same criterion and attempt
are UNKNOWN until resolved, unless a separate established mandatory failure
or unsafe path independently determines NO_GO. Do not average conflicting
evidence or choose the newest assertion without resolving the conflict.

## 2. Determine each attempt and journey

An observed unsafe published requirement can support a static STOP/NO_GO without running
it. Suspected but unconfirmed risk requires HOLD and safe review.
No authority means no execution, not a fabricated product failure.

Apply the decision table in order, recording all reasons. A required criterion
includes the first-value oracle and recovery/cleanup when predeclared.
A failure of an optional feature is a
separate finding unless it invalidates a required criterion.

| Exact attempt condition | Journey execution disposition |
| --- | --- |
| Required step or oracle actually failed under adequate scoped observation | FAIL_OBSERVED; preserve failure; downstream unattempted steps NOT_RUN |
| No execution and no evidence purporting to establish execution | NOT_RUN; retain desk findings and required next evidence |
| No observed required failure, but a required criterion cannot be substantiated | HOLD_INCOMPLETE; preserve supported observations |
| Every required criterion satisfied at predeclared grade/axes | PASS_BOUNDED; exact journey and attempt only |

Desk review may identify a static defect alongside NOT_RUN. If actual
validation was required, absent authority, host, evidence or identity is an
aggregate EVIDENCE_HOLD. An unverified failure claim is not FAIL_OBSERVED.
Never promote an old artifact, success banner or process launch to first value.

Preserve every attempt. A documented predeclared retry-tolerant journey may
pass when all mandatory conditions, retry limits and final outcome match
its contract. If first-attempt success was required, a successful
retry cannot satisfy it. An unexpected rescue, undocumented dependency,
changed command or oracle changes the path; bind a distinct contract and
rerun the whole affected journey in a fresh supported state. Do not turn
the original failure into a pass. Report documented alternatives separately
when their promises differ.

## 3. Aggregate only the declared scope

Bind the coverage matrix to the original promise and decision target.
For the controlling revisions/attempts, apply:

1. NO_GO: established unsafe mandatory path or observed failure of a
   mandatory criterion. Such a failure
   cannot be waived by labeling it low severity. Retain verified positives
   and other gaps.
2. EVIDENCE_HOLD: no controlling mandatory NO_GO, but a mandatory journey,
   required axis, authority, independence or promised coverage is unknown,
   stale, contradictory or NOT_RUN. If the mandatory set is unknown or empty, HOLD
   rather than declare vacuous eligibility.
3. ELIGIBLE_FOR_SIGNOFF: nonempty enumerated mandatory set; each current
   mandatory journey passes with exact evidence, required independent
   acceptance and proper owner authority. Optional routes explicitly
   excluded or separately reported. Eligibility is not approval or release.

A new controlling revision can supersede a prior failure for a new decision
only after adequate retest; keep the
prior failure in the history. Verify unchanged controlling fields before
reusing an unaffected receipt; unknown impact is not proof of equivalence.

## 4. Worked fictional records

Hypothetical inputs and expected adjudications, never real observations.

| Record | Fixed contract and fictional evidence | Expected |
| --- | --- | --- |
| A | Fresh host + genuine novice + export + cleanup all satisfied, exact identities, authority and independent acceptance; optional language untested | PASS_BOUNDED; eligible only for mandatory scope; optional excluded |
| B | Same as A but genuine novice uses preexisting profile | Novice observation retained; HOLD for required freshness |
| C | Mandatory import actually fails; another mandatory route untested; optional route passes | FAIL_OBSERVED, downstream NOT_RUN; NO_GO dominates HOLD |
| D | Export passes; required cleanup receipt absent | First value retained; HOLD full journey |
| E | Contradictory exact-attempt receipts unresolved, no separate established failure | UNKNOWN; HOLD |
| F | First-attempt-only contract fails; undocumented rescue succeeds | Original FAIL; distinct path needs fresh retest |
| G | One documented authorized retry predeclared; initial fault and retry success; all recovery criteria met | Preserve attempt failure, bounded recovery pass |
| H | New exact revision passes fresh complete authorized retest after older failure | New decision only; prior failure retained |
| I | Unverified elevated script, no execution authority | STOP, NOT_RUN; HOLD pending safe review, or NO_GO if unsafe requirement established |
| J | Mandatory set missing or silently shrunk | EVIDENCE_HOLD |
| K | Marketing copy changed, all controlling route/artifact/steps/oracle verified unchanged | Preserve scoped receipt with reconciliation |
| L | Failure report for unrelated version; current exact route unobserved | Current UNKNOWN/NOT_RUN or HOLD; no current observed failure |

Use the ledger and record the smallest permitted discriminating action.
Do not import fictional IDs as actual receipts. No automatic installation,
recruitment, reporting, monitoring or authority grant.
