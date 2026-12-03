"""Synthetic receipt consistency regressions, no real reader or provider evidence."""
import hashlib
from pathlib import Path
import tempfile
import unittest
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import evidence_receipt as mod


class EvidenceReceiptTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.head = "a" * 40
        self.repo = "example.invalid/demo"
        readme = b"# Example\n"
        (self.root / "README.md").write_bytes(readme)
        def held():
            return {"status": "NOT_RUN", "evidence": [], "reason": "No observation"}
        self.data = {
            "schema_version": 1, "mode": "VERIFY", "profile": "gold",
            "snapshot": {"repository": self.repo, "commit": self.head,
                         "readme_path": "README.md",
                         "readme_sha256": hashlib.sha256(readme).hexdigest(),
                         "audience": "newcomer", "archetype": "library"},
            "claims": [{"id": "c1", "kind": "feature", "state": "SOURCE_INSPECTED",
                        "decision": "PUBLISH", "evidence": ["source-1"], "scope": "source only"}],
            "first_use": {"mode": "execute", "status": "NOT_RUN", "input_evidence": [],
                          "expected_evidence": [], "observed_evidence": [], "reason": "Not executed"},
            "gates": {k: held() for k in mod.GATES}, "outcomes": {k: held() for k in mod.OUTCOMES}}
    def report(self):
        return mod.validate(self.root, self.data, self.repo, self.head)
    def test_held_receipt_is_consistent_but_never_approval(self):
        out = self.report()
        self.assertEqual(out["receipt_consistency"], "RECORDED_NOT_AUTHENTICATED")
        self.assertFalse(out["completion_permitted"])
        self.assertFalse(out["provider_head_authenticated"])
    def test_changed_readme_blocks(self):
        (self.root / "README.md").write_bytes(b"# Changed\n")
        self.assertIn("README_DIGEST_MISMATCH", self.report()["blockers"])
    def test_snapshot_mismatch_blocks(self):
        self.data["snapshot"]["commit"] = "b" * 40
        self.assertIn("SNAPSHOT_IDENTITY_MISMATCH", self.report()["blockers"])
    def test_short_head_invalid(self):
        self.data["snapshot"]["commit"] = "a" * 7
        with self.assertRaises(mod.Invalid):
            self.report()
    def test_planned_claim_cannot_publish_as_fact(self):
        self.data["claims"][0]["state"] = "PLANNED"
        self.assertIn("UNESTABLISHED_CLAIM_PUBLISHED", self.report()["blockers"])
    def test_release_claim_needs_publication_evidence(self):
        self.data["claims"][0]["kind"] = "release"
        self.assertIn("PUBLICATION_CLAIM_UNBOUND", self.report()["blockers"])
    def test_missing_claim_evidence_blocks(self):
        self.data["claims"][0]["evidence"] = []
        self.assertIn("CLAIM_EVIDENCE_MISSING", self.report()["blockers"])
    def test_duplicate_claim_identity_refused(self):
        self.data["claims"].append(dict(self.data["claims"][0]))
        with self.assertRaises(mod.Invalid):
            self.report()
    def test_expected_output_cannot_be_observed_output(self):
        self.data["first_use"].update(status="PASS", input_evidence=["input"],
                                      expected_evidence=["output"], observed_evidence=["output"])
        self.data["gates"]["first_success"].update(status="PASS", evidence=["claimed"])
        self.assertIn("FIRST_USE_OBSERVATION_MISSING_OR_REUSED", self.report()["blockers"])
    def test_first_use_gate_cannot_disagree(self):
        self.data["gates"]["first_success"].update(status="PASS", evidence=["claimed"])
        self.assertIn("FIRST_USE_GATE_CONFLICT", self.report()["blockers"])
    def test_self_asserted_editorial_pass_conflicts(self):
        self.data["outcomes"]["editorial"].update(status="PASS", evidence=["claimed"])
        self.assertIn("EDITORIAL_PASS_CONTRADICTS_GATES", self.report()["blockers"])
    def test_platinum_independent_reader_cannot_be_waived(self):
        self.data["profile"] = "platinum"
        self.data["outcomes"]["independent_reader"].update(status="NOT_APPLICABLE", evidence=["claimed"])
        self.assertIn("INDEPENDENT_READER_REQUIRED", self.report()["blockers"])
    def test_pass_without_evidence_refused(self):
        self.data["gates"]["truth"]["status"] = "PASS"
        with self.assertRaises(mod.Invalid):
            self.report()
    def test_path_escape_refused(self):
        self.data["snapshot"]["readme_path"] = "../README.md"
        with self.assertRaises(mod.Invalid):
            self.report()
    def test_duplicate_json_rejected(self):
        (self.root / "receipt.json").write_text('{"mode":"CREATE","mode":"VERIFY"}')
        with self.assertRaises(mod.Invalid):
            mod.load(self.root, "receipt.json")
    def test_unknown_fields_refused(self):
        self.data["completion_permitted"] = True
        with self.assertRaises(mod.Invalid):
            self.report()


if __name__ == "__main__":
    unittest.main()
