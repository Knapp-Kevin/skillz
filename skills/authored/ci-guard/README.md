# CI Guard

CI Guard helps maintainers and agents reduce unnecessary continuous integration
work without weakening the checks that make delivery trustworthy. Use it to
diagnose failures, evaluate verification cost, compare strategies and qualify
a proposed change before cutover. GitHub Actions is the primary provider-specific
procedure; other providers require verified semantics.

## Getting started

1. Read [SKILL.md](SKILL.md) and only the applicable sections of the
   [procedure contract](procedure-contract.md).
2. Supply the repository, exact source revision, objective, applicable
   required checks, authorized scope and available evidence.
3. Start with a read-only assessment. Identify unique verification obligations,
   actual overlap, alternative strategies, cost and uncertainty.
4. Review the proposed disposition and verification plan before authorizing
   any workflow or policy change. Unknown evidence remains HOLD.

The first useful outcome is a source-grounded decision or authorized fix.
A localized diagnosis needs only relevant evidence and verification. A consequential
routing or assurance change needs broader proof. Bundled maintainer tests and
optional diagnostic helpers are not prerequisites for ordinary consumption.

## Package navigation

| Resource | Purpose |
| --- | --- |
| [Strategy fit](components/strategy-fit.md) | Compare full, staged, coarse, graph and execution-efficiency strategies. |
| [Assurance matrix](components/assurance-matrix.md) | Identify distinct failure detectors and assurance obligations. |
| [Classification and budget](components/change-classification-and-budget.md) | Match change scope and verification budget to actual risk. |
| [Placement and experiment](components/placement-and-experiment.md) | Evaluate draft feedback, placement and cutover experiments. |
| [Outcome readiness](components/outcome-readiness.md) | Identify evidence and controls still needed before qualification. |
| [Acceptance cases](examples/acceptance.md) | Review fictional positive, negative and boundary cases. |
| [Scripts](scripts/) | Optional offline, read-only diagnostic helpers. |

## Optional offline example

From this package directory, with Python 3.9+ available, evaluate the bundled
fictional strategy scenario:

```sh
python3 scripts/ci_strategy_fit.py --input examples/ci-strategy-fit-fixture.json
```

The result is an advisory comparison of declared alternatives, not measured
savings or permission to change CI. The optional helper uses the standard
library; ordinary guided use does not require Python or a repository checkout.

## Boundaries and evidence

Preserve required statuses, native and security checks, fresh source-bound
evidence, authorization and rollback. CI Guard does not itself enforce
repository policy, authenticate caller evidence, run consumer workflows,
or establish production effectiveness. Never treat a draft result as merge
qualification. The acceptance cases are designs; native host execution and
real provider savings require separate evidence.

## License

Original first-party material is distributed under the [MIT license](LICENSE).
