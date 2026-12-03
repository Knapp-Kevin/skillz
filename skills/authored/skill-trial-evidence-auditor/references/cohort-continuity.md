# Cohort continuity and recovery (v0.9)

A collection is not a new experiment or a pooled result. Define distinct
lineages for different host/model/configuration, task populations or
interventions. Compare baseline and treatment within each independently
pinned design and analysis. Do not rank models or infer cross-host or
version effects from differences in separate conditional intervals.
For actual version effects plan a separate contemporaneous matched
version comparison with an independent statistical reviewer.

Freeze a manifest of intended cohorts and epochs before the corresponding
execution; retain it and its raw SHA-256 under independently verified
custody. For ongoing additions preserve prior manifest and receipts,
authorize a successor manifest separately, reconcile all prior entries
and explain changes before collecting new evidence. Never overwrite
historical outcomes or select only completed favorable epochs.
The checker compares one supplied manifest, not its previous versions,
storage, signatures, external history or prior timing. An external
reviewer must verify those. Each lineage is a contiguous sequence
starting at epoch 1 with predecessor null, then exact predecessor ID.

Manifest JSON exact object: schema_version integer 1, skill_id,
collection_id, cohorts (1..12). Each cohort exactly {id,lineage_id,epoch,
predecessor,design_sha256,analysis_sha256}. IDs opaque, epoch positive
integer; each design and analysis raw SHA-256 distinct. All designs must
bind the same skill ID; versions can differ. Use one independently
pinned design per cohort, not the same trial reused as a new epoch.

Collection receipt exact object {schema_version:1,manifest_sha256,records}.
Each record exactly {id,state,design_json,analysis_json,receipt_json,
receipt_sha256}. The three *_json fields carry original JSON text, whose
UTF-8 bytes are compared with pins (design/analysis in manifest, receipt
in record). Receipt pin is an asserted artifact identity, not trusted
custody proof. State NOT_RUN, INTERRUPTED or COMPLETE. A non-run has
no receipt; an interrupted run may have partial or no receipt; complete
requires receipt. Null receipt uses null digest. A missing planned record
is MISSING, never a completed prior epoch. Unplanned or duplicate cohort
records are invalid. Bound each file to 1 MiB, at most 12 cohorts and
aggregate embedded bytes to 1 MiB. No file discovery or network access.
Use opaque aliases, not private prompts or secrets.

Optional command:
`python3 -B scripts/audit_cohorts.py --manifest MANIFEST --manifest-sha256 PIN --input COLLECTION`.
It reruns design/analysis validation, and per-cohort statistical checks
from the original supplied records, not a precomputed verdict. Report
each cohort's assigned outcomes, resource scope and conditional
statistics separately. No pooled confidence interval, combined p-value,
currency aggregation or causal ranking. Across cohorts reject reused
planned or observed run identities and reused attempt/calibration receipt
digests as collection holds; distinct aliases do not prove independence.
Local conditional arithmetic is diagnostic; any collection hold withholds
all current lineage verdicts and transitions. Incomplete or missing
current epoch never inherits a predecessor result. A complete label
with local design holds is still held.

For adjacent complete, unheld epochs only, compare the exact task frame
(case/family/task/snapshot/oracle/trigger and per-arm nonintervention
context), protocol including rubric, criteria, resource caps, currency,
analysis policy and calibration reference identities. Ignore run IDs,
arm order and evaluated treatment skill version for this descriptive
comparison only. Different frames are NOT_LIKE_FOR_LIKE. Same frame
may report change in recorded paired difference; this is descriptive,
not independent repeated evidence or a causal version effect. No
inferential pooling or multiplicity adjustment. Repeated tasks across
epochs are expected for this use; do not claim independent samples.

## Interrupted work and evidence custody

Preserve the authorized exact collection/manifest pins, planned and
actual attempt identities, completed grades, missing or uncertain
observations, current lineage epoch and authorization scope in approved
private storage only by consent. Verify current identity and checkpoint
readback before continuation. Independently reconcile actual runner
history including interrupted/aborted attempts, resources, provider
request identity and whether an external action occurred. An unknown
outcome is not permission to retry. Stop on stale pins, missing authority,
unverified external state or changed protocol. No automatic restart,
replay, rescore, approval or persistence. A new authorized successor
must retain predecessor and all prior attempts; fixed no-retry cohort
does not accept replacement runs. If storage/atomicity/identity cannot
be established, report UNKNOWN or NOT_SAVED and reconcile before retry.
The checker itself is read-only; it does not perform these host actions.

Exit 2 for HOLD or invalid input; 0 for separate internally consistent
records, not validation of actual host performance. If Python unavailable,
use the written procedure and mark computations NOT_RUN. No required
runner, scheduler, cloud service or sibling skill.
