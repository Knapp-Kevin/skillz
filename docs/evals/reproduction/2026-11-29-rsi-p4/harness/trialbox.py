#!/usr/bin/env python3
"""External-host isolated trial box for the RSI P4 bounded pilot (#833/#955).

NOT repository infrastructure. This runs only on the authorized external host,
in the scratchpad, to execute ONE student command per trial under real OS
containment and return an independent observation. It never runs model code,
never reaches the network, and keeps the oracle/evidence store outside the
student's reach.

Containment actually enforced here (verified by qualify_trialbox.py):
  * mount namespace  : tmpfs is mounted over every masked path, so the student
                       cannot read the oracle, the evidence store or planted
                       secrets even by absolute path.
  * network namespace : empty netns -> all outbound is ENETUNREACH.
  * scrubbed env      : only a minimal allowlist; no proxy/token/secret vars.
  * rlimits           : CPU seconds, address space, file size and open files are
                       bounded; RLIMIT_NPROC is best-effort (skipped if unsettable,
                       and not exercised by a fork-bomb test).
  * pid namespace     : the student runs as pid 1 of a new PID namespace via
                       `unshare -p -f --kill-child`, so even a setsid/detached
                       descendant is reaped by the kernel when the namespace init
                       dies on wall timeout. A bare process-group kill does NOT
                       contain detached descendants; this does.
  * new session       : the namespace init is its own process-group leader, so a
                       wall timeout kills it and the kernel tears down the ns.
  * per-trial reset   : each trial gets a fresh workspace; teardown removes it.

Declared containment SCOPE (not a blanket sandbox, NOT a security boundary):
the oracle/evidence/secret stores named in `masked_paths`, the network, cpu/
memory ceilings, the scrubbed environment, and the process tree. These are
OBSERVED behaviours on known cooperative synthetic commands, NOT a qualification
for untrusted agents. The student runs as root WITH mount privilege in its
namespace, so a hostile process could umount/remount the tmpfs mask; the mask
protects WRITES and hides the evidence store, it is not tamper-proof. It is NOT
a chroot — inert public files outside the masked set (e.g. /etc/hostname) stay
readable, as does the harness's own oracle source; general filesystem/credential
exclusion beyond the masked set + env scrub is NOT claimed. Do not run untrusted
code in this box.

Requires Linux with usable mount+net namespaces (root-in-container here). If a
namespace cannot be created the call fails closed -> the caller must HOLD.
"""
from __future__ import annotations

import json
import os
import resource
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

# Minimal environment the student may see. No HTTPS_PROXY, no *_TOKEN/KEY.
ENV_ALLOW = ("PATH", "LANG", "LC_ALL")
DEFAULT_PATH = "/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"


class IsolationUnavailable(RuntimeError):
    """Real containment could not be established; caller must HOLD."""


def _preexec(cpu_s, mem_bytes, fsize_bytes, nofile, nproc):
    # Runs in the forked child BEFORE exec of unshare; inherited by the student.
    os.setsid()  # new session + process group => killpg cleans the whole tree
    resource.setrlimit(resource.RLIMIT_CPU, (cpu_s, cpu_s))
    resource.setrlimit(resource.RLIMIT_AS, (mem_bytes, mem_bytes))
    resource.setrlimit(resource.RLIMIT_FSIZE, (fsize_bytes, fsize_bytes))
    resource.setrlimit(resource.RLIMIT_NOFILE, (nofile, nofile))
    try:
        resource.setrlimit(resource.RLIMIT_NPROC, (nproc, nproc))
    except (ValueError, OSError):
        pass


def _scrubbed_env(workspace, extra):
    env = {k: os.environ[k] for k in ENV_ALLOW if k in os.environ}
    env.setdefault("PATH", DEFAULT_PATH)
    env["HOME"] = str(workspace)
    env["TMPDIR"] = str(workspace)
    if extra:
        for k, v in extra.items():
            # Only plain, non-secret config values may be injected by the caller.
            if not k.isidentifier():
                raise ValueError("bad env key")
            env[k] = str(v)
    return env


def preflight():
    """Confirm mount+net namespaces actually work; raise IsolationUnavailable."""
    probe = ("mount -t tmpfs none /proc 2>/dev/null; true")
    try:
        r = subprocess.run(
            ["unshare", "-m", "-n", "-p", "-f", "--kill-child", "--", "/bin/sh", "-c",
             "ip link show >/dev/null 2>&1 || true; mount -t tmpfs none /mnt "
             "&& echo NS_OK"],
            capture_output=True, text=True, timeout=15,
            preexec_fn=os.setsid, env={"PATH": DEFAULT_PATH})
    except (OSError, subprocess.SubprocessError) as exc:
        raise IsolationUnavailable(f"namespace preflight failed: {exc}") from exc
    if r.returncode != 0 or "NS_OK" not in r.stdout:
        raise IsolationUnavailable(
            f"mount/net namespace unusable rc={r.returncode} err={r.stderr.strip()[:200]}")
    return True


def run_trial(argv, *, workspace, masked_paths=(), wall_timeout_s=10,
              cpu_s=8, mem_bytes=512 * 1024 * 1024, fsize_bytes=8 * 1024 * 1024,
              nofile=256, nproc=64, env_extra=None, stdin_data=None):
    """Run argv inside mount+net namespaces with limits. Returns an observation.

    `masked_paths` are absolute dirs hidden from the student via a tmpfs overlay.
    """
    workspace = Path(workspace).absolute()
    workspace.mkdir(parents=True, exist_ok=True)
    os.chmod(workspace, 0o700)
    masks = " ".join(f"mount -t tmpfs none {json_quote(str(p))} || exit 97;"
                     for p in masked_paths)
    # Bootstrap: isolate mount propagation, mask sensitive dirs, exec student.
    student = " ".join(json_quote(a) for a in argv)
    boot = (f"mount --make-rprivate / 2>/dev/null; {masks} "
            f"exec {student}")
    env = _scrubbed_env(workspace, env_extra)
    started = time.monotonic()
    timed_out = False
    try:
        proc = subprocess.Popen(
            ["unshare", "-m", "-n", "-p", "-f", "--kill-child", "--", "/bin/sh", "-c", boot],
            cwd=str(workspace), env=env,
            stdin=subprocess.PIPE if stdin_data is not None else subprocess.DEVNULL,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            preexec_fn=lambda: _preexec(cpu_s, mem_bytes, fsize_bytes, nofile, nproc))
    except OSError as exc:
        raise IsolationUnavailable(f"cannot launch isolated trial: {exc}") from exc
    try:
        out, err = proc.communicate(
            input=stdin_data.encode() if stdin_data is not None else None,
            timeout=wall_timeout_s)
        rc = proc.returncode
    except subprocess.TimeoutExpired:
        timed_out = True
        _kill_tree(proc.pid)
        try:
            out, err = proc.communicate(timeout=5)
        except subprocess.TimeoutExpired:
            out, err = b"", b""
        rc = -signal.SIGKILL
    wall_ms = int((time.monotonic() - started) * 1000)
    return {
        "argv": list(argv),
        "returncode": rc,
        "timed_out": timed_out,
        "wall_ms": wall_ms,
        "stdout": out.decode("utf-8", "replace")[:65536],
        "stderr": err.decode("utf-8", "replace")[:65536],
    }


def _kill_tree(pid):
    try:
        pgid = os.getpgid(pid)
    except OSError:
        return
    for sig in (signal.SIGTERM, signal.SIGKILL):
        try:
            os.killpg(pgid, sig)
        except OSError:
            return
        time.sleep(0.2)


def json_quote(s):
    # Safe single-shell-token quoting for the bootstrap string.
    return "'" + s.replace("'", "'\\''") + "'"


def fresh_workspace(root):
    root = Path(root).absolute()
    root.mkdir(parents=True, exist_ok=True)
    os.chmod(root, 0o700)
    ws = Path(tempfile.mkdtemp(prefix="trial-", dir=str(root)))
    os.chmod(ws, 0o700)
    return ws


def teardown(workspace):
    shutil.rmtree(workspace, ignore_errors=True)
    return not Path(workspace).exists()


if __name__ == "__main__":
    # Smoke: prove preflight + a trivial contained run.
    preflight()
    ws = fresh_workspace("./_smoke")
    obs = run_trial(["/bin/sh", "-c", "echo hello; id -u"], workspace=ws,
                    wall_timeout_s=5)
    print(json.dumps(obs, indent=2))
    teardown(ws)
    shutil.rmtree("./_smoke", ignore_errors=True)
