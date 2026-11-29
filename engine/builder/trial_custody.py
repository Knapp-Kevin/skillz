"""Optional controller-side fixture precommit and scoped input projections.

Not a sandbox, secret store, attestation, native adapter or execution authority.
The trusted caller must keep this module's inputs and results private.
"""
import hashlib

import trial_matrix as matrix

MAX_ITEM_BYTES = 1024 * 1024
MAX_TOTAL_BYTES = 32 * 1024 * 1024


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def _snapshot(config, runtime, fixtures, oracles):
    # A precommit is independent of the candidate and of release identities.
    # It binds the same experiment settings and concrete inputs before refinement.
    matrix.need(type(config) is dict and type(config.get("schema_version")) is int
                and config["schema_version"] in (1, 2), "INVALID_CUSTODY_CONFIG")
    version = config["schema_version"]
    matrix.need(matrix.keys(config, matrix.CONFIG_FIELDS +
                            (" release_bindings" if version == 2 else "")),
                "INVALID_CUSTODY_CONFIG")
    matrix.need(matrix.ident(config["experiment_id"]) and
                matrix.hex64(config["runtime_sha256"]) and
                config["budget_unit"] in ("wall-seconds", "tokens", "tool-calls") and
                type(config["budget_per_trial"]) is int and
                1 <= config["budget_per_trial"] <= 1000000 and
                type(config["repetitions"]) is int and
                1 <= config["repetitions"] <= 10, "INVALID_CUSTODY_CONFIG")
    rows = config["fixtures"]
    matrix.need(type(rows) is list and 0 < len(rows) <= 256,
                "INVALID_CUSTODY_INVENTORY")
    seen, families, partitions, fixture_hashes, oracle_hashes = set(), {}, {}, set(), set()
    for row in rows:
        matrix.need(matrix.keys(row, "case_id family partition fixture_sha256 oracle_sha256") and
                    matrix.ident(row["case_id"]) and matrix.ident(row["family"]) and
                    row["partition"] in ("development", "held-out") and
                    matrix.hex64(row["fixture_sha256"]) and matrix.hex64(row["oracle_sha256"]),
                    "INVALID_CUSTODY_CASE")
        case = row["case_id"]
        matrix.need(case not in seen, "DUPLICATE_CUSTODY_CASE")
        seen.add(case)
        part = row["partition"]
        matrix.need(families.setdefault(row["family"], part) == part and
                    partitions.setdefault(row["fixture_sha256"], part) == part,
                    "PARTITION_LEAKAGE")
        fixture_hashes.add(row["fixture_sha256"])
        oracle_hashes.add(row["oracle_sha256"])
    matrix.need(set(families.values()) == {"development", "held-out"}, "MISSING_PARTITION")
    # A shared oracle across cases is legitimate; reusing its bytes as an
    # input or runtime is not a defensible separation of evidence roles.
    matrix.need(not (fixture_hashes & oracle_hashes) and
                config["runtime_sha256"] not in fixture_hashes | oracle_hashes,
                "CUSTODY_ROLE_COLLISION")
    matrix.need(type(fixtures) is dict and type(oracles) is dict and
                set(fixtures) == set(oracles) == seen, "CUSTODY_INVENTORY_MISMATCH")
    total = 0

    def verify(raw, expected):
        nonlocal total
        matrix.need(type(raw) is bytes and 0 < len(raw) <= MAX_ITEM_BYTES,
                    "INVALID_CUSTODY_BYTES")
        total += len(raw)
        matrix.need(total <= MAX_TOTAL_BYTES, "CUSTODY_SIZE_LIMIT")
        matrix.need(sha(raw) == expected, "CUSTODY_DIGEST_MISMATCH")
        return raw

    runtime = verify(runtime, config["runtime_sha256"])
    f, o = {}, {}
    for row in rows:
        case = row["case_id"]
        f[case] = verify(fixtures[case], row["fixture_sha256"])
        o[case] = verify(oracles[case], row["oracle_sha256"])
    scope = {key: config[key] for key in matrix.CONFIG_FIELDS.split()
             if key not in ("schema_version", "fixtures")}
    scope["schema_version"] = 1
    scope["fixtures"] = sorted((dict(row) for row in rows), key=lambda row: row["case_id"])
    return scope, runtime, f, o


def precommit(config, runtime, fixtures, oracles):
    """Retain this digest independently BEFORE refinement; no candidate needed."""
    scope, _, _, _ = _snapshot(config, runtime, fixtures, oracles)
    return matrix.digest({"kind": "controller-input-precommit-v1", "scope": scope})


def development_inputs(config, runtime, fixtures, oracles, expected_commitment):
    """Return only development fixture bytes, never oracle or held-out data."""
    scope, _, f, _ = _snapshot(config, runtime, fixtures, oracles)
    _check_commitment(scope, expected_commitment)
    return {row["case_id"]: f[row["case_id"]] for row in scope["fixtures"]
            if row["partition"] == "development"}


def _check_commitment(scope, expected):
    matrix.need(matrix.hex64(expected) and
                matrix.digest({"kind": "controller-input-precommit-v1", "scope": scope}) == expected,
                "CUSTODY_PRECOMMIT_MISMATCH")


def prepare(baseline, candidate, config, runtime, fixtures, oracles, expected_commitment):
    """Freeze exact plans against the independently retained input commitment."""
    scope, _, _, _ = _snapshot(config, runtime, fixtures, oracles)
    _check_commitment(scope, expected_commitment)
    frozen = matrix.freeze(baseline, candidate, config)
    return {"status": "CONTROLLER_INPUT_BYTES_MATCHED_NOT_RUN",
            "commitment_sha256": expected_commitment,
            "experiment_sha256": frozen["experiment_sha256"],
            "controller_input_bytes_matched": True,
            "commitment_timing_verified": False,
            "independent_custody_verified": False,
            "host_isolation_verified": False,
            "execution_authorized": False}


def trial_input(baseline, candidate, config, runtime, fixtures, oracles,
                expected_commitment, expected_experiment, run_id):
    """Trusted controller only: project one frozen run's task bytes.

    Never forward the config, complete inventory, runtime or oracle bytes to
    the evaluated agent. The caller must enforce actual process isolation.
    """
    scope, _, f, _ = _snapshot(config, runtime, fixtures, oracles)
    _check_commitment(scope, expected_commitment)
    frozen = matrix.freeze(baseline, candidate, config)
    matrix.need(matrix.hex64(expected_experiment) and
                frozen["experiment_sha256"] == expected_experiment,
                "CUSTODY_EXPERIMENT_MISMATCH")
    matrix.need(matrix.hex64(run_id), "UNKNOWN_CUSTODY_RUN")
    matches = [row for row in frozen["experiment"]["runs"] if row["run_id"] == run_id]
    matrix.need(len(matches) == 1, "UNKNOWN_CUSTODY_RUN")
    # Only task bytes cross the projected boundary, not the expected answer,
    # partition, oracle digest or other fixture identities.
    return f[matches[0]["case_id"]]
