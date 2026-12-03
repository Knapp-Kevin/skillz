# PR Integration Surgeon

**Turn a tangled pull-request backlog into the next safe integration action.**

This first-party MIT skill produces a bounded, dependency-aware integration
plan rather than a list of stale PRs or a suggestion to bypass GitHub gates.
It distinguishes drafts, conflicts, stale-head reviews and CI, stacked
parents, changed-file overlaps, unknown rulesets and merge-queue obligations.
It never presumes that a merged PR closes a related issue.

The optional Python 3.9+ stdlib CLI is offline and read-only:

```sh
python3 scripts/plan.py --input examples/synthetic-backlog.json
python3 -m unittest discover -s tests -p 'test_*.py' -v
```

The six-PR example is **entirely fictional**. The strongest planner output
is `LIVE_RECHECK_CANDIDATE`, *never* an actual merge authorization.

See [the skill](SKILL.md) and [adversarial tests](examples/acceptance.md).
No host integration, network, credentials, sibling package or repository
checkout is required for the offline example.

## v0.3.0 bounded planner candidate

Explicit 64-container JSON depth, typed enum/list checks, nonzero exact SHA identity and bounded numeric references. Reported changes requested cannot be hidden by optional-review policy. Overlap reporting uses bounded deterministic samples, exact known counts, truncation and coverage flags. See [private preferences](references/preference-lifecycle.md). Exact qualification pending.

## v0.5.0 expected-scope candidate

Schema 2 compares separate expected target, policy, PR inventory, exact HEADs, dependencies and issue obligations against the supplied snapshot. Missing or contradictory scope suppresses all candidates. Legacy schema 1 remains a local triage format. Use `--require-bound-scope` for structural consistency, never merge authority. Exact qualification pending.

## v0.9.0 freshness-bound candidate

Schema 3 and expected scope schema 2 add explicit independent as-of/window, policy revision and per-observation capture times. Strict `--require-fresh-scope` refuses legacy or stale evidence. Missing-parent resolution intentionally remains live-only; no claimed receipt can release a dependency. Mature v0.9.0 qualification completed; see [independent G4 acceptance](https://github.com/Knapp-Kevin/skillz/issues/1082#issuecomment-7395076073).

## v1.0.0 stable portable reference candidate

Version-bound metadata and private preference identity updated; planner, regression suite, fixtures and authority safeguards are unchanged. The final-version review is pending. Native host behavior, actual provider verification, merge eligibility, merge execution, issue closure and comparative outcomes remain NOT_RUN.
