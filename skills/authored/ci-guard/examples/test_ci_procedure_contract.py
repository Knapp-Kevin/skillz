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

    def test_draft_diagnostics_are_bounded_and_not_qualification(self):
        skill = (ROOT / "SKILL.md").read_text(encoding="utf8")
        placement = (ROOT / "components" / "placement-and-experiment.md").read_text(encoding="utf8")
        budget = (ROOT / "components" / "change-classification-and-budget.md").read_text(encoding="utf8")
        overlap = (ROOT / "components" / "cross-workflow-deduplication.md").read_text(encoding="utf8")
        self.assertIn("Draft PRs **skip the expensive CI path by default**", skill)
        self.assertIn("never qualify the merge", placement)
        self.assertIn("abandoned work", placement)
        self.assertIn("never hide its jobs", placement)
        self.assertIn("cannot certify costly draft exceptions", budget)
        self.assertIn("retain\n  the HOLD", overlap)

    def test_scope_and_graph_proportionality(self):
        procedure = (ROOT / "procedure-contract.md").read_text(encoding="utf8")
        skill = (ROOT / "SKILL.md").read_text(encoding="utf8")
        self.assertIn("report uninspected scope", procedure)
        self.assertIn("Do not use a narrow label to conceal broader effects", procedure)
        self.assertIn("only when selective dependency-aware execution is justified", procedure)
        self.assertIn("a proven\n   conservative full gate or coarse rule", procedure)
        self.assertIn("For whole-pipeline or dispatch optimization: Map entire terminal execution graph", skill)
        self.assertIn("For whole-pipeline or dispatch optimization, expand **every** workflow", procedure)
        self.assertIn("Load only\napplicable guidance", skill)
        self.assertIn("Do not run them as part of ordinary CI work.", skill)
        self.assertIn("a compact result with source", procedure)

    def test_preference_lifecycle_has_empty_allowlist(self):
        skill = (ROOT / "SKILL.md").read_text(encoding="utf8")
        for term in ("Preference allowlist is explicitly empty", "at activation and closeout use NO_ACTION",
                     "no preference storage, retrieval, update or revocation operation",
                     "task inputs, not persistent preferences", "CANONICAL_CANDIDATE",
                     "LOCAL_PREFERENCE", "split MIXED"):
            self.assertIn(term, skill)

    def test_optional_feedback_routes_preserve_privacy_and_authority(self):
        skill = (ROOT / "SKILL.md").read_text(encoding="utf8")
        footer = skill.split("## Optional, anonymized-content skill feedback", 1)[1]
        for marker in ("agent-skill-feedback.yml",
                       "agent-skill-outcome.yml",
                       "not required",
                       "successful outcomes",
                       "voluntary professional observations",
                       "unverified claims",
                       "not certification or release prerequisites",
                       "categorical fields",
                       "claimed evidence tier",
                       "fictional",
                       "explicitly authorized public posting",
                       "exact categorical draft",
                       "account exposure",
                       "otherwise offer",
                       "Never submit",
                       "reidentification",
                       "only the **content** can be anonymized",
                       "not the account identity",
                       "No telemetry",
                       "automatic reporting",
                       "background network activity"):
            self.assertIn(marker, footer)
        self.assertNotIn("General canonical defects only", footer)

if __name__ == "__main__":
    unittest.main()
