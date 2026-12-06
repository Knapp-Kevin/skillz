#!/usr/bin/env python3
"""Native temporary-Git regression tests; no external network or skill execution."""
import csv
import hashlib
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from index_freshness import audit, authored_metadata, package_digest, stable_id

QUALITY = ["effectiveness"]
FIELDS = ["origin", "record_role", "record_id", "skill_id", "index_row_id", "tree", "blob",
          "package_sha256", "evaluated_package_sha256", "path", "name", "version", "license",
          "status", "usage_eligibility", "category", "category_basis", "classification_basis",
          "capability_domain", "capability_subdomain", "evidence"] + QUALITY


class FreshnessTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.git("init", "-q")
        self.git("config", "user.email", "fixture@example.invalid")
        self.git("config", "user.name", "Fixture")
        self.package = "skills/authored/example"
        self.entry = self.package + "/SKILL.md"
        self.write(self.entry, "# Example\n")
        self.write(self.package + "/reference.txt", "first\n")
        self.commit()
        self.tree = self.git("rev-parse", "HEAD:" + self.package)
        self.blob = self.git("rev-parse", "HEAD:" + self.entry)
        self.digest = package_digest(self.root, self.tree)
        self.skill = {"id": "example", "package_path": self.package, "entrypoint": self.entry,
                      "display_name": "Example", "package_version": "1.0.0", "license_spdx": "MIT",
                      "review_status": "needs-re-review", "publication_status": "reference-only-not-production-qualified",
                      "package_tree_sha": self.tree, "skill_blob_sha": self.blob,
                      "capability_paths": ["law/contracts", "finance/reporting"],
                      "verification_path": "registry/verification/example.yaml"}
        self.row = {"origin": "authored", "record_role": "candidate", "record_id": "example",
                    "skill_id": stable_id(["authored", "example"]), "index_row_id": hashlib.sha256(b"row").hexdigest(),
                    "tree": self.tree, "blob": self.blob, "package_sha256": self.digest,
                    "evaluated_package_sha256": "", "path": self.entry, "name": "Example",
                    "version": "1.0.0", "license": "MIT", "status": "needs-re-review",
                    "usage_eligibility": "reference-only", "effectiveness": ""}
        self.row.update(authored_metadata(self.skill))
        self.write("registry/skill-index-schema.json", json.dumps({"quality_dimensions": QUALITY}))
        self.save([self.skill], [self.row])

    def git(self, *args):
        return subprocess.check_output(["git", "-C", str(self.root), *args]).decode().strip()

    def write(self, path, content):
        p = self.root / path
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")

    def commit(self):
        self.git("add", ".")
        self.git("commit", "-qm", "fixture")
        return self.git("rev-parse", "HEAD")

    def save(self, skills, rows):
        self.write("registry/authored-skills-index.json", json.dumps({"skills": skills}))
        with (self.root / "registry/skills.csv").open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=FIELDS)
            writer.writeheader()
            writer.writerows(rows)
        self.commit()

    def report(self):
        return audit(self.root, self.git("rev-parse", "HEAD"))

    def test_unchanged_and_unrelated_commit(self):
        self.assertEqual(self.report()["reconciliation_required"], 0)
        self.write("README.md", "unrelated")
        self.commit()
        row = self.report()["records"][0]
        self.assertEqual(row["change"], "unchanged")
        self.assertEqual(row["package_sha256"], self.digest)
        self.assertEqual(row["evaluation_state"], "unassessed")

    def test_support_change_invalidates_evaluation(self):
        self.row["evaluated_package_sha256"] = self.digest
        self.save([self.skill], [self.row])
        self.write(self.package + "/reference.txt", "second\n")
        self.commit()
        row = self.report()["records"][0]
        self.assertEqual(row["change"], "package-changed")
        self.assertTrue(row["source_index_stale"])
        self.assertEqual(row["evaluation_state"], "stale-digest")
        self.assertNotEqual(row["package_sha256"], self.digest)
        self.assertEqual(row["skill_id"], self.row["skill_id"])

    def test_metadata_drift(self):
        self.skill["display_name"] = "New display name"
        self.save([self.skill], [self.row])
        row = self.report()["records"][0]
        self.assertEqual(row["change"], "metadata-changed")
        self.assertEqual(row["metadata_drift"], ["name"])

    def test_new_and_removed(self):
        self.save([self.skill], [])
        self.assertEqual(self.report()["records"][0]["change"], "new")
        self.save([], [self.row])
        self.assertEqual(self.report()["records"][0]["change"], "removed")

    def test_matching_digest_is_not_approval(self):
        self.row["evaluated_package_sha256"] = self.digest
        self.save([self.skill], [self.row])
        report = self.report()
        self.assertEqual(report["records"][0]["evaluation_state"], "matching-digest")
        self.assertEqual(report["approval"], "not-assessed")

    def test_unbound_quality_and_duplicate_rejected(self):
        self.row["effectiveness"] = "90"
        self.save([self.skill], [self.row])
        self.assertEqual(self.report()["records"][0]["evaluation_state"], "unbound-quality")
        self.save([self.skill], [self.row, self.row])
        with self.assertRaises(ValueError):
            self.report()

    def test_worktree_not_source(self):
        self.write(self.entry, "uncommitted")
        self.assertEqual(self.report()["records"][0]["change"], "unchanged")

    def test_reference_restriction_drift(self):
        self.row["usage_eligibility"] = "unassessed"
        self.save([self.skill], [self.row])
        self.assertIn("usage_eligibility", self.report()["records"][0]["metadata_drift"])


    def test_route_drift(self):
        self.skill["capability_paths"] = ["law/contracts", "business/risk"]
        self.save([self.skill], [self.row])
        row = self.report()["records"][0]
        self.assertEqual(row["change"], "metadata-changed")
        self.assertEqual(set(row["metadata_drift"]), {"category", "capability_domain", "capability_subdomain"})

    def test_evidence_path_drift(self):
        self.skill["verification_path"] = "registry/verification/replacement.yaml"
        self.save([self.skill], [self.row])
        row = self.report()["records"][0]
        self.assertEqual(row["change"], "metadata-changed")
        self.assertEqual(row["metadata_drift"], ["evidence"])

    def test_route_normalization_and_empty_classification(self):
        self.skill["capability_paths"] = [" law/contracts ", "law/contracts", "law/a/b", "", "finance"]
        self.row.update(authored_metadata(self.skill))
        self.assertEqual(json.loads(self.row["capability_domain"]), ["law", "finance"])
        self.assertEqual(json.loads(self.row["capability_subdomain"]), ["contracts", "a/b"])
        self.save([self.skill], [self.row])
        self.assertEqual(self.report()["reconciliation_required"], 0)
        self.skill.pop("capability_paths")
        self.row.update(authored_metadata(self.skill))
        self.assertEqual(self.row["capability_domain"], "[]")
        self.assertEqual(self.row["capability_subdomain"], "[]")
        self.save([self.skill], [self.row])
        self.assertEqual(self.report()["reconciliation_required"], 0)

    def test_formula_like_metadata(self):
        self.skill["display_name"] = "=not-a-formula"
        self.row.update(authored_metadata(self.skill))
        self.assertEqual(self.row["name"], "'=not-a-formula")
        self.save([self.skill], [self.row])
        self.assertEqual(self.report()["reconciliation_required"], 0)


if __name__ == "__main__":
    unittest.main()
