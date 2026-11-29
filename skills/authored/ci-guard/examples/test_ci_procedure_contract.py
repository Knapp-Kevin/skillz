"""Structural regression for relocated normative instructions; no host claim."""
from pathlib import Path
import unittest
ROOT = Path(__file__).resolve().parents[1]

class ProcedureContractTests(unittest.TestCase):
    def test_required_procedure_is_present_and_bounded(self):
        skill = (ROOT / "SKILL.md").read_text(encoding="utf8")
        procedure = (ROOT / "procedure-contract.md").read_text(encoding="utf8")
        self.assertLess(len(skill), 20000)
        description = skill.split("description: >-\n", 1)[1].split("\nmetadata:", 1)[0].strip()
        self.assertLessEqual(len(description), 200)
        self.assertIn("[evidence-led strategy and continuity](components/evidence-led-strategy.md)", skill)
        self.assertIn("[evidence-led strategy and continuity](components/evidence-led-strategy.md)", procedure)
        strategy = (ROOT / "components/evidence-led-strategy.md").read_text(encoding="utf8")
        for marker in ("DONE_SOURCE_STAGE", "DONE_VERIFIED", "OWNER_WAIVED", "HOST_ACTION_REQUIRED", "NOT_MEASURED", "ci_cost_model.py", "ci_matched_strategy.py", "never blindly duplicate"):
            self.assertIn(marker, strategy)
        for helper in ("ci_cost_model.py", "ci_matched_strategy.py", "compare_ci_runs.py", "ci_results_proof.py", "ci_readiness.py"):
            self.assertTrue((ROOT / "scripts" / helper).is_file())
        self.assertIn("[procedure-contract.md](procedure-contract.md)", skill)
        self.assertIn("normative", skill)
        self.assertIn("HOLD affected work", skill)
        self.assertEqual(procedure.count("\n## P0:"), 9)
        for heading in ("## Classification-first budget contract", "## Decision procedure", "## Report contract"):
            self.assertIn(heading, procedure)
        self.assertIn("untrusted pull request", procedure)
        self.assertIn("Never claim savings", procedure)

if __name__ == "__main__":
    unittest.main()
