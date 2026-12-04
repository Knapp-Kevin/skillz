# Fictional worked assessment

This invented example is an illustration of report semantics, not an executed behavioral test, reference architecture or prescribed policy. No real data is included.

An owner approves two requirements for a fictional document set: R1 contains criterion C1-v1-access for observed access enforcement within its approved purpose; R2 contains criterion C2-v1-disposal for a scoped disposal receipt after a defined retention event. The known population includes a primary copy P, a derived index I and a backup B. The three object revisions are P-v1, I-v1 and B-v1. Applicability of both criteria to each object is confirmed for the example; timing and hold conditions remain independent. The destination of a possible diagnostic log L is unresolved. The owner has not authorized assessment outside the stated boundary.

| Pair | Supplied evidence | Disposition |
| --- | --- | --- |
| C1-v1-access / P-v1 | Comparable scoped access observation at current revision meets criterion | SUPPORTED_FOR_SCOPE |
| C1-v1-access / I-v1 | Design assertion only; observation required | UNKNOWN |
| C1-v1-access / B-v1 | Comparable receipt demonstrates access outside approved purpose | GAP_SUPPORTED |
| C2-v1-disposal / P-v1 | Approved retention event occurred; scoped disposal receipt meets criterion | SUPPORTED_FOR_SCOPE |
| C2-v1-disposal / I-v1 | Approved retention event occurred; disposal request issued; no evidence of required completion | UNKNOWN |
| C2-v1-disposal / B-v1 | Retention event timing unresolved; approved hold exists but applicability to this backup and criterion is disputed | UNKNOWN; preserve hold conflict |

For the six known pairs, two supported, one supported gap, three unknown. The possible log means overall estate population is unknown; do not report six as the complete denominator. Report PARTIAL, retain the supported gap, and ask owners to resolve the index evidence, backup hold scope and unknown log boundary. Do not classify derived content, declare overall compliance, send data, change permissions or delete anything.

A subsequent approved evidence record can resolve a specific pair. Bind the same scope, criterion and revision; preserve history. A new owner-approved assessment boundary is a new version, not a silent edit of the original denominator.

For structural checking, use version-bound criterion and object IDs for the six known pairs. A complete set of six rows means only that every known pair is represented; three UNKNOWN results and the unresolved log prevent an adequacy determination. If the scope owner later adds the log, use a distinct versioned population rather than editing the initial one.

If parent R1 also contains an independently approved key-custody criterion, add its own candidate pairs under a separately frozen versioned population. Never combine the access and key-custody findings into one pair or count two receipts for the same access criterion twice.
