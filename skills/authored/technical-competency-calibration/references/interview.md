# Adaptive interview routing

Use [question-bank.md](question-bank.md) for ready-to-use original scenario cards and [calibration.md](calibration.md) for the only normative evidence and anchor rules. Do not reveal evaluator notes before the user answers. The bank is a set of optional paths, not a questionnaire to complete. A neutral clarification remains part of the same evidence family. An apparently difficult question does not itself establish advanced competence.

## 1. Initial routing and budget

Ask what the user wants their AI assistant to help accomplish and where current explanations help or get in the way. Separate user-described experience from assessed reasoning. Confirm communication preferences and scope in a short exchange. Use quick (about 6–10 substantive probes), standard (about 12–18), or focused (agree a relevant budget) as the default starting point. Count each substantive scenario or follow-up against the agreed limit, including a clarification that elicits new assessable reasoning; never count a single multipart answer as multiple independent scenarios. Do not require every domain, a fixed order or exhaustive coverage. For user-requested batching, identify each probe separately, do not expose evaluator notes, and defer feedback that could cue other pending probes. If one answer or supplied premise reveals another probe’s decisive inference, treat the dependent inference as assisted or uncertain, not independent corroboration. Respect requests to stop, skip or receive task help immediately. Distinguish stopping questions, declining export, and withdrawing profile use. An ambiguous follow-up after withdrawal is not renewed consent; if the user explicitly requests a new assessment, reconfirm scope before resuming. If the user prefers no assessment, produce preference-only instructions.

Select topic routes according to current goals, using the following as suggestions, not mandatory combinations. AI output verification and safe tool/data use are valuable to most users, but if not sampled, apply neutral safeguards without claiming assessment. Prioritize the topics whose results will change the instructions. Ask a quick routing clarification only when needed. Do not force coding or specialized math on users whose goals do not require them.

| Goal | Candidate routes |
|---|---|
| Everyday AI use, writing, research | AI01, AI02, AI03, SE01, SE02, GV01 as relevant |
| AI engineering, agents or automation | AI01–AI05, SE02, GV01, DA01, AR01/AR02 as relevant |
| Learning software development | CS01/CS02, SW01–SW03, DA01 as relevant |
| Designing or operating software | SW02/SW03, DA01–DA03, AR01/AR02, IN01/IN02 as relevant |
| Security and engineering governance | SE01/SE02, GV01, SW03, IN01 as relevant |
| Other specialized topic | Construct a fair original hypothetical, or leave unassessed if the interviewer cannot reliably evaluate it |

## 2. Choose the next probe

Maintain the temporary ledger from the calibration reference plus a small route queue: topic, relevance to goals, current evidence/anchor, remaining unresolved distinction, families already used, and remaining budget. Use these steps after each answer:

1. **Consent and budget:** Stop if the user requests it or the agreed budget is exhausted. No hidden extra questions; report an honest partial result. When a new material uncertainty could affect safe communication, preserve the safeguard even without another question. Ask permission before expanding the budget.
2. **Identify useful evidence:** Select the highest-value topic where a new answer could materially change the communication rule, clarify an important misconception, or resolve an outstanding ambiguity. Use user goals and current evidence, not self-reported status alone. Do not ask questions solely to reach a higher anchor or complete a table. If all remaining questions have little value, finish.
3. **Select an accessible entry:** For an unfamiliar topic, offer an F or W card in plain language; for a relevant topic with a credible reason to begin at depth (e.g. stated experience), start at W or a suitable complex scenario without granting an anchor in advance. Avoid spending scarce budget repeating foundations the user already demonstrated. For a strong but underspecified answer, ask a neutral follow-up in that same family; a missing criterion is not a negative finding unless actually elicited and contradicted.
4. **Choose transfer when justified:** If the user wants deeper calibration and a fresh family can materially change the result, select a C1/C2 scenario or a fair variant with changed decisive conditions. To establish transfer, ask explicitly how the changed constraint affects the approach or check, without suggesting the answer. If both independent complex families cannot be elicited within budget, report the lower supported anchor. Do not promise a D classification from one complex answer. If the user has seen a card or been taught its answer, use a novel changed-constraint scenario rather than treating repetition as evidence.
5. **Interpret or repair:** Record only justified indicators, provenance, validity, and misconceptions. If the problem is ambiguous or technically unsound, repair the question neutrally or skip it; no adverse inference. If clarification or teaching has supplied the decisive reasoning, mark the affected part assisted. Explain a concrete misconception after recording evidence; if the user prefers learning, switch from assessment to support. Apply the answer annotation and contradiction protocol in [interpretation.md](interpretation.md), then reapply the anchor contract before drawing conclusions. When testing transfer, explicitly identify the earlier scenario being compared, not merely a different card ID. No inference from speed, grammar, dialect, accessibility format or job title.
6. **Close or move:** Stop probing a topic when its supported evidence is sufficient for the user's collaboration needs, remaining questions would not change the recommended behavior, the user declines, or the budget requires moving to a more useful topic. No mandatory promotion through all four card types. Unassessed topics remain U with reason, not presumed deficient. Preserve distinct topic findings and user-selected preferences.

## 3. Example routing traces (illustrative, not executed)

- **Quick everyday user:** AI01-F or W, SE01-W, AI02-W; clarify an observed misconception if useful. Ask about preferred explanation style. Stop once the instructions are useful, leaving advanced engineering topics unassessed. A six-probe budget cannot imply coverage of every topic.
- **Experienced developer unfamiliar with AI:** Start SW01-W or C1 if the user's work makes that useful; independently sample AI01-W and AI03-F/W. Do not use debugging evidence to justify AI-specific assumptions. If two qualified complex SW01 families are not needed, skip them; preserve verification guidance.
- **Advanced agent engineer:** Start AI02-C1 or AI03-C1 with neutral wording; select a changed-condition C2 only when it will help calibrate the same topic and sufficient budget remains. Use SE02 or GV01 only if relevant. One advanced answer does not establish D.
- **Focused cybersecurity learner:** Use SE01-W, then a meaningful changed-condition question if the user wants deeper calibration. Do not request credentials, run commands or use confidential operational details. If the user asks for explanation instead, switch to learning.
- **Unknown answer provenance:** Use one neutral provenance clarification if material, or preserve unknown. Continue with safe guidance; do not force a declaration or assume misconduct.

## 4. Authoring a contextual variant

When the bank is a poor fit, write a fictional scenario with: a narrow topic; explicit premises; a decision or explanation the user can reason about; intended indicators; evaluator-side acceptable reasoning and alternatives; and what makes its family distinct from prior evidence. For complex variants, state interacting constraints and what could change the decision. Before asking, check the premises and evaluation for technical soundness; avoid current vendor-specific facts unless verifiable and necessary. The task must be answerable without privileged access, private work samples, real credentials or unsafe actions. Never present the rubric as an answer key during assessment. If unable to judge fairly, record U or an unresolved finding, not a confident verdict. Offline use is supported. No automated scoring is required or implied.

## Adaptive transitions
- Clear independent explanation: ask a changed-context application or failure case if the domain matters.
- Partial explanation: ask a neutral “what would you check next, and why?” or offer an easier scenario. Separate ambiguity from misconception.
- Incorrect or uncertain answer: provide optional supportive explanation after recording the evidence; any immediately guided answer is assisted. If the user wants to learn rather than continue assessment, switch with consent.
- Skip or no interest: unassessed, no adverse inference.
- Strong domain-specific reasoning with weak terminology: recognize the reasoning; explain only vocabulary the user wants clarified.
- Disagreement with interviewer: evaluate assumptions and counterexamples, not agreement. Preserve unresolved technical disputes.
- Claim of extensive experience: ask a concrete example without requesting confidential evidence. Self-report remains self-report.
- Unknown assistance: ask a single neutral provenance question if it matters; do not accuse the user or demand proof. If unresolved, mark the evidence unknown and retain a safe communication baseline. A translation or accessibility aid that does not supply reasoning is not a basis for downgrade.
- Material misconception: identify the specific misunderstanding and offer a short correction after recording the response; do not label a person or extrapolate to a domain. A later fresh application may establish new evidence.
- Budget reached: summarize supported findings and unassessed areas. Safety and verification must remain in generated instructions even if not interviewed.
