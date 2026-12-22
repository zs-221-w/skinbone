"""Regression tests for skinbone's deterministic core.

Run from the skill root:
    python -m unittest discover -s tests -v
"""

import argparse
import datetime
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import audit_refs  # noqa: E402
import feedback  # noqa: E402
import gallery  # noqa: E402
import query  # noqa: E402
import validate  # noqa: E402


def run_cli(script, *args, root=None):
    cmd = [sys.executable, str(SCRIPTS / script)]
    if root is not None:
        cmd.extend(["--skill-root", str(root)])
    cmd.extend(args)
    return subprocess.run(
        cmd,
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
    )


class TempLibraryMixin:
    def make_temp_library(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name) / "skinbone"
        shutil.copytree(ROOT / "references", root / "references")
        return root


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


class QueryIdTests(unittest.TestCase):
    def test_id_exact_select_does_not_depend_on_keyword_scoring(self):
        for card_id in ("linear-landing", "ponytail-dev"):
            proc = run_cli("query.py", "--id", card_id, "--json")
            self.assertEqual(0, proc.returncode, proc.stderr)
            data = json.loads(proc.stdout)
            self.assertEqual("id", data["mode"])
            self.assertEqual(card_id, data["id"])
            self.assertEqual([card_id], [card["id"] for card in data["matched"]])
            self.assertEqual(["精确匹配 ID"], data["matched"][0]["reasons"])

    def test_same_style_cards_never_cross_select_by_id(self):
        linear = json.loads(run_cli("query.py", "--id", "linear-landing", "--json").stdout)
        ponytail = json.loads(run_cli("query.py", "--id", "ponytail-dev", "--json").stdout)
        self.assertEqual("linear-landing", linear["matched"][0]["id"])
        self.assertEqual("ponytail-dev", ponytail["matched"][0]["id"])
        self.assertNotEqual(linear["matched"][0]["id"], ponytail["matched"][0]["id"])

    def test_id_wins_over_keyword_and_says_so(self):
        proc = run_cli("query.py", "ponytail-dev", "--id", "linear-landing", "--json")
        self.assertEqual(0, proc.returncode, proc.stderr)
        data = json.loads(proc.stdout)
        self.assertEqual(["linear-landing"], [card["id"] for card in data["matched"]])
        self.assertEqual("ponytail-dev", data["ignored_query"])
        self.assertIn("忽略关键词", proc.stderr)

    def test_missing_id_returns_nonzero_and_close_ids(self):
        proc = run_cli("query.py", "--id", "linear-land", "--json")
        self.assertNotEqual(0, proc.returncode)
        data = json.loads(proc.stdout)
        self.assertFalse(data["ok"])
        self.assertIn("linear-landing", data["close_ids"])

        text_proc = run_cli("query.py", "--id", "linear-land")
        self.assertNotEqual(0, text_proc.returncode)
        self.assertIn("相近 ID", text_proc.stderr or text_proc.stdout)

    def test_keyword_linear_still_finds_the_card_explainably(self):
        proc = run_cli("query.py", "Linear", "--json")
        self.assertEqual(0, proc.returncode, proc.stderr)
        data = json.loads(proc.stdout)
        self.assertEqual("linear-landing", data["matched"][0]["id"])

    def test_archived_card_is_flagged_and_not_exported_by_default(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "skinbone"
            shutil.copytree(ROOT / "references", root / "references")
            archived_dir = root / "references" / "patterns" / "archived"
            archived_dir.mkdir(parents=True)
            raw = (root / "references" / "patterns" / "linear-landing.md").read_text(encoding="utf-8")
            raw = raw.replace("id: linear-landing", "id: old-landing").replace("status: active", "status: archived")
            (archived_dir / "old-landing.md").write_text(raw, encoding="utf-8")

            found = run_cli("query.py", "--id", "old-landing", "--json", root=root)
            self.assertEqual(0, found.returncode, found.stderr)
            data = json.loads(found.stdout)
            self.assertTrue(data["matched"][0]["archived"])
            self.assertIn("已归档", found.stderr)

            refused = run_cli("query.py", "--id", "old-landing", "--tokens", "css", root=root)
            self.assertNotEqual(0, refused.returncode)
            self.assertIn("归档", refused.stderr)
            allowed = run_cli("query.py", "--id", "old-landing", "--tokens", "css", "--include-archived", root=root)
            self.assertEqual(0, allowed.returncode, allowed.stderr)


class SafeWriteAndScaffoldTests(unittest.TestCase):
    def test_tokens_out_refuses_overwrite_without_force(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "nested" / "tokens.css"
            first = run_cli("query.py", "--id", "linear-landing", "--tokens", "css", "--out", str(out))
            self.assertEqual(0, first.returncode, first.stderr)
            self.assertTrue(out.exists())

            original = b"/* original bytes keep */\n"
            out.write_bytes(original)
            second = run_cli("query.py", "--id", "linear-landing", "--tokens", "css", "--out", str(out))
            self.assertNotEqual(0, second.returncode)
            self.assertEqual(original, out.read_bytes())
            self.assertIn("--force", second.stderr)

            forced = run_cli("query.py", "--id", "linear-landing", "--tokens", "css", "--out", str(out), "--force")
            self.assertEqual(0, forced.returncode, forced.stderr)
            self.assertTrue(out.read_text(encoding="utf-8").startswith("/* design tokens"))
            self.assertNotEqual(original, out.read_bytes())

    def test_persist_creates_scaffold_and_never_overwrites_on_rerun(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp) / "my-project"
            args = ("--id", "linear-landing", "--persist", str(project), "-p", "My Project", "--page", "home")
            first = run_cli("query.py", *args)
            self.assertEqual(0, first.returncode, first.stderr)
            base = project / "design-system" / "my-project"
            files = [base / "MASTER.md", base / "tokens.css", base / "tokens.json", base / "pages" / "home.md"]
            for path in files:
                self.assertTrue(path.exists(), path)
            master = (base / "MASTER.md").read_text(encoding="utf-8")
            self.assertIn("脚手架", master)
            self.assertIn("不是已完成的设计规范", master)
            combined = first.stderr + first.stdout
            self.assertIn("COMPONENTS.md", combined)
            self.assertIn("UX-RULES.md", combined)
            self.assertNotIn("设计规范已完成", combined)

            snapshot = {path: path.read_bytes() for path in files}
            second = run_cli("query.py", *args)
            self.assertNotEqual(0, second.returncode)
            self.assertIn("--force", second.stderr)
            for path in files:
                self.assertEqual(snapshot[path], path.read_bytes(), path)

            forced = run_cli("query.py", *args, "--force")
            self.assertEqual(0, forced.returncode, forced.stderr)


class FeedbackTrustTests(TempLibraryMixin, unittest.TestCase):
    def test_log_defaults_to_unrated_and_blocks_unverified_success(self):
        root = self.make_temp_library()
        card_path = root / "references" / "patterns" / "linear-landing.md"
        index_path = root / "references" / "index.md"

        logged = run_cli("feedback.py", "log", "linear-landing", "--project", "My Site",
                         "--purpose", "首页", "--taken", "取 4 条规则", "--feedback", "刚生成", root=root)
        self.assertEqual(0, logged.returncode, logged.stderr)
        card_text = card_path.read_text(encoding="utf-8")
        self.assertIn("| 未评 |", card_text)
        self.assertEqual("2", query.load_index(index_path.read_text(encoding="utf-8"))["linear-landing"]["use_count"])

        card_before = card_path.read_bytes()
        index_before = index_path.read_bytes()
        blocked = run_cli("feedback.py", "log", "linear-landing", "--project", "My Site",
                          "--purpose", "首页", "--taken", "取 4 条规则", "--result", "success",
                          "--feedback", "模型自己觉得不错", root=root)
        self.assertNotEqual(0, blocked.returncode)
        self.assertIn("--verified-by", blocked.stderr)
        self.assertEqual(card_before, card_path.read_bytes())
        self.assertEqual(index_before, index_path.read_bytes())

        verified = run_cli("feedback.py", "log", "linear-landing", "--project", "My Site",
                           "--purpose", "首页", "--taken", "取 4 条规则", "--result", "success",
                           "--verified-by", "user", "--evidence", "用户确认已采用",
                           "--feedback", "用户说这版可以", root=root)
        self.assertEqual(0, verified.returncode, verified.stderr)
        self.assertIn("| 成功 | user | 用户确认已采用 |", card_path.read_text(encoding="utf-8"))

    def test_unverified_success_never_counts_toward_proven(self):
        root = self.make_temp_library()
        card_path = root / "references" / "patterns" / "linear-landing.md"
        index_path = root / "references" / "index.md"
        card_text = card_path.read_text(encoding="utf-8")
        rows = feedback.parse_usage_rows(card_text)
        for project in ("旧项目A", "旧项目B"):
            rows.append({
                "date": "2026-12-19", "project": project, "purpose": "首页",
                "taken": "取规则", "result": "成功", "verified_by": "", "evidence": "",
                "feedback": "旧记录未验证", "issues": [],
            })
        new_card = feedback.frontmatter_replace(card_text, "use_count", len(rows))
        new_card = feedback.set_usage_rows(new_card, rows)
        new_index = feedback.update_index(index_path.read_text(encoding="utf-8"), "linear-landing", use_count=len(rows))
        card_path.write_text(new_card, encoding="utf-8", newline="\n")
        index_path.write_text(new_index, encoding="utf-8", newline="\n")

        data = feedback.review_data(root)
        self.assertEqual([], data["suggestions"]["promote"])
        self.assertIn("linear-landing", [item["id"] for item in data["suggestions"]["unverified_success"]])
        st = next(card for card in data["cards"] if card["id"] == "linear-landing")
        self.assertEqual(0, st["success"])
        self.assertEqual(2, st["unverified_success"])
        with self.assertRaises(ValueError):
            feedback.cmd_promote(root, SimpleNamespace(card="linear-landing", to="proven", force=False))

    def test_verified_success_in_two_projects_suggests_and_promotes(self):
        root = self.make_temp_library()
        for project in ("项目甲", "项目乙"):
            proc = run_cli("feedback.py", "log", "linear-landing", "--project", project,
                           "--purpose", "首页", "--taken", "取规则", "--result", "success",
                           "--verified-by", "test", "--evidence", "https://example.test/acceptance",
                           "--feedback", "验收通过", root=root)
            self.assertEqual(0, proc.returncode, proc.stderr)
        data = feedback.review_data(root)
        self.assertIn("linear-landing", [item["id"] for item in data["suggestions"]["promote"]])

    def test_failed_feedback_write_rolls_back_card_and_index(self):
        root = self.make_temp_library()
        card_path = root / "references" / "patterns" / "linear-landing.md"
        index_path = root / "references" / "index.md"
        card_before = card_path.read_bytes()
        index_before = index_path.read_bytes()
        args = argparse.Namespace(
            card="linear-landing", project="My Site", purpose="首页", taken="取规则",
            result="unrated", verified_by="", evidence="", feedback="写入失败测试",
            issue=[], date="2026-12-20",
        )
        real_replace = os.replace
        calls = {"count": 0}

        def flaky_replace(src, dst):
            calls["count"] += 1
            if calls["count"] == 2:
                raise OSError("injected replace failure")
            return real_replace(src, dst)

        with mock.patch("query.os.replace", side_effect=flaky_replace):
            with self.assertRaises(OSError):
                feedback.cmd_log(root, args)
        self.assertEqual(card_before, card_path.read_bytes())
        self.assertEqual(index_before, index_path.read_bytes())
        self.assertEqual([], list(card_path.parent.glob("*.tmp")))


class ReadmeConsistencyTests(unittest.TestCase):
    def test_readme_index_and_actual_card_counts_match(self):
        cards, _ = query.load_deep_cards(ROOT)
        active = [card for card in cards if not card["archived"]]
        index = query.load_index((ROOT / "references" / "index.md").read_text(encoding="utf-8"))
        self.assertEqual(len(active), len(index))
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        match = validate.README_STATS_RE.search(readme)
        self.assertIsNotNone(match)
        block = match.group(1)
        self.assertIn("{} 张".format(len(active)), block)
        for card_id in index:
            self.assertIn("`{}`".format(card_id), block)

    def test_stale_readme_block_is_an_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "README.md").write_text(
                "<!-- stats:start -->\nold counts\n<!-- stats:end -->\n", encoding="utf-8")
            issues = []
            validate.check_readme(Path(tmp), "new block", issues)
            self.assertEqual(1, len(issues))
            self.assertEqual("ERROR", issues[0]["level"])
            self.assertIn("sync_readme.py", issues[0]["message"])


class BilingualDocsTests(unittest.TestCase):
    def test_bilingual_readmes_link_each_other_and_same_card_counts(self):
        zh = (ROOT / "README.md").read_text(encoding="utf-8")
        en = (ROOT / "README.en.md").read_text(encoding="utf-8")
        self.assertIn("README.en.md", zh)
        self.assertIn("README.md", en)
        for doc in (zh, en):
            self.assertIn("CONTRIBUTING.md", doc)
            self.assertIn("CODE_OF_CONDUCT.md", doc)
            self.assertIn("[MIT License](LICENSE)", doc)
        cards, _ = query.load_deep_cards(ROOT)
        active = [card for card in cards if not card["archived"]]
        match = validate.README_STATS_RE.search(en)
        self.assertIsNotNone(match)
        block = match.group(1)
        self.assertIn("{} (".format(len(active)), block)
        for card in active:
            self.assertIn("`{}`".format(card["id"]), block)

    def test_stale_english_readme_block_is_an_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "README.en.md").write_text(
                "<!-- stats:start -->\nold counts\n<!-- stats:end -->\n", encoding="utf-8")
            issues = []
            validate.check_readme_en(Path(tmp), "new block", issues)
            self.assertEqual(1, len(issues))
            self.assertEqual("ERROR", issues[0]["level"])
            self.assertIn("sync_readme.py", issues[0]["message"])
        with tempfile.TemporaryDirectory() as tmp:
            issues = []
            validate.check_readme_en(Path(tmp), "new block", issues)
            self.assertEqual([], issues)

    def test_github_community_files_present(self):
        files = [
            "LICENSE",
            "CONTRIBUTING.md",
            "CODE_OF_CONDUCT.md",
            ".github/PULL_REQUEST_TEMPLATE.md",
            ".github/ISSUE_TEMPLATE/config.yml",
            ".github/ISSUE_TEMPLATE/feed-a-site.yml",
            ".github/ISSUE_TEMPLATE/new-card.yml",
            ".github/ISSUE_TEMPLATE/bug-report.yml",
        ]
        for rel in files:
            self.assertTrue((ROOT / rel).is_file(), rel)
        contributing = (ROOT / "CONTRIBUTING.md").read_text(encoding="utf-8")
        self.assertIn("## English", contributing)
        self.assertIn("## 简体中文", contributing)
        for name in ("feed-a-site.yml", "new-card.yml", "bug-report.yml"):
            text = (ROOT / ".github" / "ISSUE_TEMPLATE" / name).read_text(encoding="utf-8")
            self.assertIn("name:", text)
            self.assertIn("body:", text)


if __name__ == "__main__":
    unittest.main()
