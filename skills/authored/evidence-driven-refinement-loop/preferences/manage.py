#!/usr/bin/env python3
"""Optional, offline manager for a single user's skill preference overlay.

No execution on skill load. Writes require an explicit user/host-approved
operation, a pre-existing private POSIX configuration root, and a narrowly
allowlisted value. The host verifies the exact installed source tree and
consent. The --approved flag and supplied tree are not independent proof.
Windows ACL verification is not available from the stdlib: fail closed there
and use an authorized host-native private store instead.
"""
from __future__ import annotations

import argparse
from contextlib import contextmanager
import json
import os
from pathlib import Path
import re
import secrets
import stat
import sys

if os.name == "posix":
    import fcntl
else:
    fcntl = None

SKILL_ID = "evidence-driven-refinement-loop"
# Fixed code-level allowlist; declarative schema must agree exactly.
# A modified schema alone must never expand the manager's permissions.
SAFE_VALUES = {
    "response.detail": {"concise", "standard", "detailed"},
    "response.format": {"paragraphs", "checklist", "table"},
    "examples.focus": {"general", "documentation", "code", "ci"},
}
MAX_BYTES = 8192
MAX_DEPTH = 64
ABSENT = "ABSENT"
TREE_RE = re.compile(r"[0-9a-f]{40}")
REVISION_RE = re.compile(r"[0-9a-f]{32}")
PACKAGE = Path(__file__).resolve().parent.parent
SCHEMA_FILE = Path(__file__).with_name("schema.json")


class PreferenceError(Exception):
    pass


def current_version() -> str:
    text = (PACKAGE / "SKILL.md").read_text(encoding="utf-8")
    match = re.search(r"(?m)^  version: ([0-9]+\.[0-9]+\.[0-9]+)$", text)
    if not match:
        raise PreferenceError("Cannot verify canonical skill version")
    return match.group(1)


def trusted_tree(value: object) -> str:
    # The host, not this CLI, must verify the installed bytes against the
    # trusted canonical tree/manifest. A supplied digest is not attestation.
    if (type(value) is not str or not TREE_RE.fullmatch(value)
            or value == "0" * 40):
        raise PreferenceError("Verified nonzero canonical package tree required")
    return value


def allowed_keys() -> dict[str, set[str]]:
    try:
        with SCHEMA_FILE.open("rb") as stream:
            spec = decode_bounded_json(stream.read(MAX_BYTES + 1))
        expected = {
            "$schema": "https://json-schema.org/draft/2020-12/schema",
            "type": "object", "additionalProperties": False,
            "required": ["schema_version", "skill_id", "base_skill_version",
                         "base_package_tree_sha1", "scope", "preferences"],
            "properties": {
                "schema_version": {"type": "integer", "const": 1},
                "skill_id": {"const": SKILL_ID},
                "base_skill_version": {"const": current_version()},
                "base_package_tree_sha1": {"type": "string", "pattern": "^[a-f0-9]{40}$"},
                "scope": {"const": "user-local"},
                "preferences": {
                    "type": "object", "additionalProperties": False,
                    "properties": {k: {"enum": sorted(v)}
                                   for k, v in SAFE_VALUES.items()},
                },
            },
        }
        if json.dumps(spec, sort_keys=True) != json.dumps(expected, sort_keys=True):
            raise PreferenceError("Bundled schema differs from fixed safe preference allowlist")
    except (OSError, ValueError, TypeError, KeyError) as exc:
        raise PreferenceError("Invalid bundled preference schema") from exc
    return {key: set(values) for key, values in SAFE_VALUES.items()}


def validate_document(doc: object, *, version: str, tree: str,
                      allowlist: dict[str, set[str]]) -> dict:
    tree = trusted_tree(tree)
    if not isinstance(doc, dict) or set(doc) != {
        "schema_version", "skill_id", "base_skill_version",
        "base_package_tree_sha1", "scope", "preferences"
    }:
        raise PreferenceError("Unexpected overlay fields; manual preference reconciliation required")
    if doc["schema_version"] != 1 or type(doc["schema_version"]) is not int:
        raise PreferenceError("Unsupported overlay schema version")
    if doc["skill_id"] != SKILL_ID or doc["scope"] != "user-local":
        raise PreferenceError("Wrong skill identity or scope")
    if doc["base_skill_version"] != version or doc["base_package_tree_sha1"] != tree:
        raise PreferenceError("Canonical skill version or tree changed; manual preference reconciliation required")
    prefs = doc["preferences"]
    if type(prefs) is not dict or len(prefs) > len(allowlist):
        raise PreferenceError("Invalid preference map")
    for k, v in prefs.items():
        if k not in allowlist or type(v) is not str or v not in allowlist[k]:
            raise PreferenceError("Unknown preference or value not allowed")
    return doc


def check_private_dir(path: Path, *, allow_create: bool) -> None:
    if allow_create:
        try:
            path.mkdir(mode=0o700)
        except FileExistsError:
            pass
    try:
        info = path.lstat()
    except FileNotFoundError as exc:
        raise PreferenceError("Host must provide an existing user-private --root") from exc
    if not stat.S_ISDIR(info.st_mode):
        raise PreferenceError("Overlay directory is not a real directory")
    if info.st_uid != os.getuid() or stat.S_IMODE(info.st_mode) & 0o077:
        raise PreferenceError("Overlay directory is not private to the current user")


def reject_checkout_root(root: Path) -> None:
    """Reject all source checkouts, not just the skill's own repository.

    An apparently private 0700 directory may still be inside a different
    Git working tree (including a linked worktree with a .git FILE). Keep
    per-user preferences out of every source checkout, even when the
    caller supplied that path deliberately.
    """
    actual = root.resolve()
    if actual == PACKAGE or PACKAGE in actual.parents:
        raise PreferenceError("Local preferences cannot be written inside the skill package")
    for ancestor in (actual, *actual.parents):
        marker = ancestor / ".git"
        if (ancestor.name == ".git" or marker.exists() or marker.is_symlink()):
            raise PreferenceError("Local preferences cannot be stored in a source checkout")


def check_root_ancestors(root: Path) -> None:
    """Refuse path ancestors another OS identity could rename or replace.

    Sticky world-writable directories (such as /tmp) protect child
    ownership under normal POSIX DAC. This cannot isolate a hostile
    process running under the same effective UID.
    """
    if not root.is_absolute():
        raise PreferenceError("Private configuration root must be absolute")
    for parent in root.parents:
        info = parent.lstat()
        if not stat.S_ISDIR(info.st_mode):
            raise PreferenceError("Private root ancestor is not a real directory")
        if info.st_mode & 0o022 and not info.st_mode & stat.S_ISVTX:
            raise PreferenceError("Private root ancestor is writable by other identities")


def overlay_file(root_arg: str, *, create_dirs: bool) -> Path:
    if os.name != "posix" or not hasattr(os, "O_NOFOLLOW"):
        raise PreferenceError("Private filesystem/ACL cannot be verified here; use host-native storage")
    root = Path(root_arg).expanduser()
    if root.is_symlink():
        raise PreferenceError("Private root must not be a symlink")
    check_root_ancestors(root)
    reject_checkout_root(root)
    check_private_dir(root, allow_create=False)
    intermediate = root / "skill-overlays"
    skilldir = intermediate / SKILL_ID
    for directory in (intermediate, skilldir):
        if not create_dirs and not directory.exists() and not directory.is_symlink():
            # An unseen overlay is a normal first-run state, never an
            # instruction to create storage during a read-only operation.
            return skilldir / "preferences.local.json"
        check_private_dir(directory, allow_create=create_dirs)
    return skilldir / "preferences.local.json"


def reject_duplicate_fields(pairs: list[tuple[str, object]]) -> dict:
    result = {}
    for key, value in pairs:
        if key in result:
            raise PreferenceError("Duplicate JSON field rejected")
        result[key] = value
    return result


def decode_bounded_json(raw: bytes) -> object:
    """Reject excessive structure before invoking runtime-specific JSON parsers."""
    if len(raw) > MAX_BYTES:
        raise PreferenceError("Preference JSON too large")
    try:
        text = raw.decode("utf-8")
        depth = 0
        quoted = False
        escaped = False
        for ch in text:
            if quoted:
                if escaped:
                    escaped = False
                elif ch == "\\":
                    escaped = True
                elif ch == '"':
                    quoted = False
            elif ch == '"':
                quoted = True
            elif ch in "[{":
                depth += 1
                if depth > MAX_DEPTH:
                    raise PreferenceError("Preference JSON nesting limit exceeded")
            elif ch in "]}":
                depth -= 1
                if depth < 0:
                    raise PreferenceError("Invalid preference JSON")
        return json.loads(text, object_pairs_hook=reject_duplicate_fields)
    except (UnicodeError, ValueError, RecursionError) as exc:
        raise PreferenceError("Invalid preference JSON") from exc


def load(path: Path, *, version: str, tree: str, allowlist: dict[str, set[str]]) -> dict:
    fresh = {
        "schema_version": 1,
        "skill_id": SKILL_ID,
        "base_skill_version": version,
        "base_package_tree_sha1": trusted_tree(tree),
        "scope": "user-local",
        "preferences": {},
    }
    try:
        info = path.lstat()
    except FileNotFoundError:
        return fresh
    if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid():
        raise PreferenceError("Preference file is not a user-owned regular file")
    if stat.S_IMODE(info.st_mode) & 0o077 or info.st_size > MAX_BYTES:
        raise PreferenceError("Preference file permissions/size unsafe")
    flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
    fd = os.open(path, flags)
    with os.fdopen(fd, "rb") as stream:
        # Re-check the OPEN descriptor: lstat followed by open is a
        # separate operation and cannot defend against file swaps.
        opened = os.fstat(stream.fileno())
        if (not stat.S_ISREG(opened.st_mode)
                or opened.st_uid != os.getuid()
                or stat.S_IMODE(opened.st_mode) & 0o077
                or opened.st_size > MAX_BYTES or opened.st_nlink != 1):
            raise PreferenceError("Opened preference file is unsafe")
        raw = stream.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise PreferenceError("Preference file too large")
    doc = decode_bounded_json(raw)
    return validate_document(doc, version=version, tree=tree, allowlist=allowlist)


def write_atomic(path: Path, doc: dict) -> None:
    # Parents have been checked private. Do not follow destination symlinks.
    if path.is_symlink():
        raise PreferenceError("Refusing preference symlink")
    raw = (json.dumps(doc, indent=2, sort_keys=True) + "\n").encode("utf-8")
    if len(raw) > MAX_BYTES:
        raise PreferenceError("Preference payload too large")
    tmp = path.with_name(".preferences-" + secrets.token_hex(12) + ".tmp")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(tmp, path)
        # Persist the directory entry as well as the file contents.
        parent_fd = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            os.fsync(parent_fd)
        finally:
            os.close(parent_fd)
    finally:
        try:
            tmp.unlink()
        except FileNotFoundError:
            pass


def revoke_overlay(path: Path) -> dict:
    """Revoke private preference data even if its JSON/version is invalid.

    Revocation must not depend on successfully interpreting potentially
    stale, hostile, or corrupted preference content. Do NOT follow links.
    """
    try:
        item = path.lstat()
    except FileNotFoundError:
        return {"status": "NOT_FOUND", "remaining": 0}
    if (not stat.S_ISREG(item.st_mode) or item.st_uid != os.getuid()
            or stat.S_IMODE(item.st_mode) & 0o077 or item.st_nlink != 1):
        raise PreferenceError("Refusing to delete unsafe preference file")
    path.unlink()
    if path.is_symlink() or path.exists():
        raise PreferenceError("Post-delete verification failed; no success asserted")
    parent_fd = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        os.fsync(parent_fd)
    finally:
        os.close(parent_fd)
    return {"status": "REMOVED", "remaining": 0}


@contextmanager
def mutation_lock(path: Path, *, read_only: bool = False):
    """Nonblocking cooperating-reader/writer lock and opaque revision metadata.

    The revision lives in the persistent private lock inode, not in the
    portable overlay. A clear removes the overlay but advances the token.
    No protection against hostile same-UID programs or external deletion of
    the lock/entire private root is claimed.
    """
    if fcntl is None:
        raise PreferenceError("POSIX advisory locking unavailable")
    lock_path = path.parent / ".preferences.lock"
    flags = (os.O_RDONLY if read_only else os.O_RDWR | os.O_CREAT)
    flags |= os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NONBLOCK
    try:
        fd = os.open(lock_path, flags, 0o600)
    except FileNotFoundError:
        if not read_only:
            raise
        if path.exists() or path.is_symlink():
            raise PreferenceError("Missing revision metadata; manual preference reconciliation required")
        yield None
        return
    try:
        info = os.fstat(fd)
        if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid()
                or stat.S_IMODE(info.st_mode) & 0o077 or info.st_nlink != 1):
            raise PreferenceError("Preference lock is not a private regular file")
        try:
            fcntl.flock(fd, (fcntl.LOCK_SH if read_only else fcntl.LOCK_EX) | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise PreferenceError("Concurrent preference write in progress; retry") from exc
        try:
            yield fd
        finally:
            fcntl.flock(fd, fcntl.LOCK_UN)
    finally:
        os.close(fd)


def revision_of(fd, target: Path) -> str:
    if fd is None:
        return ABSENT
    os.lseek(fd, 0, os.SEEK_SET)
    raw = os.read(fd, 33)
    if not raw and not target.exists() and not target.is_symlink():
        return ABSENT
    try:
        value = raw.decode("ascii")
    except UnicodeError as exc:
        raise PreferenceError("Invalid revision metadata; manual preference reconciliation required") from exc
    if not REVISION_RE.fullmatch(value):
        raise PreferenceError("Invalid revision metadata; manual preference reconciliation required")
    return value


def advance_revision(fd, target: Path) -> str:
    # Advance BEFORE the overlay mutation. A crash can leave old values with
    # a new revision, never an old approval token paired with a new value.
    # Corrupt/partial metadata fails closed; authorized clear can recover.
    token = secrets.token_hex(16)
    os.lseek(fd, 0, os.SEEK_SET)
    # Never truncate to zero first: interrupted replacement must not
    # turn an established revoked revision into initial ABSENT.
    if os.write(fd, token.encode("ascii")) != len(token):
        raise PreferenceError("Revision write incomplete; outcome UNKNOWN")
    os.ftruncate(fd, len(token))
    os.fsync(fd)
    parent_fd = os.open(target.parent, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        os.fsync(parent_fd)
    finally:
        os.close(parent_fd)
    return token


def update_overlay(args: argparse.Namespace, target: Path, version: str,
                   tree: str, allow: dict[str, set[str]], fd) -> dict:
    """Called only while holding the per-skill mutation lock."""
    before = revision_of(fd, target)
    if before != getattr(args, "expected_revision", None):
        raise PreferenceError("Stale approved preference revision; inspect and obtain renewed approval")
    doc = load(target, version=version, tree=tree, allowlist=allow)
    if args.action == "set":
        doc["preferences"][args.key] = args.value
    elif args.action == "remove":
        if args.key not in doc["preferences"]:
            return {"status": "NOT_FOUND", "key": args.key, "revision": before}
        del doc["preferences"][args.key]
    else:
        raise PreferenceError("Unexpected mutation action")
    validate_document(doc, version=version, tree=tree, allowlist=allow)
    token = advance_revision(fd, target)
    if doc["preferences"]:
        write_atomic(target, doc)
        if load(target, version=version, tree=tree, allowlist=allow) != doc:
            raise PreferenceError("Post-write verification failed; outcome UNKNOWN")
    else:
        revoke_overlay(target)
    if revision_of(fd, target) != token:
        raise PreferenceError("Post-write revision verification failed; outcome UNKNOWN")
    return ({"status": "SAVED", "key": args.key, "base_skill_version": version,
             "base_package_tree_sha1": tree, "revision": token}
            if args.action == "set" else
            {"status": "REMOVED", "remaining": len(doc["preferences"]), "revision": token})


def execute(args: argparse.Namespace) -> dict:
    if args.action not in ("show", "validate", "set", "remove", "clear"):
        raise PreferenceError("Unknown action; no file operation authorized")
    if args.action in ("set", "remove", "clear") and not args.approved:
        raise PreferenceError("Mutation requires explicit user approval; --approved is not proof of consent")
    if args.action == "clear":
        # Explicit revocation also invalidates a pending first-write approval.
        # No schema, version, tree or readable old JSON is needed.
        target = overlay_file(args.root, create_dirs=True)
        with mutation_lock(target) as fd:
            token = advance_revision(fd, target)
            result = revoke_overlay(target)
            if revision_of(fd, target) != token:
                raise PreferenceError("Post-delete revision verification failed; outcome UNKNOWN")
            return {**result, "revision": token}
    tree = trusted_tree(getattr(args, "package_tree", None))
    version = current_version()
    allow = allowed_keys()
    if args.action in ("set", "remove") and args.key not in allow:
        raise PreferenceError("Unknown preference")
    if args.action == "set" and args.value not in allow[args.key]:
        raise PreferenceError("Unknown preference or disallowed value")
    expected = getattr(args, "expected_revision", None)
    if args.action in ("set", "remove") and (
            type(expected) is not str or
            (expected != ABSENT and not REVISION_RE.fullmatch(expected))):
        raise PreferenceError("Expected revision from approved private inspection required")
    target = overlay_file(args.root, create_dirs=False)
    if not target.parent.is_dir():
        if args.action in ("show", "validate"):
            return {"status": ABSENT, "preferences": {}, "count": 0,
                    "base_skill_version": version, "base_package_tree_sha1": tree,
                    "revision": ABSENT}
        if expected != ABSENT:
            raise PreferenceError("Stale approved preference revision")
        if args.action == "remove":
            return {"status": "NOT_FOUND", "key": args.key, "revision": ABSENT}
        target = overlay_file(args.root, create_dirs=True)
    if args.action in ("show", "validate"):
        with mutation_lock(target, read_only=True) as fd:
            rev = revision_of(fd, target)
            # If the lock was absent, do not read an overlay created by a
            # concurrent first writer. Return the prior absence snapshot.
            if fd is None:
                doc = {"preferences": {}}
                present = False
            else:
                doc = load(target, version=version, tree=tree, allowlist=allow)
                present = target.exists()
            common = {"base_skill_version": version, "base_package_tree_sha1": tree,
                      "revision": rev}
            if args.action == "show":
                return {"status": "LOADED" if present else ABSENT,
                        "preferences": doc["preferences"], **common}
            return {"status": "VALID" if present else ABSENT,
                    "count": len(doc["preferences"]), **common}
    with mutation_lock(target) as fd:
        return update_overlay(args, target, version, tree, allow, fd)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", required=True, help="Existing owner-private host configuration directory")
    parser.add_argument("--package-tree", help="Host-verified canonical package tree (required except clear)")
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("show")
    commands.add_parser("validate")
    setter = commands.add_parser("set")
    setter.add_argument("key")
    setter.add_argument("value")
    setter.add_argument("--approved", action="store_true")
    setter.add_argument("--expected-revision", required=True)
    remover = commands.add_parser("remove")
    remover.add_argument("key")
    remover.add_argument("--approved", action="store_true")
    remover.add_argument("--expected-revision", required=True)
    clear = commands.add_parser("clear")
    clear.add_argument("--approved", action="store_true")
    args = parser.parse_args(argv)
    try:
        print(json.dumps(execute(args), sort_keys=True))
        return 0
    except (PreferenceError, OSError) as exc:
        print(json.dumps({"status": "BLOCKED", "reason": str(exc),
                          "mutation_outcome": "UNKNOWN" if args.action in ("set", "remove", "clear") else "NOT_ATTEMPTED"}), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
