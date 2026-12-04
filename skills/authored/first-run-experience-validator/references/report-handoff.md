# Report and handoff pattern

This is a source-only reporting aid. It is not evidence, an installer,
an approval or an autonomous task runner. The decision and receipt contract
remains controlling. Use the smallest report that preserves its required facts.

## 1. Start with the decision and actual limits

State the user's requested scope, controlling contract revision, public
documentation and artifact identity, required journeys, overall decision,
actual first-value results and outstanding evidence. Give counts only from
the enumerated matrix; unknown scope is not zero missing journeys.
Do not merge observed first value with full journey acceptance.
For a desk-only request, report useful findings and execution NOT_RUN
without implying that actual validation was requested or completed.

Each required journey needs its own receipt-linked row: exact identity,
required evidence axes, actual evidence, first-value result, mandatory
recovery/cleanup, execution disposition and controlling gap. Include optional
exclusions explicitly. A single unsupported dimension never inherits
coverage from another row. Keep failed historical attempts separate from
the controlling current attempt. Do not count attempts as distinct promises. Record consumed attempt slots,
actor exposure, residual effects and cleanup across all attempts. Distinguish
non-first-run observations from a full pass; report the mandatory floor and
independent acceptance role/evidence. Report excluded optional risks and the
evidence of isolation; disclose any authorized re-scope and original verdict.
Report attempt and journey verdicts separately when documented recovery
passes; aggregate the fixed journey contract, not the best attempt.

## 2. Convert gaps into permitted next actions

For each unresolved required criterion, record:
- Journey and criterion ID, exact receipt or missing receipt.
- Fact already established, uncertainty, at least one plausible competing
  explanation if cause is disputed, and what evidence would distinguish it.
- Smallest permitted discriminating action, accountable role, prerequisite,
  required authorization and stop condition.
- Expected observable outcome and the affected rerun or preservation check.
- State: READY_READ_ONLY, NEEDS_AUTHORITY, NEEDS_CAPABILITY,
  NEEDS_EVIDENCE, BLOCKED_BY_PREREQUISITE, or EXCLUDED (optional only).

An action is not completed because it is listed or assigned.
READY_READ_ONLY requires both capability and confirmed read permission;
a merely proposed read with missing authorization is NEEDS_AUTHORITY.
Use EXCLUDED only for an optional action consistent with the fixed scope.
Do not assign a real person, permission or deadline without evidence.
Use roles (documentation maintainer, test operator, release owner) when
ownership is unknown. Prefer one read-only check that distinguishes two
explanations to an unnecessary install, rewrite or speculative repair.
If the required observation is unavailable, deliver a bounded protocol,
mark it NOT_RUN and stop rather than inventing a measurement. A proposed
repair requires a separate changed identity and fresh affected retest.

Sequence established unsafe paths first, then blocking mandatory failures,
then missing mandatory evidence, then optional observations. This ordering
is for work, not evidence escalation. Never rerun a successful unrelated
journey merely because a different route fails; verify its unchanged
controlling fields first. Do not hide an unresolved safety condition
behind a successful first-value result.

## 3. Worked end-to-end fictional example

Everything below is invented. No product, installer, host, user, receipt
or command was actually inspected or executed. The statuses illustrate
the result *if* the described evidence were genuinely available.

### Fixed contract F-01

A fictional desktop note exporter promises a public install route and a
first export containing the literal text NOTE-42. Required journeys:
Linux x64 and Windows ARM, both fresh environment and actual output,
with cleanup verified; first-attempt success required. Optional keyboard
navigation walkthrough is not needed for this particular release decision.
A real novice is not required in F-01; no novice claim is permitted.
Actor roles, permission and independent acceptance would be recorded against
exact receipts; independent acceptance and owner authority remain separate.
Docs D1, Linux artifact A1-L, Windows artifact A1-W. Oracle: create
the fictional note, export to a sandbox, inspect exact text, then verify
documented cleanup. Separate authorization for each isolated run; no
network/account/cost or privileged action beyond the approved path.

### Hypothetical observations at D1/A1

| Journey | Required evidence and hypothetical receipts | First value | Cleanup | Disposition |
| --- | --- | --- | --- | --- |
| J-L | Receipted fresh host, identified experienced test actor, exact public route and downloaded/installed artifact, authorized steps L1-L3 observed, output contains NOTE-42 (L4), all effects cleaned (L5) | PASS | PASS | PASS_BOUNDED |
| J-W | Exact artifact and fresh baseline W1 verified; public step W2 requests an unavailable prerequisite; observed install fails | NOT_RUN | Required cleanup unverified | FAIL_OBSERVED |
| J-K | Optional walkthrough; no observations | NOT_RUN | NOT_RUN, outside scope | NOT_RUN, excluded |

Overall: aggregate NO_GO at D1/A1 due to the mandatory Windows failure. Keep Linux's
bounded success. No claim of novice effectiveness, general platform coverage
or release approval. The Windows failure is at its prerequisite boundary,
not proof of a packaging defect. Hypotheses: missing documented dependency
or incorrect architecture selection. Do not substitute an internal download.

### Evidence-linked action queue

| Priority | Gap and competing explanations | Smallest permitted action | Role / state | Completion evidence |
| --- | --- | --- | --- | --- |
| 1 | J-W/W2: missing prerequisite vs incorrect platform selector | Inspect D1 prerequisite and selector instructions against exact A1-W manifest | Documentation maintainer / NEEDS_AUTHORITY until read permission confirmed | Evidence identifies correct platform and stated dependency, or explicit remaining gap |
| 2 | J-W: proposed documented prerequisite correction D2 | After source change and separate authorization, fresh Windows full journey including original oracle and cleanup | Test operator / NEEDS_AUTHORITY | Exact D2/A1-W receipt of full required path, no undocumented rescue |
| 3 | J-L: possible effect of D2 | Verify all controlling Linux route, artifact, steps and oracle fields unchanged; otherwise require fresh affected test | Test operator / NEEDS_EVIDENCE | Written equivalence or exact new receipt |
| 4 | J-K: optional | No action required under F-01; record exclusion | Release owner / EXCLUDED | No false coverage claim |

### Hypothetical successor

D2 corrects Windows prerequisite instructions; artifact A1-W unchanged.
A claimed Windows screenshot alone leaves EVIDENCE_HOLD for the new
decision target, with D1 failure retained. In an alternate fictional
branch, verified fresh Windows attempt W3-W7 passes all required criteria,
including output and cleanup, with authorized independent acceptance.
Linux controls are demonstrated unchanged, and the old bounded receipt
is explicitly reconciled to D2. Only then is D2/A1 eligible for signoff,
subject to proper owner authority. No actual release approval follows
from this report. If the Linux route changed, the result remains HOLD
until its affected rerun. Never rewrite the D1 NO_GO as a historical pass.

## 4. Handoff stop

Include exact controlling identities, protected passes, original failures,
unresolved criteria and the next permitted step. Keep private evidence
references in approved storage or the current authorized conversation;
no implicit persistent storage or public submission. Retain only minimized
details and never collect credentials or customer data for reporting.
