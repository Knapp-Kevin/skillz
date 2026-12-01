#!/usr/bin/env python3
"""Bounded local decimal checks; no external data access or mutations."""
import datetime as dt
import decimal
import json
import re
import sys

D = decimal.Decimal
MAX_BYTES = 262144
MAX_ROWS = 2000
MAX_AMOUNT = D("1000000000000")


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


def evaluate(data):
    require(type(data) is dict, "INVALID_OBJECT")
    op, currency, scale = (data.get(k) for k in ("operation", "currency", "scale"))
    require(type(currency) is str and re.fullmatch(r"[A-Z]{3}", currency) is not None,
            "INVALID_CURRENCY")
    require(type(scale) is int and 0 <= scale <= 4, "INVALID_SCALE")
    base = ("operation", "currency", "scale")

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
           "evidence": "ARITHMETIC_ONLY"}
    if op == "journal":
        shape(data, base + ("lines",))
        groups = {}
        for row in rows(data["lines"], True):
            shape(row, ("journal_id", "account", "debit", "credit"))
            jid = identifier(row["journal_id"])
            identifier(row["account"])
            debit, credit = amount(row["debit"], True), amount(row["credit"], True)
            require((debit > 0) != (credit > 0), "INVALID_JOURNAL_SIDE")
            a, b = groups.get(jid, (D(0), D(0)))
            groups[jid] = (a + debit, b + credit)
        out["journals"] = [{"id": k, "debit": fmt(a), "credit": fmt(b),
                            "difference": fmt(a-b)} for k,(a,b) in sorted(groups.items())]
        out["status"] = "ARITHMETIC_TIED" if all(a == b for a,b in groups.values()) else "NOT_RECONCILED"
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
        return 2 if result["status"] == "NOT_RECONCILED" else 0
    except (ValueError, TypeError, UnicodeError, RecursionError, decimal.DecimalException):
        # No input text or identifiers in errors.
        print('{"status":"INVALID_INPUT","evidence":"NOT_COMPUTED"}')
        return 2


if __name__ == "__main__":
    sys.exit(main())
