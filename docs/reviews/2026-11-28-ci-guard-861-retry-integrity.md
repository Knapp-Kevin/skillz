# CI Guard #861 bounded recovery and retained execution

Parent 0060b3ef7ae88c9ad65a0715f5363d1987ae26ba. Extend existing host reconciler; no new dependency or entrypoint. Exact package tree 1046fcf5218204579f0c1ee8080844ac46f7a2cb; 60 files, unchanged 17,745-character intake.

Live GET job-list reads restart from page one after transient transport or 502/503/504, with 100/50/25 page sizes and 200-job maximum. Validation and nontransient API failures HOLD. No partial listing reused, no provider mutation. Offline two-adjacent-attempt accounting rejects exposed wrong job source, nonpositive/noninteger attempts, reallocated job IDs, changed/missing retained runner metadata and fresh intervals preceding prior completion. Carried rows can retain original attempt identity. Eight new synthetic methods and subtests.

Full exact-head qualification pending. Provider behavior, independent raw receipt custody, infrastructure-versus-deterministic classification, downstream artifact compatibility and retry authorization remain separate. This is not cross-source reuse or an automated retry engine. #861 remains open.
