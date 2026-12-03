# Skill Trial Evidence Auditor v0.3.0 discovery and first remediation

Date 2026-12-02. Owner-authorized P0 #1052. Baseline main ce319543bb1eb5c207c79c7891da0a19a45a2d4f, package ad22cbbde8bf7c15566011067d4f9018271db5e5, eight files; candidate 4d6934d50ae0074521200ec2eb43c89a40a6e33a, 12 files. Inspected original eight-file inventory, SKILL, README, checker, test methods, receipt contract, acceptance cases, MIT license, source contract and registry; synthetic receipt was inventoried by exact blob, not exhaustively reviewed in this pass. Historical original 44/44 tests and static 19/20 apply only to original tree 22dc96c351ffcf9c77b81c613415d9010b16984f, not this candidate. No independent host trial.

## Comparative discovery scope

Historical pinned README observations: TiesPetersen/SkillBenchmark at 6ba8132f; tardigrde/agent-skill-eval at 536101b7; KalarisLabs/research-agent-skills at a74b0dbe; exact pins and limitations in 2026-11-20-trial-evidence-gap-comparison.md. Do not treat these as current full code reviews.
New public methodological leads checked via public search summaries on 2026-12-02; no full code audit, copied prose, external runtime or license import:
- Anthropic, [Demystifying evals for AI agents](https://www.anthropic.com/research/demystifying-evals-for-ai-agents): distinguish grader types, repeat-trial behavior and agent-specific outcome dimensions. Requirements: preserve raw criteria and noncompensatory safeguards, calibrate graders; no assumption that multiple repeated calls are independent cases.
- AISI [Inspect log files](https://inspect.aisi.org.uk/eval-logs.html): recorded run/sample/epoch history and retry semantics. Requirements: reconcile all attempts, preserve original and successor receipts, do not hide retries or failed cases.
- [OpenAI Evals](https://github.com/openai/evals) and [OpenAI cookbook migration to Promptfoo](https://github.com/openai/openai-cookbook/blob/main/examples/evaluation/moving-from-openai-evals-to-promptfoo.md): existing frameworks can supply external evidence; auditor remains runner-neutral and never executes them by default.
- Fagerland et al. [paired binomial proportions](https://pubmed.ncbi.nlm.nih.gov/24648355/) and Fay/Lumbard [paired confidence intervals](https://pubmed.ncbi.nlm.nih.gov/33263202/): paired absolute effects require uncertainty suited to matching, not two independent-arm intervals or p-value alone. Specific method selection, implementation and independent oracle deferred to statistical qualification; no unverified formula imported.
- Anthropic [building strong safety evaluations](https://www.anthropic.com/research/building-strong-safety-evaluations): grader drift is a review target, not proof of current skill failure.

## Bounded gap matrix

| Area | Baseline observation | Disposition / acceptance |
|---|---|---|
| Population | Only submitted pairs, no independent roster or total assigned count | v0.3 compares separately retained raw plan SHA-256, exact skill/protocol, assignment and run IDs, snapshot, case/trigger; missing/extra/mismatch withhold. Independent prior custody and external attempt ledger still required. |
| Estimand | Qualified triggered positive subset; exclusions hold signal but not assigned effect | v0.3 label diagnostic scope, planned counts; v0.5 explicit assigned outcomes and failure/cancellation handling. |
| Protocol | Claimed preregistration and isolation flags; limited config identities | v0.5 frozen task/rubric/intervention and order, cluster, ledger, resource caps, independent verification. |
| Outcome | Binary PASS/FAIL plus incomplete | v0.5 original multidimensional criteria and hard-fail design; no scoring compensation for authority breaches. |
| Stats | Exact discordant p, ratio and absolute delta; repeated IDs suppress inference; underflow possible at extreme tails | v0.7 independently reviewed paired interval, sample planning, missingness and cluster limits, robust tails, mutation/property checks. |
| Efficiency | Median tokens only; duration captured but unused; missing telemetry not imputed | v0.7 paired resource metrics, coverage, cost per success, latency tails; no invented money conversion. |
| Grading/leakage | Independent/blind and leakage flags asserted, dedup exact IDs only | v0.5 stronger source/fixture/answer custody, calibrated grader, duplicated-family and contamination gates; externally verified flags remain necessary. |
| Cross-host and long-term | Equal within-pair configuration; no stratified effect or longitudinal history | v0.9 preserve distinct model/host cohorts, avoid pooled confounding; drift and version/receipt bindings. |
| Preferences/feedback | Basic scope prose; defect-only feedback | v0.3 complete two-key presentation lifecycle, closed schema and fictional non-loadable example, voluntary outcome route. No persistent values or mandatory runtime. |
| Self-evaluation | Synthetic checker tests, no independent agent performance | Final bounded A/B design and separate independent adjudicator; no paid/live runner or invented results; NOT_RUN until authorized environment exists. |

## First correction

Legacy receipt schema 1 readable; absent plan withholds recorded signal (behavioral change deliberately versioned). New separate plan JSON and SHA-256 are compared without authenticating timing/custody. Exact plan skill/protocol, roster assignments and assigned arm IDs/snapshot; duplicate IDs and digest mismatches invalid. Both bounded reads; no writes, external calls or runner execution. Original tests that assert withholding now use a matching synthetic plan so missing-plan gating cannot make the old negatives vacuously pass. Seven new test methods (55 total) and six source cases (21 total). Description shortened to 192 characters for strict consumer limit; entrypoint 15,680. Preferences are presentation-only; no policy, threshold, case or authority mutation. All newly authored source, MIT unchanged. Full successor qualification, comparative originality review and actual trial environment outstanding. No claim of comprehensive ecosystem search, observed efficacy or professional certification.

Next: qualify candidate, independent exact review, merge, then v0.5 design. Preserve frozen historical results; no new framework, service or external trial.

## Hosted admission correction

Initial head e2d207548cdd48fedad0eb68a8ae91e80b007102: download and input-boundary workflows passed, feedback gate rejected missing explicit entrypoint revocation term and engine gate rejected stale exact-blob curated Claude summary. Both corrected: explicit revocation restored and summary re-reviewed/rebound to actual successor entrypoint, no compatibility or feedback gate weakened. Helper/test bytes unchanged; actual successor tests and review pending. Entrypoint 15692 characters; 192-char canonical description. 

## Executable qualification coverage correction

All four hosted workflows and exact-head Codex review passed at 33a7428ce438d2022579d49039273d38ac347ddb, zero unexpected static host holds. Inspection of actual engine job 143994233507 shows that it invokes accounting tests and engine-level trial tests, but not the authored auditor's standalone suite. Add the explicit offline stdlib suite invocation to the existing focused engine step; no new workflow, permission, network action or gate relaxation. Package bytes unchanged. Do not claim 55/55 until the actual successor job log records execution. Successor CI and review pending.
