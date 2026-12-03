# Skill Trial Evidence Auditor

Standalone, offline first-party skill for assessing **whether a skill effectiveness claim has legitimate comparative evidence**. It neither launches model evaluations nor replaces the repository's static skill review process.

Start with [SKILL.md](SKILL.md). The [receipt contract](references/trial-contract.md), [adversarial acceptance cases](examples/acceptance.md) and optional [Python standard-library checker](scripts/audit_trials.py) ship within this single package. The executable method has [local tests](tests/test_audit_trials.py) and an explicitly **synthetic** [example receipt](examples/synthetic-trial-receipt.json).

Without Python, follow the complete main procedure and clearly label calculations not executed. External benchmarking runners and vendor links are optional, not dependencies. No host access, scheduling, persistence, installation, model calls or evaluation credits are granted by reading this package.

Version 0.3 adds [assignment and estimand design](references/assignment-design.md) and a separate pinned roster comparison. Historical receipts remain readable but cannot establish a recorded positive signal without a matching roster. [Private presentation preferences](references/preference-lifecycle.md) are optional and cannot alter evaluation criteria.

Version 0.5 adds the [advanced design and observation contract](references/advanced-design.md), optional offline [design checker](scripts/audit_design.py), and independent synthetic regressions. Historical schema-1 receipts remain supported by audit_trials.py; they cannot substitute for advanced design evidence.

Version 0.7 adds [statistical assurance](references/statistical-assurance.md) and the optional [statistical checker](scripts/audit_statistics.py), which uses the same advanced design and observations plus a separately pinned analysis plan. It provides conditional calculations and descriptive resource accounting, not authenticated or observed agent performance.

Version 0.9 adds [cohort and longitudinal continuity](references/cohort-continuity.md) and the optional [cohort checker](scripts/audit_cohorts.py). It reconciles separately pinned cohort designs and observations without pooling or authenticating effects.

Version 1.0.0 stabilizes the portable reference contract without changing the reviewed checker or test algorithms. Run all checker and test commands with `python3 -B` to avoid in-package bytecode caches. Checkers do not write evidence/output files; synthetic tests use temporary fixtures. Independent source and mathematical review do not establish actual agent effectiveness or native host behavior.
