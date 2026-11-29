# CI Guard #861 matched capacity sensitivity

Parent 5313ec9624be3e26f381548c74234da515173e56. Existing matched strategy evaluator extended with optional schema v2; exact package tree 672f96fa55981b120f9d80ddb22ff69f4b336a8c; 60 files, unchanged 17,745-character intake.

Fixed pools, per-member arrivals and coherent group release times; deterministic nonpreemptive ready-task scheduling, urgent ready priority; full failed-composite split, repair and per-member postmerge charges reconciled exactly to v1 accounting. Reports modeled queue seconds, gate and lifecycle latency, failed composite and supplied extra work, direct paired deltas. Ten synthetic regression methods; exact-head qualification pending.

One serial slot per aggregate duration, fixed arrivals/capacity, zero external repair/merge delays, no speculative overlap or cancellation prediction. This is sensitivity for a declared serial abstraction, not a provider scheduler, parallel job graph, throughput forecast, causal or observed savings, price model or authorization. #861 remains open.
