#!/usr/bin/env python3
"""Native temporary-Git regression tests; no external network or skill execution."""
import csv
import hashlib
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
import reviewed_package
from index_freshness import audit, authored_metadata, package_digest, reconcile, stable_id

QUALITY = ["effectiveness"]
QUALIFICATION = ["usage_eligibility", "security_gate", "evidence_maturity"]
AVAILABILITY = ["availability_status", "rights_use"]
FIELDS = ["origin", "record_role", "record_id", "skill_id", "index_row_id", "tree", "blob",
          "package_sha256", "evaluated_package_sha256", "path", "name", "version", "license",
          "status", "usage_eligibility", "category", "category_basis", "classification_basis",
          "capability_domain", "capability_subdomain", "evidence", "revision", "revision_id", "repository",
          "kind", "description", "review_snapshot", "quality_evidence", "inventory", "review_scope",
          "legacy_score", "legacy_decision", "security_gate", "evidence_maturity",
          "availability_status", "rights_use"] + QUALITY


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
        self.write(self.entry, "---\nname: example\ndescription: >-\n  Example package.\n---\n# Example\n")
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
        self.write("registry/skill-index-schema.json", json.dumps({"quality_dimensions": QUALITY, "qualification": QUALIFICATION, "availability": AVAILABILITY}))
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


    def candidate(self):
        raw, summary = reconcile(self.root, self.git("rev-parse", "HEAD"))
        import io
        return raw, list(csv.DictReader(io.StringIO(raw.decode(), newline=""))), summary

    def test_reconcile_noop_exact_bytes(self):
        raw, _, summary = self.candidate()
        self.assertEqual(raw, (self.root / "registry/skills.csv").read_bytes())
        self.assertEqual(summary["changed"], 0)

    def test_reconcile_changed_support_archives_quality(self):
        self.row.update(evaluated_package_sha256=self.digest, effectiveness="90",
                        quality_evidence="old-receipt", usage_eligibility="approved")
        self.save([self.skill], [self.row])
        self.write(self.package + "/reference.txt", "changed\n")
        self.commit()
        with self.assertRaisesRegex(ValueError, "pins stale"):
            self.candidate()
        self.skill["package_tree_sha"] = self.git("rev-parse", "HEAD:" + self.package)
        self.save([self.skill], [self.row])
        _, rows, summary = self.candidate()
        self.assertEqual(summary["archived"], 1)
        self.assertEqual(summary["added"], 1)
        old, new = rows
        self.assertEqual(old["record_role"], "evidence-only")
        self.assertEqual(old["effectiveness"], "90")
        self.assertIn(self.row["index_row_id"], old["review_snapshot"])
        self.assertEqual(new["skill_id"], old["skill_id"])
        self.assertNotEqual(new["package_sha256"], old["package_sha256"])
        self.assertEqual(new["evaluated_package_sha256"], "")
        self.assertEqual(new["effectiveness"], "")
        self.assertEqual(new["usage_eligibility"], "reference-only")
        self.assertEqual(new["description"], "Example package.")

    def test_reconcile_removed_preserves_evidence(self):
        self.save([], [self.row])
        _, rows, summary = self.candidate()
        self.assertEqual(summary["archived"], 1)
        self.assertEqual(summary["added"], 0)
        self.assertEqual(rows[0]["record_role"], "evidence-only")

    def test_reconcile_new_and_external_bytes(self):
        external = dict(self.row, origin="external", record_id="foreign",
                        index_row_id=hashlib.sha256(b"foreign").hexdigest(),
                        name='Foreign, "quoted"')
        self.save([self.skill], [external])
        before = (self.root / "registry/skills.csv").read_bytes()
        raw, rows, summary = self.candidate()
        self.assertTrue(raw.startswith(before))
        self.assertEqual(summary["added"], 1)
        self.assertEqual(rows[1]["record_role"], "candidate")
        self.assertEqual(rows[1]["usage_eligibility"], "reference-only")

    def test_reconcile_route_change_retains_bound_quality(self):
        self.row.update(evaluated_package_sha256=self.digest, effectiveness="90",
                        quality_evidence="exact-receipt")
        self.skill["capability_paths"] = ["business/risk"]
        self.save([self.skill], [self.row])
        _, rows, _ = self.candidate()
        self.assertEqual(rows[1]["effectiveness"], "90")
        self.assertEqual(rows[1]["evaluated_package_sha256"], self.digest)
        self.assertEqual(rows[1]["category"], "business/risk")

    def test_reconcile_stale_digest_no_inheritance(self):
        self.row.update(evaluated_package_sha256="a" * 64, effectiveness="99",
                        quality_evidence="old-receipt")
        self.save([self.skill], [self.row])
        _, rows, _ = self.candidate()
        self.assertEqual(rows[0]["effectiveness"], "99")
        self.assertEqual(rows[1]["effectiveness"], "")
        self.assertEqual(rows[1]["evaluated_package_sha256"], "")


    def accept_candidate(self):
        raw, rows, summary = self.candidate()
        (self.root / "registry/skills.csv").write_bytes(raw)
        self.commit()
        return rows, summary

    def test_reconcile_reverted_rejected_content(self):
        self.row["usage_eligibility"] = "rejected"
        self.save([self.skill], [self.row])
        self.write(self.package + "/reference.txt", "second\n")
        self.commit()
        self.skill["package_tree_sha"] = self.git("rev-parse", "HEAD:" + self.package)
        self.save([self.skill], [self.row])
        rows, _ = self.accept_candidate()
        self.assertEqual(rows[-1]["usage_eligibility"], "reference-only")
        self.write(self.package + "/reference.txt", "first\n")
        self.commit()
        self.skill["package_tree_sha"] = self.tree
        self.save([self.skill], rows)
        rows, _ = self.accept_candidate()
        self.assertEqual(rows[-1]["package_sha256"], self.digest)
        self.assertEqual(rows[-1]["usage_eligibility"], "rejected")
        self.assertEqual(rows[-1]["evaluated_package_sha256"], "")
        self.assertEqual(self.report()["reconciliation_required"], 0)

    def test_reconcile_readded_rejected_content(self):
        self.row["usage_eligibility"] = "rejected"
        self.save([], [self.row])
        archived, _ = self.accept_candidate()
        self.assertEqual(archived[0]["usage_eligibility"], "historical-only")
        self.save([self.skill], archived)
        rows, _ = self.accept_candidate()
        self.assertEqual(rows[-1]["usage_eligibility"], "rejected")
        self.assertEqual(self.report()["reconciliation_required"], 0)

    def test_reconcile_readded_retired_content_holds(self):
        self.row["usage_eligibility"] = "retired"
        self.save([], [self.row])
        archived, _ = self.accept_candidate()
        self.save([self.skill], archived)
        with self.assertRaisesRegex(ValueError, "retired authored identity"):
            self.candidate()

    def test_reconcile_unresolved_archive_fails_closed(self):
        self.row["usage_eligibility"] = "rejected"
        self.save([], [self.row])
        archived, _ = self.accept_candidate()
        archived[0]["review_snapshot"] = "missing"
        self.save([self.skill], archived)
        with self.assertRaisesRegex(ValueError, "unresolved historical eligibility"):
            self.candidate()

    def test_reconcile_archive_identity_mismatch_fails_closed(self):
        self.row["usage_eligibility"] = "rejected"
        self.save([], [self.row])
        archived, _ = self.accept_candidate()
        archived[0]["package_sha256"] = "a" * 64
        self.save([self.skill], archived)
        with self.assertRaisesRegex(ValueError, "historical eligibility identity mismatch"):
            self.candidate()


    def test_reconcile_append_after_unterminated_external_row(self):
        external = dict(self.row, origin="external", record_id="foreign",
                        index_row_id=hashlib.sha256(b"foreign").hexdigest(),
                        name='Foreign, "quoted"\nmultiline')
        self.save([self.skill], [external])
        path = self.root / "registry/skills.csv"
        before = path.read_bytes().rstrip(b"\r\n")
        path.write_bytes(before)
        self.commit()
        raw, rows, summary = self.candidate()
        self.assertTrue(raw.startswith(before + b"\n"))
        # DictWriter supplies empty cells for fields absent from the fixture.
        # Compare the full decoded original record, not the sparse input dict.
        import io
        original = list(csv.DictReader(io.StringIO(before.decode("utf-8"), newline=""), strict=True))
        self.assertEqual(len(original), 1)
        self.assertEqual(rows[0], original[0])
        self.assertEqual(len(rows), 2)
        self.assertEqual(summary["added"], 1)
        self.accept_candidate()
        self.assertEqual(self.report()["reconciliation_required"], 0)

    def test_reconcile_unterminated_noop_preserves_bytes(self):
        path = self.root / "registry/skills.csv"
        before = path.read_bytes().rstrip(b"\r\n")
        path.write_bytes(before)
        self.commit()
        raw, rows, summary = self.candidate()
        self.assertEqual(raw, before)
        self.assertEqual(len(rows), 1)
        self.assertEqual(summary["changed"], 0)

    def test_reconcile_append_after_unterminated_header(self):
        self.save([self.skill], [])
        path = self.root / "registry/skills.csv"
        before = path.read_bytes().rstrip(b"\r\n")
        path.write_bytes(before)
        self.commit()
        raw, rows, summary = self.candidate()
        self.assertTrue(raw.startswith(before + b"\n"))
        self.assertEqual(len(rows), 1)
        self.assertEqual(summary["added"], 1)


    def test_reconcile_preserves_physical_separators_and_unicode(self):
        external = dict(self.row, origin="external", record_id="foreign",
                        index_row_id=hashlib.sha256(b"foreign").hexdigest(),
                        name='Foreign, "quoted"\r\nline\u2028separator')
        self.save([self.skill], [external, self.row])
        path = self.root / "registry/skills.csv"
        original = path.read_bytes()
        import io
        stream = io.StringIO(original.decode(), newline="")
        reader = csv.DictReader(stream, strict=True)
        fields = reader.fieldnames
        header_end = stream.tell()
        next(reader)
        external_end = stream.tell()
        text = original.decode()
        source = text[:header_end] + "\r\n" + text[header_end:external_end] + "\n" + text[external_end:] + "\r\n"
        path.write_bytes(source.encode())
        self.commit()
        self.write(self.package + "/reference.txt", "changed\n")
        self.commit()
        self.skill["package_tree_sha"] = self.git("rev-parse", "HEAD:" + self.package)
        # Update the manifest without reserializing the original CSV.
        self.write("registry/authored-skills-index.json", json.dumps({"skills": [self.skill]}))
        self.commit()
        raw, rows, summary = self.candidate()
        self.assertTrue(raw.startswith((text[:header_end] + "\r\n" + text[header_end:external_end] + "\n").encode()))
        self.assertEqual(rows[0]["name"], external["name"])
        self.assertEqual(rows[1]["record_role"], "evidence-only")
        self.assertEqual(summary["added"], 1)
        self.accept_candidate()
        self.assertEqual(self.report()["reconciliation_required"], 0)


class ReviewedPackageTests(unittest.TestCase):
    """An outside review counts only for the exact reviewed content. Inert fixtures, local Git only."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        base = Path(self.tmp.name)
        self.root, self.up, self.copy = base / "library", base / "sources/owner__repo.git", base / "copy"
        self.up.mkdir(parents=True)
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.email", "fixture@example.invalid")
        self.git("config", "user.name", "Fixture")
        (self.up / "skills/demo/tools").mkdir(parents=True)
        (self.up / "skills/demo/SKILL.md").write_text("---\nname: demo\ndescription: Demo.\n---\n# Demo\n", encoding="utf-8")
        (self.up / "skills/demo/tools/show.sh").write_text("echo ready\n", encoding="utf-8")
        (self.up / "skills/demo/tools.md").write_text("Sorts before the folder.\n", encoding="utf-8")
        self.first = self.commit()
        self.git("tag", "v1")
        self.record(package_tree_sha=self.git("rev-parse", "HEAD:skills/demo"))
        self.save({})
        candidate, self.bound = reviewed_package.bind(self.root, ["source/demo"], self.up.parent)
        (self.root / "registry/skills.csv").write_bytes(candidate)
        shutil.copytree(self.up / "skills/demo", self.copy)

    def git(self, *args):
        return subprocess.check_output(["git", "-C", str(self.up), *args]).decode().strip()

    def commit(self):
        self.git("add", ".")
        self.git("commit", "-qm", "fixture")
        return self.git("rev-parse", "HEAD")

    def record(self, **changes):
        fields = {"fingerprint_algorithm": "git-blob-sha1", "verification_status": "verified",
                  "source_snapshot_revision": self.first,
                  "content_blob_sha": self.git("rev-parse", self.first + ":skills/demo/SKILL.md"), **changes}
        path = self.root / "registry/verification/source/demo.yaml"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(f"{k}: {v}\n" for k, v in fields.items() if v), encoding="utf-8")

    def save(self, changes):
        path = self.root / "registry/skills.csv"
        row = dict.fromkeys(FIELDS, "")
        if path.exists():
            with path.open(encoding="utf-8", newline="") as stream:
                row = next(csv.DictReader(stream))
        else:
            row.update(origin="external", record_role="candidate", record_id="source/demo", repository="owner/repo",
                       path="skills/demo/SKILL.md", revision=self.first, usage_eligibility="unassessed")
        row.update(changes)
        with path.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=FIELDS, lineterminator="\n")
            writer.writeheader()
            writer.writerow(row)

    def state(self, **offer):
        result = reviewed_package.check(self.root, "source/demo", **(offer or {"package": self.copy}))
        return result["state"], result["reason"]

    def void(self, reason, **offer):
        self.assertEqual(self.state(**offer), ("void", reason))

    def at(self, commit):
        return {"repository": self.up, "commit": commit}

    def test_exact_content_matches_on_disk_and_in_git(self):
        self.assertEqual(self.bound, {"source/demo": "bound"})
        self.assertEqual(self.state(), ("matches-review", "exact-content"))
        self.assertEqual(self.state(**self.at(self.first)), ("matches-review", "exact-content"))

    def test_any_change_to_the_package_voids_the_review(self):
        def edit_entry(): (self.copy / "SKILL.md").write_text("One more step.\n")
        def edit_helper(): (self.copy / "tools/show.sh").write_text("echo changed\n")
        def add_helper(): (self.copy / "tools/new.sh").write_text("echo new\n")
        def add_hidden(): (self.copy / ".extra").write_text("")
        def remove(): (self.copy / "tools.md").unlink()
        def rename(): (self.copy / "tools.md").rename(self.copy / "notes.md")
        def mode(): (self.copy / "tools/show.sh").chmod(0o755)
        for change in (edit_entry, edit_helper, add_helper, add_hidden, remove, rename, mode):
            with self.subTest(change=change.__name__):
                shutil.rmtree(self.copy)
                shutil.copytree(self.up / "skills/demo", self.copy)
                change()
                self.void("content-changed")

    def test_a_link_cannot_be_checked(self):
        os.symlink("SKILL.md", self.copy / "link.md")
        self.void("cannot-check-package-member")

    def test_upstream_moves_after_the_review(self):
        (self.up / "skills/demo/tools/show.sh").write_text("echo later\n", encoding="utf-8")
        later = self.commit()
        self.git("tag", "-f", "v1")
        self.void("content-changed", **self.at(later))
        for name in ("main", "v1", "HEAD", self.first[:12]):
            with self.subTest(name=name):
                self.void("source-not-an-exact-commit", **self.at(name))
        self.assertEqual(self.state(**self.at(self.first))[0], "matches-review")

    def test_unrelated_upstream_commit_keeps_the_review(self):
        (self.up / "README.md").write_text("Other work.\n", encoding="utf-8")
        self.assertEqual(self.state(**self.at(self.commit()))[0], "matches-review")

    def test_unreachable_source_or_folder(self):
        self.void("package-unreachable", **self.at("0" * 40))
        self.void("package-unreachable", package=self.copy / "absent")
        self.git("rm", "-qr", "skills/demo")
        self.void("package-unreachable", **self.at(self.commit()))

    def test_missing_or_broken_hash(self):
        self.save({"evaluated_package_sha256": ""})
        self.void("no-reviewed-hash")
        self.assertEqual(reviewed_package.audit(self.root), {"bound": [], "void": {"no-reviewed-hash": ["source/demo"]}})
        self.save({"evaluated_package_sha256": "abc"})
        self.void("reviewed-hash-invalid")

    def test_index_that_moved_on_without_a_new_review(self):
        self.save({"package_sha256": "1" * 64})
        self.void("content-changed")
        self.save({"revision": "2" * 40})
        self.void("index-and-review-disagree")

    def test_only_positive_reviews_can_match(self):
        for status in ("rejected", "stale", "retired", "unverified", ""):
            with self.subTest(status=status):
                self.record(verification_status=status)
                self.void("not-verified")
        self.assertEqual(reviewed_package.check(self.root, "source/absent", package=self.copy)["state"], "void")
        self.assertEqual(reviewed_package.check(self.root, "../../x", package=self.copy)["reason"], "no-review-record")

    def test_no_hash_for_a_review_that_does_not_cover_the_package(self):
        cases = {"review-names-entry-file-only": {}, "review-fingerprint-differs": {"package_tree_sha": "3" * 40},
                 "not-verified": {"verification_status": "rejected"}}
        for reason, changes in cases.items():
            with self.subTest(reason=reason):
                self.record(**changes)
                candidate, report = reviewed_package.bind(self.root, ["source/demo"], self.up.parent)
                self.assertEqual(report, {"source/demo": reason})
                row = next(csv.DictReader(candidate.decode().splitlines()))
                self.assertEqual((row["package_sha256"], row["evaluated_package_sha256"]), ("", ""))


class ReviewedPackageListTests(unittest.TestCase):
    def test_short_list_matches_the_index(self):
        root = Path(__file__).resolve().parents[1]
        self.assertEqual((root / reviewed_package.VIEW).read_text(encoding="utf-8"), reviewed_package.view(root))


if __name__ == "__main__":
    unittest.main()
