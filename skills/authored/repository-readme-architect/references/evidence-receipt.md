# Portable README evidence receipt

Optional offline consistency check for the required evidence ledger and separate delivery and editorial decisions. No external runtime, storage, model or sibling skill. The receipt is private working evidence; never publish it automatically. It contains only opaque evidence IDs, not logs, secrets, commands, source excerpts or credentials. Maintain the ID-to-evidence mapping in authorized private custody. The checker cannot inspect or authenticate that mapping.

## Snapshot and gates

Use the canonical repository identity, full current commit, actual candidate README path and SHA-256, audience, project archetype and selected profile. Check provider-displayed README selection and truncation rules against the actual target host (for GitHub, .github, root, docs precedence and documented rendering limits); do not apply one provider's rules to every host. If unavailable, mark rendering NOT_RUN. Rebind after source or candidate drift.

Record every consequential claim independently, including its scope, evidence state (source inspected, executed, published, independently observed, planned or not established) and publish, qualify or omit decision. A claims array can omit important facts: a consistent receipt is not evidence of completeness. Verify command origin, prerequisites, platform, working directory, expected output and observed output separately. An observation ID cannot be substituted by an expected-output ID. A source candidate or checked receipt is not an executed command. For a genuine empty project, a baseline profile may document why no first action exists; Gold/Platinum need a supported reader path.

Record truth, first success, navigation, preservation, information architecture and authority gates. Separately record technical delivery, editorial, rendered and independent-reader outcomes. PASS and NOT_APPLICABLE require actual evidence IDs and reason; never manufacture evidence. A CREATE preservation exception and baseline no-action exception require explicit evidence. Gold and Platinum require rendered review; Platinum requires independent reader evidence. Missing evidence remains NOT_RUN. Do not override the normative procedure.

## Example

See [synthetic receipt](../examples/evidence-receipt.json) for schema version 1. It intentionally holds all gates; its placeholder digest must not be used for another README. Run within an authorized local snapshot:

~~~text
python3 -B scripts/evidence_receipt.py --root /approved/repo --receipt .review/receipt.json --repository owner/repo --head FULL_COMMIT
~~~

Exit 0 means recorded consistency only; 1 indicates a detected contradiction or mismatch; 2 indicates invalid input. The machine never permits completion, authenticates a provider head, observes actual first use or assigns a quality grade. Actual source review and independent judgment remain mandatory. The helper reads bounded regular files with lexical path and symlink checks, not an adversarial filesystem sandbox; use a stable, authorized checkout. It has no network calls, does not execute content, and writes no files (use -B for interpreter cache suppression).
