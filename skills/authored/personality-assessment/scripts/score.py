#!/usr/bin/env python3
"""Optional local, deterministic scoring. No writes, network, or inference."""
import json
import sys
from pathlib import Path

BANK = Path(__file__).resolve().parents[1] / "references" / "instruments.json"

def unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate key")
        result[key] = value
    return result

def load_bank():
    data = json.loads(BANK.read_text(encoding="utf-8"), object_pairs_hook=unique_pairs)
    if data["schema_version"] != 1:
        raise ValueError("unsupported bank")
    measures = {}
    for measure in data["instruments"]:
        mid = measure["id"]
        if mid in measures:
            raise ValueError("duplicate instrument")
        items = measure["items"]
        if [item["id"] for item in items] != [str(i) for i in range(1, len(items)+1)]:
            raise ValueError("invalid item identifiers")
        if any(type(i["key"]) is not int or i["key"] not in (-1, 1) or
               i["domain"] not in measure["domains"] for i in items):
            raise ValueError("invalid key")
        expected = {"mini-ipip-20": (20, 4, set("EACNI")),
                    "lexical-bfm-50": (50, 10, set("EACSI"))}.get(mid)
        if not expected or len(items) != expected[0] or set(measure["domains"]) != expected[2]:
            raise ValueError("unexpected instrument schema")
        for domain in measure["domains"]:
            if sum(i["domain"] == domain for i in items) != expected[1]:
                raise ValueError("unexpected domain size")
        measures[mid] = measure
    if set(measures) != {"mini-ipip-20", "lexical-bfm-50"}:
        raise ValueError("missing instrument")
    return measures

def score(payload, measures=None):
    if not isinstance(payload, dict) or set(payload) != {"instrument", "responses"}:
        raise ValueError("expected instrument and responses only")
    measures = load_bank() if measures is None else measures
    mid, responses = payload["instrument"], payload["responses"]
    if not isinstance(mid, str) or mid not in measures or not isinstance(responses, dict):
        raise ValueError("unknown instrument or invalid responses")
    measure = measures[mid]
    items = measure["items"]
    known = {i["id"] for i in items}
    if set(responses) - known:
        raise ValueError("unknown item")
    if any(v is not None and (type(v) is not int or not 1 <= v <= 5) for v in responses.values()):
        raise ValueError("rating must be integer 1-5 or null")
    result = {}
    for domain, name in measure["domains"].items():
        selected = [i for i in items if i["domain"] == domain]
        missing = [i["id"] for i in selected if responses.get(i["id"]) is None]
        n = len(selected)
        row = {"name": name, "answered": n-len(missing), "required": n,
               "possible_min": n, "possible_max": 5*n, "missing": missing,
               "status": "NOT_SCORED" if missing else "SCORED", "total": None, "mean": None}
        if not missing:
            total = sum(responses[i["id"]] if i["key"] == 1 else 6-responses[i["id"]] for i in selected)
            row.update(total=total, mean=total/n)
        result[domain] = row
    return {"instrument": mid, "bank_schema_version": 1,
            "answered": sum(v is not None for v in responses.values()), "required": len(items),
            "domains": result, "norms": "NOT_APPLIED"}

def self_test():
    measures = load_bank()
    for mid, measure in measures.items():
        for mode in ("max", "min", "neutral"):
            ratings = {i["id"]: 3 if mode == "neutral" else
                       (5 if (i["key"] == 1) == (mode == "max") else 1) for i in measure["items"]}
            report = score({"instrument": mid, "responses": ratings}, measures)
            assert all(row["mean"] == {"max": 5, "min": 1, "neutral": 3}[mode] for row in report["domains"].values())
        ratings = {i["id"]: 3 for i in measure["items"]}
        del ratings["1"]
        result = score({"instrument": mid, "responses": ratings}, measures)
        assert result["domains"]["E"]["status"] == "NOT_SCORED"
        assert result["domains"]["E"]["total"] is None
        assert sum(r["status"] == "SCORED" for r in result["domains"].values()) == 4
        for invalid in (True, False, 0, 6, 3.0, "3", []):
            try:
                score({"instrument": mid, "responses": {"1": invalid}}, measures)
            except ValueError:
                pass
            else:
                raise AssertionError("invalid rating accepted")
        try:
            score({"instrument": mid, "responses": {"999": 3}}, measures)
        except ValueError:
            pass
        else:
            raise AssertionError("unknown item accepted")
    try:
        json.loads('{"1":1,"1":2}', object_pairs_hook=unique_pairs)
    except ValueError:
        pass
    else:
        raise AssertionError("duplicate accepted")
    print("PASS: synthetic endpoint, neutral, missingness, invalid input and duplicate-key checks")

def main():
    if sys.argv[1:] == ["--self-test"]:
        self_test()
        return 0
    if sys.argv[1:]:
        return 2
    try:
        raw = sys.stdin.read(65537)
        if len(raw) > 65536:
            raise ValueError("input too long")
        payload = json.loads(raw, object_pairs_hook=unique_pairs)
        print(json.dumps(score(payload), ensure_ascii=False, indent=2))
        return 0
    except (ValueError, TypeError, KeyError, OSError) as exc:
        print("Scoring rejected: " + str(exc), file=sys.stderr)
        return 2

if __name__ == "__main__":
    sys.exit(main())
