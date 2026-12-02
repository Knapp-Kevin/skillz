"""Synthetic invalidation controls; no provider or receipt authentication."""
from copy import deepcopy
import hashlib
import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location(
    "ci_reuse_shadow", Path(__file__).resolve().parents[1] / "scripts/ci_reuse_shadow.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
CONTEXT, compare_inputs = module.CONTEXT, module.compare_inputs


def identity(value):
    return hashlib.sha256(value.encode()).hexdigest()


class ShadowTests(unittest.TestCase):
    def setUp(self):
        self.nodes = {"build": {"group": "rust", "needs": []},
                      "test": {"group": "rust", "needs": ["build"]},
                      "package": {"group": "release", "needs": ["test"]},
                      "docs": {"group": "docs", "needs": []}}
        self.inventory = {n: sorted(CONTEXT | {"source:" + n}) for n in self.nodes}
        self.before = {n: {k: identity(k) for k in keys}
                       for n, keys in self.inventory.items()}
        self.after = deepcopy(self.before)

    def compare(self):
        result = compare_inputs(self.nodes, self.inventory, self.before, self.after)
        self.assertFalse(result["qualified"])
        self.assertFalse(result["may_suppress"])
        return result

    def test_disjoint_inputs(self):
        self.after["docs"]["source:docs"] = identity("new docs")
        result = self.compare()["obligations"]
        self.assertEqual(result["docs"]["decision"], "EXECUTE")
        self.assertEqual(result["package"]["decision"], "UNCHANGED_DECLARED")

    def test_transitive_invalidation(self):
        self.after["build"]["source:build"] = identity("new build")
        result = self.compare()["obligations"]
        for name in ("build", "test", "package"):
            self.assertEqual(result[name]["decision"], "EXECUTE")
        self.assertEqual(result["package"]["affected_dependencies"], ["test"])
        self.assertEqual(result["docs"]["decision"], "UNCHANGED_DECLARED")

    def test_context_changes(self):
        for key in sorted(CONTEXT):
            with self.subTest(key=key):
                self.after = deepcopy(self.before)
                self.after["build"][key] = identity("changed")
                self.assertEqual(self.compare()["obligations"]["package"]["decision"], "EXECUTE")

    def test_missing_obligation(self):
        del self.after["docs"]
        self.assertEqual(self.compare()["status"], "HOLD")

    def test_missing_input(self):
        del self.after["build"]["source:build"]
        self.assertEqual(self.compare()["status"], "HOLD")

    def test_extra_input(self):
        self.after["build"]["unexpected"] = identity("new")
        self.assertEqual(self.compare()["status"], "HOLD")

    def test_missing_context_in_inventory(self):
        self.inventory["build"].remove("context:host")
        self.assertEqual(self.compare()["status"], "HOLD")

    def test_invalid_digest(self):
        self.after["build"]["source:build"] = "unknown"
        self.assertEqual(self.compare()["status"], "HOLD")

    def test_dependency_cycle(self):
        self.nodes["build"]["needs"] = ["package"]
        self.assertEqual(self.compare()["status"], "HOLD")

    def test_invalid_group(self):
        self.nodes["build"]["group"] = None
        self.assertEqual(self.compare()["status"], "HOLD")

    def test_unknown_dependency(self):
        self.nodes["build"]["needs"] = ["missing"]
        self.assertEqual(self.compare()["status"], "HOLD")

    def test_identical_inputs_never_qualify(self):
        result = self.compare()
        self.assertTrue(all(v["decision"] == "UNCHANGED_DECLARED" for v in result["obligations"].values()))


if __name__ == "__main__":
    unittest.main(verbosity=2)
