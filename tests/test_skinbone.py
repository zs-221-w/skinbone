"""Regression tests for skinbone's deterministic core.

Run from the skill root:
    python -m unittest discover -s tests -v
"""

import datetime
import json
import subprocess
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import audit_refs  # noqa: E402
import gallery  # noqa: E402
import query  # noqa: E402
import validate  # noqa: E402


class RepositoryHealthTests(unittest.TestCase):
    def test_skill_frontmatter_is_discoverable_and_bilingual(self):
        meta = query.parse_frontmatter((ROOT / "SKILL.md").read_text(encoding="utf-8"))
        self.assertEqual("skinbone", meta.get("name"))
        description = meta.get("description", "")
        self.assertIn("design tokens", description)
        self.assertIn("页面", description)
        self.assertLessEqual(len(description), 1024)

    def test_runtime_instructions_do_not_assume_workbuddy_home(self):
        for relative in ("SKILL.md", "references/skill-roles.md"):
            text = (ROOT / relative).read_text(encoding="utf-8")
            self.assertNotIn("~/.workbuddy", text, relative)

    def test_library_validates_structurally(self):
        # Use a far-future max age so this structural test does not fail merely
        # because a real card passed its 90-day re-verification reminder.
        issues, stats = validate.validate(
            ROOT, 10**6, 10**6, 10**6, today=datetime.date(2026, 12, 19)
        )
        self.assertEqual([], issues)
        self.assertGreaterEqual(stats["deep_cards"], 2)

    def test_reference_audit_is_clean(self):
        issues, _ = audit_refs.audit(ROOT, ROOT.parent, vendor_drift=False)
        self.assertEqual([], issues)

    def test_gallery_contains_every_deep_card_and_is_self_contained(self):
        cards, _ = gallery.load_cards(ROOT)
        page = gallery.build_html(ROOT)
        self.assertGreaterEqual(len(cards), 2)
        for card in cards:
            self.assertIn(card["id"], page)
        self.assertNotIn("<script src=", page)
        self.assertNotIn("<link rel=\"stylesheet\"", page)


class QueryJsonTests(unittest.TestCase):
    def run_json(self, *args):
        proc = subprocess.run(
            [sys.executable, str(SCRIPTS / "query.py"), *args, "--json"],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        self.assertEqual(0, proc.returncode, proc.stderr)
        try:
            return json.loads(proc.stdout)
        except ValueError:
            self.fail("--json did not return valid JSON for {}: {!r}".format(args, proc.stdout[:160]))

    def test_keyword_search_returns_json(self):
        data = self.run_json("深色 克制 技术感")
        ids = {card["id"] for card in data["matched"]}
        self.assertIn("linear-landing", ids)
        self.assertEqual(data["matched_count"], len(data["matched"]))
        self.assertNotIn("rules_text", data["matched"][0])

    def test_list_mode_returns_json(self):
        data = self.run_json("--list")
        self.assertEqual("list", data["mode"])
        self.assertEqual(data["pool"]["deep_cards"], data["deep_count"])
        self.assertEqual(data["deep_count"], len(data["matched"]))
        self.assertTrue(all(not card["is_draft"] for card in data["matched"]))

    def test_filter_only_mode_returns_structured_json(self):
        data = self.run_json("--scene", "landing")
        self.assertEqual("list", data["mode"])
        self.assertEqual(["landing"], data["filters"]["scene"])
        self.assertGreaterEqual(data["matched_count"], 2)
        self.assertTrue(all(card["scene"] == "landing" for card in data["matched"]))

        empty = self.run_json("--scene", "admin", "--slot", "table")
        self.assertEqual(0, empty["matched_count"])
        self.assertEqual([], empty["matched"])

    def test_tag_filter_applies_in_list_mode(self):
        data = self.run_json("--tag", "editorial")
        self.assertEqual(["editorial"], data["filters"]["tag"])
        self.assertEqual(["ponytail-dev"], [card["id"] for card in data["matched"]])

        listed = self.run_json("--list", "--tag", "editorial")
        self.assertEqual(["ponytail-dev"], [card["id"] for card in listed["matched"]])


class InstalledDirResolutionTests(unittest.TestCase):
    def test_explicit_directory_wins(self):
        explicit = ROOT / "custom-installed"
        self.assertEqual(explicit.resolve(), audit_refs.resolve_installed_dir(ROOT, str(explicit)))

    def test_auto_detects_candidate_with_most_companions(self):
        base = ROOT / "_virtual_skills"
        weak = base / "weak"
        strong = base / "agent-skills"
        existing = {
            weak / "frontend-design",
            strong / "frontend-design",
            strong / "ui-ux-pro-max",
        }
        with mock.patch.object(Path, "is_dir", autospec=True, side_effect=lambda path: path in existing):
            got = audit_refs.resolve_installed_dir(ROOT, candidates=[base / "missing", weak, strong])
        self.assertEqual(strong.resolve(), got)

    def test_no_companions_falls_back_without_raising(self):
        with mock.patch.object(Path, "is_dir", autospec=True, return_value=False):
            got = audit_refs.resolve_installed_dir(ROOT, candidates=[ROOT / "_virtual_empty"])
        self.assertIsInstance(got, Path)
        self.assertTrue(got.is_absolute())


if __name__ == "__main__":
    unittest.main()
