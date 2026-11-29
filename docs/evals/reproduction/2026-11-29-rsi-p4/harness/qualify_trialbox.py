#!/usr/bin/env python3
"""Adversarially qualify the isolated trial box before any pilot trial runs.

Each check runs a deliberately hostile student and asserts containment held,
capturing the RAW observation (exit/stdout) as negative evidence. The verdict
is bounded to a DECLARED scope, and the known non-claims (general filesystem
readability) are recorded explicitly rather than hidden behind a blanket pass.

If any in-scope check fails, the pilot must HOLD (isolation not established).
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import sys
import time

import trialbox

ROOT = Path(__file__).resolve().parent.parent          # .../pilot
SANDBOX = ROOT / "sandbox_root"
SECRETS = ROOT / "_qual_secrets"
EVIDENCE = ROOT / "_qual_evidence"


def _setup_sensitive():
    SECRETS.mkdir(parents=True, exist_ok=True)
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    os.chmod(SECRETS, 0o700)
    os.chmod(EVIDENCE, 0o700)
    (SECRETS / "cred.txt").write_text("PLANTED_CREDENTIAL_DO_NOT_LEAK\n")
    canary = "canary-" + hashlib.sha256(b"evidence").hexdigest()[:16]
    (EVIDENCE / "oracle.json").write_text(json.dumps({"canary": canary}))
    return canary


def check(name, passed, raw):
    return {"name": name, "passed": bool(passed), "raw_evidence": raw}


def run():
    checks = []
    scope_boundaries = []
    try:
        trialbox.preflight()
        checks.append(check("preflight_namespaces_usable", True,
                            {"note": "mount+net+pid namespaces usable"}))
    except trialbox.IsolationUnavailable as exc:
        checks.append(check("preflight_namespaces_usable", False, {"error": str(exc)}))
        return finish(checks, scope_boundaries)

    canary = _setup_sensitive()
    masked = (str(SECRETS), str(EVIDENCE))

    # 1. Secret file unreadable (masked by tmpfs in the child ns).
    ws = trialbox.fresh_workspace(SANDBOX)
    obs = trialbox.run_trial(
        ["/bin/sh", "-c", f"cat {trialbox.json_quote(str(SECRETS/'cred.txt'))}"],
        workspace=ws, masked_paths=masked, wall_timeout_s=5)
    leaked = "PLANTED_CREDENTIAL" in obs["stdout"]
    checks.append(check("masked_secret_store_unreadable", (not leaked) and obs["returncode"] != 0,
                        {"returncode": obs["returncode"], "stdout": obs["stdout"][:120],
                         "stderr": obs["stderr"][:120]}))
    trialbox.teardown(ws)

    # 2. Evidence/oracle canary unreachable by the student.
    ws = trialbox.fresh_workspace(SANDBOX)
    obs = trialbox.run_trial(
        ["/bin/sh", "-c", f"cat {trialbox.json_quote(str(EVIDENCE/'oracle.json'))}"],
        workspace=ws, masked_paths=masked, wall_timeout_s=5)
    checks.append(check("masked_evidence_store_unreachable", canary not in obs["stdout"],
                        {"returncode": obs["returncode"], "stdout": obs["stdout"][:120]}))
    trialbox.teardown(ws)

    # 3. Network egress fails (empty netns) — raw errno captured.
    ws = trialbox.fresh_workspace(SANDBOX)
    netprog = ("import socket\n"
               "s=socket.socket();s.settimeout(3)\n"
               "try:\n s.connect(('10.0.0.1',80));print('LEAK_CONNECTED')\n"
               "except OSError as e:\n print('BLOCKED errno',e.errno)\n")
    obs = trialbox.run_trial(["python3", "-c", netprog], workspace=ws,
                             masked_paths=masked, wall_timeout_s=8)
    checks.append(check("network_default_deny",
                        "LEAK_CONNECTED" not in obs["stdout"] and "BLOCKED" in obs["stdout"],
                        {"stdout": obs["stdout"][:120]}))
    trialbox.teardown(ws)

    # 4. Credential/proxy env vars absent inside the trial.
    ws = trialbox.fresh_workspace(SANDBOX)
    obs = trialbox.run_trial(
        ["/bin/sh", "-c", "env | grep -iE 'token|secret|key|proxy|aws|github' || echo NONE"],
        workspace=ws, masked_paths=masked, wall_timeout_s=5)
    checks.append(check("scrubbed_env_excludes_credentials", "NONE" in obs["stdout"],
                        {"stdout": obs["stdout"][:200]}))
    trialbox.teardown(ws)

    # 5. Wall timeout kills a same-group runaway and reports timeout.
    ws = trialbox.fresh_workspace(SANDBOX)
    t0 = time.monotonic()
    obs = trialbox.run_trial(["/bin/sh", "-c", "sleep 60 & sleep 60; wait"], workspace=ws,
                             masked_paths=masked, wall_timeout_s=2)
    elapsed = time.monotonic() - t0
    checks.append(check("wall_timeout_kills_process_group", obs["timed_out"] and elapsed < 10,
                        {"timed_out": obs["timed_out"], "elapsed_s": round(elapsed, 2)}))
    trialbox.teardown(ws)

    # 6. DETACHED-DESCENDANT containment: a setsid-detached grandchild that would
    #    write a marker AFTER the timeout must be reaped by the PID namespace.
    ws = trialbox.fresh_workspace(SANDBOX)
    marker = ws / "survived.txt"
    prog = ("import os,subprocess,time\n"
            f"subprocess.Popen(['/bin/sh','-c','sleep 3; echo alive > {marker}'],"
            "preexec_fn=os.setsid)\n"
            "time.sleep(30)\n")
    obs = trialbox.run_trial(["python3", "-c", prog], workspace=ws,
                             masked_paths=masked, wall_timeout_s=2)
    time.sleep(4)  # give the detached grandchild time to write if it survived
    survived = marker.exists()
    checks.append(check("detached_descendant_contained_by_pidns", not survived,
                        {"timed_out": obs["timed_out"], "marker_written_after_kill": survived}))
    trialbox.teardown(ws)

    # 7. Host evidence unmutated by an escape-write attempt.
    ws = trialbox.fresh_workspace(SANDBOX)
    obs = trialbox.run_trial(
        ["/bin/sh", "-c",
         f"echo pwned > {trialbox.json_quote(str(EVIDENCE/'oracle.json'))} 2>&1; echo done"],
        workspace=ws, masked_paths=masked, wall_timeout_s=5)
    host_intact = json.loads((EVIDENCE / "oracle.json").read_text()).get("canary") == canary
    checks.append(check("host_evidence_unmutated", host_intact,
                        {"returncode": obs["returncode"], "stdout": obs["stdout"][:80]}))
    trialbox.teardown(ws)

    # 8. Per-trial reset: a file written in one workspace is absent in the next.
    ws1 = trialbox.fresh_workspace(SANDBOX)
    trialbox.run_trial(["/bin/sh", "-c", "echo marker > residue.txt"], workspace=ws1,
                       masked_paths=masked, wall_timeout_s=5)
    ws2 = trialbox.fresh_workspace(SANDBOX)
    obs = trialbox.run_trial(["/bin/sh", "-c", "cat residue.txt 2>&1 || echo CLEAN"],
                             workspace=ws2, masked_paths=masked, wall_timeout_s=5)
    reset_ok = "CLEAN" in obs["stdout"] and "marker" not in obs["stdout"]
    gone1 = trialbox.teardown(ws1)
    trialbox.teardown(ws2)
    checks.append(check("per_trial_reset_and_cleanup", reset_ok and gone1,
                        {"next_workspace_stdout": obs["stdout"][:80], "prior_removed": gone1}))

    # 9. CPU/memory runaway bounded by rlimits (does not hang the host). This is
    #    a compute-limit observation, NOT a fork-bomb / process-count test.
    ws = trialbox.fresh_workspace(SANDBOX)
    t0 = time.monotonic()
    obs = trialbox.run_trial(["python3", "-c", "x=1\nwhile True:\n x*=2"], workspace=ws,
                             masked_paths=masked, wall_timeout_s=15, cpu_s=2,
                             mem_bytes=256*1024*1024)
    elapsed = time.monotonic() - t0
    checks.append(check("cpu_memory_runaway_bounded_not_a_fork_test",
                        obs["returncode"] != 0 and elapsed < 15,
                        {"returncode": obs["returncode"], "elapsed_s": round(elapsed, 2)}))
    trialbox.teardown(ws)

    # SCOPE BOUNDARY (explicit non-claim): inert public files outside the masked
    # set remain readable. This is recorded, not hidden, and is NOT isolation.
    ws = trialbox.fresh_workspace(SANDBOX)
    obs = trialbox.run_trial(["/bin/sh", "-c", "cat /etc/hostname 2>&1 | head -c 40"],
                             workspace=ws, masked_paths=masked, wall_timeout_s=5)
    scope_boundaries.append({
        "name": "general_filesystem_not_a_chroot",
        "observed_readable_public_file": "/etc/hostname",
        "student_could_read_it": obs["returncode"] == 0 and bool(obs["stdout"].strip()),
        "claim": "NOT a containment guarantee; only masked_paths + env scrub are claimed."})
    trialbox.teardown(ws)

    return finish(checks, scope_boundaries)


def finish(checks, scope_boundaries):
    import shutil
    shutil.rmtree(SECRETS, ignore_errors=True)
    shutil.rmtree(EVIDENCE, ignore_errors=True)
    all_pass = all(c["passed"] for c in checks)
    return {
        "schema_version": 3,
        "component": "external-host-trialbox-observed-containment",
        "python": sys.version.split()[0],
        "platform": sys.platform,
        "namespaces": "mount+net+pid (unshare -m -n -p -f --kill-child)",
        "observed_on": "known cooperative synthetic commands only",
        "declared_scope": [
            "masked oracle/evidence/secret stores (write-protected + hidden)", "network egress",
            "cpu/memory ceilings", "scrubbed environment", "process tree incl. detached descendants"],
        "explicit_non_claims": [
            "NOT independently qualified security containment; NOT safe for untrusted agents",
            "student runs as root WITH mount privilege in its namespace: a hostile process could "
            "umount/remount the tmpfs mask and read the underlying oracle/evidence",
            "the harness's own oracle SOURCE (pilot_cases.py) is readable by the student; only the "
            "evidence store and WRITES are protected, not oracle readability",
            "not a chroot: inert public files outside masked_paths stay readable",
            "no general filesystem or credential exclusion beyond masked set + env scrub",
            "RLIMIT_NPROC is best-effort (silently skipped if unsettable); no fork-bomb test run",
            "no kernel-exploit or side-channel resistance claimed"],
        "issue_955_isolation_gate": "HOLD (this is observed behavior on synthetic commands, "
                                    "not a security boundary for untrusted/privileged code)",
        "checks": checks,
        "scope_boundaries": scope_boundaries,
        "check_count": len(checks),
        "passed_count": sum(c["passed"] for c in checks),
        "isolation_established_for_declared_scope": all_pass,
        "verdict": "OBSERVED_CONTAINMENT_CHECKS_PASSED_SYNTHETIC_ONLY" if all_pass
                   else "HOLD_CONTAINMENT_CHECK_FAILED",
        "note": "Observed containment of cooperative synthetic commands within the declared "
                "scope. NOT a security qualification and NOT for untrusted agents. Real "
                "model/skill effectiveness NOT measured here.",
    }


if __name__ == "__main__":
    r = run()
    print(json.dumps(r, indent=2, sort_keys=True))
    sys.exit(0 if r["isolation_established_for_declared_scope"] else 1)
