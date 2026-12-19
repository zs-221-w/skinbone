#!/usr/bin/env python3
"""Validate a project's design system (design-system/<slug>/).

Usage:
    python validate_project.py <项目根目录> [--skill-root DIR] [--json] [--max-age 180]
    python validate_project.py <design-system/slug 目录> ...

Checks (per design-system/<slug>/ found):
  1. MASTER.md exists, looks like a real MASTER (title / 页面清单), and its
     "设计计划" scaffold has been filled (not left as empty template lines).
  2. tokens.css: parses to at least one --variable, has a :root block, no
     placeholder values ("...", "待定", "TODO"), no duplicate names, every
     var(--x) inside the file resolves, and at least one color token exists.
  3. tokens.json (optional): valid JSON with DTCG-style $value leaves.
  4. COMPONENTS.md / UX-RULES.md exist (warn when missing).
  5. Page list in MASTER vs pages/*.md on disk stay consistent:
     - listed file missing -> ERROR (WARN if status is still 待写/草稿),
     - pages/*.md on disk not listed in MASTER -> WARN,
     - each page spec declares inheritance from MASTER ("继承 ... MASTER"),
     - var(--x) / `--x` tokens used by a page exist in tokens.css,
     - empty scaffold pages are flagged.
  6. Cards referenced in MASTER's card table / pages (paths under
     references/patterns/ or ids known to the skinbone index) exist in the
     skill library.
  7. Update date older than --max-age days -> WARN.

Exit code 0 when there are no errors (warnings do not fail), 1 otherwise.
Only the Python standard library is used.
"""

import argparse
import datetime
import json
import re
import sys
from pathlib import Path

from query import (
    cell,
    col_index,
    is_placeholder,
    load_index,
    out,
    parse_css_tokens,
    parse_table,
    split_sections,
)

DATE_RE = re.compile(r"(?:更新日期|最后更新|生成于)(?:[：:]\s*|\s+)(\d{4}-\d{2}-\d{2})")
VAR_RE = re.compile(r"var\(\s*--([\w-]+)\s*\)")
BACKTICK_TOKEN_RE = re.compile(r"`--([\w-]+)`")
CARD_PATH_RE = re.compile(r"references/patterns/[\w.-]+\.md")
TOKEN_PLACEHOLDERS = {"...", "…", "待定", "todo", "tbd", "?", "？？"}
PLAN_PLACEHOLDER_RE = re.compile(
    r"^\s*-\s*(题材|受众|唯一任务|配色（4–6 个 hex）|字族与角色|布局概念|主角声明（全页只有哪一处让人记住）|反模板自检：改掉了哪一处默认套路)[：:]\s*$"
)
PAGE_PLACEHOLDER_RE = re.compile(
    r"^\s*-\s*(唯一任务|与其他页面不同的地方|配色 / 字体 / 布局 / 密度 / 动效)[：:]\s*$"
)


def add(issues, level, subject, message):
    issues.append({"level": level, "subject": subject, "message": message})


def parse_date(value):
    try:
        return datetime.date.fromisoformat(str(value).strip())
    except (TypeError, ValueError):
        return None


def check_date(text, subject, today, max_age, issues):
    match = DATE_RE.search(text)
    if not match:
        return
    parsed = parse_date(match.group(1))
    if parsed is None:
        add(issues, "ERROR", subject, "日期不是 YYYY-MM-DD：{}".format(match.group(1)))
    elif (today - parsed).days > max_age:
        add(issues, "WARN", subject, "最后更新于 {}，已 {} 天（> {} 天），建议复核".format(
            match.group(1), (today - parsed).days, max_age))


def check_tokens(ds_dir, subject, issues):
    """Validate tokens.css (and optional tokens.json). Return token name set."""
    token_names = set()
    css_path = ds_dir / "tokens.css"
    json_path = ds_dir / "tokens.json"

    if not css_path.exists():
        add(issues, "WARN", subject, "缺少 tokens.css（设计 token 应落到 :root 变量；用 query.py --tokens css 或按 MASTER 模板写）")
    else:
        css = css_path.read_text(encoding="utf-8")
        pairs = parse_css_tokens(css)
        if not pairs:
            add(issues, "ERROR", subject, "tokens.css 解析不到任何 CSS 变量（应形如 :root { --color-bg: #fff; }）")
        if ":root" not in css:
            add(issues, "WARN", subject, "tokens.css 没有 :root 块（变量应定义在 :root 里）")
        seen = set()
        for name, value in pairs:
            if name in seen:
                add(issues, "ERROR", subject, "tokens.css 里 `--{}` 定义了多次".format(name))
            seen.add(name)
            token_names.add(name)
            low = value.strip().lower()
            if low in TOKEN_PLACEHOLDERS or "..." in low or "…" in low or "待定" in low:
                add(issues, "WARN", subject, "tokens.css 的 `--{}` 还是占位值：{}（按项目品牌确定真实值）".format(name, value))
        for ref in sorted(set(VAR_RE.findall(css))):
            if ref not in token_names:
                add(issues, "ERROR", subject, "tokens.css 引用了未定义的变量 var(--{})".format(ref))
        if token_names and not any(n.startswith("color") or n.startswith("bg") or n.startswith("text") for n in token_names):
            add(issues, "WARN", subject, "tokens.css 没有颜色类变量（如 --color-bg / --color-text）")

    if json_path.exists():
        try:
            data = json.loads(json_path.read_text(encoding="utf-8"))
        except (ValueError, OSError) as exc:
            add(issues, "ERROR", subject, "tokens.json 不是合法 JSON：{}".format(str(exc)[:80]))
        else:
            leaves = []

            def walk(node):
                if isinstance(node, dict):
                    if "$value" in node:
                        leaves.append(node)
                        return
                    for value in node.values():
                        walk(value)
                elif isinstance(node, list):
                    for value in node:
                        walk(value)

            walk(data)
            if not leaves:
                add(issues, "WARN", subject, "tokens.json 里没有 DTCG 风格的 $value 叶子")
            elif token_names and len(leaves) != len(token_names):
                add(issues, "WARN", subject, "tokens.json 有 {} 个 token，tokens.css 有 {} 个，核对是否同步".format(
                    len(leaves), len(token_names)))
    return token_names


def check_master(ds_dir, subject, skill_root, card_ids, token_names, today, max_age, issues):
    """Validate MASTER.md; return dict of page rows (name -> {path, status})."""
    path = ds_dir / "MASTER.md"
    pages = {}
    if not path.exists():
        add(issues, "ERROR", subject, "缺少 MASTER.md（项目设计系统入口）")
        return pages
    text = path.read_text(encoding="utf-8")
    if "MASTER" not in text and "设计系统" not in text:
        add(issues, "WARN", subject, "MASTER.md 标题不像设计系统 MASTER（应说明是 MASTER）")
    check_date(text, subject, today, max_age, issues)

    sections = split_sections(text)

    # ---- scaffold left empty? ----
    for heading, content in sections.items():
        if heading.startswith("设计计划") or heading.startswith("4."):
            blank = [m.group(1) for m in (PLAN_PLACEHOLDER_RE.match(line) for line in content.splitlines()) if m]
            if blank and len(blank) >= 3:
                add(issues, "WARN", subject, "「{}」还有 {} 项空着（{}），套用时应先填完".format(
                    heading, len(blank), "、".join(blank[:4])))

    # ---- card table ----
    card_found = 0
    for heading, content in sections.items():
        if "选定的" not in heading and "卡片" not in heading:
            continue
        header, rows = parse_table(content)
        if not header:
            continue
        i_card = col_index(header, "卡片路径", "路径")
        i_id = col_index(header, "卡片", "ID")
        for row in rows:
            if is_placeholder(row):
                continue
            card_found += 1
            cpath = cell(row, i_card)
            cid = cell(row, i_id).strip("`")
            if cpath:
                if cpath.startswith("references/patterns/") and cpath.endswith(".md"):
                    if not (skill_root / cpath).exists():
                        add(issues, "ERROR", subject, "MASTER 引用的卡片文件不存在：{}".format(cpath))
                    cid_from_path = Path(cpath).stem
                    if cid and cid != cid_from_path and cid != "轻卡（未验证，仅灵感）":
                        add(issues, "WARN", subject, "卡片表里 ID `{}` 与路径 {} 不一致".format(cid, cpath))
                elif not cpath.startswith("http"):
                    add(issues, "WARN", subject, "卡片表的路径不是 references/patterns/<id>.md：{}".format(cpath))
            if cid and cid not in ("_(未命中)_", "轻卡（未验证，仅灵感）", "-") and card_ids:
                if cid not in card_ids:
                    add(issues, "WARN", subject, "MASTER 登记的卡片 ID `{}` 不在 skinbone 索引里".format(cid))
    if card_found == 0:
        add(issues, "WARN", subject, "MASTER 没有登记任何选用的卡片（选卡后再写回或重跑 --persist）")

    # ---- page list ----
    page_section = next((content for heading, content in sections.items() if "页面清单" in heading), None)
    if page_section is None:
        add(issues, "ERROR", subject, "MASTER.md 缺少「页面清单」小节")
        return pages
    header, rows = parse_table(page_section)
    if not rows:
        add(issues, "WARN", subject, "MASTER 的「页面清单」没有页面行")
        return pages
    i_page = col_index(header, "页面")
    i_file = col_index(header, "覆盖文件")
    i_status = col_index(header, "状态")
    for row in rows:
        if is_placeholder(row):
            continue
        page = cell(row, i_page).strip("`")
        rel = cell(row, i_file).strip("`")
        status = cell(row, i_status).strip("`")
        if not page:
            continue
        if not rel:
            add(issues, "WARN", subject, "页面清单里 `{}` 没有填写覆盖文件".format(page))
            continue
        target = (ds_dir / rel).resolve()
        try:
            target.relative_to(ds_dir.resolve())
        except ValueError:
            add(issues, "ERROR", subject, "页面清单里 `{}` 的覆盖文件跑出了 design-system 目录：{}".format(page, rel))
            continue
        pending = any(word in status for word in ("待写", "待补", "草稿"))
        if not target.exists():
            level = "WARN" if pending else "ERROR"
            add(issues, level, subject, "页面清单登记的 {} 不存在（页面 `{}`，状态：{}）".format(
                rel, page, status or "空"))
        pages[page] = {"path": rel, "status": status, "exists": target.exists()}
    return pages


def check_page_spec(ds_dir, rel, subject, card_ids, token_names, today, max_age, issues):
    path = (ds_dir / rel).resolve()
    if not path.exists():
        return
    text = path.read_text(encoding="utf-8")
    check_date(text, subject, today, max_age, issues)

    inherit_ok = any(re.search(r"继承.*MASTER", line, re.I) for line in text.splitlines()[:15])
    if not inherit_ok:
        add(issues, "ERROR", subject, "页面 spec 未声明继承 MASTER（开头应有「继承 `../MASTER.md`」一行）")

    # token references must resolve against tokens.css
    refs = set(VAR_RE.findall(text)) | set(BACKTICK_TOKEN_RE.findall(text))
    if refs and token_names:
        missing = sorted(r for r in refs if r not in token_names)
        if missing:
            add(issues, "WARN", subject, "页面 spec 引用了 tokens.css 里没有的 token：{}".format(
                ", ".join("--" + m for m in missing[:6]) + (" 等" if len(missing) > 6 else "")))
    elif refs and not token_names:
        add(issues, "WARN", subject, "页面 spec 引用了 token（{}），但项目还没有 tokens.css".format(
            ", ".join("--" + r for r in sorted(refs)[:4])))

    # card references by path or id
    for cpath in sorted(set(CARD_PATH_RE.findall(text))):
        if not (Path(__file__).resolve().parent.parent / cpath).exists():
            add(issues, "ERROR", subject, "引用的卡片文件不存在：{}".format(cpath))
    # empty scaffold?
    lines = text.splitlines()
    blank = [m.group(1) for m in (PAGE_PLACEHOLDER_RE.match(line) for line in lines) if m]
    has_answer = "全部继承 MASTER" in text or "无覆盖" in text or re.search(r"^\|\s*[^|\-\s].*\|\s*[^|\-\s]", text, re.M)
    if len(blank) >= 2 and not has_answer:
        add(issues, "WARN", subject, "页面 spec 还是空模板（{} 等项未填；没有覆盖就写「无，全部继承 MASTER」）".format(
            "、".join(blank[:3])))


def validate_project(project_root, skill_root, max_age=180, today=None):
    today = today or datetime.date.today()
    issues = []
    root = project_root.resolve()
    ds_root = root / "design-system"
    if not ds_root.is_dir():
        if (root / "MASTER.md").exists():
            ds_root = root.parent
            candidates = [root]
        else:
            add(issues, "ERROR", str(project_root), "没有 design-system/<slug>/ 目录（先跑 query.py --persist 或按 templates/project-master.md 建）")
            return issues, {"projects": 0, "pages": 0}
    else:
        candidates = sorted(p for p in ds_root.iterdir() if p.is_dir() and not p.name.startswith("."))
    if not candidates:
        add(issues, "ERROR", str(ds_root), "design-system/ 下没有项目目录")
        return issues, {"projects": 0, "pages": 0}

    # card ids known to the skinbone library (best effort; empty if index missing)
    card_ids = set()
    index_path = skill_root / "references" / "index.md"
    if index_path.exists():
        try:
            card_ids = set(load_index(index_path.read_text(encoding="utf-8")).keys())
        except Exception:  # noqa: BLE001 - index problems belong to validate.py
            card_ids = set()

    total_pages = 0
    for ds_dir in candidates:
        subject = "design-system/{}/".format(ds_dir.name)
        token_names = check_tokens(ds_dir, subject, issues)

        for doc in ("COMPONENTS.md", "UX-RULES.md"):
            if not (ds_dir / doc).exists():
                add(issues, "WARN", subject, "缺少 {}（模板结构见 templates/project-master.md）".format(doc))

        pages = check_master(ds_dir, subject, skill_root, card_ids, token_names, today, max_age, issues)

        listed_paths = set()
        for page, info in pages.items():
            listed_paths.add((ds_dir / info["path"]).resolve())
            page_subject = "{}pages/{}".format(subject, Path(info["path"]).name)
            check_page_spec(ds_dir, info["path"], page_subject, card_ids, token_names, today, max_age, issues)

        pages_dir = ds_dir / "pages"
        if pages_dir.is_dir():
            for path in sorted(pages_dir.glob("*.md")):
                if path.resolve() in listed_paths:
                    continue
                add(issues, "WARN", subject, "pages/{} 未登记在 MASTER 页面清单里".format(path.name))
                total_pages += 1
            total_pages += len(pages)

    return issues, {"projects": len(candidates), "pages": total_pages}


def main():
    parser = argparse.ArgumentParser(description="Validate a project's design-system/ directory.")
    parser.add_argument("project_root", help="Project root containing design-system/ (or a design-system/<slug> dir itself)")
    parser.add_argument("--skill-root", help="skinbone skill directory (default: parent of scripts/)")
    parser.add_argument("--json", action="store_true", help="Machine-readable output")
    parser.add_argument("--max-age", type=int, default=180, help="Days before an update date is flagged stale (default 180)")
    args = parser.parse_args()

    skill_root = Path(args.skill_root).resolve() if args.skill_root else Path(__file__).resolve().parent.parent
    issues, stats = validate_project(Path(args.project_root), skill_root, args.max_age)
    errors = [i for i in issues if i["level"] == "ERROR"]
    warnings = [i for i in issues if i["level"] == "WARN"]
    ok = not errors

    if args.json:
        out(json.dumps({
            "ok": ok,
            "errors": len(errors),
            "warnings": len(warnings),
            "projects": stats["projects"],
            "pages": stats["pages"],
            "issues": issues,
        }, ensure_ascii=False, indent=2))
        sys.exit(0 if ok else 1)

    lines = ["检查项目：{}".format(Path(args.project_root).resolve())]
    for issue in errors + warnings:
        lines.append("[{}] {}: {}".format(issue["level"], issue["subject"], issue["message"]))
    summary = "项目 {} 个，页面 {} 个".format(stats["projects"], stats["pages"])
    if not issues:
        lines.append("全部通过：0 个错误，0 个警告（{}）。".format(summary))
    else:
        lines.append("结果：{} 个错误，{} 个警告（{}）。".format(len(errors), len(warnings), summary))
    out("\n".join(lines))
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
