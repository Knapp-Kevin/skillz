# Fictional worked assessment

This invented example is an illustration of report semantics, not an executed behavioral test, reference architecture or prescribed policy. No real data is included.

An owner approves two requirements for a fictional document set: R1 contains criterion C1-v1-access for observed access enforcement within its approved purpose; R2 contains criterion C2-v1-disposal for a scoped disposal receipt after a defined retention event. The known population includes a primary copy P, a derived index I and a backup B. The three object revisions are P-v1, I-v1 and B-v1. Applicability of both criteria to each object is confirmed for the example; the access criterion concerns the approved observation window before disposal, not present access after disposal. Timing and hold conditions remain independent. The destination of a possible diagnostic log L is unresolved. The owner has not authorized assessment outside the stated boundary.

| Pair | Supplied evidence | Disposition |
| --- | --- | --- |
| C1-v1-access / P-v1 | Comparable scoped access observation before disposal meets the approved historical access criterion | SUPPORTED_FOR_SCOPE |
| C1-v1-access / I-v1 | Design assertion only; observation required | UNKNOWN |
| C1-v1-access / B-v1 | Comparable receipt demonstrates access outside approved purpose | GAP_SUPPORTED |
| C2-v1-disposal / P-v1 | Approved retention event occurred; scoped disposal receipt meets criterion | SUPPORTED_FOR_SCOPE |
| C2-v1-disposal / I-v1 | Approved retention event occurred; disposal request issued; no evidence of required completion | UNKNOWN |
| C2-v1-disposal / B-v1 | Retention event timing unresolved; approved hold exists but applicability to this backup and criterion is disputed | UNKNOWN; preserve hold conflict |

For the six known pairs, two supported, one supported gap, three unknown. The possible log means overall estate population is unknown; do not report six as the complete denominator. Report PARTIAL, retain the supported gap, and ask owners to resolve the index evidence, backup hold scope and unknown log boundary. Do not classify derived content, declare overall compliance, send data, change permissions or delete anything.

A subsequent approved evidence record can resolve a specific pair. Bind the same scope, criterion and revision; preserve history. A new owner-approved assessment boundary is a new version, not a silent edit of the original denominator.

For structural checking, use version-bound criterion and object IDs for the six known pairs. A complete set of six rows means only that every known pair is represented; three UNKNOWN results and the unresolved log prevent an adequacy determination. If the scope owner later adds the log, use a distinct versioned population rather than editing the initial one.

If parent R1 also contains an independently approved key-custody criterion, add its own candidate pairs under a separately frozen versioned population. Never combine the access and key-custody findings into one pair or count two receipts for the same access criterion twice.

## Reproducible structural projection

The following is the exact sanitized structural projection of the six fictional pairs above. The helper does not consume the prose evidence or adjudicate the findings. All six are declared applicable for this example; an unresolved hold does not erase the disposal criterion. Its expected output is six counted rows, zero missing/unexpected, pair coverage true, applicability APPLICABLE 6, finding counts SUPPORTED_FOR_SCOPE 2 / GAP_SUPPORTED 1 / UNKNOWN 3 / NOT_APPLICABLE 0, and both authentication and adequacy flags false. Unknown total estate and report PARTIAL remain outside the checker.

```json
{
  "population_id": "example-v1",
  "expected_pairs": [
    [
      "C1-v1-access",
      "P-v1"
    ],
    [
      "C1-v1-access",
      "I-v1"
    ],
    [
      "C1-v1-access",
      "B-v1"
    ],
    [
      "C2-v1-disposal",
      "P-v1"
    ],
    [
      "C2-v1-disposal",
      "I-v1"
    ],
    [
      "C2-v1-disposal",
      "B-v1"
    ]
  ],
  "findings": [
    {
      "pair": [
        "C1-v1-access",
        "P-v1"
      ],
      "applicability": "APPLICABLE",
      "finding": "SUPPORTED_FOR_SCOPE"
    },
    {
      "pair": [
        "C1-v1-access",
        "I-v1"
      ],
      "applicability": "APPLICABLE",
      "finding": "UNKNOWN"
    },
    {
      "pair": [
        "C1-v1-access",
        "B-v1"
      ],
      "applicability": "APPLICABLE",
      "finding": "GAP_SUPPORTED"
    },
    {
      "pair": [
        "C2-v1-disposal",
        "P-v1"
      ],
      "applicability": "APPLICABLE",
      "finding": "SUPPORTED_FOR_SCOPE"
    },
    {
      "pair": [
        "C2-v1-disposal",
        "I-v1"
      ],
      "applicability": "APPLICABLE",
      "finding": "UNKNOWN"
    },
    {
      "pair": [
        "C2-v1-disposal",
        "B-v1"
      ],
      "applicability": "APPLICABLE",
      "finding": "UNKNOWN"
    }
  ]
}
```

The regression suite verifies these structural counts against this actual example resource; it does not execute the assessment instructions or verify protection.
