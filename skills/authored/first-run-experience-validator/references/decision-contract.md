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

Apply the decision table in order, recording all reasons. Classify the
attempt first, then evaluate the journey under its fixed contract. A required criterion
includes the first-value oracle and recovery/cleanup when predeclared.
A failure of an optional feature is a
separate finding unless it invalidates a required criterion.

| Exact attempt condition | Journey execution disposition |
| --- | --- |
| Required step or oracle actually failed under adequate scoped observation | FAIL_OBSERVED; preserve failure; downstream unattempted steps NOT_RUN |
| No execution and no evidence purporting to establish execution | NOT_RUN; retain desk findings and required next evidence |
| No observed required failure, but a required criterion cannot be substantiated | HOLD_INCOMPLETE; preserve supported observations |
| Every required criterion satisfied at predeclared grade/axes | PASS_BOUNDED; exact journey and attempt only |

Resolve the apparent overlap in these rows before classification: a failed
criterion counts only when its observation is adequate for that precise
claim. Inadmissible observations stay outside the intended verdict. An
unverified purported execution is HOLD, not NOT_RUN. A known unattempted
journey is NOT_RUN; static findings and safety decisions remain separate.
A successful attempt is not automatically the controlling journey result.

Desk review may identify a static defect alongside NOT_RUN. If actual
validation was required, absent authority, host, evidence or identity is an
aggregate EVIDENCE_HOLD. An unverified failure claim is not FAIL_OBSERVED.
Never promote an old artifact, success banner or process launch to first value.

### Stage-specific evidence and admissibility

Establish enough identity and environmental evidence for the particular
claim, not impossible downstream receipts. If the exact public entry route,
doc revision, supported environment and authorized attempt are corroborated,
an observed download failure can establish that required route failed even
though no artifact was obtained or installed. Record downstream identity
and steps NOT_RUN; do not claim the unavailable artifact itself is defective.
A successful full journey still needs all required artifact/installed identity
and outcome receipts. An unverified route or ambiguous transient response
may leave the alleged failure UNKNOWN; preserve the observed response and
seek the smallest discriminating read without asserting root cause.

Check the actual attempt against the predeclared supported baseline, inputs,
permissions and required prerequisites before attributing a failed step to
the promised path. An out-of-contract attempt is invalid for that claim:
record observed behavior at its actual scope and HOLD the intended journey.
Distinguish a documented prerequisite omitted by the operator from a required
prerequisite that the public instructions fail to disclose or obtain. The
former is an invalid attempt; the latter can be a genuine journey failure
when the applicable public path was actually followed. Do not require a
novice to know an undisclosed dependency. An environmental failure caused by
an independently established promised-path defect is not dismissed as invalid.

An unauthorized action is STOP; do not use its apparent success to establish
an authorized journey pass. A required cleanup actually failed under adequate
observation is FAIL_OBSERVED, even after successful first value; missing
cleanup evidence is HOLD instead. Explicitly out-of-scope cleanup remains
NOT_RUN with known remaining effects, not an observed cleanup pass.
Required criteria cannot be relabeled NOT_APPLICABLE after failure. An
exclusion requires the fixed contract or an explicitly new decision scope;
never rewrite the historical verdict.

Preserve every attempt. A documented predeclared retry-tolerant journey may
pass when all mandatory conditions, retry limits and final outcome match
its contract. If first-attempt success was required, a successful
retry cannot satisfy it. An unexpected rescue, undocumented dependency,
changed command or oracle changes the path; bind a distinct contract and
rerun the whole affected journey in a fresh supported state. Do not turn
the original failure into a pass. Retry tolerance applies only to explicitly
allowed recoverable failures and cannot cure unsafe requirements, invalid
identity, unauthorized effects or a mandatory criterion that remains failed.
A retry receipt must identify what changed and whether that state change was
permitted by the fixed retry policy. Report documented alternatives separately
when their promises differ.

### Separate the three decision levels

1. **Attempt**: preserve the immutable execution disposition and individual
   criterion receipts. Never upgrade a failed attempt because a later one passes.
2. **Journey**: bind the attempt sequence to the predeclared contract. A
   first-attempt-only failure remains FAIL_OBSERVED. For a retry-tolerant
   journey, a recoverable failed attempt may coexist with PASS_BOUNDED only
   if a permitted retry actually satisfies every mandatory criterion and all
   safety, authority, identity, state-transition and retry-limit requirements.
   Until such a recovery is established, retain the unresolved failure.
   Do not select the most favorable attempt from an unverified sequence.
   If no adequate failure is established and required attempt evidence is
   missing or contradictory, HOLD; if none was attempted or claimed, NOT_RUN.
3. **Decision target**: aggregate the controlling journey verdicts, not the
   count of passing attempts or the entire historical failure ledger. Prior
   failed attempts remain visible even when a declared recovery passes.
   Any established unsafe mandatory path or unresolved mandatory journey
   failure is NO_GO; otherwise missing required evidence or independent
   acceptance is EVIDENCE_HOLD. A permitted recovery is not an exception to
   the mandatory criteria: the fixed criteria must actually be satisfied.

Do not confuse permission to perform the trial with authority to approve
its release. Independent acceptance and owner authority are separate
aggregate requirements; they do not turn an incomplete journey into a pass.

## 3. Aggregate only the declared scope

Bind the coverage matrix to the original promise and decision target.
For the controlling revisions/attempts, apply:

1. NO_GO: established unsafe mandatory path or unresolved observed failure of a
   mandatory criterion under the controlling journey contract. Such a failure
   cannot be waived by labeling it low severity. Retain verified positives
   and other gaps.
2. EVIDENCE_HOLD: no controlling mandatory NO_GO, but a mandatory journey,
   required axis, authority, independence or promised coverage is unknown,
   stale, contradictory or NOT_RUN. If the mandatory set is unknown or empty, HOLD
   rather than declare vacuous eligibility.
3. ELIGIBLE_FOR_SIGNOFF: nonempty enumerated mandatory set; each current
   mandatory journey passes with exact evidence, required independent
   acceptance and proper owner authority. Optional routes explicitly
   excluded or separately reported. An optional unsafe path must be stopped
   and recorded even when excluded; it blocks mandatory eligibility if it
   affects a shared mandatory prerequisite or safety criterion. Eligibility
   is not approval or release.

A new controlling revision can supersede a prior failure for a new decision
only after adequate retest; keep the
prior failure in the history. An unvalidated new revision receives its own
EVIDENCE_HOLD, not a transfer of the old observed failure or a new pass.
The earlier NO_GO remains visible and cannot be claimed resolved. Verify unchanged controlling fields before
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
