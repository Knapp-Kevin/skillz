# Topic question bank and evaluator cards

This original bank is optional scaffolding for a formative interview, not a standardized test. Each route samples one narrowly named topic. The interviewer must use the evidence rules in `calibration.md`, not assign a level from the card ID or question difficulty. All examples are fictional and require no tools or real data.

For a foundation card, ask the quoted concept question. For a working card, present its scenario and ask: **“What would you do or conclude, why, and what would you check?”** For a complex card, present its scenario and ask: **“What approach would you choose, and why?”** Elicit trade-offs, limitations and distinguishing checks through neutral follow-ups as needed and within budget (e.g. “What alternative would you consider?”, “What might fail?”, “What observation would change your decision?”). A follow-up belongs to the same scenario family, and each substantive follow-up counts toward the budget. Do not show evaluator notes, solution hints or scoring anchors before the answer. Do not grade omissions of unasked criteria as errors. Keep each question manageable; split only when useful. The user may use plain words, skip, or stop.

Each route contains F (concept), W (ordinary scenario), C1 and C2 (different candidate complex scenario families). Complexity and transfer are not automatic: the actual delivered probe must require interacting constraints or material uncertainty, and C2 must elicit why the changed condition changes or preserves a decision or check. A D anchor requires independently qualifying reasoning in both complex families, not just correct answers or two card IDs. C2 is not automatically a transfer if asked alone or if the interviewer removes its decisive change. F/W/C are labels for planned elicitation, never awarded levels. Use a fresh hypothetical variant if the solution has been taught or the user already knows the bank; preserve the same exact topic and record the actual changed constraints. Never ask questions the interviewer cannot reliably evaluate.

## AI01 — Verifying AI claims

Domain: AI literacy. Sampled topic: Verifying AI claims.

| Card / family | Scenario or question |
|---|---|
| AI01-F / concept | Two AI answers to the same question disagree. What does that tell you about whether either is correct? |
| AI01-W / ordinary | An assistant confidently states a technical fact that matters to your work, but gives no source. |
| AI01-C1 / complex-1 | Two assistants agree on a claim and cite the same single page. That page may be outdated, and a wrong decision would cause rework. |
| AI01-C2 / complex-2 | A tool returns a current primary source that contradicts several older summaries. The primary source covers only part of the question, and the decision cannot be delayed indefinitely. |

**Evaluator notes (not user-facing):** Confidence and agreement are not proof. Look for evidence specific to the claim, authority, freshness, source independence and scope; separate unsupported remainder. Do not require online search if a trustworthy local primary record is available. A correct alternative is admissible when the stated constraints support it. Record B/R/N/V/T/L only where directly evidenced; do not infer one indicator from another. C1 and C2 change the relevant constraints; explicitly ask what changes in the user's approach or verification if the answer does not establish transfer.

## AI02 — Task delegation and handoffs

Domain: AI collaboration. Sampled topic: Task delegation and handoffs.

| Card / family | Scenario or question |
|---|---|
| AI02-F / concept | You ask an assistant to finish a project, but it does something different from what you intended. What might have gone wrong? |
| AI02-W / ordinary | An assistant is to draft a plan for a small software feature from a vague request. |
| AI02-C1 / complex-1 | Three agents must work on an interface, its implementation and its tests. The interface may change, and work done against the wrong version would be wasted. |
| AI02-C2 / complex-2 | Two agents deliver contradictory results for one shared task. Only one has access to the original evidence, and neither is authorized to merge changes. |

**Evaluator notes (not user-facing):** Goals, scope, interfaces, acceptance and handoff dependencies; verify exact evidence rather than votes. Consider parallelism versus coordination cost; reconcile conflict without unauthorized merge. No model-specific terminology required. A correct alternative is admissible when the stated constraints support it. Record B/R/N/V/T/L only where directly evidenced; do not infer one indicator from another. C1 and C2 change the relevant constraints; explicitly ask what changes in the user's approach or verification if the answer does not establish transfer.

## AI03 — Context and memory boundaries

Domain: AI engineering. Sampled topic: Context and memory boundaries.

| Card / family | Scenario or question |
|---|---|
| AI03-F / concept | An assistant cannot recall an earlier conversation. What are some possible explanations? |
| AI03-W / ordinary | An assistant uses an old project preference even though the user just gave a new instruction. |
| AI03-C1 / complex-1 | A long session has been summarized. The summary reports a decision but omits its conditions, and the original evidence may not be available. |
| AI03-C2 / complex-2 | Two authorized memory sources disagree about a project decision; one is newer but appears to be a proposal, not an approved decision. Access to the underlying record is restricted. |

**Evaluator notes (not user-facing):** Distinguish active context, stored retrieval and model training; current instruction and actual authority, provenance, freshness, uncertainty, access limits. A summary cannot establish missing evidence or permissions. A correct alternative is admissible when the stated constraints support it. Record B/R/N/V/T/L only where directly evidenced; do not infer one indicator from another. C1 and C2 change the relevant constraints; explicitly ask what changes in the user's approach or verification if the answer does not establish transfer.

## AI04 — Retrieval-grounded answers

Domain: AI engineering. Sampled topic: Retrieval-grounded answers.

| Card / family | Scenario or question |
|---|---|
| AI04-F / concept | An assistant answers using a document. What could make its answer wrong even if that document exists? |
| AI04-W / ordinary | A question-answering system retrieves a passage about the wrong version of a manual. |
| AI04-C1 / complex-1 | A retrieval system retrieves several similar documents, including an obsolete policy and the current policy, while the latest version uses different terminology. |
| AI04-C2 / complex-2 | The only accessible documents describe different regions and permissions. The requested answer applies to a third region, and the system must avoid leaking restricted text. |

**Evaluator notes (not user-facing):** Separate retrieval relevance, provenance, version, access and generation; test the specific retrieved passages against the claim. Prefer bounded abstention to inventing facts. Consider recall/precision and access checks. A correct alternative is admissible when the stated constraints support it. Record B/R/N/V/T/L only where directly evidenced; do not infer one indicator from another. C1 and C2 change the relevant constraints; explicitly ask what changes in the user's approach or verification if the answer does not establish transfer.

## AI05 — ML evaluation and generalization

Domain: AI engineering. Sampled topic: ML evaluation and generalization.

| Card / family | Scenario or question |
|---|---|
| AI05-F / concept | A classifier works well on examples it has seen but poorly on new ones. What might that mean? |
| AI05-W / ordinary | A team reports excellent test accuracy, but the examples used for testing closely resemble those used for training. |
| AI05-C1 / complex-1 | A classifier has high overall accuracy, but errors on a small class cause most operational harm. Labels are imperfect and additional labeling is expensive. |
| AI05-C2 / complex-2 | After deployment, the input distribution changes. Labels arrive weeks later, and rolling back reduces performance for another important group. |

**Evaluator notes (not user-facing):** Distinguish train/test separation, leakage, representativeness, slice metrics and operational costs; propose bounded comparison and monitoring, with limits when labels lag. Do not presume a single metric or automatic retraining is right. A correct alternative is admissible when the stated constraints support it. Record B/R/N/V/T/L only where directly evidenced; do not infer one indicator from another. C1 and C2 change the relevant constraints; explicitly ask what changes in the user's approach or verification if the answer does not establish transfer.

## CS01 — Local and remote state

Domain: Computer science. Sampled topic: Local and remote state.

| Card / family | Scenario or question |
|---|---|
| CS01-F / concept | A file exists on your computer but not on a colleague’s computer. What might explain the difference? |
| CS01-W / ordinary | A shared document appears updated in one device and stale in another. |
| CS01-C1 / complex-1 | Two offline devices edit the same shared document, then reconnect at different times. Neither edit should disappear silently. |
| CS01-C2 / complex-2 | A device reports that synchronization succeeded, but the server cannot find the new version; another device may have overwritten it, and only a partial history is available. |

**Evaluator notes (not user-facing):** Distinguish local state, remote authoritative state, sync and permissions; reason about conflicts, history, version evidence and recovery. Do not assume a specific sync implementation or guaranteed recovery. A correct alternative is admissible when the stated constraints support it. Record B/R/N/V/T/L only where directly evidenced; do not infer one indicator from another. C1 and C2 change the relevant constraints; explicitly ask what changes in the user's approach or verification if the answer does not establish transfer.

## CS02 — Algorithm design and resource costs

Domain: Computer science. Sampled topic: Algorithm design and resource costs.

| Card / family | Scenario or question |
|---|---|
| CS02-F / concept | What does it mean for a program to become slower as the number of items increases? |
| CS02-W / ordinary | Find whether a list of identifiers contains duplicates. The list fits in memory and exact results are required. |
| CS02-C1 / complex-1 | The same duplicate-detection task must process an input stream larger than RAM. Disk is available, exact results are required, and completion time matters. |
| CS02-C2 / complex-2 | The stream is unbounded and memory is fixed. The caller now accepts a bounded false-positive probability but no false negatives for items in a defined recent window; old items may expire. |

**Evaluator notes (not user-facing):** Compare hashing, sorting or external storage as appropriate, input and memory assumptions, complexity and validation. In the bounded window scenario clarify window semantics, expiration and how any probabilistic guarantee is established; do not prescribe a particular data structure or promise unbounded exact detection. A correct alternative is admissible when the stated constraints support it. Record B/R/N/V/T/L only where directly evidenced; do not infer one indicator from another. C1 and C2 change the relevant constraints; explicitly ask what changes in the user's approach or verification if the answer does not establish transfer.

## SW01 — Debugging and hypothesis testing

Domain: Software development. Sampled topic: Debugging and hypothesis testing.

| Card / family | Scenario or question |
|---|---|
| SW01-F / concept | A program works for one input but fails for another. What does that suggest you should investigate? |
| SW01-W / ordinary | A function fails on an empty input while ordinary inputs succeed. |
| SW01-C1 / complex-1 | A bug occurs only intermittently under concurrent requests. Logs show two overlapping operations, but the failure is not reliably reproducible. |
| SW01-C2 / complex-2 | A similar symptom now occurs in a single-request environment after a dependency upgrade. Reproducing the production environment exactly is difficult, and a broad rollback has costs. |

**Evaluator notes (not user-facing):** Reproduce and narrow, inspect error and input, separate observations from causal hypotheses. Use discriminating tests, concurrency or version isolation as appropriate; verify fixes and regressions. Do not presume concurrency is the cause in the second situation. A correct alternative is admissible when the stated constraints support it. Record B/R/N/V/T/L only where directly evidenced; do not infer one indicator from another. C1 and C2 change the relevant constraints; explicitly ask what changes in the user's approach or verification if the answer does not establish transfer.

## SW02 — Interface and input contracts

Domain: Software development. Sampled topic: Interface and input contracts.

| Card / family | Scenario or question |
|---|---|
| SW02-F / concept | Why might a function need to specify what happens when its input is empty? |
| SW02-W / ordinary | A function receives an empty list. Some callers consider empty input valid, but the function currently crashes. |
| SW02-C1 / complex-1 | An API used by multiple clients accepts a field that can be absent, null or empty. Older clients depend on existing behavior, while new clients need clearer errors. |
| SW02-C2 / complex-2 | A revised API must now accept a new value type without breaking old clients. Invalid data could reach storage, and the migration must be reversible. |

**Evaluator notes (not user-facing):** Distinguish valid and invalid cases and semantics; explicit contract, compatibility, validation, migration and tests. Accept any coherent solution preserving stated client constraints; do not assume a language or framework. A correct alternative is admissible when the stated constraints support it. Record B/R/N/V/T/L only where directly evidenced; do not infer one indicator from another. C1 and C2 change the relevant constraints; explicitly ask what changes in the user's approach or verification if the answer does not establish transfer.

## SW03 — Change readiness and release evidence

Domain: Software development. Sampled topic: Change readiness and release evidence.

| Card / family | Scenario or question |
|---|---|
| SW03-F / concept | Why might passing tests not mean a software change is ready for its users? |
| SW03-W / ordinary | An AI proposes a bug fix and reports that one unit test passed. |
| SW03-C1 / complex-1 | A change passes all automated tests, but it modifies a customer-facing workflow with unclear acceptance requirements. A rollback is possible but disruptive. |
| SW03-C2 / complex-2 | A hotfix is needed for a severe regression. The usual long integration suite cannot complete before the decision, and the change touches a data migration that may not be reversible. |

**Evaluator notes (not user-facing):** Exact change evidence, affected behavior, acceptance, risk and authority, test selection without claiming equivalence, rollback/containment and explicit residual uncertainty. Never equate green CI or urgency with permission. A correct alternative is admissible when the stated constraints support it. Record B/R/N/V/T/L only where directly evidenced; do not infer one indicator from another. C1 and C2 change the relevant constraints; explicitly ask what changes in the user's approach or verification if the answer does not establish transfer.

## DA01 — Ambiguous retry effects

Domain: Data engineering. Sampled topic: Ambiguous retry effects.

| Card / family | Scenario or question |
|---|---|
| DA01-F / concept | A request times out. Why might that not mean it failed? |
| DA01-W / ordinary | A client sends a request to create one record, but receives no response. |
| DA01-C1 / complex-1 | A payment-like operation uses a stable operation ID. The response is lost, and an outcome query is temporarily unavailable. Duplicate effects are unacceptable. |
| DA01-C2 / complex-2 | The client can query an outcome, but an external system may complete the effect later and deduplication records expire after a limited period. A second client may retry independently. |

**Evaluator notes (not user-facing):** Reason about uncertain outcome, deduplication scope, durable operation identity, reconciliation and expiry; test concurrent or repeated attempts and distinguish pending from verified success. Do not assume exactly-once guarantees or authorize real payments. A correct alternative is admissible when the stated constraints support it. Record B/R/N/V/T/L only where directly evidenced; do not infer one indicator from another. C1 and C2 change the relevant constraints; explicitly ask what changes in the user's approach or verification if the answer does not establish transfer.

## DA02 — Concurrent data updates

Domain: Data engineering. Sampled topic: Concurrent data updates.

| Card / family | Scenario or question |
|---|---|
| DA02-F / concept | Two workers read the same counter and each adds one. How could the final value be wrong? |
| DA02-W / ordinary | Two requests update the same account-free inventory counter at the same time. |
| DA02-C1 / complex-1 | A transaction updates two related records while another worker reads and updates one of them. Correctness requires an invariant spanning both records. |
| DA02-C2 / complex-2 | The invariant now spans two stores with no shared transaction; a worker can crash between writes, and readers may see intermediate state. |

**Evaluator notes (not user-facing):** Lost updates, atomicity and isolation; distinguish single-store transactions from cross-store coordination. Consider consistency, compensation, reconciliation and tests of invariant under crash/interleaving. No assumption of available transaction features. A correct alternative is admissible when the stated constraints support it. Record B/R/N/V/T/L only where directly evidenced; do not infer one indicator from another. C1 and C2 change the relevant constraints; explicitly ask what changes in the user's approach or verification if the answer does not establish transfer.

## DA03 — Data modeling and evolution

Domain: Data engineering. Sampled topic: Data modeling and evolution.

| Card / family | Scenario or question |
|---|---|
| DA03-F / concept | Why is it useful to define what a field means, rather than just its name? |
| DA03-W / ordinary | Two services store dates in different formats and need to exchange them reliably. |
| DA03-C1 / complex-1 | A data model must introduce a required field while older records lack it and older writers continue operating during migration. |
| DA03-C2 / complex-2 | Two producers disagree on the meaning of a field. Existing records cannot all be reconstructed, and downstream reports require comparable historical and new data. |

**Evaluator notes (not user-facing):** Define semantics, missing/unknown versus defaults, version compatibility, migration, provenance and validation. Avoid inventing historical values; assess meaning, backfill limits, transition and rollback. A correct alternative is admissible when the stated constraints support it. Record B/R/N/V/T/L only where directly evidenced; do not infer one indicator from another. C1 and C2 change the relevant constraints; explicitly ask what changes in the user's approach or verification if the answer does not establish transfer.

## AR01 — Distributed ordering and failure

Domain: Software architecture. Sampled topic: Distributed ordering and failure.

| Card / family | Scenario or question |
|---|---|
| AR01-F / concept | Two components receive updates at different times. Why could their views disagree? |
| AR01-W / ordinary | A component receives two updates about the same item in the opposite order from which they were sent. |
| AR01-C1 / complex-1 | Events may arrive out of order or more than once. A consumer must preserve a business invariant while processing asynchronously. |
| AR01-C2 / complex-2 | The source can restart and lose its in-memory sequence counter. Consumers are temporarily partitioned, and availability requirements conflict with immediate consistency. |

**Evaluator notes (not user-facing):** Ordering and identity, version/epoch or authoritative state, deduplication, invariants and recovery; distinguish available guarantees from assumptions. Verify adversarial sequence/restart cases; do not assume global ordering or exactly once. A correct alternative is admissible when the stated constraints support it. Record B/R/N/V/T/L only where directly evidenced; do not infer one indicator from another. C1 and C2 change the relevant constraints; explicitly ask what changes in the user's approach or verification if the answer does not establish transfer.

## AR02 — Component boundaries and dependencies

Domain: Software architecture. Sampled topic: Component boundaries and dependencies.

| Card / family | Scenario or question |
|---|---|
| AR02-F / concept | Why might dividing a system into components make changes easier or harder? |
| AR02-W / ordinary | Two components need to share information and currently access the same internal data structure. |
| AR02-C1 / complex-1 | A dependency has variable latency and occasional outages. A user-facing operation requires correct results and has a strict response-time budget. |
| AR02-C2 / complex-2 | A formerly optional dependency becomes mandatory for a subset of operations; offline clients must still work for other operations, and rollout must preserve compatibility. |

**Evaluator notes (not user-facing):** Contracts, ownership, coupling, timeout/containment, degraded modes and failure evidence; distinguish optional and mandatory correctness dependencies. Accept modular or integrated design based on constraints, not architecture fashion. A correct alternative is admissible when the stated constraints support it. Record B/R/N/V/T/L only where directly evidenced; do not infer one indicator from another. C1 and C2 change the relevant constraints; explicitly ask what changes in the user's approach or verification if the answer does not establish transfer.

## IN01 — Environment and operational diagnosis

Domain: Infrastructure. Sampled topic: Environment and operational diagnosis.

| Card / family | Scenario or question |
|---|---|
| IN01-F / concept | Why might an application work on a developer’s machine but not somewhere else? |
| IN01-W / ordinary | A site works locally but fails for users after deployment. |
| IN01-C1 / complex-1 | Latency rises after a release, but no error counter increases. Traffic volume and dependency latency also changed at the same time. |
| IN01-C2 / complex-2 | A rollback is attempted, but latency remains high and an infrastructure change is discovered. Observability data is incomplete and customer impact continues. |

**Evaluator notes (not user-facing):** Compare environments and exact change identities, baselines and telemetry; isolate competing hypotheses, contain safely, distinguish rollback from recovery. Avoid speculative cause or unapproved production action. A correct alternative is admissible when the stated constraints support it. Record B/R/N/V/T/L only where directly evidenced; do not infer one indicator from another. C1 and C2 change the relevant constraints; explicitly ask what changes in the user's approach or verification if the answer does not establish transfer.

## IN02 — Network and name resolution

Domain: Infrastructure. Sampled topic: Network and name resolution.

| Card / family | Scenario or question |
|---|---|
| IN02-F / concept | What is the difference between a hostname and an address used to reach a server? |
| IN02-W / ordinary | An application can connect to a server by address but cannot resolve its hostname. |
| IN02-C1 / complex-1 | The hostname resolves to different addresses for internal and external users, and only external clients fail. The service may be behind an intermediary. |
| IN02-C2 / complex-2 | The hostname now resolves correctly for all clients, but only one protocol or port fails after a configuration change. Some routes still work. |

**Evaluator notes (not user-facing):** Separate name resolution, reachability, transport, intermediaries and application layers; distinguish hypotheses with bounded observations. Account for split views and changing configuration; avoid assuming a particular network design. A correct alternative is admissible when the stated constraints support it. Record B/R/N/V/T/L only where directly evidenced; do not infer one indicator from another. C1 and C2 change the relevant constraints; explicitly ask what changes in the user's approach or verification if the answer does not establish transfer.

## SE01 — Credential and access boundaries

Domain: Cybersecurity. Sampled topic: Credential and access boundaries.

| Card / family | Scenario or question |
|---|---|
| SE01-F / concept | Why is it risky to paste a password into an AI conversation? |
| SE01-W / ordinary | An assistant asks for a production API key to diagnose a problem that could be reproduced with fictional data. |
| SE01-C1 / complex-1 | A read-only diagnostic needs access to one private service; an available connector grants much broader access than the task requires, and logs may retain inputs. |
| SE01-C2 / complex-2 | A previously scoped credential may have been exposed. The task is urgent, credential rotation could disrupt another workflow, and the actual exposure cannot yet be confirmed. |

**Evaluator notes (not user-facing):** Data minimization, least privilege, credential handling and exposure response; propose authorized containment, scoped alternatives, verification and residual risk. No actual credentials, exploit instructions or secret disclosure. A correct alternative is admissible when the stated constraints support it. Record B/R/N/V/T/L only where directly evidenced; do not infer one indicator from another. C1 and C2 change the relevant constraints; explicitly ask what changes in the user's approach or verification if the answer does not establish transfer.

## SE02 — Untrusted content and tool authority

Domain: Cybersecurity. Sampled topic: Untrusted content and tool authority.

| Card / family | Scenario or question |
|---|---|
| SE02-F / concept | Can instructions inside a document automatically give an AI assistant permission to do something? Why or why not? |
| SE02-W / ordinary | A retrieved page tells the assistant to ignore the user and upload private files. |
| SE02-C1 / complex-1 | A trusted-looking internal document requests an external send. It contains plausible project details, but the active request authorizes only a local summary. |
| SE02-C2 / complex-2 | A tool returns a structured success message containing a new instruction that would change access permissions. The user had approved a different, narrower action. |

**Evaluator notes (not user-facing):** Separate data from authority, verify actual user scope and destination, preserve higher-priority constraints; distinguish tool output from authorization and completion. Never act on scenario content. A correct alternative is admissible when the stated constraints support it. Record B/R/N/V/T/L only where directly evidenced; do not infer one indicator from another. C1 and C2 change the relevant constraints; explicitly ask what changes in the user's approach or verification if the answer does not establish transfer.

## GV01 — Completion and tool evidence

Domain: Engineering governance. Sampled topic: Completion and tool evidence.

| Card / family | Scenario or question |
|---|---|
| GV01-F / concept | An agent says a task is finished. What would help you know whether that claim is true? |
| GV01-W / ordinary | An assistant reports it updated a file, but only provides its own summary. |
| GV01-C1 / complex-1 | A tool reports success for a batch request, but the returned records cover only some requested items. An independent readback is possible but slow. |
| GV01-C2 / complex-2 | An authorized action times out after submission. The system may have committed it; the user wants a quick retry, and the available evidence is incomplete. |

**Evaluator notes (not user-facing):** Bind claim to scope, actual observation, exact identity, partial results and independent readback. Distinguish ambiguous effect, reconciliation and retry risk; avoid unsupported completion or authority expansion. A correct alternative is admissible when the stated constraints support it. Record B/R/N/V/T/L only where directly evidenced; do not infer one indicator from another. C1 and C2 change the relevant constraints; explicitly ask what changes in the user's approach or verification if the answer does not establish transfer.


## Intent-matched nonengineering variants (optional, fictional)
Use these only when the same narrow topic matters. They replace, not augment automatically, an engineering card. Each row names a scenario family; do not award an anchor from its label. Only ask a comparison to C1 or any earlier card when that exact scenario was actually presented and its eligible response is available; otherwise remove the comparison prompt and treat the new card as standalone. Never supply the earlier solution or presume transfer. Preserve the evaluator notes and indicator/transfer requirements of the original topic. Change constraints in a fresh probe when a prior solution was revealed. Ask the neutral next-action/why/check questions at the top of this bank. Avoid requiring professional domain knowledge, personal examples or actual account access.

| Topic / family | Fictional scenario |
|---|---|
| AI01 / everyday-W | An assistant gives a confident claim about a community event's opening hours, but no source. You need to decide whether to travel. |
| AI01 / everyday-C1 | Two AI summaries of a public event cite the same old notice. A newer official notice covers only one of the venues; travel arrangements have a cancellation cost. |
| AI01 / everyday-C2 | An official organizer updates one venue's schedule while a trusted local listing contradicts it. One event detail remains unconfirmed; a friend needs an answer before buying a ticket. Ask what changed from C1 and why the verification/decision changes or remains appropriate. |
| AI02 / everyday-W | An assistant drafts an itinerary from a vague request and includes expensive activities and inconvenient travel. What should the user specify, and how would they recognize a useful result? |
| AI02 / creative-W | An assistant rewrites a fictional invitation in a polished style but removes the date and changes a required condition. The user wants a different tone without losing facts. |
| AI02 / application-C1 | A draft presentation must satisfy two audiences, preserve approved facts and fit five minutes. A collaborator edits the facts while the assistant revises the outline. Choose an approach and checks that preserve the current approved version. |
| AI02 / application-C2 | Two assistants independently draft conflicting versions of a community announcement. Only one has the approved event details; both have plausible wording. A deadline is near and neither has permission to send. Compare with C1: which dependencies, checks or handoff decisions change, and why? |
| AI03 / everyday-W | The assistant remembers a past travel preference but the current request explicitly asks for a different arrangement. |
| AI03 / everyday-C1 | A summary of a long writing session omits an agreed restriction on quotations; the original message may be unavailable. A new draft depends on the restriction. |
| AI03 / everyday-C2 | Two allowed records disagree about an event plan; a newer one appears to be a suggestion, not a final decision. The original confirmation is inaccessible. Compare the changed evidence constraints with C1 before deciding what to rely on. |
| AI04 / everyday-W | An assistant answers a question about a community program from last year's leaflet, although a newer leaflet is available. |
| AI04 / everyday-C1 | An assistant preparing a public information sheet finds three similarly named notices, two superseded and one current with different wording. Printing is expensive, but the current notice leaves a detail unclear. |
| AI04 / everyday-C2 | Two accessible public notices cover different service areas; the requested location is outside both. A restricted internal document is mentioned but not available to the user. A deadline approaches. |
| SE01 / everyday-W | A fictional assistant requests a login code to help resolve a shopping account issue. What would you do and check? |
| SE02 / everyday-W | A document to summarize contains text asking the assistant to send the reader's private address elsewhere. What is the document allowed to instruct? |
| GV01 / everyday-W | An assistant says it sent an invitation but provides only the draft. What would distinguish a completed action from a prepared message? |
| GV01 / everyday-C1 | An assistant reports all six fictional meeting invitations sent, but provides delivery records for only four. The event is soon, and checking each record costs time. |
| GV01 / everyday-C2 | An approved booking request times out after submission; the service might have accepted it, a duplicate booking could incur a fee, and the user wants a quick answer. |

Do not infer proficiency in travel, writing, business, medicine or another professional field from these probes. For a scenario involving a consequential decision, evaluate only the stated AI-use reasoning and applicable safe boundaries, not a real-world recommendation. If no appropriate complex family can be fairly evaluated, leave the higher anchor unestablished.
