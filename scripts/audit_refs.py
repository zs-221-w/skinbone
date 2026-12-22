#!/usr/bin/env python3
"""Audit file references, script health, gallery freshness and vendor drift.

Usage:
    python audit_refs.py [--skill-root DIR] [--vendor-drift] [--installed-dir DIR] [--json]

Checks:
  1. Internal paths mentioned in SKILL.md / README.md / README.en.md /
     CONTRIBUTING.md / CODE_OF_CONDUCT.md / references/*.md / templates/*.md /
     .github/PULL_REQUEST_TEMPLATE.md (references/..., scripts/..., templates/...,
     vendor/..., evals/..., assets/... plus root files) exist on disk.
  2. Relative markdown links in those docs resolve (relative to the file or
     to the skill root).
  3. Every scripts/*.py compiles.
  4. gallery.html exists, is newer than the library sources, and mentions
     every deep card id from references/index.md.
  5. evals/evals.json is valid JSON and its skill_name matches SKILL.md.
  6. --vendor-drift: each snapshot listed in vendor/versions.md is compared
     file-by-file with the installed skill under the auto-detected skills
     directory (sibling of this skill first, then common agent skill roots,
     or --installed-dir), reporting files only in vendor / only installed /
     changed. No network access is used.

Exit code 0 when there are no errors (warnings do not fail), 1 otherwise.
Only the Python standard library is used.
"""

import argparse
import ast
import hashlib
import json
import os
import re
import sys
from pathlib import Path

from query import load_index, out, parse_frontmatter

PREFIX_RE = re.compile(
    r"(?<![/\\:.\w])((?:references|scripts|templates|vendor|evals|assets)/[\w./\u4e00-\u9fff-]+)"
)
ROOT_FILE_RE = re.compile(
    r"(?<![/\\:.\w])(SKILL\.md|README\.en\.md|README\.md|CONTRIBUTING\.md|CODE_OF_CONDUCT\.md|LICENSE|gallery\.html)"
)
MD_LINK_RE = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")
SKIP_PATH_CHARS = set("<>*{}")


def add(issues, level, subject, message):
    issues.append({"level": level, "subject": subject, "message": message})


def line_of(text, pos):
    return text.count("\n", 0, pos) + 1


def doc_files(root):
    files = [
        root / "SKILL.md",
        root / "README.md",
        root / "README.en.md",
        root / "CONTRIBUTING.md",
        root / "CODE_OF_CONDUCT.md",
        root / ".github" / "PULL_REQUEST_TEMPLATE.md",
    ]
    for sub in ("references", "templates"):
        base = root / sub
        if base.is_dir():
            files.extend(sorted(base.glob("*.md")))
    return [p for p in files if p.exists()]


def check_path_refs(root, files, issues):
    checked = set()
    for path in files:
        rel = path.relative_to(root).as_posix()
        text = path.read_text(encoding="utf-8")
        for pattern in (PREFIX_RE, ROOT_FILE_RE):
            for match in pattern.finditer(text):
                token = match.group(1).rstrip(".,;:、，。；：）)")
                if not token or token in checked:
                    continue
                if any(ch in SKIP_PATH_CHARS for ch in token):
                    continue
                # Drop url fragments/anchors and trailing markdown emphasis.
                token = token.split("#", 1)[0].rstrip("_")
                if not token or token in checked:
                    continue
                checked.add(token)
                target = root / token
                if not target.exists():
                    add(issues, "ERROR", "{}:{}".format(rel, line_of(text, match.start())),
                        "引用的路径不存在：{}".format(token))
    return len(checked)


def check_md_links(root, files, issues):
    for path in files:
        rel = path.relative_to(root).as_posix()
        text = path.read_text(encoding="utf-8")
        for match in MD_LINK_RE.finditer(text):
            target = match.group(1).strip()
            if not target or target.startswith(("http://", "https://", "mailto:", "#", "tel:", "data:")):
                continue
            if target.startswith(("/", "\\")) or re.match(r"^[a-zA-Z]:", target):
                continue
            clean = target.split("#", 1)[0]
            if not clean or any(ch in SKIP_PATH_CHARS for ch in clean):
                continue
            candidates = [path.parent / clean, root / clean]
            if not any(c.exists() for c in candidates):
                add(issues, "ERROR", "{}:{}".format(rel, line_of(text, match.start())),
                    "markdown 链接指向不存在的文件：{}".format(target))


def check_scripts(root, issues):
    scripts = root / "scripts"
    if not scripts.is_dir():
        add(issues, "ERROR", "scripts/", "scripts/ 目录不存在")
        return
    py_files = sorted(scripts.glob("*.py"))
    if not py_files:
        add(issues, "WARN", "scripts/", "没有任何 .py 脚本")
    for path in py_files:
        try:
            ast.parse(path.read_text(encoding="utf-8"), filename=path.name)
        except SyntaxError as exc:
            add(issues, "ERROR", "scripts/{}".format(path.name), "语法错误（第 {} 行）：{}".format(exc.lineno, exc.msg))


def check_gallery(root, issues):
    gallery = root / "gallery.html"
    index = root / "references" / "index.md"
    if not gallery.exists():
        add(issues, "ERROR", "gallery.html", "gallery.html 不存在，运行 python scripts/gallery.py 生成")
        return
    if not index.exists():
        return
    text = gallery.read_text(encoding="utf-8", errors="replace")
    ids = [cid for cid in load_index(index.read_text(encoding="utf-8")) if cid]
    missing = [cid for cid in ids if cid not in text]
    if missing:
        add(issues, "WARN", "gallery.html", "缺少这些深卡（重跑 python scripts/gallery.py）：{}".format(", ".join(missing[:8])))
    sources = [index]
    sources.extend((root / "references" / "patterns").glob("*.md"))
    if (root / "references" / "drafts.md").exists():
        sources.append(root / "references" / "drafts.md")
    newest = max((p.stat().st_mtime for p in sources if p.exists()), default=0)
    if newest and gallery.stat().st_mtime < newest:
        add(issues, "WARN", "gallery.html", "比库文件旧（库改过但画廊没重跑 python scripts/gallery.py）")


def check_evals(root, issues):
    skill_md = root / "SKILL.md"
    name = ""
    if skill_md.exists():
        name = (parse_frontmatter(skill_md.read_text(encoding="utf-8")).get("name") or "").strip()
    path = root / "evals" / "evals.json"
    if not path.exists():
        add(issues, "WARN", "evals/evals.json", "缺少评测用例文件")
        return
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except ValueError as exc:
        add(issues, "ERROR", "evals/evals.json", "不是合法 JSON：{}".format(str(exc)[:80]))
        return
    items = data.get("evals", data) if isinstance(data, dict) else data
    if not isinstance(items, list) or not items:
        add(issues, "WARN", "evals/evals.json", "没有解析到用例列表")
        return
    for idx, item in enumerate(items, 1):
        if not isinstance(item, dict):
            continue
        item_name = (item.get("skill_name") or "").strip()
        if name and item_name and item_name != name:
            add(issues, "ERROR", "evals/evals.json 第 {} 条".format(idx),
                "skill_name='{}' 与 SKILL.md name='{}' 不一致".format(item_name, name))
        if not (item.get("prompt") or "").strip():
            add(issues, "WARN", "evals/evals.json 第 {} 条".format(idx), "prompt 为空")


def file_map(directory):
    entries = {}
    for cur, dirs, files in os.walk(str(directory)):
        dirs[:] = sorted(d for d in dirs if d != "__pycache__")
        for name in sorted(files):
            path = Path(cur) / name
            rel = path.relative_to(directory).as_posix()
            entries[rel] = hashlib.sha256(path.read_bytes()).hexdigest()
    return entries


def vendor_snapshots(root):
    versions = root / "vendor" / "versions.md"
    if not versions.exists():
        return []
    snaps = []
    for line in versions.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if len(cells) < 6:
            continue
        snap = cells[0].strip("`").strip().rstrip("/")
        if not snap.startswith("vendor/") or snap.endswith("versions.md"):
            continue
        snaps.append((snap, Path(root / snap)))
    return snaps


def resolve_installed_dir(root, explicit=None, candidates=None):
    """Pick the directory that holds installed companion skills for drift checks.

    An explicit path always wins. Otherwise prefer a sibling installation
    (``<skills-root>/frontend-design`` next to ``<skills-root>/skinbone``),
    then common agent skill roots, and pick the candidate containing the most
    snapshot siblings. This keeps the audit portable across WorkBuddy, DSH,
    Claude and other hosts instead of assuming ~/.workbuddy/skills.
    """
    if explicit:
        return Path(explicit).expanduser().resolve()
    root = Path(root)
    names = [snap_path.name for _, snap_path in vendor_snapshots(root)]
    if candidates is None:
        home = Path.home()
        candidates = [
            root.parent,
            home / ".agents" / "skills",
            home / ".workbuddy" / "skills",
            home / ".claude" / "skills",
            home / ".codex" / "skills",
        ]
    best = None
    best_score = 0
    seen = set()
    for candidate in candidates:
        candidate = Path(candidate).expanduser()
        key = str(candidate.resolve())
        if key in seen:
            continue
        seen.add(key)
        score = sum(1 for name in names if (candidate / name).is_dir())
        if score > best_score:
            best, best_score = candidate, score
    if best is not None:
        return best.resolve()
    return Path.home() / ".workbuddy" / "skills"


def check_vendor_drift(root, installed_dir, issues):
    snaps = vendor_snapshots(root)
    if not snaps:
        add(issues, "WARN", "vendor/versions.md", "没有解析到快照记录，无法对比漂移")
        return []
    report = []
    for snap, snap_dir in snaps:
        name = snap_dir.name
        installed = installed_dir / name
        if not installed.is_dir():
            add(issues, "WARN", snap, "已安装副本不存在（{}），运行时会回退 vendor 快照".format(installed))
            report.append({"snapshot": snap, "installed": str(installed), "status": "installed-missing"})
            continue
        if not snap_dir.is_dir():
            add(issues, "ERROR", snap, "vendor 快照目录不存在")
            continue
        vendor_files = file_map(snap_dir)
        installed_files = file_map(installed)
        only_vendor = sorted(set(vendor_files) - set(installed_files))
        only_installed = sorted(set(installed_files) - set(vendor_files))
        changed = sorted(k for k in set(vendor_files) & set(installed_files)
                         if vendor_files[k] != installed_files[k])
        if not (only_vendor or only_installed or changed):
            report.append({"snapshot": snap, "installed": str(installed), "status": "identical"})
            continue
        detail = []
        if changed:
            detail.append("内容不同 {} 个（{}）".format(len(changed), ", ".join(changed[:5]) + (" 等" if len(changed) > 5 else "")))
        if only_installed:
            detail.append("已安装有而 vendor 没有 {} 个（{}）".format(
                len(only_installed), ", ".join(only_installed[:5]) + (" 等" if len(only_installed) > 5 else "")))
        if only_vendor:
            detail.append("vendor 有而已安装没有 {} 个（{}）".format(
                len(only_vendor), ", ".join(only_vendor[:5]) + (" 等" if len(only_vendor) > 5 else "")))
        add(issues, "WARN", snap, "与已安装 Skill 漂移：{}。运行时优先用已安装副本；要更新快照请重新复制并同步 vendor/versions.md 的文件数与树哈希".format("；".join(detail)))
        report.append({
            "snapshot": snap, "installed": str(installed), "status": "drifted",
            "changed": len(changed), "only_vendor": len(only_vendor), "only_installed": len(only_installed),
        })
    return report


def audit(root, installed_dir, vendor_drift=False):
    issues = []
    files = doc_files(root)
    if not (root / "SKILL.md").exists():
        add(issues, "ERROR", "SKILL.md", "SKILL.md 不存在")
    refs = check_path_refs(root, files, issues)
    check_md_links(root, files, issues)
    check_scripts(root, issues)
    check_gallery(root, issues)
    check_evals(root, issues)
    drift = check_vendor_drift(root, installed_dir, issues) if vendor_drift else []
    return issues, {"docs": len(files), "paths": refs, "drift": drift}


def main():
    parser = argparse.ArgumentParser(description="Audit skinbone references, scripts, gallery and vendor drift.")
    parser.add_argument("--skill-root", help="Skill directory (default: parent of scripts/)")
    parser.add_argument("--vendor-drift", action="store_true", help="Compare vendor snapshots with installed skills")
    parser.add_argument("--installed-dir", help="Installed skills dir (default: auto-detect sibling or common agent skill roots)")
    parser.add_argument("--json", action="store_true", help="Machine-readable output")
    args = parser.parse_args()

    root = Path(args.skill_root).resolve() if args.skill_root else Path(__file__).resolve().parent.parent
    installed = resolve_installed_dir(root, args.installed_dir)
    issues, stats = audit(root, installed, args.vendor_drift)
    errors = [i for i in issues if i["level"] == "ERROR"]
    warnings = [i for i in issues if i["level"] == "WARN"]
    ok = not errors

    if args.json:
        out(json.dumps({
            "ok": ok,
            "errors": len(errors),
            "warnings": len(warnings),
            "docs": stats["docs"],
            "paths": stats["paths"],
            "drift": stats["drift"],
            "issues": issues,
        }, ensure_ascii=False, indent=2))
        sys.exit(0 if ok else 1)

    lines = ["检查目录：{}".format(root)]
    for issue in errors + warnings:
        lines.append("[{}] {}: {}".format(issue["level"], issue["subject"], issue["message"]))
    summary = "文档 {} 份，路径引用 {} 处".format(stats["docs"], stats["paths"])
    if args.vendor_drift:
        summary += "，vendor 快照 {} 个".format(len(stats["drift"]))
    if not issues:
        lines.append("全部通过：0 个错误，0 个警告（{}）。".format(summary))
    else:
        lines.append("结果：{} 个错误，{} 个警告（{}）。".format(len(errors), len(warnings), summary))
    out("\n".join(lines))
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
