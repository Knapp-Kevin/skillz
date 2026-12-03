# Conditional paired statistics and resources (v0.7)

Use the advanced design contract and a separately retained pre-execution
analysis plan. Its exact JSON keys are schema_version (integer 1),
design_sha256 (exact raw design pin), primary (fixed
ASSIGNED_POSITIVE_BINARY_DIFFERENCE), alpha_bps (100..1000),
minimum_effect_bps (1..10000), independent_sampling_declared (boolean).
For example, alpha 500 means 95% confidence, minimum effect 1000 means
10 percentage points. Independently freeze the policy, population,
sampling frame, intervention, threshold, stopping rule and primary
comparison. An assertion is not proof. No adjustment for multiple
endpoints, optional stopping, clustering, domain shift or post-selection:
these require a separate valid design and method, not an optimistic flag.
No sample-power claim; plan adequate independent pairs using a justified
effect distribution, desired precision/power and feasibility with an
independent statistical reviewer. Do not choose sample size after seeing
outcomes. For an independent bounded paired difference in [-1,1],
a conservative Hoeffding planning screen for two-sided absolute precision
h is n >= ceil(2*ln(2/alpha)/h^2). For h=0.10, alpha=0.05 this is 738
pairs; it is a sufficient bound for that separate concentration argument,
not a power calculation or a guarantee of the implemented interval width.
Check feasibility against the actual fixed-sample interval independently.
This deliberately conservative fixed-sample method may be
wide or underpowered; a non-signal does not prove equivalence or no effect.

Optional command from the package:
`python3 -B scripts/audit_statistics.py --design DESIGN --design-sha256 PIN --input OBSERVATIONS --analysis ANALYSIS --analysis-sha256 ANALYSIS_PIN`.
All three inputs are bounded regular files, 1 MiB each, no external calls.
The separately supplied expected analysis SHA-256 must come from prior
trusted custody; compare raw bytes, not a newly recomputed agent claim.
Rerun advanced design checks from original observations. Never use an
untrusted precomputed summary as an oracle. With no Python, reconcile
manually and report calculations NOT_RUN.

## Paired effect and uncertainty

Define each planned pair's difference as treatment success minus baseline
success, with possible values -1, 0, +1. Report the four observed joint
counts and unknown pair count. For any unknown arm use [0,1] as its
success range; sum pairwise lower and upper differences over the entire
planned positive denominator. These are descriptive missingness bounds,
not confidence intervals. A relative pass ratio with zero baseline
successes is undefined. Nontrigger controls are separately reported.

Conditional inference is withheld for any advanced-design hold, unknown
outcome, undeclared independence, duplicate case/task/family identity,
or mixed host/model/agent/config/toolset/skill cohort. Distinct aliases
do not establish independent sampling or semantic uniqueness; an external
reviewer must verify those assumptions, actual receipts, grader and
custody. The checker cannot verify these claims. No actual causal or
host effectiveness conclusion follows from consistency.

For n complete independent identically distributed paired binary
observations, let w and l be treatment-only and baseline-only successes.
Estimate absolute difference (w-l)/n, not the difference between two
independent samples. Conditional on d=w+l discordances, the equal
marginal success null has Binomial(d,1/2) count of treatment wins.
Return exact two-sided p = min(1,2*sum choose(d,i)/2^d for
i=0..min(w,l)); d=0 gives 1. Rational output avoids floating underflow.

Confidence method: construct simultaneous marginal-binomial limits for
p_plus=P(pair difference +1) and p_minus=P(pair difference -1).
Each of the four one-sided Clopper-Pearson tails uses alpha/4.
Each count separately has a binomial marginal under the stated sampling
assumption, even though the two counts are dependent. The union bound
gives joint coverage at least 1-alpha; subtract opposite interval
endpoints to bound p_plus-p_minus. This is a conservative original
composition, not claimed to be the shortest or test-compatible interval.
The method uses exact integer binomial tail comparisons on a 10^6 grid,
outward-brackets the root, then reflects for the upper bound. Endpoints
are integer grid units (divide by 10^6); point estimates and p-values
are exact rational strings. Boundaries (zero/all wins, no discordance)
remain finite. A conditional material signal requires the lower bound
to reach the independently frozen minimum improvement, not just p<.05.
Otherwise MATERIAL_SIGNAL_NOT_ESTABLISHED; never infer equivalence.
Independent statistical review and empirical oracle verification are
required before general use. No external implementation copied.

## Resource accounting

For each positive/nontrigger arm and resource (tokens, duration_ms,
tool_calls, cost_minor), expose expected and reported record counts,
known sum, complete total only with all assigned values, exact median
and nearest-rank p95 only with complete coverage. Zero is observed zero,
not a missing value. Per-success ratio divides total resources for all
assigned attempts (including failures) by known successes only when all
grades and telemetry are known and at least one success exists.
Report paired-record coverage and median within-pair treatment-minus-
baseline difference only with complete telemetry. Compare total treatment
minus baseline only with complete telemetry.
Separately expose all submitted attempts' recorded resources including
unexpected attempts; these are not an independently complete runner
ledger or proof of savings. Missing records, retries, holds and unknown
grades remain visible. Currency is a declared label, not verified money;
no conversion or cross-currency aggregation. Resource metrics are
descriptive; do not convert aggregate duration to wall-clock elapsed
time or report a favorable savings verdict from held evidence.

The CLI exits 2 for HOLD/WITHHELD or INVALID_INPUT; 0 for a conditional
mathematical result, including no established material signal.
The result never authenticates sources, independence, observed host
execution or causal improvement. Synthetic tests exercise the method,
not agent effectiveness.
