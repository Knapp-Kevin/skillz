#!/usr/bin/env python3
"""Offline release chain reconciliation for supplied claims + actual local bytes.

No network, package installation, signature verification, GitHub access,
release publication, executable extraction, or automatic writes.
Python >=3.9 standard library only.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys

MAX_JSON = 1_048_576
MAX_JSON_DEPTH = 64
MAX_ARTIFACT_BYTES = 134_217_728
MAX_CHANNELS = 32
MAX_TOTAL_ARTIFACT_BYTES = 268_435_456
SHA1 = re.compile(r"^[0-9a-f]{40}$")
SHA256 = re.compile(r"^[0-9a-f]{64}$")
IDENT = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_+./:@-]{0,127}$")
FILENAME = re.compile(r"^[A-Za-z0-9._@+-][A-Za-z0-9._@+/-]{0,254}$")
CHECK_STATES = {"success", "failure", "pending", "cancelled", "skipped", "neutral", "unknown"}
INSTALL_STATES = {"reported_pass", "reported_fail", "not_run"}
ATTEST_STATES = {"reported_verified", "reported_failed", "not_run"}


class Invalid(ValueError):
    pass


def need(ok, error):
    if not ok:
        raise Invalid(error)


def fields(value, required, optional=(), where="record"):
    need(isinstance(value, dict), where + ": object required")
    need(set(required).issubset(value), where + ": missing required fields")
    need(not (set(value) - set(required) - set(optional)),
         where + ": unexpected field")


def ident(v, label):
    need(isinstance(v, str) and IDENT.fullmatch(v) is not None,
         label + ": invalid identifier")
    return v


def check_name(value):
    # Provider display names are not identifier slugs. Preserve exact spelling
    # and interior spaces; refuse ambiguous or nonprintable names.
    need(isinstance(value, str) and 1 <= len(value) <= 128 and
         value.isprintable() and value == value.strip(),
         "check name: invalid display name")
    return value


def sha(v, regex, label):
    need(isinstance(v, str) and regex.fullmatch(v) is not None,
         label + ": full lowercase digest required")
    return v


def safe_filename(name):
    need(isinstance(name, str) and FILENAME.fullmatch(name) is not None and
         not name.startswith("/") and "\\" not in name and
         all(p not in ("", ".", "..") for p in name.split("/")),
         "INVALID_LOCAL_ARTIFACT_PATH")
    return name


def unique_json_keys(pairs):
    obj = {}
    for k, v in pairs:
        need(k not in obj, "DUPLICATE_JSON_KEY")
        obj[k] = v
    return obj


def check_json_depth(text):
    """Bound container nesting before decoding, independently of Python version.

    Only unquoted brackets/braces count. The JSON decoder still validates
    grammar, delimiter matching, escapes and duplicate keys.
    """
    depth = 0
    in_string = False
    escaped = False
    for char in text:
        if in_string:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                in_string = False
        elif char == '"':
            in_string = True
        elif char in "[{":
            depth += 1
            need(depth <= MAX_JSON_DEPTH, "INPUT_JSON_TOO_DEEP")
        elif char in "]}":
            depth -= 1
            need(depth >= 0, "INVALID_JSON_NESTING")
    need(depth == 0 and not in_string, "INVALID_JSON_NESTING")


def read_json(path):
    p = Path(path).absolute()
    need(p.is_file() and not any(a.is_symlink() for a in (p, *p.parents)),
         "JSON_PATH_MISSING_OR_SYMLINKED")
    need(p.stat().st_size <= MAX_JSON, "INPUT_JSON_TOO_LARGE")
    with p.open("rb") as stream:
        raw = stream.read(MAX_JSON + 1)
    need(len(raw) <= MAX_JSON, "INPUT_JSON_TOO_LARGE")
    text = raw.decode("utf-8")
    check_json_depth(text)
    try:
        return json.loads(text, object_pairs_hook=unique_json_keys,
                          parse_constant=lambda _: (_ for _ in ()).throw(
                              Invalid("NONFINITE_JSON")))
    except RecursionError as exc:
        raise Invalid("INPUT_JSON_TOO_DEEP") from exc


def local_digest(root, relative, budget=None):
    """Hash regular local bytes from a non-symlinked bounded directory.

    Not a sandbox: callers must provide an authorized *stable/isolated*
    local snapshot. Directory-write races require host containment.
    """
    name = safe_filename(relative)
    base = Path(root).absolute()
    need(base.is_dir() and not any(p.is_symlink() for p in (base, *base.parents)),
         "ARTIFACT_ROOT_MISSING_OR_SYMLINKED")
    parent = base
    for component in name.split("/")[:-1]:
        parent = parent / component
        need(parent.is_dir() and not parent.is_symlink(),
             "ARTIFACT_PARENT_MISSING_OR_SYMLINKED")
    p = parent / name.split("/")[-1]
    need(not p.is_symlink(), "ARTIFACT_SYMLINK_REFUSED")
    # O_NOFOLLOW is available on supported hosted Linux. Never silently
    # follow a leaf symlink on systems that lack this flag.
    need(hasattr(os, "O_NOFOLLOW"), "NOFOLLOW_UNAVAILABLE")
    flags = os.O_RDONLY | os.O_NOFOLLOW
    if hasattr(os, "O_NONBLOCK"):
        flags |= os.O_NONBLOCK
    fd = os.open(str(p), flags)
    try:
        info = os.fstat(fd)
        need(stat.S_ISREG(info.st_mode), "ARTIFACT_NOT_REGULAR_FILE")
        need(0 <= info.st_size <= MAX_ARTIFACT_BYTES,
             "ARTIFACT_TOO_LARGE")
        if budget is None:
            budget = {"remaining": MAX_TOTAL_ARTIFACT_BYTES, "measured": 0}
        need(info.st_size <= budget["remaining"], "AGGREGATE_ARTIFACT_BUDGET_EXHAUSTED")
        digest = hashlib.sha256()
        size = 0
        with os.fdopen(os.dup(fd), "rb", buffering=0, closefd=True) as f:
            while size < info.st_size:
                chunk = f.read(min(1 << 20, info.st_size - size))
                if not chunk:
                    break
                size += len(chunk)
                budget["remaining"] -= len(chunk)
                budget["measured"] += len(chunk)
                digest.update(chunk)
        final = os.fstat(fd)
        need(size == info.st_size == final.st_size and
             info.st_mtime_ns == final.st_mtime_ns and
             info.st_ctime_ns == final.st_ctime_ns,
             "ARTIFACT_CHANGED_DURING_READ")
        return digest.hexdigest(), size
    finally:
        os.close(fd)


TARGET_FIELDS = ("platform", "architecture", "environment_id",
                 "acceptance_profile_id", "artifact_id")
CONTRACT_FIELDS = ("schema_version", "repository", "commit", "tag",
                   "build_run_id", "builder_id", "verification_policy_id",
                   "targets")
PUBLICATION_FIELDS = ("publisher_id", "published_asset_id")
DOWNLOAD_STATES = {"reported_obtained", "reported_failed", "not_run"}


def required_check_keys(checks):
    need(isinstance(checks, list) and 0 < len(checks) <= 64,
         "INVALID_REQUIRED_CHECKS")
    required = set()
    for check in checks:
        fields(check, ("name", "app"), where="required check")
        key = (check_name(check["name"]), ident(check["app"], "check app"))
        need(key not in required, "DUPLICATE_REQUIRED_CHECK")
        required.add(key)
    return required


def target_contract_index(contract, expected_version=1):
    fields(contract, CONTRACT_FIELDS + (("required_checks",) if expected_version == 2 else ()),
           where="target contract")
    need(type(contract["schema_version"]) is int and
         contract["schema_version"] == expected_version, "UNSUPPORTED_TARGET_CONTRACT_SCHEMA")
    for name in ("repository", "tag", "build_run_id", "builder_id",
                 "verification_policy_id"):
        ident(contract[name], "target contract " + name)
    sha(contract["commit"], SHA1, "target contract commit")
    targets = contract["targets"]
    need(isinstance(targets, list) and 0 < len(targets) <= MAX_CHANNELS,
         "INVALID_TARGET_CONTRACT_COUNT")
    index = {}
    for target in targets:
        fields(target, ("id", *TARGET_FIELDS) +
               ((*PUBLICATION_FIELDS, "expected_sha256") if expected_version == 2 else ()),
               where="target")
        key = ident(target["id"], "target channel")
        need(key not in index, "DUPLICATE_TARGET_CONTRACT_ID")
        for name in TARGET_FIELDS:
            ident(target[name], "target " + name)
        if expected_version == 2:
            for name in PUBLICATION_FIELDS:
                ident(target[name], "target " + name)
            sha(target["expected_sha256"], SHA256, "expected artifact digest")
        index[key] = target
    return index


def inspect(data, root, target_contract=None):
    fields(data, ("schema_version", "source", "build", "expected_channels",
                  "channels"), where="release")
    need(type(data["schema_version"]) is int and data["schema_version"] in (1, 2, 3),
         "UNSUPPORTED_SCHEMA")
    v2 = data["schema_version"] >= 2
    v3 = data["schema_version"] == 3
    need(v2 or target_contract is None, "LEGACY_SCHEMA_TARGET_CONTRACT_UNSUPPORTED")
    target_index = (target_contract_index(target_contract, 2 if v3 else 1)
                    if target_contract is not None else {})
    source = data["source"]
    fields(source, ("repository", "commit", "tag", "tag_target"), where="source")
    ident(source["repository"], "repository")
    ident(source["tag"], "tag")
    sha(source["commit"], SHA1, "source commit")
    sha(source["tag_target"], SHA1, "tag target")
    build = data["build"]
    fields(build, ("source_commit", "run_id", "conclusion", "checks_complete",
                   "required_checks", "checks"), where="build")
    sha(build["source_commit"], SHA1, "build source commit")
    ident(build["run_id"], "run ID")
    need(build["conclusion"] in ("success", "failure", "pending", "unknown"),
         "INVALID_BUILD_CONCLUSION")
    need(type(build["checks_complete"]) is bool, "INVALID_CHECK_COMPLETENESS")
    required = required_check_keys(build["required_checks"])
    need(isinstance(build["checks"], list) and len(build["checks"]) <= 128,
         "INVALID_OBSERVED_CHECKS")
    observed = {}
    for check in build["checks"]:
        fields(check, ("name", "app", "state", "head_sha"), where="observed check")
        key = (check_name(check["name"]), ident(check["app"], "check app"))
        need(key not in observed, "DUPLICATE_OBSERVED_CHECK")
        need(isinstance(check["state"], str) and check["state"] in CHECK_STATES, "INVALID_CHECK_STATE")
        sha(check["head_sha"], SHA1, "check HEAD")
        observed[key] = check

    blocked = []
    holds = []
    if v2 and target_contract is None:
        holds.append("EXPECTED_TARGET_CONTRACT_MISSING")
    if target_contract is not None:
        for contract_field, actual in (
                ("repository", source["repository"]), ("commit", source["commit"]),
                ("tag", source["tag"]), ("build_run_id", build["run_id"])):
            if target_contract[contract_field] != actual:
                blocked.append("TARGET_CONTRACT_RELEASE_IDENTITY_DIFFERS:" + contract_field)
    if v3 and target_contract is not None:
        expected_required = required_check_keys(target_contract["required_checks"])
        if required != expected_required:
            blocked.append("REQUIRED_CHECKS_DIFFER_FROM_TARGET_CONTRACT")
        # Evaluate the union, so dropping an expected failed check cannot
        # suppress its specific failure diagnostic.
        required |= expected_required
    if source["tag_target"] != source["commit"]:
        blocked.append("TAG_TARGET_DIFFERS_FROM_SOURCE")
    if build["source_commit"] != source["commit"]:
        blocked.append("BUILD_SOURCE_DIFFERS_FROM_RELEASE")
    if build["conclusion"] == "failure":
        blocked.append("BUILD_REPORTED_FAILED")
    elif build["conclusion"] != "success":
        holds.append("BUILD_SUCCESS_NOT_OBSERVED")
    if not build["checks_complete"]:
        holds.append("REQUIRED_CHECK_INVENTORY_INCOMPLETE")
    for name, app in sorted(required):
        key = (name, app)
        label = name + "@" + app
        check = observed.get(key)
        if check is None:
            holds.append("REQUIRED_CHECK_MISSING:" + label)
        elif check["head_sha"] != source["commit"]:
            holds.append("REQUIRED_CHECK_STALE_HEAD:" + label)
        elif check["state"] == "failure":
            blocked.append("REQUIRED_CHECK_REPORTED_FAILED:" + label)
        elif check["state"] != "success":
            holds.append("REQUIRED_CHECK_NOT_SUCCESS:" + label)

    expected = data["expected_channels"]
    need(isinstance(expected, list) and 0 < len(expected) <= MAX_CHANNELS,
         "INVALID_EXPECTED_CHANNELS")
    declared_expected = set()
    for item_id in expected:
        key = ident(item_id, "expected channel")
        need(key not in declared_expected, "DUPLICATE_EXPECTED_CHANNEL_ID")
        declared_expected.add(key)
    if target_contract is not None and declared_expected != set(target_index):
        blocked.append("EXPECTED_CHANNELS_DIFFER_FROM_TARGET_CONTRACT")
    channels = data["channels"]
    need(isinstance(channels, list) and len(channels) <= MAX_CHANNELS,
         "INVALID_CHANNEL_COUNT")
    seen = set()
    output = []
    budget = {"remaining": MAX_TOTAL_ARTIFACT_BYTES, "measured": 0}
    used_install_receipts = set()
    provenance_receipts = {}
    artifact_claims = {}
    published_claims = {}
    used_download_receipts = set()
    for item in channels:
        fields(item, ("id", "platform", "architecture", "filename",
                      "build_sha256", "published_sha256_claim",
                      "provenance", "install") + (("artifact_id",) if v2 else ()) +
               ((*PUBLICATION_FIELDS, "download") if v3 else ()),
               where="channel")
        key = ident(item["id"], "channel")
        need(key not in seen, "DUPLICATE_CHANNEL_ID")
        seen.add(key)
        ident(item["platform"], "platform")
        ident(item["architecture"], "architecture")
        safe_filename(item["filename"])
        target = target_index.get(key)
        if v2:
            ident(item["artifact_id"], "build artifact ID")
            if target is None:
                holds.append("EXPECTED_TARGET_NOT_BOUND:" + key)
            elif any(item[name] != target[name] for name in
                     ("platform", "architecture", "artifact_id")):
                blocked.append("CHANNEL_TARGET_DIFFERS:" + key)
        for field_name in ("build_sha256", "published_sha256_claim"):
            sha(item[field_name], SHA256, field_name)
        if v2:
            previous_digest = artifact_claims.setdefault(item["artifact_id"], item["build_sha256"])
            if previous_digest != item["build_sha256"]:
                blocked.append("BUILD_ARTIFACT_ID_DIGEST_CONFLICT:" + key)
        if v3:
            for name in PUBLICATION_FIELDS:
                ident(item[name], "publication " + name)
            if target is not None:
                if any(item[name] != target[name] for name in PUBLICATION_FIELDS):
                    blocked.append("PUBLICATION_IDENTITY_DIFFERS:" + key)
                if item["build_sha256"] != target["expected_sha256"]:
                    blocked.append("EXPECTED_ARTIFACT_DIGEST_DIFFERS:" + key)
            published_key = tuple(item[name] for name in PUBLICATION_FIELDS)
            prior_digest = published_claims.setdefault(published_key, item["published_sha256_claim"])
            if prior_digest != item["published_sha256_claim"]:
                blocked.append("PUBLICATION_IDENTITY_DIGEST_CONFLICT:" + key)
            download = item["download"]
            fields(download, ("status", "receipt", "channel_id", *PUBLICATION_FIELDS,
                              "artifact_sha256"), where="download")
            need(isinstance(download["status"], str) and download["status"] in DOWNLOAD_STATES,
                 "INVALID_DOWNLOAD_STATUS")
            ident(download["channel_id"], "download channel")
            for name in PUBLICATION_FIELDS:
                ident(download[name], "download " + name)
            sha(download["artifact_sha256"], SHA256, "download digest")
            if (download["channel_id"] != key or
                    any(download[name] != item[name] for name in PUBLICATION_FIELDS) or
                    download["artifact_sha256"] != item["published_sha256_claim"]):
                blocked.append("DOWNLOAD_CONTEXT_DIFFERS:" + key)
            if download["status"] == "reported_failed":
                blocked.append("DOWNLOAD_REPORTED_FAILED:" + key)
            elif download["status"] != "reported_obtained":
                holds.append("DOWNLOAD_NOT_OBSERVED:" + key)
            if download["receipt"] is None:
                holds.append("DOWNLOAD_RECEIPT_MISSING:" + key)
            else:
                ident(download["receipt"], "download receipt")
                if download["receipt"] in used_download_receipts:
                    blocked.append("DOWNLOAD_RECEIPT_REUSED:" + key)
                used_download_receipts.add(download["receipt"])
        if item["build_sha256"] != item["published_sha256_claim"]:
            blocked.append("DECLARED_BUILD_PUBLISH_DIGEST_DIFFER:" + key)
        provenance = item["provenance"]
        fields(provenance, ("status", "subject_sha256", "source_commit",
                           "repository", "verifier_receipt") +
               (("build_run_id", "artifact_id", "builder_id", "verification_policy_id")
                if v2 else ()), where="provenance")
        need(isinstance(provenance["status"], str) and provenance["status"] in ATTEST_STATES, "INVALID_ATTEST_STATUS")
        sha(provenance["subject_sha256"], SHA256, "provenance subject digest")
        sha(provenance["source_commit"], SHA1, "provenance source")
        ident(provenance["repository"], "provenance repository")
        if provenance["status"] == "reported_failed":
            blocked.append("ATTESTATION_REPORTED_FAILED:" + key)
        elif provenance["status"] != "reported_verified":
            holds.append("ATTESTATION_NOT_VERIFIED_EXTERNALLY:" + key)
        if provenance["verifier_receipt"] is None:
            holds.append("ATTESTATION_VERIFIER_RECEIPT_MISSING:" + key)
        else:
            ident(provenance["verifier_receipt"], "verifier receipt")
        if provenance["subject_sha256"] != item["build_sha256"]:
            blocked.append("ATTESTATION_SUBJECT_DIGEST_DIFFERS:" + key)
        if provenance["source_commit"] != source["commit"] or (
                provenance["repository"] != source["repository"]):
            blocked.append("ATTESTATION_SOURCE_OR_REPO_DIFFERS:" + key)
        if v2:
            for name in ("build_run_id", "artifact_id", "builder_id", "verification_policy_id"):
                ident(provenance[name], "provenance " + name)
            if (provenance["build_run_id"] != build["run_id"] or
                    provenance["artifact_id"] != item["artifact_id"]):
                blocked.append("PROVENANCE_BUILD_CONTEXT_DIFFERS:" + key)
            if target_contract is not None and any(
                    provenance[name] != target_contract[name]
                    for name in ("builder_id", "verification_policy_id")):
                blocked.append("PROVENANCE_EXPECTED_POLICY_DIFFERS:" + key)
            if provenance["verifier_receipt"] is not None:
                receipt_context = tuple(provenance[name] for name in (
                    "status", "subject_sha256", "source_commit", "repository",
                    "build_run_id", "artifact_id", "builder_id", "verification_policy_id"))
                prior = provenance_receipts.setdefault(provenance["verifier_receipt"], receipt_context)
                if prior != receipt_context:
                    blocked.append("PROVENANCE_RECEIPT_CONTEXT_REUSED:" + key)
        install = item["install"]
        fields(install, ("status", "artifact_sha256", "receipt") +
               (("channel_id", "repository", "source_commit", "build_run_id",
                 *TARGET_FIELDS) if v2 else ()) +
               (("download_receipt",) if v3 else ()), where="install")
        need(isinstance(install["status"], str) and install["status"] in INSTALL_STATES, "INVALID_INSTALL_STATUS")
        sha(install["artifact_sha256"], SHA256, "install artifact digest")
        if install["artifact_sha256"] != item["build_sha256"]:
            blocked.append("INSTALL_ARTIFACT_DIGEST_DIFFERS:" + key)
        if install["status"] == "reported_fail":
            blocked.append("INSTALL_REPORTED_FAILED:" + key)
        elif install["status"] != "reported_pass":
            holds.append("INSTALL_NOT_TESTED:" + key)
        if install["receipt"] is None:
            holds.append("INSTALL_RECEIPT_MISSING:" + key)
        else:
            ident(install["receipt"], "install receipt")
        if v2:
            for name in ("channel_id", "repository", "build_run_id", *TARGET_FIELDS):
                ident(install[name], "install " + name)
            sha(install["source_commit"], SHA1, "install source commit")
            if (install["channel_id"] != key or
                    install["repository"] != source["repository"] or
                    install["source_commit"] != source["commit"] or
                    install["build_run_id"] != build["run_id"] or
                    any(install[name] != item[name] for name in
                        ("platform", "architecture", "artifact_id"))):
                blocked.append("INSTALL_RELEASE_CONTEXT_DIFFERS:" + key)
            if target is not None and any(install[name] != target[name] for name in TARGET_FIELDS):
                blocked.append("INSTALL_EXPECTED_TARGET_DIFFERS:" + key)
            if install["receipt"] is not None:
                if install["receipt"] in used_install_receipts:
                    blocked.append("INSTALL_RECEIPT_REUSED:" + key)
                used_install_receipts.add(install["receipt"])
        if v3:
            if install["download_receipt"] is None:
                holds.append("INSTALL_DOWNLOAD_BINDING_MISSING:" + key)
            else:
                ident(install["download_receipt"], "install download receipt")
                if install["download_receipt"] != download["receipt"]:
                    blocked.append("INSTALL_DOWNLOAD_RECEIPT_DIFFERS:" + key)
        local = None
        try:
            local, size = local_digest(root, item["filename"], budget)
            if local != item["published_sha256_claim"]:
                blocked.append("LOCAL_PUBLISHED_BYTES_DIGEST_DIFFERS:" + key)
            output.append({"id": key, "file_size": size,
                           "actual_local_sha256": local,
                           "matches_published_claim": (
                               local == item["published_sha256_claim"])})
        except (Invalid, OSError) as exc:
            if isinstance(exc, Invalid) and str(exc) == "AGGREGATE_ARTIFACT_BUDGET_EXHAUSTED":
                holds.append("AGGREGATE_ARTIFACT_BUDGET_EXHAUSTED:" + key)
            holds.append("LOCAL_ARTIFACT_UNAVAILABLE_OR_UNSAFE:" + key)
            output.append({"id": key, "file_size": None,
                           "actual_local_sha256": None,
                           "matches_published_claim": False})
    for missing in sorted(declared_expected - seen):
        holds.append("EXPECTED_RELEASE_CHANNEL_NOT_OBSERVED:" + missing)
    for unexpected in sorted(seen - declared_expected):
        holds.append("UNDECLARED_RELEASE_CHANNEL:" + unexpected)
    status = ("BLOCKED_CONTRADICTORY_EVIDENCE" if blocked else
              "HOLD_INCOMPLETE_EVIDENCE" if holds else
              "LOCAL_BYTE_CHAIN_MATCHED_UNTRUSTED_RECEIPTS")
    return {"schema_version": data["schema_version"], "status": status,
            "claimed_repository": source["repository"],
            "claimed_source_commit": source["commit"],
            "declared_channel_count": len(channels),
            "expected_channel_count": len(declared_expected),
            "local_artifacts": output,
            "measured_artifact_bytes": budget["measured"],
            "aggregate_artifact_byte_limit": MAX_TOTAL_ARTIFACT_BYTES,
            "target_context_bound": bool(v2 and target_contract is not None and
                                         not blocked and not holds),
            "release_contract_bound": bool(v3 and target_contract is not None and
                                          not blocked and not holds),
            "target_contract_authenticated": False,
            "blockers": sorted(set(blocked)),
            "holds": sorted(set(holds)),
            "build_provider_authenticated": False,
            "external_attestation_signature_verified_by_this_tool": False,
            "publisher_or_download_origin_authenticated": False,
            "installer_execution_observed_by_this_tool": False,
            "installed_product_accepted": False,
            "release_authorized": False,
            "scope": "LOCAL_BYTES_PLUS_CALLER_ASSERTED_RELEASE_CHAIN_ONLY"}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--manifest", required=True)
    p.add_argument("--artifact-root", required=True)
    p.add_argument("--require-local-match", action="store_true")
    p.add_argument("--target-contract", help="Separately supplied expected target contract JSON")
    p.add_argument("--require-target-context", action="store_true")
    p.add_argument("--require-release-contract", action="store_true")
    args = p.parse_args()
    try:
        contract = read_json(args.target_contract) if args.target_contract else None
        if args.target_contract and contract is None:
            raise Invalid("INVALID_TARGET_CONTRACT")
        result = inspect(read_json(args.manifest), args.artifact_root, contract)
        print(json.dumps(result, sort_keys=True, indent=2))
        if args.require_release_contract and not result["release_contract_bound"]:
            return 3
        if args.require_target_context and not result["target_context_bound"]:
            return 3
        return 3 if args.require_local_match and result["status"] != (
            "LOCAL_BYTE_CHAIN_MATCHED_UNTRUSTED_RECEIPTS") else 0
    except Invalid as exc:
        print("RELEASE_HOLD: " + str(exc), file=sys.stderr)
        return 2
    except (ValueError, TypeError, KeyError, OSError, UnicodeError, RecursionError):
        print("RELEASE_HOLD: INVALID_OR_UNAVAILABLE_INPUT", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
