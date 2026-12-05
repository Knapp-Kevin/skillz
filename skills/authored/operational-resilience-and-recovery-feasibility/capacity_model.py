#!/usr/bin/env python3
"""Bounded conditional fluid-work arithmetic; no operational or safety verdict."""
import json
import re
import sys
from fractions import Fraction

MAX_BYTES = 65536
DECIMAL = re.compile(r"(?:0|[1-9][0-9]{0,8})(?:\.[0-9]{1,6})?\Z")
UNIT = re.compile(r"[A-Za-z][A-Za-z0-9 _-]{0,39}\Z")


def object_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate field")
        result[key] = value
    return result


def fields(value, expected):
    if type(value) is not dict or set(value) != set(expected):
        raise ValueError("unexpected or missing fields")


def number(value):
    if type(value) is not str or not DECIMAL.fullmatch(value):
        raise ValueError("expected bounded nonnegative decimal string")
    return Fraction(value)


def model(data):
    fields(data, ("work_unit", "initial_backlog", "intervals"))
    if type(data["work_unit"]) is not str or not UNIT.fullmatch(data["work_unit"]):
        raise ValueError("invalid work unit")
    intervals = data["intervals"]
    if type(intervals) is not list or not 1 <= len(intervals) <= 128:
        raise ValueError("expected 1 to 128 intervals")
    backlog = number(data["initial_backlog"])
    results = []
    for i, row in enumerate(intervals, 1):
        fields(row, ("hours", "arrival_rate", "capacity_rate", "minimum_rate"))
        hours, demand, capacity, minimum = (
            number(row[key]) for key in ("hours", "arrival_rate", "capacity_rate", "minimum_rate"))
        if hours == 0:
            raise ValueError("duration must be positive")
        arrivals = hours * demand
        served = min(backlog + arrivals, hours * capacity)
        end = backlog + arrivals - served
        results.append({"interval": i, "hours": str(hours),
                        "initial_backlog": str(backlog), "arrivals": str(arrivals),
                        "modeled_completed": str(served), "final_backlog": str(end),
                        "potential_capacity_rate": str(capacity),
                        "modeled_average_delivery_rate": str(served / hours),
                        "minimum_rate": str(minimum),
                        "capacity_meets_minimum": capacity >= minimum,
                        "modeled_delivery_meets_minimum": served / hours >= minimum,
                        "delivery_limit": ("MINIMUM_MET" if served / hours >= minimum else
                                           "DEMAND_AND_CAPACITY_LIMITED" if capacity < minimum and (backlog + arrivals) / hours < minimum else
                                           "CAPACITY_LIMITED" if capacity < minimum else "DEMAND_LIMITED")})
        backlog = end
    return {"status": "CONDITIONAL_ESTIMATE_ONLY", "work_unit": "generic_work_unit",
            "rate_time_unit": "hour", "comparator_semantics": "interval_average_only",
            "observed_behavior": False,
            "safety_or_recovery_verdict": False, "intervals": results}


def main():
    try:
        raw = sys.stdin.buffer.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES:
            raise ValueError("input too large")
        data = json.loads(raw.decode("utf-8"), object_pairs_hook=object_pairs)
        print(json.dumps(model(data), sort_keys=True))
        return 0
    except (ValueError, UnicodeError, RecursionError) as exc:
        # Do not echo potentially sensitive input.
        print("CAPACITY_MODEL_HOLD: invalid or unsupported input", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
