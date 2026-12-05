#!/usr/bin/env python3
"""Optional local deterministic scoring. No writes, network, or inference."""
import hashlib
import json
import sys
import subprocess
from pathlib import Path

BANK = Path(__file__).resolve().parents[1] / "references" / "instruments.json"
BANK_BLOB = "482ece62ef057fcbabf79e1e2b601c1b9af326c3"
EXPECTED = {
    "mini-ipip-20": (20, 5, {d: 4 for d in "EACNI"}),
    "lexical-bfm-50": (50, 5, {d: 10 for d in "EACSI"}),
    "mini-ipip6-24": (24, 7, {d: 4 for d in "EACNOH"}),
    "ipip-neo-facets-116": (116, 5, {
        f"{d}{i}": 4 for d in "NEOAC" for i in range(1, 6 if d == "O" else 7)
    }),
    "ipip-via-core-18": (18, 5, {d: 6 for d in "PDM"}),
    "ipip-hexaco-facets-230": (230, 5, {d: 10 for d in (
        "H:Sinc H:Fair H:Gree H:Mode E:Fear E:Anxi E:Depe E:Sent "
        "X:Expr X:SocB X:Soci X:Live A:Forg A:Gent A:Flex A:Pati "
        "C:Orga C:Dili C:Perf C:Prud O:AesA O:Crea O:Unco"
    ).split()}),
    "ipip-via-r-92": (92, 5, {d: 4 for d in (
        "APP CAP CIT CUR EQU FOR GRA HOP HUM IND INT JUD KIN LEA LOV MOD ORI PER PRU SEL SOC VAL ZES"
    ).split()}),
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
    return _validate_bank_bytes(BANK.read_bytes())

def _validate_bank_bytes(raw):
    # Exact bundled Git source identity, not a signature or trust attestation.
    fingerprint = hashlib.sha1(b"blob " + str(len(raw)).encode("ascii") + b"\0" + raw,
                               usedforsecurity=False).hexdigest()
    if fingerprint != BANK_BLOB:
        raise ValueError("instrument bank source identity mismatch")
    data = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_pairs)
    if type(data.get("schema_version")) is not int or data["schema_version"] != 3:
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
        elif mid in ("ipip-hexaco-facets-230", "ipip-via-r-92"):
            expected_omission = {"O:Inqu"} if mid == "ipip-hexaco-facets-230" else {"SPI"}
            expected_unavailable = {"O"} if mid == "ipip-hexaco-facets-230" else set()
            if ("aggregates" in measure
                    or set(measure.get("omitted_scales", {})) != expected_omission
                    or set(measure.get("unavailable_aggregates", {})) != expected_unavailable):
                raise ValueError("invalid selected-scale boundary")
            expected_positive = (
                [1,5,2,4,5,5,10,5,5,5,5,8,4,4,2,5,5,5,8,3,5,6,5]
                if mid == "ipip-hexaco-facets-230" else [2]*23
            )
            if any(sum(i["domain"] == d and i["key"] == 1 for i in items) != n
                   for d, n in zip(counts, expected_positive)):
                raise ValueError("invalid source key balance")
        elif any(k in measure for k in ("aggregates", "omitted_scales", "unavailable_aggregates")):
            raise ValueError("unexpected aggregate boundary")
        measures[mid] = measure
    if set(measures) != set(EXPECTED):
        raise ValueError("missing instrument")
    return measures

def score(payload, measures=None):
    required_fields = {"instrument", "responses"}
    if not isinstance(payload, dict) or set(payload) not in (required_fields, required_fields | {"selected_scales"}):
        raise ValueError("expected instrument, responses and optional selected_scales")
    measures = load_bank() if measures is None else measures
    mid, responses = payload["instrument"], payload["responses"]
    if not isinstance(mid, str) or mid not in measures or not isinstance(responses, dict):
        raise ValueError("unknown instrument or invalid responses")
    measure = measures[mid]
    items = measure["items"]
    maximum = EXPECTED[mid][1]
    scope = set(measure["domains"])
    explicit_scope = "selected_scales" in payload
    if explicit_scope:
        if mid not in ("ipip-hexaco-facets-230", "ipip-via-r-92"):
            raise ValueError("explicit scale selection unsupported for instrument")
        chosen = payload["selected_scales"]
        if (type(chosen) is not list or not chosen or
                any(type(d) is not str or d not in scope for d in chosen) or
                len(chosen) != len(set(chosen))):
            raise ValueError("invalid selected scale identifiers")
        scope = set(chosen)
    known = {i["id"] for i in items}
    if set(responses) - known:
        raise ValueError("unknown item")
    selected_items = {i["id"] for i in items if i["domain"] in scope}
    if set(responses) - selected_items:
        raise ValueError("response outside selected scale scope")
    if any(v is not None and (type(v) is not int or not 1 <= v <= maximum)
           for v in responses.values()):
        raise ValueError("rating must be integer within instrument bounds or null")
    result = {}
    for domain, name in measure["domains"].items():
        selected = [i for i in items if i["domain"] == domain]
        n = len(selected)
        if domain not in scope:
            result[domain] = {"name": name, "answered": 0, "required": 0,
                              "eligible": n, "skipped": 0, "pending": 0, "possible_min": None, "possible_max": None,
                              "missing": [], "status": "NOT_ADMINISTERED", "total": None, "mean": None}
            continue
        missing = [i["id"] for i in selected if responses.get(i["id"]) is None]
        skipped = sum(i["id"] in responses and responses[i["id"]] is None for i in selected)
        pending = sum(i["id"] not in responses for i in selected)
        row = {"name": name, "answered": n-len(missing), "required": n, "eligible": n,
               "skipped": skipped, "pending": pending,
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
                              "skipped": sum(result[m]["skipped"] for m in members),
                              "pending": sum(result[m]["pending"] for m in members),
                              "possible_min": n, "possible_max": maximum*n,
                              "missing_scales": missing,
                              "status": "NOT_SCORED" if missing else "SCORED",
                              "total": total, "mean": None if missing else total/n}
    return {"instrument": mid, "bank_schema_version": 3, "bank_git_blob": BANK_BLOB,
            "skipped": sum(v is None for v in responses.values()),
            "pending": len(selected_items) - len(responses),
            "rating_min": 1, "rating_max": maximum,
            "answered": sum(v is not None for v in responses.values()), "required": len(selected_items),
            "eligible": len(items), "selection_provenance": "EXPLICIT_INPUT" if explicit_scope else "UNSPECIFIED",
            "selected_scales": [d for d in measure["domains"] if d in scope] if explicit_scope else None,
            "domains": result, "aggregates": aggregates,
            "omitted_scales": measure.get("omitted_scales", {}),
            "unavailable_aggregates": measure.get("unavailable_aggregates", {}),
            "norms": "NOT_APPLIED"}

def _source_position_oracle():
    """Author-transcribed source key positions; never constructed from the bank."""
    def cyclic(domains, count, negative):
        return [(domains[(i-1) % len(domains)], -1 if i in negative else 1)
                for i in range(1, count+1)]

    def interleaved(domains, positives, size):
        if len(domains) != len(positives):
            raise AssertionError("source position oracle shape")
        return [(d, 1 if pos < n else -1)
                for pos in range(size) for d, n in zip(domains, positives)]

    # Source: English Mini-IPIP sequence and published key.
    mini = cyclic("EACNI", 20, {6,7,8,9,10,15,16,17,18,19,20})
    # Source: IPIP 50-item sample questionnaire, last column.
    lexical = cyclic("EACSI", 50, {
        2,4,6,8,10,12,14,16,18,20,22,24,26,28,29,30,32,34,36,38,39,44,46,49})
    # Source: Sibley 2012 appendix, printed p. 30.
    six_domains = {}
    for domain, ids in (("E",(1,7,19,23)), ("A",(2,8,14,20)),
                        ("C",(3,10,11,22)), ("N",(4,15,16,17)),
                        ("O",(5,9,13,21)), ("H",(6,12,18,24))):
        six_domains.update({i: domain for i in ids})
    six_neg = {6,7,8,9,11,12,13,15,17,18,19,20,21,22,24}
    six = [(six_domains[i], -1 if i in six_neg else 1) for i in range(1,25)]
    # Source: Johnson keyed scale groups, interleaved by retained source order.
    deep = interleaved(
        "N1 N2 N3 N4 N5 N6 E1 E2 E3 E4 E5 E6 O1 O2 O3 O4 O5 A1 A2 A3 A4 A5 A6 C1 C2 C3 C4 C5 C6".split(),
        [4,3,3,3,1,3,2,2,3,3,4,4,4,2,2,1,1,3,0,2,0,0,2,4,1,2,2,2,0], 4)
    core = interleaved("PDM", [3,3,3], 6)
    hexaco = interleaved(
        ("H:Sinc H:Fair H:Gree H:Mode E:Fear E:Anxi E:Depe E:Sent "
         "X:Expr X:SocB X:Soci X:Live A:Forg A:Gent A:Flex A:Pati "
         "C:Orga C:Dili C:Perf C:Prud O:AesA O:Crea O:Unco").split(),
        [1,5,2,4,5,5,10,5,5,5,5,8,4,4,2,5,5,5,8,3,5,6,5], 10)
    via = interleaved("APP CAP CIT CUR EQU FOR GRA HOP HUM IND INT JUD KIN LEA LOV MOD ORI PER PRU SEL SOC VAL ZES".split(),
                      [2]*23, 4)
    return {"mini-ipip-20": mini, "lexical-bfm-50": lexical,
            "mini-ipip6-24": six, "ipip-neo-facets-116": deep,
            "ipip-via-core-18": core, "ipip-hexaco-facets-230": hexaco,
            "ipip-via-r-92": via}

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
    for mid, omitted, constant_totals in (
        ("ipip-hexaco-facets-230", "O:Inqu", {"H:Sinc": 14, "H:Gree": 18, "E:Depe": 50, "C:Perf": 42}),
        ("ipip-via-r-92", "SPI", {"CAP": 12, "LOV": 12, "SEL": 12}),
    ):
        m = measures[mid]
        result = score({"instrument": mid, "responses": {
            i["id"]: 5 for i in m["items"]}}, measures)
        check(len(result["domains"]) == 23)
        check(set(result["omitted_scales"]) == {omitted})
        check(not result["aggregates"])
        for d, total in constant_totals.items():
            check(result["domains"][d]["total"] == total)
        for d in m["domains"]:
            selected = [i for i in m["items"] if i["domain"] == d]
            answers = {i["id"]: 3 for i in selected}
            result = score({"instrument": mid, "responses": answers}, measures)
            check(result["domains"][d]["status"] == "SCORED")
            check(sum(row["status"] == "SCORED" for row in result["domains"].values()) == 1)
            for item in selected:
                incomplete = dict(answers)
                del incomplete[item["id"]]
                result = score({"instrument": mid, "responses": incomplete}, measures)
                check(result["domains"][d]["status"] == "NOT_SCORED")
                check(result["domains"][d]["total"] is None)
    for mid in ("ipip-hexaco-facets-230", "ipip-via-r-92"):
        m = measures[mid]
        for d in m["domains"]:
            selected = [i for i in m["items"] if i["domain"] == d]
            other = next(i for i in m["items"] if i["domain"] != d)
            base = {"instrument": mid, "selected_scales": [d]}
            result = score({**base, "responses": {i["id"]: 3 for i in selected}}, measures)
            check(result["required"] == result["answered"] == len(selected))
            check(result["eligible"] == len(m["items"]))
            check(result["selection_provenance"] == "EXPLICIT_INPUT")
            check(result["selected_scales"] == [d])
            check(result["domains"][d]["total"] == 3*len(selected))
            check(all(row["status"] == "NOT_ADMINISTERED" and row["required"] == 0
                      and row["missing"] == [] and row["total"] is None
                      and row["possible_max"] is None
                      for k, row in result["domains"].items() if k != d))
            partial = score({**base, "responses": {selected[0]["id"]: None}}, measures)
            check(partial["domains"][d]["status"] == "NOT_SCORED")
            check(partial["answered"] == 0 and partial["required"] == len(selected))
            rejects({**base, "responses": {other["id"]: 3}})
            rejects({**base, "responses": {other["id"]: None}})
        first = next(iter(m["domains"]))
        for invalid in ([], [first, first], ["unknown"], [True], [[first]], first, None,
                        list(m["omitted_scales"])):
            rejects({"instrument": mid, "selected_scales": invalid, "responses": {}})
        unspecified = score({"instrument": mid, "responses": {}}, measures)
        check(unspecified["selection_provenance"] == "UNSPECIFIED")
        check(all(row["status"] == "NOT_SCORED" for row in unspecified["domains"].values()))
    rejects({"instrument": "mini-ipip-20", "selected_scales": ["E"], "responses": {}})
    for mid, m in measures.items():
        first, second = m["items"][:2]
        payload = {"instrument": mid, "responses": {first["id"]: None, second["id"]: 3}}
        report = score(payload, measures)
        check(report["bank_git_blob"] == BANK_BLOB)
        check(report["skipped"] == 1 and report["pending"] == len(m["items"])-2)
        check(report["answered"] + report["skipped"] + report["pending"] == report["required"])
        for row in list(report["domains"].values()) + list(report["aggregates"].values()):
            check(row["answered"] + row["skipped"] + row["pending"] == row["required"])
        check(report["domains"][first["domain"]]["skipped"] == 1)
        if mid in ("ipip-hexaco-facets-230", "ipip-via-r-92"):
            domain = first["domain"]
            report = score({"instrument": mid, "selected_scales": [domain],
                            "responses": {first["id"]: None}}, measures)
            check(report["skipped"] == 1 and report["pending"] == report["required"]-1)
            check(all(row["pending"] == row["skipped"] == 0
                      for d, row in report["domains"].items() if d != domain))
    try:
        json.loads('{"1":1,"1":2}', object_pairs_hook=unique_pairs)
    except ValueError:
        check(True)
    else:
        raise AssertionError("duplicate accepted")
    oracle = _source_position_oracle()
    check(set(oracle) == set(measures))
    for mid, positions in oracle.items():
        m = measures[mid]
        maximum = EXPECTED[mid][1]
        midpoint = (maximum+1)//2
        check(len(positions) == len(m["items"]))
        base = {str(i): midpoint for i in range(1, len(positions)+1)}
        baseline = score({"instrument": mid, "responses": base}, measures)
        for idx, (domain, key) in enumerate(positions, 1):
            item = m["items"][idx-1]
            check((item["id"], item["domain"], item["key"]) == (str(idx), domain, key))
            changed = dict(base)
            changed[str(idx)] = maximum
            result = score({"instrument": mid, "responses": changed}, measures)
            delta = (maximum-midpoint)*key
            check(result["domains"][domain]["total"] == baseline["domains"][domain]["total"]+delta)
            check(all(row["total"] == baseline["domains"][d]["total"]
                      for d, row in result["domains"].items() if d != domain))
            check(all(row["total"] == baseline["aggregates"][d]["total"] +
                      (delta if domain in row["members"] else 0)
                      for d, row in result["aggregates"].items()))
    # Fixed fictional journey vectors, not derived from the loaded key.
    broad = {"1": 5, "6": 2, "11": 4, "16": 3}
    result = score({"instrument": "mini-ipip-20", "responses": broad}, measures)
    check(result["domains"]["E"]["total"] == 16)
    broad["6"] = 4
    result = score({"instrument": "mini-ipip-20", "responses": broad}, measures)
    check(result["domains"]["E"]["total"] == 14)
    check(result["domains"]["E"]["mean"] == 3.5)
    strengths = {"4": 4, "27": 5, "50": None, "73": 2}
    payload = {"instrument": "ipip-via-r-92", "selected_scales": ["CUR"], "responses": strengths}
    result = score(payload, measures)
    check((result["required"], result["answered"], result["skipped"], result["pending"]) == (4,3,1,0))
    check(result["domains"]["CUR"]["status"] == "NOT_SCORED")
    strengths["50"] = 1
    result = score(payload, measures)
    check(result["domains"]["CUR"]["total"] == 18)
    check(result["domains"]["CUR"]["mean"] == 4.5)
    raw = BANK.read_bytes()
    for altered in (raw + b" ", raw[:-1], raw.replace(b'"key": 1', b'"key": -1', 1)):
        check(altered != raw)
        try:
            _validate_bank_bytes(altered)
        except ValueError as exc:
            check(str(exc) == "instrument bank source identity mismatch")
        else:
            raise AssertionError("altered bank accepted")
    # Exercise the actual CLI boundary using fictional malformed input only.
    for raw, message in (
        ("[" * 32000 + "0" + "]" * 32000, "input nesting too deep"),
        ('{"instrument":"mini-ipip-20","responses":{"1":1,"1":2}}', "duplicate key"),
        (" " * 65537, "input too long"),
    ):
        child = subprocess.run([sys.executable, "-B", str(Path(__file__).resolve())],
                               input=raw, text=True, capture_output=True, timeout=10)
        check(child.returncode == 2)
        check(child.stdout == "")
        check(child.stderr.strip() == "Scoring rejected: " + message)
    # ASCII-only host stdout must preserve a valid Unicode-bearing score report.
    import os
    child = subprocess.run([sys.executable, "-B", str(Path(__file__).resolve())],
                           input='{"instrument":"ipip-neo-facets-116","responses":{}}',
                           text=True, encoding="ascii", capture_output=True, timeout=10,
                           env={**os.environ, "PYTHONIOENCODING": "ascii"})
    check(child.returncode == 0)
    check(child.stderr == "")
    check(json.loads(child.stdout) == score({"instrument": "ipip-neo-facets-116", "responses": {}}, measures))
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
        print(json.dumps(score(payload), ensure_ascii=True, indent=2))
        return 0
    except RecursionError:
        print("Scoring rejected: input nesting too deep", file=sys.stderr)
        return 2
    except (ValueError, TypeError, KeyError, OSError, AttributeError) as exc:
        print("Scoring rejected: " + str(exc), file=sys.stderr)
        return 2

if __name__ == "__main__":
    sys.exit(main())
