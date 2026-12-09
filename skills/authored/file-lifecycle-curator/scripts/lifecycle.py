"""Pure lifecycle ledger transitions; host persists using atomic CAS.
No source access, scheduler, index, or filesystem operations.
"""
import copy
import reconcile
import state

GATES = ("installation", "recovery", "inventory", "index", "retrieval", "cold_walk")
LIMIT = 10000

def check(ok, code="INVALID_LIFECYCLE"):
    state.refuse(ok, code)

def validate(ledger):
    check(type(ledger) is dict and set(ledger) == {
        "setup_id", "scope", "generation", "gates", "units", "sealed"})
    reconcile.token(ledger["setup_id"])
    check(type(ledger["scope"]) is dict and set(ledger["scope"]) == reconcile.SCOPE)
    for value in ledger["scope"].values():
        reconcile.token(value)
    check(type(ledger["generation"]) is int and ledger["generation"] >= 0)
    check(type(ledger["sealed"]) is bool)
    check(type(ledger["gates"]) is dict and set(ledger["gates"]) == set(GATES))
    for receipt in ledger["gates"].values():
        if receipt is not None:
            reconcile.token(receipt)
    units = ledger["units"]
    check(type(units) is dict and len(units) <= LIMIT)
    for key, row in units.items():
        reconcile.token(key)
        check(type(row) is dict and set(row) == {"status", "receipt"})
        check(row["status"] in ("pending", "accepted", "held"))
        if row["status"] == "pending":
            check(row["receipt"] is None)
        else:
            reconcile.token(row["receipt"])
    gates = ledger["gates"]
    check(ledger["sealed"] == (gates["inventory"] is not None))
    if gates["recovery"] is not None:
        check(gates["installation"] is not None)
    for i in range(3, len(GATES)):
        if gates[GATES[i]] is not None:
            check(all(gates[k] is not None for k in GATES[:i]))
            check(all(row["status"] == "accepted" for row in units.values()))
    return ledger

def phase(ledger):
    validate(ledger)
    gates = ledger["gates"]
    if not all(gates[k] for k in GATES[:2]):
        return "BOOTSTRAP"
    if not ledger["sealed"] or any(
        row["status"] == "pending" for row in ledger["units"].values()
    ):
        return "INITIALIZING"
    if any(row["status"] == "held" for row in ledger["units"].values()):
        return "HOLD"
    if gates["index"] is None:
        return "INITIALIZING"
    if not all(gates[k] for k in GATES[4:]):
        return "BASELINE_VERIFICATION"
    return "MAINTAINING"

def advance(ledger, *, scope, setup_id, expected_generation, current_authority,
            event, key=None, receipt=None):
    """Return a candidate only; caller must verify receipts and persist CAS."""
    check(type(current_authority) is bool)
    if not current_authority:
        return {"status": "ACCESS_HOLD", "written": False}
    validate(ledger)
    check(scope == ledger["scope"] and setup_id == ledger["setup_id"], "CROSS_SCOPE_HOLD")
    check(type(expected_generation) is int and expected_generation == ledger["generation"],
          "GENERATION_CONFLICT")
    out = copy.deepcopy(ledger)
    units, gates = out["units"], out["gates"]
    if event in ("add", "accept", "hold", "retry", "seal"):
        check(all(gates[k] for k in GATES[:2]), "BOOTSTRAP_REQUIRED")
    if event == "add":
        reconcile.token(key)
        check(not out["sealed"] and key not in units and receipt is None)
        check(len(units) < LIMIT, "UNIT_LIMIT_HOLD")
        units[key] = {"status": "pending", "receipt": None}
    elif event in ("accept", "hold", "retry"):
        check(key in units)
        row = units[key]
        if event == "retry":
            check(row["status"] == "held" and receipt is None)
            units[key] = {"status": "pending", "receipt": None}
        else:
            reconcile.token(receipt)
            target = {"status": "accepted" if event == "accept" else "held",
                      "receipt": receipt}
            if row == target:
                return {"status": "ALREADY_APPLIED", "written": False}
            check(row["status"] == "pending")
            units[key] = target
    elif event == "seal":
        check(key is None and not out["sealed"])
        reconcile.token(receipt)
        # Inventory evidence is bound to the closed denominator.
        check(gates["inventory"] is None)
        out["sealed"] = True
        gates["inventory"] = receipt
    elif event == "gate":
        check(key in GATES and key != "inventory")
        reconcile.token(receipt)
        if gates[key] == receipt:
            return {"status": "ALREADY_APPLIED", "written": False}
        check(gates[key] is None)
        if key == "recovery":
            check(gates["installation"] is not None)
        if key in GATES[3:]:
            check(out["sealed"] and all(gates[k] for k in GATES[:GATES.index(key)]))
            check(all(row["status"] == "accepted" for row in units.values()))
        gates[key] = receipt
    else:
        check(False)
    out["generation"] += 1
    return {"status": "CANDIDATE_NOT_PERSISTED", "written": False,
            "phase": phase(out), "ledger": out}
