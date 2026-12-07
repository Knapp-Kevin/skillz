#!/usr/bin/env python3
"""Bounded local decimal checks; no external data access or mutations."""
import datetime as dt
from collections import deque
import decimal
from fractions import Fraction
import json
import re
import sys

D = decimal.Decimal
MAX_BYTES = 262144
MAX_ROWS = 2000
MAX_AMOUNT = D("1000000000000")

# Numeric ISO 4217 code/exponent facts from SIX List One, 2026-09-17.
# Source provenance and limitations: references/arithmetic.md.
ISO_MINOR_UNIT_SNAPSHOT = "2026-09-17"
ISO_MINOR_UNITS = {code: scale for scale, codes in {
    0: (
        "BIF CLP DJF GNF ISK JPY KMF KRW PYG RWF UGX UYI VND VUV XAF "
        "XOF XPF"
    ).split(),
    2: (
        "AED AFN ALL AMD AOA ARS AUD AWG AZN BAM BBD BDT BMD BND BOB "
        "BOV BRL BSD BTN BWP BYN BZD CAD CDF CHE CHF CHW CNY COP COU "
        "CRC CUP CVE CZK DKK DOP DZD EGP ERN ETB EUR FJD FKP GBP GEL "
        "GHS GIP GMD GTQ GYD HKD HNL HTG HUF IDR ILS INR IRR JMD KES "
        "KGS KHR KPW KYD KZT LAK LBP LKR LRD LSL MAD MDL MGA MKD MMK "
        "MNT MOP MRU MUR MVR MWK MXN MXV MYR MZN NAD NGN NIO NOK NPR "
        "NZD PAB PEN PGK PHP PKR PLN QAR RON RSD RUB SAR SBD SCR SDG "
        "SEK SGD SHP SLE SOS SRD SSP STN SVC SYP SZL THB TJS TMT TOP "
        "TRY TTD TWD TZS UAH USD USN UYU UZS VED VES WST XAD XCD XCG "
        "YER ZAR ZMW ZWG"
    ).split(),
    3: (
        "BHD IQD JOD KWD LYD OMR TND"
    ).split(),
    4: (
        "CLF UYW"
    ).split(),
}.items() for code in codes}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def shape(value, keys):
    require(type(value) is dict and set(value) == set(keys), "INVALID_FIELDS")


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "DUPLICATE_KEY")
        result[key] = value
    return result


def identifier(value):
    require(type(value) is str and re.fullmatch(r"[A-Za-z0-9_.:-]{1,80}", value) is not None,
            "INVALID_ID")
    return value


def date(value):
    require(type(value) is str and re.fullmatch(r"\d{4}-\d{2}-\d{2}", value) is not None,
            "INVALID_DATE")
    return dt.date.fromisoformat(value)


def rows(value, nonempty=False):
    require(type(value) is list and len(value) <= MAX_ROWS and (not nonempty or len(value) > 0),
            "INVALID_ROWS")
    return value


def dependency_status(data):
    """Read-only graph consistency check; never grants or restores approval."""
    shape(data, ("operation", "nodes"))
    nodes, edges = {}, 0
    for row in rows(data["nodes"], True):
        shape(row, ("id", "recorded_revision", "current_revision",
                    "coverage_complete", "usable", "dependencies"))
        key = identifier(row["id"])
        require(key not in nodes, "DUPLICATE_NODE")
        recorded = identifier(row["recorded_revision"])
        current = row["current_revision"]
        if current is not None:
            current = identifier(current)
        require(type(row["coverage_complete"]) is bool and
                type(row["usable"]) is bool, "INVALID_GRAPH_STATE")
        deps = {}
        for dep in rows(row["dependencies"]):
            shape(dep, ("id", "revision"))
            target, revision = identifier(dep["id"]), identifier(dep["revision"])
            require(target != key and target not in deps, "INVALID_DEPENDENCY")
            deps[target] = revision
            edges += 1
            require(edges <= 8000, "EDGE_LIMIT")
        nodes[key] = (recorded, current, row["coverage_complete"], row["usable"], deps)

    # Topologically evaluate known dependencies, without recursive traversal.
    # Unknown nodes are explicit blockers, never silently invented as roots.
    successors = {key: [] for key in nodes}
    indegree = {key: 0 for key in nodes}
    for key, (_, _, _, _, deps) in nodes.items():
        for dep in deps:
            if dep in nodes:
                successors[dep].append(key)
                indegree[key] += 1
    ready = deque(sorted(key for key in nodes if indegree[key] == 0))
    results = {}
    while ready:
        key = ready.popleft()
        recorded, current, complete, usable, deps = nodes[key]
        reasons = []
        if current is None:
            reasons.append("CURRENT_REVISION_UNKNOWN")
        elif current != recorded:
            reasons.append("OWN_REVISION_CHANGED")
        if not complete:
            reasons.append("DEPENDENCY_COVERAGE_UNKNOWN")
        if not usable:
            reasons.append("EVIDENCE_NOT_USABLE")
        missing, changed, unknown, held = [], [], [], []
        for dep, revision in sorted(deps.items()):
            if dep not in nodes:
                missing.append(dep)
                continue
            observed = nodes[dep][1]
            if observed is None:
                unknown.append(dep)
            elif observed != revision:
                changed.append(dep)
            if results[dep]["status"] == "HOLD":
                held.append(dep)
        blocked = bool(reasons or missing or changed or unknown or held)
        results[key] = {"id": key, "status": "HOLD" if blocked else "GRAPH_CONSISTENT",
                        "reasons": reasons, "missing_dependencies": missing,
                        "changed_dependencies": changed, "unknown_dependencies": unknown,
                        "held_dependencies": held}
        for successor in successors[key]:
            indegree[successor] -= 1
            if indegree[successor] == 0:
                ready.append(successor)
    require(len(results) == len(nodes), "CYCLIC_DEPENDENCIES")
    ordered = [results[key] for key in sorted(results)]
    return {"operation": "dependency_status", "evidence": "DEPENDENCY_GRAPH_ONLY",
            "status": "HOLD" if any(r["status"] == "HOLD" for r in ordered)
                      else "GRAPH_CONSISTENT",
            "nodes": ordered}


PREFERENCE_VALUES = {
    "report-detail": ("concise", "standard", "detailed"),
    "report-format": ("narrative", "table", "workpaper"),
    "review-order": ("process-order", "exception-first", "evidence-first"),
    "review-cadence": ("task-based", "weekly", "monthly", "quarterly"),
}


def preference_preflight(data):
    """Compare supplied consent and observed state; never authorize or save."""
    shape(data, ("operation", "observed", "request", "approved", "now"))

    def binding(value):
        shape(value, ("principal", "tenant", "namespace", "scope"))
        for key in ("principal", "tenant", "namespace"):
            identifier(value[key])
        require(value["scope"] in ("user-local", "organization-local"), "INVALID_SCOPE")

    def generation(value):
        identifier(value)
        require(value.upper() != "ABSENT", "REUSABLE_ABSENCE_GENERATION")

    def package(version, tree):
        require(type(version) is str and re.fullmatch(r"[0-9]{1,6}\.[0-9]{1,6}\.[0-9]{1,6}", version)
                is not None, "INVALID_VERSION")
        require(type(tree) is str and re.fullmatch(r"[a-f0-9]{40}", tree)
                is not None and tree != "0" * 40, "INVALID_TREE")

    def timestamp(value):
        require(type(value) is int and 0 <= value <= 253402300799, "INVALID_TIME")

    def proposal(value):
        shape(value, ("binding", "expected_generation", "target_version",
                      "target_tree", "action", "preferences", "expires_at"))
        binding(value["binding"])
        generation(value["expected_generation"])
        package(value["target_version"], value["target_tree"])
        timestamp(value["expires_at"])
        action, prefs = value["action"], value["preferences"]
        require(action in ("set", "migrate", "revoke"), "INVALID_ACTION")
        if action == "revoke":
            require(prefs is None, "REVOCATION_HAS_VALUES")
        else:
            require(type(prefs) is dict and set(prefs) <= set(PREFERENCE_VALUES),
                    "INVALID_PREFERENCES")
            for key, item in prefs.items():
                require(type(item) is str and item in PREFERENCE_VALUES[key],
                        "INVALID_PREFERENCE_VALUE")

    timestamp(data["now"])
    request, approved, observed = data["request"], data["approved"], data["observed"]
    proposal(request)
    if approved is not None:
        proposal(approved)
    reasons = []
    if approved is None:
        reasons.append("CONSENT_NOT_ESTABLISHED")
    elif request != approved:
        reasons.append("CONSENT_PAYLOAD_MISMATCH")
    if data["now"] >= request["expires_at"]:
        reasons.append("CONSENT_EXPIRED")
    if observed is None:
        reasons.append("PRIVATE_STATE_NOT_ESTABLISHED")
    else:
        shape(observed, ("binding", "generation", "installed_version",
                         "installed_tree", "state", "overlay_version", "overlay_tree"))
        binding(observed["binding"])
        generation(observed["generation"])
        package(observed["installed_version"], observed["installed_tree"])
        state = observed["state"]
        require(state in ("ABSENT", "PRESENT", "INVALID"), "INVALID_OVERLAY_STATE")
        if state == "PRESENT":
            package(observed["overlay_version"], observed["overlay_tree"])
        else:
            require(observed["overlay_version"] is None and observed["overlay_tree"] is None,
                    "UNVERIFIED_OVERLAY_IDENTITY")
        if request["binding"] != observed["binding"]:
            reasons.append("SCOPE_MISMATCH")
        if request["expected_generation"] != observed["generation"]:
            reasons.append("STALE_GENERATION")
        target = (request["target_version"], request["target_tree"])
        installed = (observed["installed_version"], observed["installed_tree"])
        prior = (observed["overlay_version"], observed["overlay_tree"])
        if target != installed:
            reasons.append("TARGET_PACKAGE_CHANGED")
        if request["action"] == "set" and (state == "INVALID" or
                                             (state == "PRESENT" and prior != installed)):
            reasons.append("RECONCILIATION_REQUIRED")
        if request["action"] == "migrate" and (state != "PRESENT" or prior == installed):
            reasons.append("MIGRATION_SOURCE_NOT_ESTABLISHED")
    return {"operation": "preference_preflight", "evidence": "CONSENT_COMPARISON_ONLY",
            "status": "HOLD" if reasons else "PREFLIGHT_CONSISTENT",
            "reasons": reasons}


def evaluate(data):
    require(type(data) is dict, "INVALID_OBJECT")
    if data.get("operation") == "preference_preflight":
        return preference_preflight(data)
    if data.get("operation") == "dependency_status":
        return dependency_status(data)
    op, currency, scale = (data.get(k) for k in ("operation", "currency", "scale"))
    require(type(currency) is str and re.fullmatch(r"[A-Z]{3}", currency) is not None,
            "INVALID_CURRENCY")
    require(type(scale) is int and 0 <= scale <= 4, "INVALID_SCALE")
    basis = data.get("precision_basis", "iso_minor_unit")
    require(basis in ("iso_minor_unit", "caller_declared_book"), "INVALID_PRECISION_BASIS")
    iso_scale = ISO_MINOR_UNITS.get(currency)
    require(currency not in ("XTS", "XXX"), "NON_MONETARY_CURRENCY_CODE")
    if basis == "iso_minor_unit":
        require(iso_scale is not None and scale == iso_scale, "CURRENCY_PRECISION_MISMATCH")
    base = ("operation", "currency", "scale")
    if "precision_basis" in data:
        base += ("precision_basis",)

    def amount(value, nonnegative=False):
        require(type(value) is str and re.fullmatch(r"-?\d{1,13}(?:\.\d{1,4})?", value) is not None,
                "INVALID_DECIMAL")
        n = D(value)
        require(abs(n) <= MAX_AMOUNT and n.as_tuple().exponent >= -scale,
                "AMOUNT_OR_PRECISION_LIMIT")
        require(not nonnegative or n >= 0, "NEGATIVE_AMOUNT")
        return n

    def fmt(n):
        return format(n if n != 0 else D(0), f".{scale}f")

    def total(values):
        return sum((amount(v) for v in rows(values)), D(0))

    out = {"operation": op, "currency": currency, "scale": scale,
           "precision_basis": basis, "iso_minor_unit": iso_scale,
           "iso_minor_unit_snapshot": ISO_MINOR_UNIT_SNAPSHOT,
           "evidence": "ARITHMETIC_ONLY"}
    if op == "journal":
        shape(data, base + ("lines",))
        groups, seen, duplicates = {}, set(), {}
        for row in rows(data["lines"], True):
            shape(row, ("journal_id", "account", "debit", "credit"))
            jid = identifier(row["journal_id"])
            account = identifier(row["account"])
            debit, credit = amount(row["debit"], True), amount(row["credit"], True)
            require((debit > 0) != (credit > 0), "INVALID_JOURNAL_SIDE")
            key = (jid, account, debit, credit)
            # Decimal equality detects equivalent representations such as 1 and 1.00.
            # Repeated tuples are candidates for review, not proof of double posting.
            if key in seen:
                duplicates[jid] = duplicates.get(jid, 0) + 1
            seen.add(key)
            a, b = groups.get(jid, (D(0), D(0)))
            groups[jid] = (a + debit, b + credit)
        out["journals"] = [{"id": k, "debit": fmt(a), "credit": fmt(b),
                            "difference": fmt(a-b)} for k,(a,b) in sorted(groups.items())]
        out["status"] = "ARITHMETIC_TIED" if all(a == b for a,b in groups.values()) else "NOT_RECONCILED"
        if duplicates:
            out["duplicate_line_candidates"] = [
                {"journal_id": jid, "repeated_rows": count}
                for jid, count in sorted(duplicates.items())]
            # Preserve all amounts and any independent imbalance. Do not delete,
            # net away, or silently accept legitimate-looking repeated lines.
            if out["status"] == "ARITHMETIC_TIED":
                out["status"] = "HOLD"
    elif op == "reconciliation":
        shape(data, base + ("statement_open", "statement_close", "statement_activity",
                           "book_open", "book_close", "book_activity",
                           "statement_adjustments", "book_adjustments"))
        sc, bc = amount(data["statement_close"]), amount(data["book_close"])
        sd = amount(data["statement_open"]) + total(data["statement_activity"]) - sc
        bd = amount(data["book_open"]) + total(data["book_activity"]) - bc
        sa = sc + total(data["statement_adjustments"])
        ba = bc + total(data["book_adjustments"])
        out.update(statement_rollforward_difference=fmt(sd), book_rollforward_difference=fmt(bd),
                   adjusted_statement=fmt(sa), adjusted_book=fmt(ba), adjusted_difference=fmt(sa-ba))
        out["status"] = "ARITHMETIC_TIED" if sd == bd == sa-ba == 0 else "NOT_RECONCILED"
    elif op == "aging":
        shape(data, base + ("as_of", "items"))
        cutoff = date(data["as_of"])
        buckets = {k:D(0) for k in ("CURRENT","1_30","31_60","61_90","OVER_90","UNKNOWN_DUE")}
        seen = set()
        allocations = []
        for row in rows(data["items"], True):
            shape(row, ("id","due_date","open_amount"))
            key = identifier(row["id"])
            require(key not in seen, "DUPLICATE_ITEM")
            seen.add(key)
            n = amount(row["open_amount"], True)
            days = None if row["due_date"] is None else (cutoff-date(row["due_date"])).days
            bucket = ("UNKNOWN_DUE" if days is None else "CURRENT" if days <= 0
                      else "1_30" if days <= 30 else "31_60" if days <= 60
                      else "61_90" if days <= 90 else "OVER_90")
            buckets[bucket] += n
            allocations.append({"id":key,"bucket":bucket,"days_overdue":days,"amount":fmt(n)})
        out.update(status="COMPUTED", items=allocations,
                   buckets={k:fmt(v) for k,v in buckets.items()},
                   total=fmt(sum(buckets.values(),D(0))))
    elif op == "cash_forecast":
        shape(data, base + ("opening","periods"))
        opening = amount(data["opening"])
        seen = set()
        periods = []
        for row in rows(data["periods"], True):
            shape(row, ("id","inflow","outflow"))
            key = identifier(row["id"])
            require(key not in seen, "DUPLICATE_PERIOD")
            seen.add(key)
            inflow, outflow = amount(row["inflow"], True), amount(row["outflow"], True)
            closing = opening + inflow - outflow
            periods.append({"id":key,"opening":fmt(opening),"inflow":fmt(inflow),
                            "outflow":fmt(outflow),"closing":fmt(closing),
                            "shortfall":fmt(max(-closing,D(0)))})
            opening = closing
        out.update(status="COMPUTED", periods=periods)
    elif op == "payment_allocation":
        shape(data, base + ("documents", "payments", "allocations"))
        docs, payments = {}, {}
        for key, dest in (("documents", docs), ("payments", payments)):
            for row in rows(data[key], True):
                shape(row, ("id", "party", "amount"))
                ident, party = identifier(row["id"]), identifier(row["party"])
                require(ident not in dest, "DUPLICATE_ID")
                n = amount(row["amount"], True)
                require(n > 0, "ZERO_AMOUNT")
                dest[ident] = (party, n, D(0))
        seen = set()
        for row in rows(data["allocations"]):
            shape(row, ("id", "document", "payment", "amount"))
            key, doc, pay = (identifier(row[k]) for k in ("id", "document", "payment"))
            require(key not in seen and doc in docs and pay in payments,
                    "INVALID_ALLOCATION_REFERENCE")
            seen.add(key)
            dparty, face, used = docs[doc]
            pparty, received, applied = payments[pay]
            n = amount(row["amount"], True)
            require(dparty == pparty and n > 0, "INVALID_ALLOCATION_PARTY_OR_AMOUNT")
            require(used + n <= face and applied + n <= received, "OVERALLOCATION")
            docs[doc] = (dparty, face, used + n)
            payments[pay] = (pparty, received, applied + n)
        out.update(status="COMPUTED",
                   documents=[{"id":k, "amount":fmt(n), "applied":fmt(a),
                               "open":fmt(n-a)} for k,(_,n,a) in sorted(docs.items())],
                   payments=[{"id":k, "amount":fmt(n), "applied":fmt(a),
                              "unapplied":fmt(n-a)} for k,(_,n,a) in sorted(payments.items())],
                   total_allocated=fmt(sum((a for _,_,a in docs.values()),D(0))),
                   total_open=fmt(sum((n-a for _,n,a in docs.values()),D(0))),
                   total_unapplied=fmt(sum((n-a for _,n,a in payments.values()),D(0))))
    elif op == "balance_rollforward":
        shape(data, base + ("accounts",))
        seen, results = set(), []
        tied = True
        for row in rows(data["accounts"], True):
            shape(row, ("id","opening","increases","decreases","reported_closing"))
            key = identifier(row["id"])
            require(key not in seen, "DUPLICATE_ACCOUNT")
            seen.add(key)
            opening, reported = amount(row["opening"]), amount(row["reported_closing"])
            inc = sum((amount(v, True) for v in rows(row["increases"])),D(0))
            dec = sum((amount(v, True) for v in rows(row["decreases"])),D(0))
            closing = opening + inc - dec
            diff = closing - reported
            tied = tied and diff == 0
            results.append({"id":key,"opening":fmt(opening),"increases":fmt(inc),
                            "decreases":fmt(dec),"computed_closing":fmt(closing),
                            "reported_closing":fmt(reported),"difference":fmt(diff)})
        out.update(status="ARITHMETIC_TIED" if tied else "NOT_RECONCILED",
                   accounts=results)
    elif op == "cost_allocation":
        shape(data, base + ("pool", "weights", "rounding_policy"))
        require(data["rounding_policy"] == "largest_remainder_id_order", "UNSUPPORTED_ROUNDING")
        pool = amount(data["pool"], True)
        units = int(pool.scaleb(scale))
        weights = {}
        for row in rows(data["weights"], True):
            shape(row, ("id", "weight"))
            key, weight = identifier(row["id"]), row["weight"]
            require(key not in weights, "DUPLICATE_WEIGHT")
            require(type(weight) is int and 0 <= weight <= 10**12, "INVALID_WEIGHT")
            weights[key] = weight
        denominator = sum(weights.values())
        require(denominator > 0, "ZERO_WEIGHT_TOTAL")
        shares = {k: divmod(units * w, denominator) for k,w in weights.items()}
        assigned = {k:q for k,(q,_) in shares.items()}
        remaining = units - sum(assigned.values())
        order = sorted(weights, key=lambda k: (-shares[k][1], k))
        for key in order[:remaining]:
            assigned[key] += 1
        require(sum(assigned.values()) == units, "ALLOCATION_TOTAL_MISMATCH")
        out.update(status="COMPUTED", pool=fmt(pool), weight_total=denominator,
                   rounding_policy=data["rounding_policy"],
                   allocations=[{"id":k,"weight":weights[k],
                                 "amount":fmt(D(assigned[k]).scaleb(-scale))}
                                for k in sorted(weights)])
    elif op == "straight_line_book":
        shape(data, base + ("cost","residual","periods","rounding_policy"))
        require(data["rounding_policy"] == "cumulative_floor", "UNSUPPORTED_ROUNDING")
        cost, residual = amount(data["cost"], True), amount(data["residual"], True)
        n = data["periods"]
        require(type(n) is int and 1 <= n <= MAX_ROWS, "INVALID_PERIOD_COUNT")
        require(residual <= cost, "RESIDUAL_EXCEEDS_COST")
        units = int((cost-residual).scaleb(scale))
        periods, prior = [], 0
        for i in range(1,n+1):
            cumulative = units*i//n
            charge = D(cumulative-prior).scaleb(-scale)
            accumulated = D(cumulative).scaleb(-scale)
            periods.append({"period":i,"charge":fmt(charge),
                            "accumulated":fmt(accumulated),
                            "closing_carrying_amount":fmt(cost-accumulated)})
            prior = cumulative
        out.update(status="COMPUTED", cost=fmt(cost), residual=fmt(residual),
                   rounding_policy=data["rounding_policy"], periods=periods)
    elif op == "budget_variance":
        shape(data, base + ("items", "percent_policy"))
        require(data["percent_policy"] == "absolute_budget_half_even_2", "UNSUPPORTED_PERCENT_POLICY")
        seen, result = set(), []
        for row in rows(data["items"], True):
            shape(row, ("id","actual","budget"))
            key = identifier(row["id"])
            require(key not in seen, "DUPLICATE_ITEM")
            seen.add(key)
            actual, budget = amount(row["actual"]), amount(row["budget"])
            delta = actual-budget
            # Integer hundredths of a percent: exact ratio, no float.
            percent = None
            if budget != 0:
                numerator = abs(int(delta.scaleb(scale))) * 10000
                denominator = abs(int(budget.scaleb(scale)))
                q, remainder = divmod(numerator, denominator)
                if remainder*2 > denominator or (remainder*2 == denominator and q%2):
                    q += 1
                percent = format(D(-q if delta < 0 else q).scaleb(-2), ".2f")
            result.append({"id":key,"actual":fmt(actual),"budget":fmt(budget),
                           "variance":fmt(delta),"percent":percent,
                           "percent_status":"NOT_APPLICABLE" if budget == 0 else "COMPUTED"})
        out.update(status="COMPUTED", percent_policy=data["percent_policy"], items=result)
    elif op == "statement_ties":
        shape(data, base + ("opening","closing","income","expenses","reported_profit",
                           "other_equity_movements","cash_flows","cash_statement_open",
                           "cash_statement_close"))
        for key in ("opening","closing"):
            shape(data[key], ("assets","liabilities","equity","cash"))
        opening = {k:amount(v) for k,v in data["opening"].items()}
        closing = {k:amount(v) for k,v in data["closing"].items()}
        shape(data["cash_flows"], ("operating","investing","financing","other"))
        cash_change = sum((total(v) for v in data["cash_flows"].values()),D(0))
        profit = total(data["income"])-total(data["expenses"])
        reported = amount(data["reported_profit"])
        cf_open = amount(data["cash_statement_open"])
        cf_close = amount(data["cash_statement_close"])
        checks = {
            "opening_balance_sheet":opening["assets"]-opening["liabilities"]-opening["equity"],
            "closing_balance_sheet":closing["assets"]-closing["liabilities"]-closing["equity"],
            "income_statement":profit-reported,
            "equity_bridge":opening["equity"]+profit+total(data["other_equity_movements"])-closing["equity"],
            "opening_cash_cross_statement":cf_open-opening["cash"],
            "closing_cash_cross_statement":cf_close-closing["cash"],
            "cash_rollforward":cf_open+cash_change-cf_close,
        }
        out.update(status="ARITHMETIC_TIED" if all(v == 0 for v in checks.values()) else "NOT_RECONCILED",
                   computed_profit=fmt(profit), cash_change=fmt(cash_change),
                   differences={k:fmt(v) for k,v in checks.items()})
    elif op == "intercompany_ties":
        shape(data, base + ("balances",))
        groups = {}
        for row in rows(data["balances"], True):
            shape(row, ("claim", "entity", "counterparty", "side", "amount"))
            claim, entity, counterparty = (identifier(row[k]) for k in
                                          ("claim", "entity", "counterparty"))
            side = row["side"]
            require(entity != counterparty and side in ("receivable", "payable"),
                    "INVALID_RECIPROCAL_SIDE")
            n = amount(row["amount"], True)
            key = (entity, counterparty, claim) if side == "receivable" else (
                counterparty, entity, claim)
            group = groups.setdefault(key, {})
            require(side not in group, "DUPLICATE_RECIPROCAL_SIDE")
            group[side] = n
        results, tied = [], True
        for (creditor, debtor, claim), sides in sorted(groups.items()):
            receivable, payable = sides.get("receivable"), sides.get("payable")
            difference = None if receivable is None or payable is None else receivable-payable
            status = ("MISSING_SIDE" if difference is None else
                      "ARITHMETIC_TIED" if difference == 0 else "NOT_RECONCILED")
            tied = tied and status == "ARITHMETIC_TIED"
            results.append({"creditor": creditor, "debtor": debtor, "claim": claim,
                            "receivable": None if receivable is None else fmt(receivable),
                            "payable": None if payable is None else fmt(payable),
                            "difference": None if difference is None else fmt(difference),
                            "status": status})
        out.update(status="ARITHMETIC_TIED" if tied else "NOT_RECONCILED",
                   claims=results)
    elif op == "discounted_cash_flows":
        shape(data, base + ("initial", "flows", "rate_bps", "rounding_policy"))
        rate = data["rate_bps"]
        require(type(rate) is int and -9000 <= rate <= 100000, "INVALID_RATE")
        require(data["rounding_policy"] == "total_half_even", "UNSUPPORTED_ROUNDING")
        flows = rows(data["flows"], True)
        require(len(flows) <= 120, "INVALID_PERIOD_COUNT")
        initial = amount(data["initial"])
        require(initial <= 0, "POSITIVE_INITIAL_FLOW")
        initial_units = int(initial.scaleb(scale))
        factor = Fraction(10000, 10000 + rate)
        discounted = Fraction(initial_units)
        undiscounted = initial_units
        for period, value in enumerate(flows, 1):
            units = int(amount(value).scaleb(scale))
            discounted += units * factor ** period
            undiscounted += units
        # Round the exact rational total once, never each individual flow.
        q, r = divmod(abs(discounted.numerator), discounted.denominator)
        if 2 * r > discounted.denominator or (2 * r == discounted.denominator and q % 2):
            q += 1
        units = -q if discounted < 0 else q
        require(abs(units) <= int(MAX_AMOUNT.scaleb(scale)), "NPV_RESULT_LIMIT")
        out.update(status="COMPUTED", rate_bps=rate, periods=len(flows),
                   rounding_policy=data["rounding_policy"],
                   npv=fmt(D(units).scaleb(-scale)),
                   undiscounted_total=fmt(D(undiscounted).scaleb(-scale)))
    elif op == "population_ties":
        shape(data, base + ("source", "target"))
        populations = {}
        for side in ("source", "target"):
            entries = {}
            for row in rows(data[side]):
                shape(row, ("id", "amount"))
                key = identifier(row["id"])
                require(key not in entries, "DUPLICATE_POPULATION_ID")
                entries[key] = amount(row["amount"])
            populations[side] = entries
        source, target = populations["source"], populations["target"]
        require(source or target, "EMPTY_POPULATIONS")
        result, tied = [], True
        for key in sorted(source.keys() | target.keys()):
            a, b = source.get(key), target.get(key)
            difference = None if a is None or b is None else a-b
            status = ("MISSING_SOURCE" if a is None else "MISSING_TARGET" if b is None else
                      "ARITHMETIC_TIED" if difference == 0 else "NOT_RECONCILED")
            tied = tied and status == "ARITHMETIC_TIED"
            result.append({"id": key, "source": None if a is None else fmt(a),
                           "target": None if b is None else fmt(b),
                           "difference": None if difference is None else fmt(difference),
                           "status": status})
        out.update(status="ARITHMETIC_TIED" if tied else "NOT_RECONCILED",
                   source_count=len(source), target_count=len(target),
                   source_total=fmt(sum(source.values(), D(0))),
                   target_total=fmt(sum(target.values(), D(0))), items=result)
    elif op == "periodic_fifo":
        shape(data, base + ("layers","issued_quantity","reported_quantity","reported_value"))
        def quantity(value):
            require(type(value) is int and 0 <= value <= 10**9, "INVALID_QUANTITY")
            return value
        issued = quantity(data["issued_quantity"])
        reported_qty = quantity(data["reported_quantity"])
        reported_value = amount(data["reported_value"], True)
        remaining, seen, prior_date = issued, set(), None
        available_qty, available_value, cost_issued = 0, D(0), D(0)
        closing_layers = []
        for row in rows(data["layers"], True):
            shape(row, ("id","date","quantity","unit_cost"))
            key, day = identifier(row["id"]), date(row["date"])
            require(key not in seen and (prior_date is None or day >= prior_date),
                    "DUPLICATE_OR_UNORDERED_LAYER")
            seen.add(key)
            prior_date = day
            qty, cost = quantity(row["quantity"]), amount(row["unit_cost"], True)
            require(qty > 0, "EMPTY_LAYER")
            available_qty += qty
            available_value += qty*cost
            take = min(remaining, qty)
            remaining -= take
            cost_issued += take*cost
            if qty > take:
                closing_layers.append({"id":key,"quantity":qty-take,"unit_cost":fmt(cost),
                                       "value":fmt((qty-take)*cost)})
        require(remaining == 0, "ISSUES_EXCEED_AVAILABLE")
        close_qty, close_value = available_qty-issued, available_value-cost_issued
        qty_diff, value_diff = close_qty-reported_qty, close_value-reported_value
        out.update(status="ARITHMETIC_TIED" if qty_diff == 0 and value_diff == 0 else "NOT_RECONCILED",
                   available_quantity=available_qty,available_value=fmt(available_value),
                   cost_issued=fmt(cost_issued),closing_quantity=close_qty,
                   closing_value=fmt(close_value),quantity_difference=qty_diff,
                   value_difference=fmt(value_diff),closing_layers=closing_layers)
    else:
        raise ValueError("UNSUPPORTED_OPERATION")
    return out


def main():
    try:
        raw = sys.stdin.buffer.read(MAX_BYTES + 1)
        require(len(raw) <= MAX_BYTES, "INPUT_TOO_LARGE")
        data = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_object,
                          parse_constant=lambda _: (_ for _ in ()).throw(ValueError("INVALID_CONSTANT")))
        with decimal.localcontext() as ctx:
            ctx.prec = 40
            result = evaluate(data)
        print(json.dumps(result, sort_keys=True))
        return 2 if result["status"] in ("NOT_RECONCILED", "HOLD") else 0
    except (ValueError, TypeError, UnicodeError, RecursionError, decimal.DecimalException):
        # No input text or identifiers in errors.
        print('{"status":"INVALID_INPUT","evidence":"NOT_COMPUTED"}')
        return 2


if __name__ == "__main__":
    sys.exit(main())
