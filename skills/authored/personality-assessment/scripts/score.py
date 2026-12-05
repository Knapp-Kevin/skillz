#!/usr/bin/env python3
"""Optional local deterministic scoring. No writes, network, or inference."""
import hashlib
import json
import sys
from pathlib import Path

BANK = Path(__file__).resolve().parents[1] / "references" / "instruments.json"
EXPECTED = {
    "mini-ipip-20": (20, 5, {d: 4 for d in "EACNI"}),
    "lexical-bfm-50": (50, 5, {d: 10 for d in "EACSI"}),
    "mini-ipip6-24": (24, 7, {d: 4 for d in "EACNOH"}),
    "ipip-neo-facets-116": (116, 5, {
        f"{d}{i}": 4 for d in "NEOAC" for i in range(1, 6 if d == "O" else 7)
    }),
    "ipip-via-core-18": (18, 5, {d: 6 for d in "PDM"}),
}
AGGREGATES = {d: [f"{d}{i}" for i in range(1, 7)] for d in "NEAC"}

def unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate key")
        result[key] = value
    return result

def load_bank():
    raw = BANK.read_bytes()
    # Exact bundled Git source identity, not a signature or trust attestation.
    fingerprint = hashlib.sha1(b"blob " + str(len(raw)).encode("ascii") + b"\0" + raw,
                               usedforsecurity=False).hexdigest()
    if fingerprint != "e74bb6284ed1c7d68e9425dd9e0ce42c5a67badd":
        raise ValueError("instrument bank source identity mismatch")
    data = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_pairs)
    if type(data.get("schema_version")) is not int or data["schema_version"] != 2:
        raise ValueError("unsupported bank")
    measures = {}
    for measure in data["instruments"]:
        mid = measure["id"]
        if mid in measures or mid not in EXPECTED:
            raise ValueError("duplicate or unknown instrument")
        expected_count, scale, counts = EXPECTED[mid]
        items, domains = measure["items"], measure["domains"]
        if (len(items) != expected_count or len(measure["anchors"]) != scale
                or set(domains) != set(counts)):
            raise ValueError("unexpected instrument schema")
        if [item["id"] for item in items] != [str(i) for i in range(1, len(items)+1)]:
            raise ValueError("invalid item identifiers")
        if any(type(i["key"]) is not int or i["key"] not in (-1, 1)
               or i["domain"] not in domains or not isinstance(i["text"], str)
               or not i["text"].strip() for i in items):
            raise ValueError("invalid key or item")
        if any(sum(i["domain"] == d for i in items) != n for d, n in counts.items()):
            raise ValueError("unexpected scale size")
        if mid == "ipip-neo-facets-116":
            if (measure.get("aggregates") != AGGREGATES
                    or set(measure.get("omitted_scales", {})) != {"O6"}
                    or set(measure.get("unavailable_aggregates", {})) != {"O"}):
                raise ValueError("invalid facet boundary")
        elif any(k in measure for k in ("aggregates", "omitted_scales", "unavailable_aggregates")):
            raise ValueError("unexpected aggregate boundary")
        measures[mid] = measure
    if set(measures) != set(EXPECTED):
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
    maximum = EXPECTED[mid][1]
    known = {i["id"] for i in items}
    if set(responses) - known:
        raise ValueError("unknown item")
    if any(v is not None and (type(v) is not int or not 1 <= v <= maximum)
           for v in responses.values()):
        raise ValueError("rating must be integer within instrument bounds or null")
    result = {}
    for domain, name in measure["domains"].items():
        selected = [i for i in items if i["domain"] == domain]
        missing = [i["id"] for i in selected if responses.get(i["id"]) is None]
        n = len(selected)
        row = {"name": name, "answered": n-len(missing), "required": n,
               "possible_min": n, "possible_max": maximum*n, "missing": missing,
               "status": "NOT_SCORED" if missing else "SCORED", "total": None, "mean": None}
        if not missing:
            total = sum(responses[i["id"]] if i["key"] == 1 else
                        maximum+1-responses[i["id"]] for i in selected)
            row.update(total=total, mean=total/n)
        result[domain] = row
    aggregates = {}
    for domain, members in measure.get("aggregates", {}).items():
        n = sum(result[m]["required"] for m in members)
        missing = [m for m in members if result[m]["status"] != "SCORED"]
        total = None if missing else sum(result[m]["total"] for m in members)
        aggregates[domain] = {"members": members, "required": n,
                              "answered": sum(result[m]["answered"] for m in members),
                              "possible_min": n, "possible_max": maximum*n,
                              "missing_scales": missing,
                              "status": "NOT_SCORED" if missing else "SCORED",
                              "total": total, "mean": None if missing else total/n}
    return {"instrument": mid, "bank_schema_version": 2,
            "rating_min": 1, "rating_max": maximum,
            "answered": sum(v is not None for v in responses.values()), "required": len(items),
            "domains": result, "aggregates": aggregates,
            "omitted_scales": measure.get("omitted_scales", {}),
            "unavailable_aggregates": measure.get("unavailable_aggregates", {}),
            "norms": "NOT_APPLIED"}

def self_test():
    measures = load_bank()
    checks = 0
    def check(condition):
        nonlocal checks
        if not condition:
            raise AssertionError("synthetic scoring check failed")
        checks += 1
    def rejects(payload):
        try:
            score(payload, measures)
        except ValueError:
            check(True)
        else:
            raise AssertionError("invalid input accepted")
    for mid, measure in measures.items():
        mx = EXPECTED[mid][1]
        for mode in ("max", "min", "neutral"):
            target = {"max": mx, "min": 1, "neutral": (mx+1)//2}[mode]
            ratings = {i["id"]: target if i["key"] == 1 else mx+1-target
                       for i in measure["items"]}
            report = score({"instrument": mid, "responses": ratings}, measures)
            for row in list(report["domains"].values()) + list(report["aggregates"].values()):
                check(row["mean"] == target)
                check(row["total"] == row["required"]*target)
        ratings = {i["id"]: (mx+1)//2 for i in measure["items"]}
        missing_domain = measure["items"][0]["domain"]
        ratings["1"] = None
        result = score({"instrument": mid, "responses": ratings}, measures)
        check(result["domains"][missing_domain]["status"] == "NOT_SCORED")
        check(result["domains"][missing_domain]["total"] is None)
        check(sum(r["status"] == "SCORED" for r in result["domains"].values())
              == len(measure["domains"])-1)
        for invalid in (True, False, 0, mx+1, 3.0, "3", []):
            rejects({"instrument": mid, "responses": {"1": invalid}})
        rejects({"instrument": mid, "responses": {"999": 3}})
    six = measures["mini-ipip6-24"]
    check([int(i["id"]) for i in six["items"] if i["key"] == -1] ==
          [6,7,8,9,11,12,13,15,17,18,19,20,21,22,24])
    result = score({"instrument": "mini-ipip6-24", "responses": {
        str(i): 1 for i in (6,12,18,24)}}, measures)
    check(result["domains"]["H"]["total"] == 28)
    check(result["domains"]["H"]["mean"] == 7)
    deep = measures["ipip-neo-facets-116"]
    result = score({"instrument": deep["id"], "responses": {
        i["id"]: 5 if i["key"] == 1 else 1 for i in deep["items"]}}, measures)
    check(len(result["domains"]) == 29)
    check(set(result["aggregates"]) == set("NEAC"))
    check(result["aggregates"]["C"]["total"] == 120)
    check("O" in result["unavailable_aggregates"] and "O6" in result["omitted_scales"])
    result = score({"instrument": deep["id"], "responses": {
        i["id"]: 3 for i in deep["items"] if i["id"] != "1"}}, measures)
    check(result["aggregates"]["N"]["status"] == "NOT_SCORED")
    check(result["aggregates"]["N"]["missing_scales"] == ["N1"])
    check(result["aggregates"]["E"]["total"] == 72)
    try:
        json.loads('{"1":1,"1":2}', object_pairs_hook=unique_pairs)
    except ValueError:
        check(True)
    else:
        raise AssertionError("duplicate accepted")
    print(f"PASS: {checks} synthetic scoring assertions")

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
    except (ValueError, TypeError, KeyError, OSError, AttributeError) as exc:
        print("Scoring rejected: " + str(exc), file=sys.stderr)
        return 2

if __name__ == "__main__":
    sys.exit(main())
