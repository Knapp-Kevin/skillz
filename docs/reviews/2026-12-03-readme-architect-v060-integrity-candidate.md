# Repository README Architect v0.6.0 integrity candidate

Parent #1060. Baseline main `2779c916a58afc00a2d06d7fce2e099488b7c071`, package `51c9e49a6ac8c15c0e2fd0f957b544773f0fa5bf`, entrypoint `fae8ef92b4c95127842f303e214caec055ea3821`. Candidate package `dba9278078becb6e0cb9b7f4a44663f7e541e630`, entrypoint `b49bcffec9b95d6015d1bc831a138299e2a35862`, 18 files. Original MIT and all unrelated package files retained. Candidate only; not yet admitted.

## Targeted repairs

- Preserve exact UTF-8 heading/body bytes, including indentation and newline distinctions; consume duplicate occurrences one-to-one. Legacy normalized section hashes must be recomputed from the original baseline. Context and semantic disposition remain independent review tasks.
- First matching Markdown reference definition wins; same-character fence with trailing text cannot close an open fence; preserve newline distinctions within supported generated spans.
- Block removal of explicit baseline generator ownership marker even with a supplied disposition. Require full commit identifiers for receipt consistency; no CI authentication claim.
- Non-object package.json becomes unavailable configuration, not an uncontrolled attribute error.
- Ten targeted tests added to existing suites. Procedure and reference updated; documented Python invocation suppresses bytecode caches. No new dependencies.

## Qualification boundary

Hosted exact-head regression, targeted negative evidence, source pin/anchor checks, static host packaging and changed-byte review are required before merge. Direct local checkout unavailable in implementation session; no claimed current full suite execution. Prior baseline 190 tests historical. No independent whole-package review, native host behavior, reader outcome, or comparative benefit claimed. Later #1060 stages retain first-use, semantic hierarchy/context, full Markdown ambiguity, resource bounds, private preferences and independent stable review.

## First hosted run and fixture correction

At `6a70ea73a729e191d99711a7bbb08601acee4f30`, dedicated run 47139968637/job 144372444966 executed 200 methods, 199 passed and one legacy test failed. All ten added methods passed. The old warning-deletion fixture also removed the previous section's trailing blank line; exact-byte preservation correctly required two dispositions. The revised test isolates deletion with identical preceding bytes, then independently asserts the original two-change scenario requires two dispositions. No production checker change or weakened assertion. Other four hosted workflows passed at predecessor; successor qualification remains pending.
