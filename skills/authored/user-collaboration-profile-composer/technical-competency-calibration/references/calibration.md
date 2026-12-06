# Calibration and instruction mapping

## 1. What this interview can and cannot establish

The construct is **communication-relevant reasoning about a sampled technical topic**, under the conditions of this interview. It is not a general ability, employment, intelligence, certification or psychometric measure. A topic finding is a conservative communication starting point, not a prediction of future performance. Do not produce an aggregate grade, percentage, percentile or pass/fail judgment about the person.

Keep four distinct records: (a) self-described familiarity and role, used only to route questions; (b) reasoning demonstrated in the interview; (c) practical execution observed in a separately authorized task, if any; (d) user-selected communication preferences. A strong hypothetical answer cannot establish (c); a practical action alone does not establish the reasoning behind it. A user can choose any explanation depth independently of (b). Do not create or require a durable evidence record.

## 2. Evidence contract

Use a temporary topic-scoped ledger. Apply the mandatory annotation and adjudication procedure in [interpretation.md](interpretation.md) before applying these anchor thresholds. It operationalizes the evidence rules without adding a numerical score. One row per substantive response or coherent answer segment. A neutral clarification of the same scenario extends the same evidence unit; it never creates a second independent scenario. Record only the minimum paraphrase needed to justify the result, not the full transcript. Keep topic boundaries narrow (e.g. `data / ambiguous retry effects`, not `data engineering`).

| Field | Required meaning |
|---|---|
| Topic and evidence ID | Stable local identifier, sampled domain and exact topic; cross-topic answers may support separate topics only where the relevant reasoning is explicit. |
| Scenario family / decisive conditions | What makes the task different from another probe; relevant premise, complexity (ordinary or complex), and actual change in constraint. |
| Elicitation and provenance | Own reasoning declared by user and not supplied by the interviewer (`APPARENTLY_UNAIDED`); outside or interviewer-supplied reasoning (`ASSISTED`); experience claim only (`SELF_REPORTED`); insufficient disclosure (`UNKNOWN`). These are conversational descriptions, never authentication. |
| Answer validity | `USABLE`, `AMBIGUOUS`, `DISPUTED`, `SKIPPED`, or `INVALID_PROBE`. Invalid or under-specified probes cannot count against the user. Resolve ambiguities fairly; a defensible alternative is usable. |
| Observed indicators | Mark each indicator SUPPORTED, ABSENT, CONTRADICTED, NOT_ELICITED or UNCERTAIN, with a minimal answer paraphrase and the relevant premise. Only SUPPORTED counts; see interpretation.md for distinctions. No numerical point tally. |
| Misconception / counterevidence | Specific incorrect claim under established premises, its impact, and any unresolved conflict with earlier evidence. |
| Practical evidence | `NOT_OBSERVED` by default. If actually observed with separate authority: task, conditions, outcome, verification and limitations; do not transfer the result to other tasks. |

The interviewer must know the concept well enough to evaluate the response. If it cannot establish the premises or assess an answer, use `DISPUTED` or `INVALID_PROBE`, not a fabricated correction. Do not infer answer provenance from writing style, speed, vocabulary, job title, disability, translation or assistive technology. The user need not prove authorship. A declaration that they supply their own reasoning may cover the current interview until contrary information is supplied; do not repeatedly interrogate provenance. Help that supplies a decisive inference makes that inference assisted; accessibility aids that do not supply reasoning do not. For a mixed answer, identify any independently explained segment only if its provenance and reasoning can be separated; otherwise mark it assisted or unknown. The same supplied solution restated in a new vocabulary is not fresh evidence.

### Observable indicators

| ID | Evidence required | Insufficient on its own |
|---|---|---|
| B (basic concept) | Accurate explanation of a relevant concept or issue in the scenario, in the user's own words or equivalent reasoning. | Naming a term or agreeing with a leading answer. |
| R (rationale) | Explains why an approach follows from the relevant premises; not merely a conclusion. | Correct guess, memorized phrase without explanation. |
| N (next action) | Feasible approach, action or decision appropriate to the situation and scope. | A plausible slogan or tool name. |
| V (verification) | Concrete check or observable outcome that could distinguish success or a plausible failure. | “Test it”, without saying what to observe. |
| T (trade-off) | Explains an alternative, competing constraint, or cost and its consequence for the decision. | Listing alternatives without evaluating them. |
| L (limits/failure) | Identifies a meaningful boundary, failure mode or uncertainty and its consequence or mitigation. | Generic caution unrelated to the scenario. |

Not every indicator needs to be elicited for every probe. Mark `not elicited` rather than treating omitted criteria as a failure. For concept-only topics, N means a concrete judgment or interpretation, and V means a way to test or falsify it, not a command or actual execution.

## 3. Anchor decision procedure (original, formative)

The following are **minimum design rules**, not statistically validated thresholds. A usable, apparently unaided evidence unit with explicit support for the listed indicators is eligible. Exclude ambiguous, disputed, invalid, assisted, self-reported, unknown and skipped evidence from the anchor proof. They may still inform supportive questions or confirmed preferences. Never infer absent indicators from confidence or correct jargon.

| State | Minimum eligible evidence for that exact topic | Default communication behavior |
|---|---|---|
| U — Unassessed | No eligible proof of B, or a material conflict prevents a defensible topic anchor. | Plain language, brief definitions, no inferred deficit. |
| F — Foundation | One eligible unit demonstrating B. | Explain what and why; manageable steps and examples. |
| W — Working familiarity | One eligible ordinary or complex scenario demonstrating B, R, N and V together. | Familiar terminology with concise definitions; ordered actions and checks. |
| A — Applied reasoning | Two eligible units in distinct scenario families, each satisfying W and T; at least one L; one is a meaningful transfer or failure variant, with explicit reasoning about the changed constraint. | Results, assumptions, practical alternatives and checks; skip only established basics, while explaining or verifying material unfamiliar implementation context and prerequisites. |
| D — Deep reasoning | Two eligible complex scenario families, each satisfying W, T and L; meaningful transfer or failure variant, with explicit reasoning about the changed constraint, and concrete boundary-sensitive verification in both. | Topic-specific technical depth, invariants, trade-offs, failure modes and evidence. |

A scenario is **complex** only if the question actually requires reasoning through interacting constraints or material uncertainty, not because it uses advanced jargon. Record the constraints before the answer when possible. A transfer scenario is distinct only if a changed premise or failure mode could materially affect a decision or validation strategy; the user must explain why it changes or does not change the outcome. Bind the transfer to the exact pair of eligible evidence IDs, with distinct actual families, the changed premise and the user’s explicit comparison. A comparison against an assisted, invalid, unresolved or third unit does not establish transfer for a different pair. No transitive inference from pair links. A renamed variable, rephrased question or new example with identical decisive conditions is not another qualifying family. A single response can demonstrate multiple indicators but cannot be counted as two scenarios. A multi-part task may support multiple topics, never independent corroboration of the same topic from one response.

Apply in order:

1. Scope the topic and decide whether the probe was fair and its evaluation technically sound. Collect one neutral clarification where useful; if budget or capability prevents resolution, retain uncertainty.
2. Identify eligible units and indicators, then explicitly check D, A, W and F in that order. Do not add weak signals across unrelated units to synthesize a W proof. If two units satisfy different parts of an advanced rule but neither independently satisfies W+T, they cannot establish A or D. Higher proof subsumes lower only within the same topic.
3. Examine counterevidence **before** finalizing. A material unresolved contradiction about a decisive concept or prerequisite invalidates the affected inference even if the positive count would otherwise qualify. Preserve historical evidence separately. If an unaffected lower F or W anchor is explicitly supported by eligible evidence whose required claims do not depend on the disputed claim, it may be reported as provisional with that limitation; otherwise use U / unresolved. Recompute using the unaffected proof, not the original higher label or a user-selected fallback. If dependency cannot be resolved, do not assume independence. A material unresolved topic conflict prevents A/D even when an unrelated pair appears strong. An unrelated topic finding is not erased. An ordinary slip, changed premise, clarified ambiguity or accurately acknowledged uncertainty is not automatically contradictory. Document the rationale. A fresh non-leading probe can resolve a conflict; correcting the user and receiving a restatement is not independent resolution.
4. Record the highest justified anchor, evidence IDs, missing conditions for the next anchor if useful, and reason for any restriction. Use **limited** for single-scenario/provisional F or W; **supported in sampled scenarios** for A or D with qualifying coherent evidence; **unresolved** for a material conflict or interviewer uncertainty. U without a dispute remains unassessed; distinguish no opportunity, skipped, assisted-only and unknown-provenance reasons. Do not call these confidence labels probabilities.
5. Check the communication recommendation against the actual user's explicit preferences, task stakes and topic scope. Do not generalize from these anchors to another topic, whole domain, model or execution capability. When a misconception is observed, explain that specific gap, irrespective of anchor; avoid using a wrong answer alone to assign F. Never remove risk or verification disclosures.

If the rubric resource is missing, do not improvise these thresholds: use preference-only instructions or plain-language provisional observations of specific answers without F–D classifications. Disclose the limitation.

## 4. Worked anchor boundary examples

These fictional examples are interpretive aids, not recorded interviews. They use a narrow topic and hypothetical provenance declaration.

| Evidence | Expected decision and rationale |
|---|---|
| User says “I have built many APIs” and correctly names idempotency, without explaining it. | U; routing claim and term recognition only. |
| User explains that a timed-out request may already have changed state, but cannot say what to do. | F on ambiguous retry effects, if apparently unaided; B only. |
| User explains the risk, proposes checking an operation identifier and explains that the durable result distinguishes completed from unresolved. | W on ambiguous retry effects; B/R/N/V; one scenario, limited confidence. |
| The same user repeats the solution after the interviewer changes the service name. | Still W; same decisive conditions. |
| A second independently reasoned scenario has an operation result that is temporarily unavailable; user evaluates delaying retry versus duplicate effects, explains a bounded reconciliation approach and checks. Both scenarios contain explicit trade-offs and at least one meaningful limit. | A if W+T is evidenced in both and changed-condition reasoning is explicit; not a claim of database mastery. |
| Both scenarios involve interacting constraints, both explain failure boundaries and boundary-sensitive checks; the second changes a decisive condition. | D only when all D conditions are actually observed, not inferred from the prior example. |
| An otherwise strong user later asserts retries are always safe, contradicting the decisive claim, and no neutral clarification resolves it. | Restrict the disputed finding; U/unresolved unless an explicitly supported unaffected lower anchor remains. Do not erase unrelated topics. |
| User prefers concise advanced terminology after receiving only assisted answers. | U; honor the explicit preference, define unfamiliar terms when useful and preserve safeguards. |

## Map evidence to behavior and output

Use [instruction-generation.md](instruction-generation.md) as the normative compilation procedure. The anchor table above supplies topic depth defaults only; it never sets communication preferences or authority. Use its clause trace, precedence, compression and review checks. Where the compiler resource is missing, follow the entrypoint fallback rather than improvising a stronger claim. The user-facing summary and standalone instructions are separate artifacts; neither may imply unsampled competence or practical execution.
