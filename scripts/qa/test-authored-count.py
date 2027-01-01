"""Regression tests for check-authored-count.py; offline, temp copies only."""
import importlib.util
import shutil
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location("check_authored_count", ROOT / "scripts/qa/check-authored-count.py")
checker = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(checker)
FILES = ("README.md", "ROADMAP.md", "registry/authored-skills-index.json",
         "registry/governed-review-name-index.json", "registry/skills.csv")


class AuthoredCountTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="skillz-count-"))
        self.addCleanup(shutil.rmtree, self.tmp, True)
        for name in FILES:
            (self.tmp / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / name, self.tmp / name)
        for skill in (ROOT / "skills/authored").glob("*/SKILL.md"):
            target = self.tmp / "skills/authored" / skill.parent.name
            target.mkdir(parents=True)
            (target / "SKILL.md").write_text("fixture\n", encoding="utf-8")

    def problems(self):
        return checker.check(self.tmp)[0]

    def test_repository_counts_are_aligned(self):
        self.assertEqual(checker.check(ROOT)[0], [])
        self.assertEqual(self.problems(), [])

    def test_stale_marked_markdown_count_fails(self):
        roadmap = self.tmp / "ROADMAP.md"
        text = roadmap.read_text(encoding="utf-8")
        expected = checker.check(ROOT)[1]
        roadmap.write_text(text.replace(f"authored-count -->{expected}<", "authored-count -->48<", 1), encoding="utf-8")
        self.assertTrue(any("ROADMAP.md states '48'" in p for p in self.problems()))

    def test_removed_marker_fails(self):
        readme = self.tmp / "README.md"
        readme.write_text(readme.read_text(encoding="utf-8").replace("authored-count", "count"), encoding="utf-8")
        self.assertTrue(any("README.md has no authored-count marker" in p for p in self.problems()))

    def test_unindexed_package_directory_fails(self):
        extra = self.tmp / "skills/authored/new-unindexed-skill"
        extra.mkdir()
        (extra / "SKILL.md").write_text("fixture\n", encoding="utf-8")
        self.assertTrue(any("new-unindexed-skill" in p for p in self.problems()))

    def test_stale_name_index_fails(self):
        path = self.tmp / "registry/governed-review-name-index.json"
        expected = checker.check(ROOT)[1]
        path.write_text(path.read_text(encoding="utf-8").replace(f"{expected} current authored", "44 current authored", 1), encoding="utf-8")
        self.assertTrue(any("says 44 current authored" in p for p in self.problems()))


if __name__ == "__main__":
    unittest.main()
