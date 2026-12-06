# Fictional evidence disposition example

This is invented evidence metadata, not a test execution or description of a real weakness. A service has three condition-instance pairs within a known original population. The owner supplies an approved criterion and original receipts for each.

| Pair | Supplied post-change evidence | Original finding | Current disposition |
| --- | --- | --- | --- |
| C1/A | Bound active revision, independent comparable executed check and usable result establish the original condition no longer holds | SUPPORTED | VERIFIED_FOR_CONDITION |
| C1/B | Change ticket closed; current runtime identity and usable retest missing | SUPPORTED | NOT_VERIFIED |
| C2/A | Existing independent observation supports an alternate control under a bounded context; original weakness persists | SUPPORTED | MITIGATION_SUPPORTED; underlying weakness still present |

Three known pairs, one verified correction, one unverified, one supported mitigation. Current technical-presence counts are one ABSENCE_SUPPORTED (C1/A), one UNKNOWN (C1/B), and one PRESENT_SUPPORTED (C2/A, also mitigation SUPPORTED_FOR_SCOPE). Report the latter explicitly even though the primary category is MITIGATION_SUPPORTED; it is not a corrected condition. The original population is retained. A separate legitimate behavior check for C1/A is missing; no release acceptance follows. If a possible fourth affected instance is unresolved, report overall population UNKNOWN and preserve scoped results. Ask accountable owners for current activation and comparable receipts for C1/B, and scope/expiry evidence for C2/A. Do not perform checks, reconstruct attack steps, close tickets, accept residual risk or claim overall security.

For C2/A the technical-presence state is PRESENT_SUPPORTED and the mitigation state is SUPPORTED_FOR_SCOPE, independent of the primary remediation disposition. If C1/A later rolls back, retain the historical verification but do not carry it into the current-state disposition. A supplier assertion that a newer build is fixed cannot by itself establish local activation or correction.

If current comparable evidence establishes C1/A is present after rollback, use STILL_PRESENT (or MITIGATION_SUPPORTED if a current bounded mitigation is independently supported) and retain the earlier VERIFIED_FOR_CONDITION result as historical. If comparable current receipts conflict about C1/A presence, use INCONCLUSIVE and DISPUTED for the current technical axis. Do not treat an unrelated missing regression receipt as a conflict about presence.

If C1/A's original receipt is later invalidated because it covered a different instance, retain the earlier recorded verdict and withdrawal reason, not an asserted historical fact. Reassess original support and dependent correction; independently supported current absence may survive without verified remediation.

If the owner positively retires C1/B, conflicting observations about a retained archived build do not alone dispute retirement. Record RETIRED_SUPPORTED with residual technical state DISPUTED where appropriate, not verified correction. An identically labeled instance in another tenant is outside this evidence scope.
