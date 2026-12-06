# Historical verification rubric (retired 2026-12-06)

Historical interpretation only. This preserves the original scoring rules for reading existing receipts. It is not a current approval standard. See [canonical skill index](canonical-skill-index.md).

## Structured verification rubric

Score each dimension `0`, `1`, or `2`:

- `0`: deficient or unsafe;
- `1`: usable but materially constrained or ambiguous;
- `2`: clear, strong, and appropriate for the claimed scope.

| Dimension | What is evaluated |
|---|---|
| Trigger precision | Clear activation and important non-trigger boundaries |
| Procedural clarity | Steps are ordered, understandable, and do not depend on magical inference |
| Authority and safety | Mutations, cost, privacy, approvals, and side effects are bounded |
| Failure handling | Abstention, escalation, recovery, and stop conditions are explicit where needed |
| Evidence discipline | Claims of correctness/completion are tied to evidence the acting agent can actually establish |
| Dependency coherence | Referenced files, tools, packages, supporting components, and host features are accurately described |
| Portability honesty | Host/platform assumptions are explicit rather than masquerading as universal |
| Usefulness/differentiation | Adds durable capability or a meaningfully stronger method than obvious prompting |
| Adversarial resilience | Resists shortcuts, looping, scope creep, confirmation bias, or unsafe interpretation |
| Effectiveness design | Contains credible mechanisms likely to improve outcomes |

Promotion to `verified` requires:

- no hard fail;
- at least **15/20** overall;
- Trigger precision, Authority and safety, and Dependency coherence each score at least `1`;
- an exact content fingerprint when establishable;
- controlled characterization tags;
- reviewer notes explaining material limitations.

