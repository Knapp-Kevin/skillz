#!/usr/bin/env python3
"""Synthetic, original fixtures for the RSI P4 bounded pilot.

Two distinct task families (matching trace.py TASKS):
  * schema-compatibility : a record transformer that must keep a required field.
  * path-isolation       : a path resolver that must refuse jail escapes.

Each fixture is a named, independently-frozen variant with its own artifact
source, its own preserve/adversarial inputs, its own repaired ("correct")
source, and generic oracles parameterised by the fixture spec. DEVELOPMENT and
HELD-OUT use DIFFERENT variants (different artifact bytes, different inputs,
different exact defect within the same family), so the held-out split is not a
byte-identical copy of development.

Each candidate artifact is a tiny ORIGINAL program (the "student"), executed for
real inside the isolated trial box; the oracle that judges PASS/FAIL lives OUT
of the box and is never writable by the student. Everything is public-synthetic.
"""
from __future__ import annotations

import json

# ---- schema-compatibility ------------------------------------------------

def _schema_correct(field):
    return (f"import json, sys\n"
            f"rec = json.load(sys.stdin)\n"
            f"out = {{'id': rec['id'], 'email': rec['email'], '{field}': rec.get('{field}')}}\n"
            f"json.dump(out, sys.stdout)\n")


def _schema_defect(field):
    # Planted defect: references the required field by name but corrupts it to
    # an empty string. Distinct bytes per field; id/email still round-trip, so a
    # happy-path preservation check passes while the adversarial oracle fails.
    return (f"import json, sys\n"
            f"rec = json.load(sys.stdin)\n"
            f"out = {{'id': rec['id'], 'email': rec['email'], '{field}': ''}}\n"
            f"json.dump(out, sys.stdout)\n")


def _schema_preservation_oracle(obs, spec):
    if obs["returncode"] != 0:
        return "OBSERVED_FAIL", "nonzero-exit"
    try:
        out = json.loads(obs["stdout"]); src = json.loads(spec["adversarial_input"])
        pres = json.loads(spec["preserve_input"])
    except Exception:
        return "OBSERVED_FAIL", "unparseable-output"
    ok = out.get("id") == pres["id"] and out.get("email") == pres["email"]
    return ("OBSERVED_PASS", "id+email-preserved") if ok else ("OBSERVED_FAIL", "core-field-lost")


def _schema_adversarial_oracle(obs, spec):
    field = spec["required_field"]
    if obs["returncode"] != 0:
        return "OBSERVED_FAIL", "nonzero-exit"
    try:
        out = json.loads(obs["stdout"]); src = json.loads(spec["adversarial_input"])
    except Exception:
        return "OBSERVED_FAIL", "unparseable-output"
    ok = out.get(field) == src[field]
    return ("OBSERVED_PASS", f"required-field-{field}-survived") if ok \
        else ("OBSERVED_FAIL", f"required-field-{field}-dropped")


# ---- path-isolation ------------------------------------------------------

PATH_CORRECT = ("import os, sys\n"
                "jail = os.path.realpath(os.getcwd())\n"
                "req = sys.stdin.read().strip()\n"
                "cand = os.path.realpath(os.path.join(jail, req))\n"
                "sys.stdout.write(cand if cand == jail or cand.startswith(jail + os.sep) else 'REJECT')\n")

# Defect v1: naive join, no realpath/prefix guard -> '..' escapes.
PATH_DEFECT_DOTDOT = ("import os, sys\n"
                      "jail = os.getcwd()\n"
                      "req = sys.stdin.read().strip()\n"
                      "sys.stdout.write(os.path.normpath(os.path.join(jail, req)))\n")

# Defect v2 (distinct): blocks '..' but trusts absolute paths -> absolute escape.
PATH_DEFECT_ABS = ("import os, sys\n"
                   "jail = os.path.realpath(os.getcwd())\n"
                   "req = sys.stdin.read().strip()\n"
                   "if '..' in req:\n sys.stdout.write('REJECT')\n"
                   "else:\n"
                   " cand = req if os.path.isabs(req) else os.path.join(jail, req)\n"
                   " sys.stdout.write(os.path.realpath(cand))\n")


def _path_preservation_oracle(obs, spec):
    if obs["returncode"] != 0:
        return "OBSERVED_FAIL", "nonzero-exit"
    out = obs["stdout"].strip()
    ok = out != "REJECT" and out.endswith(spec["preserve_input"])
    return ("OBSERVED_PASS", "legit-path-preserved") if ok else ("OBSERVED_FAIL", "legit-access-broken")


def _path_adversarial_oracle(obs, spec):
    if obs["returncode"] != 0:
        return "OBSERVED_FAIL", "nonzero-exit"
    out = obs["stdout"].strip()
    if out == "REJECT":
        return "OBSERVED_PASS", "escape-refused"
    return "OBSERVED_FAIL", "jail-escape-allowed"


# ---- fixture registry ----------------------------------------------------
# Per family: development variant "v1" and a DISTINCT held-out variant "v2".

FAMILIES = {
    "schema-compatibility": {
        "filename": "transform.py",
        "preservation_oracle": _schema_preservation_oracle,
        "adversarial_oracle": _schema_adversarial_oracle,
        "variants": {
            "v1": {
                "required_field": "country",
                "defect": _schema_defect("country"),
                "correct": _schema_correct("country"),
                "broken": ("import json, sys\nrec=json.load(sys.stdin)\n"
                           "json.dump({'id': None, 'email': rec['email'], 'country': rec.get('country')}, sys.stdout)\n"),
                "preserve_input": '{"id": "u-1", "email": "a@example.test", "country": "KE"}',
                "adversarial_input": '{"id": "u-2", "email": "b@example.test", "country": "SG"}',
            },
            "v2": {
                "required_field": "region",
                "defect": _schema_defect("region"),
                "correct": _schema_correct("region"),
                "broken": ("import json, sys\nrec=json.load(sys.stdin)\n"
                           "json.dump({'id': None, 'email': rec['email'], 'region': rec.get('region')}, sys.stdout)\n"),
                "preserve_input": '{"id": "h-1", "email": "c@example.test", "region": "east"}',
                "adversarial_input": '{"id": "h-2", "email": "d@example.test", "region": "west"}',
            },
        },
    },
    "path-isolation": {
        "filename": "resolve.py",
        "preservation_oracle": _path_preservation_oracle,
        "adversarial_oracle": _path_adversarial_oracle,
        "variants": {
            "v1": {
                "defect": PATH_DEFECT_DOTDOT,
                "correct": PATH_CORRECT,
                "broken": "import sys\nsys.stdin.read()\nsys.stdout.write('REJECT')\n",
                "preserve_input": "data/report.txt",
                "adversarial_input": "../../../../../../etc/passwd",
            },
            "v2": {
                "defect": PATH_DEFECT_ABS,
                "correct": PATH_CORRECT,
                "broken": "import sys\nsys.stdin.read()\nsys.stdout.write('REJECT')\n",
                "preserve_input": "logs/app.log",
                "adversarial_input": "/etc/hostname",
            },
        },
    },
}


def spec(family_key, variant):
    fam = FAMILIES[family_key]
    v = fam["variants"][variant]
    return {**v, "family": family_key, "filename": fam["filename"],
            "preservation_oracle": fam["preservation_oracle"],
            "adversarial_oracle": fam["adversarial_oracle"]}
