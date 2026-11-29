# Claim integrity cautions: capability is not a promise

A skill may solve a valuable problem while overstating privacy, portability, accuracy, safety, or execution guarantees. Skillz records the difference, not a verdict on the author's character.

## Independent decisions

- **Capability fit:** what problem the method may solve; retain useful discovery and lawful adaptation opportunities.
- **Functional evidence:** existing semantic rubric and observed behavior; do not automatically reduce all rubric axes or label a useful skill rejected because one claim is contradicted. Score the affected existing axis only when supported by a complete review.
- **Claim integrity:** `supported`, `contradicted`, `unverified`, or `not-applicable` for each material claim at the exact inspected identity. A confirmed material contradiction creates a caution; unsupported marketing is not automatically a contradiction.
- **Operational fit and authority:** apply user's constraints and existing safety, licensing, host, approval and exact-package eligibility rules. A warning is not permission to execute. A claim-only discrepancy with no unresolved material risk need not prohibit use after normal qualification; a material privacy/authority defect remains held.
- **Review priority:** elevate on a source-confirmed material contradiction. Expand into related claims, data paths, failure modes and shared mechanisms. Do not infer deceptive intent or blacklist an entire publisher from one defect.

## Before recommending or using a candidate

Look up its exact source ID and package identity in the [machine-readable caution index](../registry/security/claim-integrity-cautions.json) alongside normal provenance, review and security evidence. Disclose active cautions with **claim vs source reality**, consumer impact, relevant constraints, evidence links and available alternative/adaptation. An absent caution means no recorded caution in this incremental index, not safety clearance. A newer tree requires fresh adjudication; retain the old warning as historical and explicitly flag its unresolved current applicability. Do not silently inherit or clear it. Use the same rule for first-party and upstream skills.

Escalation is evidence-based, not guilt by association: inspect all material paths in the package; expand to sibling packages only when a common dependency, copied claim, shared implementation or other concrete evidence makes that relevant. Preserve a bounded follow-up plan and independent closure criteria. Do not replace scanner state, quality state or user consent with a caution flag.

## Current consumer caution: BRAINS Resume Skill

**Material privacy-claim contradiction | Elevated review | Potential capability retained | Unchanged use held**

| Advertised assurance | Source-confirmed reality | Consumer consequence |
| --- | --- | --- |
| No outbound requests beyond the Claude conversation | The import workflow sends supplied résumé text to a separate Anthropic API before warning confirmation; a JD fetcher also makes outbound requests. | Does not meet strict local-only processing. |
| No user data persists between sessions | Candidate-linked disclosure preferences, employer details, factors and notes are stored in SQLite. | Does not meet ephemeral-only requirements. |

Claim sources: [SKILL.md privacy contract](https://github.com/BRAINS-Certified/BRAINS-resume-skill/blob/d8763b8bdaddd0345288fdb4b4fdd2a652677bdc/SKILL.md#L221-L235), [onboarding notice](https://github.com/BRAINS-Certified/BRAINS-resume-skill/blob/d8763b8bdaddd0345288fdb4b4fdd2a652677bdc/SKILL.md#L268-L278), [README privacy](https://github.com/BRAINS-Certified/BRAINS-resume-skill/blob/d8763b8bdaddd0345288fdb4b4fdd2a652677bdc/README.md#L319-L328). Implementation: [import workflow](https://github.com/BRAINS-Certified/BRAINS-resume-skill/blob/d8763b8bdaddd0345288fdb4b4fdd2a652677bdc/scripts/dashboard/workflows/import_.py#L69-L87), [external extractor](https://github.com/BRAINS-Certified/BRAINS-resume-skill/blob/d8763b8bdaddd0345288fdb4b4fdd2a652677bdc/scripts/drift/extract_facts.py#L58-L75), [JD fetcher](https://github.com/BRAINS-Certified/BRAINS-resume-skill/blob/d8763b8bdaddd0345288fdb4b4fdd2a652677bdc/scripts/parsers/jd_url_fetch.py#L33-L56), [disclosure persistence](https://github.com/BRAINS-Certified/BRAINS-resume-skill/blob/d8763b8bdaddd0345288fdb4b4fdd2a652677bdc/scripts/tracker/disclosure.py#L61-L95).

Potential value: résumé coaching, accessibility-aware review, and tailoring techniques remain relevant. Current evidence: partial static review, no witnessed external transmission, no breach or intent determination. Existing material findings and incomplete review hold unchanged use; an independently designed or licensed adaptation may be considered under ordinary qualification. The review is not a new score or scanner result.

The [bounded receipt](../registry/security/q8-brains-candidate-isolation-bounded-inspection-20261128.json) records the exact source and ongoing coverage. No upstream changes or communication are authorized by this policy.

## Maintainer validation scope

The existing Q8 progress generator validates the initial bounded-review caution records against their exact bounded receipts, rejects unsupported states and missing required cautions, and does not change review counts. This first implementation is not a universal claim classifier. Extend the receipt resolver and tests when adding other review types, including completed or remediated packages; do not force those into a bounded-review disposition. Removing the required caution marker or changing a warning's status needs a documented exact-source closure decision; absence from the index never proves clearance.
