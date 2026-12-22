#!/usr/bin/env python3
"""Query the web design pattern library and return the best-fitting cards.

Usage:
    python query.py "深色 克制 技术感"
    python query.py "pricing table" --type section --top 5
    python query.py "深色 落地页"
    python query.py --scene landing
    python query.py --scene admin --slot table
    python query.py "表格" --slot table --type section
    python query.py --include-drafts "深色 科技"
    python query.py --list
    python query.py "深色" --json
    python query.py "深色 克制 技术感" --variance 8 --motion 6 --density 4
    python query.py --id linear-landing --json
    python query.py --id linear-landing --tokens css --out tokens.css
    python query.py --id linear-landing --persist ./my-project -p "My Project"
    python query.py "深色 科技" --tokens css --out tokens.css
    python query.py "深色 科技" --tokens dtcg
    python query.py "深色 科技" --persist ./my-site -p "My Site" --page home

Reads (all relative to the skill root = parent of this script's folder):
    references/index.md       controlled tag vocabulary + index table + recipes
    references/patterns/*.md  deep cards (frontmatter + body + optional "设计 tokens" section)
    references/drafts.md      light draft cards

Scoring is intentionally simple and transparent: every hit records why it
matched. When nothing matches the script says so instead of inventing an
answer. `--id` bypasses scoring and selects a card by exact frontmatter id;
tokens export, persist, JSON and plain search all share that same selection.
Only the Python standard library is used.
"""

import argparse
import datetime
import difflib
import hashlib
import json
import os
import re
import sys
import tempfile
from pathlib import Path

# Natural-language (mostly Chinese) words -> controlled tags from index.md.
# Keys with CJK characters are also matched as substrings of a query token, so
# "深色科技感" resolves to dark + tech even without spaces.
SYNONYMS = {
    # 色调
    "深色": ["dark"], "暗色": ["dark"], "暗黑": ["dark"], "黑色": ["dark"], "黑底": ["dark"], "夜间": ["dark"], "暗色系": ["dark"],
    "浅色": ["light"], "亮色": ["light"], "白色": ["light"], "白底": ["light"], "明亮": ["light"],
    "高对比": ["high-contrast"], "强对比": ["high-contrast"],
    "低饱和": ["muted"], "灰调": ["muted"], "素雅": ["muted"],
    "暖色": ["warm"], "暖调": ["warm"], "温暖": ["warm"],
    "冷色": ["cool"], "冷调": ["cool"], "冷峻": ["cool"],
    "单色": ["monochrome"], "同色系": ["monochrome"],
    "鲜艳": ["vivid"], "高饱和": ["vivid"], "多彩": ["vivid"], "浓烈": ["vivid"],
    # 气质
    "极简": ["minimal"], "简约": ["minimal"], "简洁": ["minimal"], "克制": ["minimal", "muted"],
    "大胆": ["bold"], "强烈": ["bold"],
    "报刊": ["editorial"], "杂志": ["editorial"], "编辑感": ["editorial"], "杂志风": ["editorial"], "报刊式": ["editorial"],
    "粗野": ["brutalist"], "野兽派": ["brutalist"],
    "活泼": ["playful"], "有趣": ["playful"], "俏皮": ["playful"], "可爱": ["playful"],
    "奢华": ["luxury"], "高端": ["luxury"], "精致": ["luxury"], "高级": ["luxury"],
    "科技": ["tech"], "技术": ["tech"], "技术感": ["tech"], "科技感": ["tech"], "开发者": ["tech"], "工具感": ["tech"],
    "自然": ["organic"], "有机": ["organic"], "手作": ["organic"],
    "复古": ["retro"], "怀旧": ["retro"],
    "瑞士": ["swiss"], "国际主义": ["swiss"],
    # 页面用途（scene）
    "落地页": ["landing"], "首页": ["landing"], "营销页": ["landing"], "宣传页": ["landing"], "推广页": ["landing"],
    "官网": ["website"], "企业站": ["website"], "品牌站": ["website"], "品牌官网": ["website"],
    "应用界面": ["app-ui"], "产品界面": ["app-ui"], "界面": ["app-ui"], "工作台": ["app-ui"], "工具软件": ["app-ui"], "专业工具": ["app-ui"], "产品内": ["app-ui"],
    "后台": ["admin"], "管理后台": ["admin"], "控制台": ["admin"], "管理系统": ["admin"], "运营后台": ["admin"],
    "看板": ["dashboard"], "仪表盘": ["dashboard"], "数据面板": ["dashboard"], "数据看板": ["dashboard"], "监控面板": ["dashboard"],
    "文档": ["docs"], "说明文档": ["docs"], "帮助中心": ["docs"], "文档站": ["docs"], "技术文档": ["docs"],
    "博客": ["content"], "文章页": ["content"], "资讯": ["content"], "内容页": ["content"],
    "电商": ["commerce"], "商城": ["commerce"], "购物": ["commerce"], "商品": ["commerce"], "结账": ["commerce"], "购买": ["commerce"], "下单": ["commerce"], "商品页": ["commerce"], "结算": ["commerce"],
    "作品集": ["portfolio"], "个人站": ["portfolio"], "个人主页": ["portfolio"],
    "登录": ["auth"], "注册": ["auth"], "引导": ["auth"], "身份验证": ["auth"],
    "定价": ["pricing"], "套餐": ["pricing"], "价格页": ["pricing"], "价格表": ["pricing"],
    # 模块用途（slot）
    "导航": ["nav"], "导航栏": ["nav"], "菜单": ["nav"], "顶栏": ["nav"], "顶部栏": ["nav"], "菜单栏": ["nav"],
    "首屏": ["hero"], "头图": ["hero"], "主视觉": ["hero"],
    "功能": ["features"], "卖点": ["features"], "功能块": ["features"], "特性": ["features"],
    "评价": ["testimonial"], "用户评价": ["testimonial"], "案例": ["testimonial"], "口碑": ["testimonial"],
    "行动号召": ["cta"], "转化区": ["cta"], "转化": ["cta"],
    "页脚": ["footer"], "底部": ["footer"], "脚注": ["footer"],
    "表格": ["table"], "列表": ["table"], "数据表": ["table"],
    "工具栏": ["toolbar"], "筛选栏": ["toolbar"], "筛选": ["toolbar"], "操作栏": ["toolbar"], "批量操作": ["toolbar"],
    "表单": ["form"], "填写": ["form"], "输入": ["form"],
    "上传": ["upload"], "上传区域": ["upload"], "拖放": ["upload"], "拖拽上传": ["upload"], "文件上传": ["upload"],
    "空态": ["empty-state"], "空状态": ["empty-state"], "无数据": ["empty-state"], "错误态": ["empty-state"],
    "指标": ["stats"], "数字": ["stats"], "统计": ["stats"], "数据卡": ["stats"],
    "常见问题": ["faq"], "问答": ["faq"], "FAQ": ["faq"],
    # 结构
    "单栏": ["single-column"], "单列": ["single-column"],
    "双栏": ["split-screen"], "分屏": ["split-screen"], "左右分栏": ["split-screen"],
    "便当": ["bento"], "格子": ["bento"],
    "网格": ["grid"], "时间线": ["timeline"],
    "满屏": ["full-bleed"], "全屏": ["full-bleed"], "通栏": ["full-bleed"],
    "侧边栏": ["sidebar"], "侧栏": ["sidebar"],
    "卡片堆叠": ["card-stack"], "卡片流": ["card-stack"],
    # 手段
    "字体主导": ["typography-led"], "大字": ["typography-led"], "排版主导": ["typography-led"], "字为主": ["typography-led"],
    "图片主导": ["image-led"], "大图": ["image-led"], "摄影": ["image-led"],
    "动效": ["motion-led"], "动画": ["motion-led"], "动态": ["motion-led"],
    "数据密集": ["data-dense"], "信息密集": ["data-dense"], "密集": ["data-dense"],
    "留白": ["negative-space"], "大留白": ["negative-space"],
    "描边": ["outline"], "线框": ["outline"],
    "玻璃": ["glass"], "毛玻璃": ["glass"],
}

SPLIT_RE = re.compile(r"[\s,，、;；/|+]+")
CONFIDENCE_WEIGHT = {"proven": 1.15, "stable": 1.0, "draft": 0.85}
DRAFT_WEIGHT = 0.7
MIN_SCORE = 3.0
# Mutually exclusive tag pairs inside the controlled vocabulary. A query that
# clearly asks for one side should not surface a card that only has the other.
CONFLICTS = [
    ("dark", "light"), ("warm", "cool"), ("minimal", "bold"),
    ("monochrome", "vivid"), ("single-column", "split-screen"),
]

# Design dials: optional 1-10 knobs the caller sets on top of the card rules.
DIALS = {
    "variance": (
        (3, "低 1–3：居中、对称、极简版式；不破格，自由度只花在材质与字体上"),
        (7, "中 4–7：常规现代版式，允许最多一处轻微破格（错位或不对称留白）"),
        (10, "高 8–10：非对称、错位、强尺度对比；明确打破对称，但只破一处"),
    ),
    "motion": (
        (3, "低 1–3：只做交互反馈微动效（≤150ms），不做入场动画"),
        (7, "中 4–7：一次编排的入场（150–400ms，ease-out），卡片不做全员 hover 动画"),
        (10, "高 8–10：允许复杂编排（滚动驱动 / pin / flip），但全页只保留一个高潮，且必须尊重 prefers-reduced-motion"),
    ),
    "density": (
        (3, "低 1–3：大留白，间距尺度 24–96px，适合营销页 / 作品集"),
        (7, "中 4–7：标准间距尺度 16–64px"),
        (10, "高 8–10：紧凑，间距尺度 8–32px，适合后台 / 数据密集页面"),
    ),
}

COLOR_VALUE_RE = re.compile(r"^(#[0-9a-fA-F]{3,8}|rgba?\([^)]*\)|hsla?\([^)]*\))$")
DIMENSION_RE = re.compile(r"^-?\d*\.?\d+(px|rem|em|%|vh|vw|s|ms|deg|ch)$")


def out(text):
    """Write UTF-8 safely even on Windows consoles."""
    sys.stdout.buffer.write((text + "\n").encode("utf-8"))
    sys.stdout.buffer.flush()


def err(text):
    """Write diagnostics to stderr without polluting redirected stdout."""
    sys.stderr.buffer.write((text + "\n").encode("utf-8"))
    sys.stderr.buffer.flush()


def dial_value(text):
    value = int(text)
    if not 1 <= value <= 10:
        raise argparse.ArgumentTypeError("必须在 1–10 之间")
    return value


def dial_guidance(name, value):
    for upper, text in DIALS[name]:
        if value <= upper:
            return text
    return DIALS[name][-1][1]


def collect_dials(args):
    dials = {}
    for name in ("variance", "motion", "density"):
        value = getattr(args, name, None)
        if value is not None:
            dials[name] = {"value": value, "guidance": dial_guidance(name, value)}
    return dials


def parse_css_tokens(css):
    """Return [(name without --, value)] from a :root-style CSS block."""
    text = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    tokens = []
    for match in re.finditer(r"(--[\w-]+)\s*:\s*([^;]+);", text):
        name = match.group(1)[2:].strip().lower()
        value = re.sub(r"\s+", " ", match.group(2).strip())
        tokens.append((name, value))
    return tokens


def tokens_to_dtcg(css, card_id):
    groups = {"$description": "Design tokens exported by skinbone from card {}".format(card_id)}
    for name, value in parse_css_tokens(css):
        if COLOR_VALUE_RE.match(value):
            group, kind = "color", "color"
        elif name.startswith("font"):
            group, kind = "font", "fontFamily"
        elif DIMENSION_RE.match(value):
            group, kind = "dimension", "dimension"
        else:
            group, kind = "other", "string"
        leaf = name[len(group) + 1:] if name.startswith(group + "-") else name
        groups.setdefault(group, {})[leaf] = {"$type": kind, "$value": value}
    return groups


def build_tokens_payload(card, fmt):
    css = card.get("tokens_css", "")
    if fmt == "css":
        return "/* design tokens · card {} · skinbone */\n{}\n".format(card["id"], css)
    return json.dumps(tokens_to_dtcg(css, card["id"]), ensure_ascii=False, indent=2) + "\n"


def slugify(name, fallback="project"):
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    if slug:
        return slug
    return "{}-{}".format(fallback, hashlib.md5(name.encode("utf-8")).hexdigest()[:6])


class SafeWriteError(ValueError):
    """Raised when a safe write refuses to overwrite an existing file."""


def _stage_temp(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=".{}.".format(path.name), suffix=".tmp", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
    except BaseException:
        try:
            Path(tmp_name).unlink(missing_ok=True)
        except OSError:
            pass
        raise
    return Path(tmp_name)


def atomic_write_many(items, force=False):
    """Write several files atomically; on any failure keep every original intact.

    Each target is first written to a temp file next to it and then swapped in
    with os.replace. Existing targets are refused unless force=True. If a later
    replace fails, already-committed targets are rolled back to their original
    bytes so card/index pairs never drift apart.
    """
    prepared = []
    try:
        for raw_path, content in items:
            path = Path(raw_path)
            if path.exists():
                if path.is_dir():
                    raise SafeWriteError("路径是目录，不能写入文件：{}".format(path))
                if not force:
                    raise SafeWriteError("文件已存在：{}；如确认覆盖，请加 --force".format(path))
            prepared.append((path, _stage_temp(path, content)))
        backups = {}
        committed = []
        try:
            for path, tmp_path in prepared:
                if path.exists():
                    if not force:
                        raise SafeWriteError("文件已存在：{}；如确认覆盖，请加 --force".format(path))
                    backups[path] = path.read_bytes()
                else:
                    backups[path] = None
                os.replace(str(tmp_path), str(path))
                committed.append(path)
        except BaseException:
            for path in reversed(committed):
                original = backups.get(path)
                try:
                    if original is None:
                        path.unlink(missing_ok=True)
                    else:
                        path.write_bytes(original)
                except OSError:
                    pass
            raise
        finally:
            for _, tmp_path in prepared:
                try:
                    tmp_path.unlink(missing_ok=True)
                except OSError:
                    pass
    except BaseException:
        for _, tmp_path in prepared:
            try:
                tmp_path.unlink(missing_ok=True)
            except OSError:
                pass
        raise


def safe_write(path, content, force=False):
    """Create/overwrite one file safely (temp file + atomic replace)."""
    atomic_write_many([(path, content)], force=force)
    return Path(path)


def persist_design_system(args, results, dials):
    """Write a design-system scaffold under design-system/<slug>/."""
    persist_dir = Path(args.persist).resolve()
    project = (args.project or persist_dir.name or "project").strip()
    base = persist_dir / "design-system" / slugify(project)
    today = datetime.date.today().isoformat()
    chosen = results[: args.top]

    card_lines = []
    for card in chosen:
        if card["is_draft"]:
            card_lines.append("| {} | 轻卡（未验证，仅灵感） | - | - | {} | {} |".format(
                card["id"], card["summary"], card["path"]))
        else:
            card_lines.append("| {} | {} | {} | {} | {} | {} |".format(
                card["id"], card["type"], card["confidence"], card["evidence"], card["summary"], card["path"]))
    card_table = "\n".join(card_lines) or "| _(未命中)_ | | | | | |"

    dial_lines = []
    for name in ("variance", "motion", "density"):
        if name in dials:
            dial_lines.append("- `{}` = {}：{}".format(name, dials[name]["value"], dials[name]["guidance"]))
    dial_block = "\n".join(dial_lines) if dial_lines else "- 未设置：按卡片默认（variance 5 / motion 5 / density 5）"

    token_note = "- 未导出（首选卡片没有登记「设计 tokens」小节）"
    token_files = []
    top_token = next((c for c in chosen if not c["is_draft"] and c.get("tokens_css")), None)
    if top_token:
        token_files.append((base / "tokens.css", build_tokens_payload(top_token, "css")))
        token_files.append((base / "tokens.json", build_tokens_payload(top_token, "dtcg")))
        token_note = "- `tokens.css` / `tokens.json`（来自卡片 `{}` 的「设计 tokens」小节）".format(top_token["id"])

    page_name = (args.page or "").strip()
    safe_page = ""
    if page_name:
        safe_page = re.sub(r"[^\w\u4e00-\u9fff-]+", "-", page_name).strip("-") or "page"
        page_note = "| {} | pages/{}.md | 待写 |".format(page_name, safe_page)
    else:
        page_note = "| _(待补充)_ | | |"

    query_label = "id:{}".format(args.id) if getattr(args, "id", None) else (args.query or "").strip()
    master = """# {project} · 设计系统（MASTER）· 脚手架

> 由 skinbone 生成于 {today} · 检索词：「{query}」
> **状态：脚手架，不是已完成的设计规范。** 还需人工补齐：`COMPONENTS.md`、`UX-RULES.md`、下面的「设计计划」、页面覆盖（如需要），并把示例 token 换成项目真实值。
> 用法：具体页面把与 MASTER 不同的决定写进 `pages/<page>.md`；没写的继承本文件。已存在时默认拒绝覆盖，需要覆盖加 `--force`。

## 0. 脚手架待填清单

- [ ] 补齐 `COMPONENTS.md`（组件约定）与 `UX-RULES.md`（项目 UX 规则），结构见 `templates/project-master.md`
- [ ] 填完「设计计划」的全部条目，不要留空模板行
- [ ] 核对并替换 `tokens.css` / `tokens.json` 为项目真实值（`evidence: partial/minimal` 的卡不要照搬精确值）
- [ ] 按需填写页面覆盖（`pages/<page>.md`），没有覆盖就写「无，全部继承 MASTER」
- [ ] 跑 `python scripts/validate_project.py <项目根>`，直到未完成项清零

## 1. 选定的方法卡

| 卡片 | 类型 | 置信度 | 证据 | 摘要 | 卡片路径 |
|---|---|---|---|---|---|
{card_table}

- 取用前先读卡片正文（路径见上），按规则原文执行；「慎用场景」和 taste.md 雷区优先。
- 回填：使用后跑 `feedback.py log`（生成后先记 `--result unrated`，用户确认或测试通过再用 `--verified-by` + `--evidence` 记成功）。

## 2. 设计旋钮（叠在卡片规则之上）

{dial_block}

## 3. 已导出 tokens

{token_note}

## 4. 设计计划（套用时填写）

- 题材：
- 受众：
- 唯一任务：
- 配色（4–6 个 hex）：
- 字族与角色：
- 布局概念：
- 主角声明（全页只有哪一处让人记住）：
- 反模板自检：改掉了哪一处默认套路：

## 5. 本项目补充红线

- 对照 `references/taste.md` 与 `references/anti-patterns.md`；这里只记本项目特有的补充。

## 6. 页面清单

| 页面 | 覆盖文件 | 状态 |
|---|---|---|
{page_note}
""".format(
        project=project, today=today, query=query_label,
        card_table=card_table, dial_block=dial_block, token_note=token_note, page_note=page_note,
    )

    targets = [(base / "MASTER.md", master)]
    targets.extend(token_files)
    if page_name and safe_page:
        page_md = """# {project} · 页面覆盖：{page}（脚手架）

> 继承 `../MASTER.md`。只写下与 MASTER 不同的决定；没写的全部按 MASTER 执行。
> 状态：脚手架，页面特有内容还需填写。

## 本页目标

- 唯一任务：
- 与其他页面不同的地方：

## 与 MASTER 不同的决定

- 配色 / 字体 / 布局 / 密度 / 动效：

## 本页用到的模块卡（type: section）

-
""".format(project=project, page=page_name)
        targets.append((base / "pages" / "{}.md".format(safe_page), page_md))

    existing = [str(path) for path, _ in targets if path.exists()]
    if existing and not args.force:
        raise SafeWriteError("文件已存在：{}；如确认覆盖，请加 --force".format("、".join(existing)))
    atomic_write_many(targets, force=args.force)

    for path, _ in targets:
        err("已写入 {}".format(path))
    missing = [name for name in ("COMPONENTS.md", "UX-RULES.md") if not (base / name).exists()]
    err("已创建设计系统脚手架（不是规范完成品）：{}".format(base))
    todo = []
    if missing:
        todo.append("补齐 {}".format("、".join(missing)))
    todo.append("填完 MASTER.md 的「设计计划」")
    if page_name and safe_page:
        todo.append("补齐 pages/{}.md".format(safe_page))
    todo.append("跑 python scripts/validate_project.py {} 查看未完成项".format(persist_dir))
    err("仍需人工完成：" + "；".join(todo))
    return base


def has_cjk(text):
    return any("\u4e00" <= ch <= "\u9fff" for ch in text)


def split_sections(md):
    sections = {}
    current = ""
    buf = []
    for line in md.splitlines():
        if line.startswith("## "):
            sections[current] = "\n".join(buf)
            current = line[3:].strip()
            buf = []
        else:
            buf.append(line)
    sections[current] = "\n".join(buf)
    return sections


def parse_frontmatter(text):
    match = re.match(r"^---\s*\n(.*?)\n---\s*(?:\n|$)", text, re.S)
    if not match:
        return {}
    data = {}
    lines = match.group(1).splitlines()
    i = 0
    while i < len(lines):
        raw = lines[i]
        line = raw.strip()
        i += 1
        if not line or line.startswith("#") or ":" not in line:
            continue
        key, _, val = line.partition(":")
        key = key.strip()
        val = val.strip()
        # Strip trailing inline comments ("page   # page | section").
        val = re.sub(r"\s+#.*$", "", val).strip()
        if val.startswith("[") and val.endswith("]"):
            items = [item.strip().strip("'\"") for item in val[1:-1].split(",")]
            data[key] = [item for item in items if item]
        elif not val:
            # YAML-style block list: key: followed by indented "- item" lines.
            items = []
            while i < len(lines) and lines[i][:1] in (" ", "\t") and lines[i].strip().startswith("- "):
                item = lines[i].strip()[2:].strip().strip("'\"")
                if item:
                    items.append(item)
                i += 1
            data[key] = items if items else ""
        else:
            data[key] = val.strip("'\"")
    return data


def strip_frontmatter(text):
    return re.sub(r"^---\s*\n.*?\n---\s*(?:\n|$)", "", text, count=1, flags=re.S)


def parse_table(section_text):
    """Return (header, rows) for the first markdown table in the section."""
    header = None
    rows = []
    for raw in section_text.splitlines():
        line = raw.strip()
        if not line.startswith("|"):
            continue
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        if all(re.fullmatch(r":?-{2,}:?", cell) for cell in cells if cell):
            continue
        if header is None:
            header = cells
            continue
        rows.append(cells)
    return header, rows


def col_index(header, *keywords):
    for idx, name in enumerate(header or []):
        low = name.lower()
        if any(kw.lower() in low for kw in keywords):
            return idx
    return None


def cell(row, idx):
    if idx is None or idx >= len(row):
        return ""
    return row[idx].strip()


def backticked(text):
    return re.findall(r"`([^`]+)`", text or "")


def is_placeholder(row):
    """True when a table row is empty or only carries placeholder text like _(暂无)_."""
    if not row:
        return True
    for value in row:
        cleaned = value.strip("_*()（） ` ")
        if cleaned and "暂无" not in cleaned and "待补充" not in cleaned:
            return False
    return True


def load_vocab_groups(index_text):
    """Map each **group** line of the vocabulary section to its backticked tokens.

    The section has two kinds of groups: style tags (色调/气质/结构/手段) and
    usage groups (页面用途 scene / 模块用途 slot). The group label keeps the
    Chinese name, e.g. {"色调": {...}, "页面用途（scene）": {...}}.
    """
    sections = split_sections(index_text)
    vocab_text = sections.get("受控标签词表", "")
    groups = {}
    for line in vocab_text.splitlines():
        match = re.match(r"^\s*\*\*([^*]+)\*\*\s*[：:]\s*(.+)$", line)
        if not match:
            continue
        label = match.group(1).strip()
        tokens = set(backticked(match.group(2)))
        if not tokens:
            continue
        # "页面用途（scene）" -> "scene"; "模块用途（slot）" -> "slot"; otherwise keep label
        group = label
        for key in ("scene", "slot"):
            if key in label:
                group = key
                break
        groups[group] = tokens
    return groups


def load_vocab(index_text):
    """All controlled tokens (style tags + usage scenes/slots) as a flat set."""
    tokens = set()
    for group in load_vocab_groups(index_text).values():
        tokens.update(group)
    return tokens


def parse_usage_cell(text):
    """Read the 用途 column: `landing` for a page card, `landing` / `hero` for a section card."""
    tokens = [t.strip() for t in backticked(text) if t.strip()]
    if not tokens:
        return "", ""
    if len(tokens) >= 2:
        return tokens[0], tokens[1]
    return tokens[0], ""


def load_index(index_text):
    sections = split_sections(index_text)
    rows = {}
    header, table_rows = parse_table(sections.get("卡片清单", ""))
    for row in table_rows:
        if is_placeholder(row):
            continue
        id_cell = cell(row, col_index(header, "ID"))
        link = re.search(r"\[([^\]]+)\]\(([^)]+)\)", id_cell)
        if not link:
            continue
        card_id, path = link.group(1).strip(), link.group(2).strip()
        scene, slot = parse_usage_cell(cell(row, col_index(header, "用途")))
        rows[card_id] = {
            "id": card_id,
            "path": path,
            "archived": "archived" in path,
            "summary": cell(row, col_index(header, "一句话")),
            "type": cell(row, col_index(header, "类型")),
            "scene": scene,
            "slot": slot,
            "tags": backticked(cell(row, col_index(header, "标签"))),
            "fit": cell(row, col_index(header, "适合")),
            "avoid": cell(row, col_index(header, "慎用")),
            "confidence": cell(row, col_index(header, "置信度")),
            "evidence": cell(row, col_index(header, "证据")),
            "use_count": cell(row, col_index(header, "使用次数")),
        }
    return rows


def load_deep_cards(root):
    ref = root / "references"
    index_text = (ref / "index.md").read_text(encoding="utf-8") if (ref / "index.md").exists() else ""
    index_rows = load_index(index_text)
    cards = []
    patterns_dir = ref / "patterns"
    if patterns_dir.exists():
        card_paths = [(path, False) for path in sorted(patterns_dir.glob("*.md"))]
        archived_dir = patterns_dir / "archived"
        if archived_dir.is_dir():
            card_paths.extend((path, True) for path in sorted(archived_dir.glob("*.md")))
        for path, is_archived in card_paths:
            raw = path.read_text(encoding="utf-8")
            meta = parse_frontmatter(raw)
            body = strip_frontmatter(raw)
            sections = split_sections(body)
            summary = ""
            for line in sections.get("一句话概括", "").splitlines():
                if line.strip():
                    summary = line.strip()
                    break
            rules_text = ""
            for heading, content in sections.items():
                if heading.startswith("核心方法"):
                    rules_text = content.strip()
                    break
            tokens_css = ""
            for heading, content in sections.items():
                if heading.startswith("设计 tokens") or heading.startswith("设计令牌"):
                    fence = re.search(r"```(?:css)?\s*\n(.*?)```", content, re.S)
                    tokens_css = (fence.group(1) if fence else content).strip()
                    break
            row = index_rows.get(meta.get("id", path.stem), {})
            use_count = 0
            try:
                use_count = int(meta.get("use_count") or row.get("use_count") or 0)
            except ValueError:
                use_count = 0
            def as_list(key):
                value = meta.get(key)
                if isinstance(value, list):
                    return value
                if isinstance(value, str) and value.strip():
                    return [value.strip()]
                return []

            cards.append({
                "id": meta.get("id", path.stem),
                "name": meta.get("name", path.stem),
                "type": meta.get("type") or row.get("type") or "page",
                "scene": (meta.get("scene") or row.get("scene") or "").strip().strip("`"),
                "slot": (meta.get("slot") or row.get("slot") or "").strip().strip("`"),
                # Optional V2 metadata (all default to empty for legacy cards).
                "target_audience": as_list("target_audience"),
                "device": as_list("device"),
                "tech_stack": as_list("tech_stack"),
                "interaction": as_list("interaction"),
                "responsive": (meta.get("responsive") or "").strip(),
                "accessibility": (meta.get("accessibility") or "").strip(),
                "adaptation_cost": (meta.get("adaptation_cost") or "").strip(),
                "limitations": as_list("limitations"),
                "summary": summary or row.get("summary", ""),
                "rules_text": rules_text.lower(),
                "tokens_css": tokens_css,
                "tags": meta.get("tags") or row.get("tags") or [],
                "skin": meta.get("skin") or [],
                "bone": meta.get("bone") or [],
                "confidence": meta.get("confidence") or row.get("confidence") or "draft",
                "evidence": meta.get("evidence") or row.get("evidence") or "minimal",
                "use_count": use_count,
                "fit": row.get("fit", ""),
                "avoid": row.get("avoid", ""),
                "path": path.relative_to(root).as_posix(),
                "is_draft": False,
                "archived": bool(is_archived or row.get("archived") or (meta.get("status") == "archived")),
            })
    return cards, index_text


def load_drafts(root):
    ref = root / "references"
    drafts = []
    path = ref / "drafts.md"
    if not path.exists():
        return drafts
    sections = split_sections(path.read_text(encoding="utf-8"))
    active = sections.get("草稿清单", "")
    if not active:
        active = path.read_text(encoding="utf-8").split("## 已归档")[0]
    header, rows = parse_table(active)
    i_id = col_index(header, "ID")
    i_src = col_index(header, "来源")
    i_sum = col_index(header, "一句话")
    i_tags = col_index(header, "标签")
    i_date = col_index(header, "捕获日期", "日期")
    for row in rows:
        if is_placeholder(row):
            continue
        draft_id = cell(row, i_id).strip("` ")
        if not draft_id:
            continue
        drafts.append({
            "id": draft_id,
            "source": cell(row, i_src).strip("<> "),
            "summary": cell(row, i_sum),
            "tags": backticked(cell(row, i_tags)),
            "captured": cell(row, i_date),
            "path": "references/drafts.md",
            "is_draft": True,
            "archived": False,
            "type": "draft",
            "scene": "",
            "slot": "",
            "name": draft_id,
            "confidence": "draft",
            "evidence": "minimal",
            "use_count": 0,
            "skin": [],
            "bone": [],
            "fit": "",
            "avoid": "",
        })
    return drafts


def token_tags(token, vocab):
    """Resolve a raw query token to controlled tags."""
    token_low = token.lower()
    tags = set()
    if token_low in vocab:
        tags.add(token_low)
    for key, mapped in SYNONYMS.items():
        key_low = key.lower()
        if token_low == key_low:
            tags.update(t for t in mapped if t in vocab)
        elif has_cjk(key) and len(key) >= 2 and key in token:
            tags.update(t for t in mapped if t in vocab)
    return tags


def analyze_query(query, vocab):
    tokens = []
    seen = set()
    for raw in SPLIT_RE.split(query):
        raw = raw.strip().lower()
        if not raw or raw in seen:
            continue
        seen.add(raw)
        tokens.append({"token": raw, "tags": sorted(token_tags(raw, vocab))})
    return tokens


DIAL_DESC = {
    "variance": "1=居中克制 / 10=大胆不对称",
    "motion": "1=克制微动效 / 10=复杂编排",
    "density": "1=大留白 / 10=信息密集",
}
VARIANCE_BOLD = {"bold", "brutalist", "bento"}
VARIANCE_CALM = {"minimal", "swiss", "single-column"}


def dial_adjust(card, dials):
    """Apply 1-10 design dials on top of a matched card. Returns (bonus, reasons).

    Dials never create a match on their own (they run after the base score has
    passed the threshold); they only re-rank cards that already fit.
    """
    if not dials:
        return 0.0, []
    tags = set(card["tags"])
    bonus = 0.0
    reasons = []

    def scaled(value):
        # 5-6 is neutral; each point away from 5.5 moves the bonus by 0.4, capped at 1.8
        return max(-1.8, min(1.8, (value - 5.5) * 0.4))

    variance = dials.get("variance")
    if variance is not None and abs(scaled(variance)) >= 0.8:
        v = scaled(variance)
        if v > 0 and tags & VARIANCE_BOLD:
            bonus += v
            reasons.append("旋钮 variance={} 偏大胆 → 卡片大胆(+{:.1f})".format(variance, v))
        elif v > 0 and tags & VARIANCE_CALM:
            bonus -= v
            reasons.append("旋钮 variance={} 偏大胆 → 卡片太克制(-{:.1f})".format(variance, v))
        elif v < 0 and tags & VARIANCE_CALM:
            bonus += abs(v)
            reasons.append("旋钮 variance={} 偏克制 → 卡片克制(+{:.1f})".format(variance, abs(v)))
        elif v < 0 and tags & VARIANCE_BOLD:
            bonus -= abs(v)
            reasons.append("旋钮 variance={} 偏克制 → 卡片太大胆(-{:.1f})".format(variance, abs(v)))

    motion = dials.get("motion")
    if motion is not None and abs(scaled(motion)) >= 0.8:
        m = scaled(motion)
        if m > 0 and "motion-led" in tags:
            bonus += m
            reasons.append("旋钮 motion={} 要动效 → 卡片动效主导(+{:.1f})".format(motion, m))
        elif m < 0 and "motion-led" in tags:
            bonus -= abs(m)
            reasons.append("旋钮 motion={} 要克制 → 卡片动效主导(-{:.1f})".format(motion, abs(m)))

    density = dials.get("density")
    if density is not None and abs(scaled(density)) >= 0.8:
        d = scaled(density)
        if d > 0 and "data-dense" in tags:
            bonus += d
            reasons.append("旋钮 density={} 要密集 → 数据密集(+{:.1f})".format(density, d))
        elif d > 0 and "negative-space" in tags:
            bonus -= d
            reasons.append("旋钮 density={} 要密集 → 卡片大留白(-{:.1f})".format(density, d))
        elif d < 0 and "negative-space" in tags:
            bonus += abs(d)
            reasons.append("旋钮 density={} 要留白 → 卡片大留白(+{:.1f})".format(density, abs(d)))
        elif d < 0 and "data-dense" in tags:
            bonus -= abs(d)
            reasons.append("旋钮 density={} 要留白 → 卡片信息密集(-{:.1f})".format(density, abs(d)))

    return bonus, reasons


def score_card(card, tokens, dials=None, usage_vocab=None):
    score = 0.0
    reasons = []
    card_tags = set(card["tags"])
    card_usage = {u for u in (card.get("scene"), card.get("slot")) if u}
    asked_tags = {t for item in tokens for t in item["tags"]}
    skin_text = " ".join(card["skin"]).lower()
    bone_text = " ".join(card["bone"]).lower()
    name_text = "{} {}".format(card["name"], card["id"]).lower()
    summary = card["summary"].lower()
    fit = card["fit"].lower()
    avoid = card["avoid"].lower()
    rules_text = card.get("rules_text", "")

    for item in tokens:
        token = item["token"]
        tag_hits = sorted(set(item["tags"]) & card_tags)
        if tag_hits:
            score += 5.0 * len(tag_hits)
            reasons.append("标签 " + "/".join(tag_hits))
        usage_hits = sorted(set(item["tags"]) & card_usage)
        if usage_hits:
            score += 6.0 * len(usage_hits)
            reasons.append("用途 " + "/".join(usage_hits))
        if usage_vocab:
            # A query that names a page/module purpose should not quietly fall
            # back to cards of another purpose just because a style tag matched.
            for missed in sorted((set(item["tags"]) & usage_vocab) - card_usage):
                score -= 4.0
                reasons.append("用途 {} 未匹配(-)".format(missed))
        if item["tags"]:
            # Tag-mapped tokens are scored through tags only, so the same word
            # is not counted twice via free-text fields.
            continue
        if token in skin_text:
            score += 2.0
            reasons.append("皮:" + token)
        if token in bone_text:
            score += 2.0
            reasons.append("骨:" + token)
        if token in name_text:
            score += 3.0
            reasons.append("名:" + token)
        if token in summary:
            score += 1.5
            reasons.append("简介:" + token)
        if token in fit:
            score += 1.0
            reasons.append("适合:" + token)
        if token in rules_text:
            score += 1.5
            reasons.append("规则:" + token)
        if token in avoid:
            score -= 2.0
            reasons.append("慎用提到(-):" + token)

    for a, b in CONFLICTS:
        if a in asked_tags and b not in asked_tags and b in card_tags and a not in card_tags:
            score -= 4.0
            reasons.append("冲突:要{}但卡片是{}(-)".format(a, b))
        elif b in asked_tags and a not in asked_tags and a in card_tags and b not in card_tags:
            score -= 4.0
            reasons.append("冲突:要{}但卡片是{}(-)".format(b, a))

    if score < MIN_SCORE:
        return 0.0, []
    weight = DRAFT_WEIGHT if card["is_draft"] else CONFIDENCE_WEIGHT.get(card["confidence"], 0.9)
    score = score * weight + 0.05 * min(int(card.get("use_count") or 0), 5)
    bonus, dial_reasons = dial_adjust(card, dials)
    score += bonus
    reasons.extend(dial_reasons)
    if score < MIN_SCORE:
        return 0.0, []
    return round(score, 2), reasons


def usage_label(card):
    parts = [p for p in (card.get("scene"), card.get("slot")) if p]
    return " / ".join(parts)


def run_query(root, args):
    cards, index_text = load_deep_cards(root)
    vocab_groups = load_vocab_groups(index_text)
    vocab = load_vocab(index_text)
    usage_vocab = vocab_groups.get("scene", set()) | vocab_groups.get("slot", set())
    all_drafts = load_drafts(root)
    drafts = all_drafts if args.include_drafts else []
    include_archived = bool(getattr(args, "include_archived", False))
    active_cards = [c for c in cards if not c.get("archived")]
    archived_cards = [c for c in cards if c.get("archived")]

    def public_card(card):
        """Card fields that are useful to callers without the heavy raw text."""
        item = dict(card)
        item.pop("rules_text", None)
        item.pop("tokens_css", None)
        return item

    required_scenes = set()
    for chunk in getattr(args, "scene", None) or []:
        required_scenes.update(t.strip() for t in chunk.split(",") if t.strip())
    required_slots = set()
    for chunk in getattr(args, "slot", None) or []:
        required_slots.update(t.strip() for t in chunk.split(",") if t.strip())
    required_devices = set()
    for chunk in getattr(args, "device", None) or []:
        required_devices.update(t.strip().lower() for t in chunk.split(",") if t.strip())
    required_audience = set()
    for chunk in getattr(args, "audience", None) or []:
        required_audience.update(t.strip().lower() for t in chunk.split(",") if t.strip())

    def keep(card):
        if args.type and card["type"] != args.type:
            return False
        if required_scenes and card.get("scene") not in required_scenes:
            return False
        if required_slots and card.get("slot") not in required_slots:
            return False
        # V2 optional filters: cards without the metadata do not match.
        if required_devices:
            card_devices = {d.lower() for d in (card.get("device") or [])}
            if not (card_devices & required_devices):
                return False
        if required_audience:
            card_aud = " ".join(card.get("target_audience") or []).lower()
            if not any(a in card_aud for a in required_audience):
                return False
        return True

    required_tags = set()
    for chunk in getattr(args, "tag", None) or []:
        required_tags.update(t.strip() for t in chunk.split(",") if t.strip())
    if required_tags:
        base_keep = keep

        def keep(card):
            return base_keep(card) and required_tags.issubset(set(card["tags"]))

    filter_bits = []
    if args.type:
        filter_bits.append("type={}".format(args.type))
    if required_scenes:
        filter_bits.append("scene={}".format(",".join(sorted(required_scenes))))
    if required_slots:
        filter_bits.append("slot={}".format(",".join(sorted(required_slots))))
    if required_devices:
        filter_bits.append("device={}".format(",".join(sorted(required_devices))))
    if required_audience:
        filter_bits.append("audience={}".format(",".join(sorted(required_audience))))
    if required_tags:
        filter_bits.append("tag={}".format(",".join(sorted(required_tags))))

    def fail_id(wanted, close_ids, msg):
        if args.json:
            out(json.dumps({
                "ok": False,
                "mode": "id",
                "id": wanted,
                "error": msg,
                "close_ids": close_ids,
            }, ensure_ascii=False, indent=2))
        else:
            err("错误：" + msg)
        return 1

    selection_mode = "search"
    tokens = []
    dials_meta = {}
    results = []

    if getattr(args, "id", None):
        # Exact selection by frontmatter id. This is the single selection entry
        # shared by tokens / persist / JSON / plain output; keyword scoring is
        # never applied and a keyword argument is ignored with a notice.
        selection_mode = "id"
        wanted = args.id.strip()
        candidates = cards + all_drafts
        found = next((c for c in candidates if c["id"] == wanted), None)
        if found is None:
            all_ids = [c["id"] for c in candidates]
            close = difflib.get_close_matches(wanted, all_ids, n=5, cutoff=0.35)
            lowered = wanted.lower()
            for cid in all_ids:
                if cid != wanted and (lowered in cid.lower() or cid.lower() in lowered) and cid not in close:
                    close.append(cid)
            close = close[:5]
            msg = "找不到 ID 为 `{}` 的卡片。".format(wanted)
            if close:
                msg += " 相近 ID：" + "、".join(close)
            else:
                msg += " 库里没有相近 ID；用 --list 查看全部卡片。"
            return fail_id(wanted, close, msg)
        if args.query and args.query.strip():
            err("提示：已指定 --id，忽略关键词「{}」（--id 精确匹配优先，不参与关键词评分）。".format(args.query.strip()))
        if found["is_draft"]:
            err("提示：`{}` 是轻卡草稿（仅灵感，未验证，没有设计 tokens）。".format(wanted))
        if found.get("archived"):
            err("提示：`{}` 已归档（{}），默认不参与 tokens 导出 / persist。".format(wanted, found["path"]))
            if (args.tokens or args.persist) and not include_archived:
                err("错误：归档卡片不默认导出；如确认要导出，请加 --include-archived。")
                return 1
        card = dict(found)
        card["score"] = None
        card["reasons"] = ["精确匹配 ID"]
        results = [card]
        dials_meta = collect_dials(args)
    else:
        list_mode = args.list or (not (args.query and args.query.strip()) and bool(filter_bits))
        if list_mode:
            selection_mode = "list"
            listed_cards = cards if include_archived else active_cards
            deep = [c for c in listed_cards if keep(c)]
            shown_drafts = [d for d in drafts if keep(d)] if args.include_drafts else []
            if args.json:
                matched = [public_card(c) for c in sorted(deep, key=lambda c: (c.get("scene") or "", c.get("slot") or "", c["id"]))]
                matched.extend(public_card(d) for d in shown_drafts)
                payload = {
                    "mode": "list",
                    "query": args.query or "",
                    "filters": {
                        "type": args.type or "",
                        "scene": sorted(required_scenes),
                        "slot": sorted(required_slots),
                        "device": sorted(required_devices),
                        "audience": sorted(required_audience),
                        "tag": sorted(required_tags),
                    },
                    "tokens": [],
                    "matched": matched,
                    "matched_count": len(matched),
                    "deep_count": len(deep),
                    "draft_count": len(shown_drafts),
                    "pool": {
                        "deep_cards": len(active_cards) if not include_archived else len(cards),
                        "archived_cards": len(archived_cards),
                        "included_drafts": len(drafts),
                    },
                    "dials": {},
                }
                out(json.dumps(payload, ensure_ascii=False, indent=2))
                return 0
            lines = []
            lines.append("深卡 {} 张{}：".format(len(deep), "（筛选：{}）".format("，".join(filter_bits)) if filter_bits else ""))
            for card in sorted(deep, key=lambda c: (c.get("scene") or "", c.get("slot") or "", c["id"])):
                archived_note = " · 已归档" if card.get("archived") else ""
                lines.append("- {} [{} · 用途 {} · {}{} · 证据 {} · 用 {} 次] {} — {}".format(
                    card["id"], card["type"], usage_label(card) or "未标", card["confidence"], archived_note,
                    card["evidence"], card["use_count"], card["summary"] or card["name"],
                    " ".join("`{}`".format(t) for t in card["tags"])))
            if archived_cards and not include_archived:
                lines.append("（另有 {} 张已归档卡片，默认不参与检索/导出；加 --include-archived 查看）".format(len(archived_cards)))
            if args.include_drafts:
                lines.append("轻卡草稿 {} 张：".format(len(shown_drafts)))
                for draft in shown_drafts:
                    lines.append("- {} [轻卡 · 未验证] {} — {} （{}）".format(
                        draft["id"], draft["summary"], " ".join("`{}`".format(t) for t in draft["tags"]), draft["captured"]))
            out("\n".join(lines))
            return 0

        if not args.query or not args.query.strip():
            out("错误：请给出查询关键词，例如：python query.py \"深色 克制 技术感\"；或按 ID 精确查：--id linear-landing；或按用途筛：--scene landing / --slot hero / --list")
            return 2

        tokens = analyze_query(args.query, vocab)
        dials_meta = collect_dials(args)
        dial_values = {name: info["value"] for name, info in dials_meta.items()}

        pool_cards = cards if include_archived else active_cards
        pool = [c for c in pool_cards if keep(c)] + [d for d in drafts if keep(d)]
        for card in pool:
            score, reasons = score_card(card, tokens, dial_values or None, usage_vocab)
            if score > 0:
                card = dict(card)
                card["score"] = score
                card["reasons"] = reasons
                results.append(card)
        results.sort(key=lambda c: (-c["score"], -int(c.get("use_count") or 0), c["id"]))

    if args.tokens:
        if not results:
            err("未命中任何卡片，无法导出 tokens。")
            return 1
        card = next((c for c in results[: args.top] if not c["is_draft"] and c.get("tokens_css")), None)
        if card is None:
            err("命中的卡片（{}）没有「设计 tokens」小节，无法导出。见 card-template.md 的规范。".format(results[0]["id"]))
            return 1
        payload = build_tokens_payload(card, args.tokens)
        if args.out:
            try:
                safe_write(Path(args.out), payload, force=args.force)
            except SafeWriteError as exc:
                err("错误：{}".format(exc))
                return 1
            err("已写入 {}（来自卡片 {}）".format(args.out, card["id"]))
        else:
            out(payload.rstrip("\n"))
        return 0

    if args.persist:
        if not results:
            err("未命中任何卡片，未写入 design-system/（先调整关键词，或加 --include-drafts 看轻卡，或用 --id 点名卡片）。")
            return 1
        try:
            persist_design_system(args, results, dials_meta)
        except SafeWriteError as exc:
            err("错误：{}".format(exc))
            return 1

    if args.json:
        matched = [public_card(card) for card in results[: args.top]]
        payload = {
            "mode": selection_mode,
            "query": args.query or "",
            "tokens": tokens,
            "matched": matched,
            "matched_count": len(results),
            "pool": {
                "deep_cards": len(active_cards) if not include_archived else len(cards),
                "archived_cards": len(archived_cards),
                "included_drafts": len(drafts) if not getattr(args, "id", None) else len(all_drafts),
            },
            "dials": dials_meta,
        }
        if selection_mode == "id":
            payload["id"] = args.id.strip()
            if args.query and args.query.strip():
                payload["ignored_query"] = args.query.strip()
        out(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0

    if selection_mode == "id":
        card = results[0]
        lines = ["精确命中：{} （--id 精确匹配，不参与关键词评分）".format(card["id"])]
        if args.query and args.query.strip():
            lines.append("已忽略关键词：「{}」".format(args.query.strip()))
        if card["is_draft"]:
            lines.append("类型：轻卡草稿（仅灵感，未验证）")
        else:
            lines.append("类型：{} · 用途 {} · {} · 证据 {} · 用 {} 次".format(
                card["type"], usage_label(card) or "未标", card["confidence"], card["evidence"], card["use_count"]))
        if card.get("archived"):
            lines.append("状态：已归档（默认不参与 tokens 导出 / persist；如确需导出加 --include-archived）")
        lines.append("  {}".format(card["summary"]))
        lines.append("  路径: {}".format(card["path"]))
        out("\n".join(lines))
        return 0

    tag_summary = sorted({t for item in tokens for t in item["tags"]})
    free_summary = [item["token"] for item in tokens if not item["tags"]]
    lines = []
    lines.append("查询：「{}」".format(args.query))
    lines.append("识别：标签 {}；自由词 {}".format(
        ", ".join(tag_summary) or "（无）",
        ", ".join(free_summary) or "（无）"))
    if dials_meta:
        lines.append("旋钮：" + "；".join(
            "{}={}（{}）".format(name, info["value"], info["guidance"]) for name, info in dials_meta.items()))
    lines.append("")
    if not results:
        asked_usage = sorted(set(tag_summary) & usage_vocab)
        active_count = len(cards) if include_archived else len(active_cards)
        if asked_usage:
            lines.append("未命中：库里没有 {} 用途的卡（深卡 {} 张{}）。".format(
                " / ".join(asked_usage), active_count, "，轻卡 {} 张".format(len(drafts)) if args.include_drafts else "，轻卡未参与检索"))
        else:
            lines.append("未命中：库里没有匹配的卡（深卡 {} 张{}）。".format(
                active_count, "，轻卡 {} 张".format(len(drafts)) if args.include_drafts else "，轻卡未参与检索"))
        lines.append("下一步：1) 加 --include-drafts 看轻卡草稿（只能当灵感，不能当已验证方法）；")
        lines.append("        2) 换更短、更贴近词表的关键词重试一次，或用户点名时用 --id <id>；")
        lines.append("        3) 仍然没有就如实告诉用户「库里没有」，请用户投喂一个参考，或基于通用设计判断先做。不要硬套。")
        out("\n".join(lines))
        return 0

    lines.append("命中 {} 张（显示前 {} 张）：".format(len(results), min(args.top, len(results))))
    for rank, card in enumerate(results[: args.top], 1):
        if card["is_draft"]:
            meta = "轻卡 · 未验证"
        else:
            meta = "{} · 用途 {} · {} · 证据 {} · 用 {} 次".format(
                card["type"], usage_label(card) or "未标", card["confidence"], card["evidence"], card["use_count"])
            if card.get("archived"):
                meta += " · 已归档"
        lines.append("{}. {}  [{}]  分数 {:.1f}".format(rank, card["id"], meta, card["score"]))
        lines.append("   {}".format(card["summary"]))
        lines.append("   路径: {}".format(card["path"]))
        lines.append("   命中: {}".format("；".join(card["reasons"])))
    out("\n".join(lines))
    return 0


def main():
    parser = argparse.ArgumentParser(description="Query the web design pattern library.")
    parser.add_argument("query", nargs="?", help="Keywords describing the feeling, scenario or structure you want")
    parser.add_argument("--id", help="Select one card by exact frontmatter id (skips keyword scoring; overrides keywords/filters)")
    parser.add_argument("--top", type=int, default=3, help="Number of results to show (default 3)")
    parser.add_argument("--type", choices=["page", "section", "draft"], help="Only cards of this type")
    parser.add_argument("--scene", action="append", help="Only cards for this page purpose (landing / admin / docs / pricing ...), comma separated, repeatable")
    parser.add_argument("--slot", action="append", help="Only section cards for this module purpose (hero / pricing / table / empty-state ...), comma separated, repeatable")
    parser.add_argument("--tag", action="append", help="Require these tags (comma separated, repeatable)")
    parser.add_argument("--device", action="append", help="Only cards whose optional V2 device list includes this (desktop / tablet / mobile), comma separated, repeatable")
    parser.add_argument("--audience", action="append", help="Only cards whose optional V2 target_audience mentions this word, comma separated, repeatable")
    parser.add_argument("--include-drafts", action="store_true", help="Also search light draft cards in drafts.md")
    parser.add_argument("--include-archived", action="store_true", help="Include archived cards in list/search and allow --id export of an archived card")
    parser.add_argument("--list", action="store_true", help="List all cards instead of querying")
    parser.add_argument("--json", action="store_true", help="Machine-readable output")
    parser.add_argument("--variance", type=dial_value, metavar="1-10", help="Design dial: 1 calm/centered .. 10 bold/asymmetric")
    parser.add_argument("--motion", type=dial_value, metavar="1-10", help="Design dial: 1 subtle feedback only .. 10 rich choreography")
    parser.add_argument("--density", type=dial_value, metavar="1-10", help="Design dial: 1 spacious .. 10 data-dense")
    parser.add_argument("--tokens", choices=["css", "dtcg"], help="Export the top card's design tokens instead of the result list")
    parser.add_argument("--out", help="With --tokens: write the exported tokens to this file (refuses to overwrite without --force)")
    parser.add_argument("--persist", metavar="DIR", help="Write a design-system scaffold under DIR/design-system/<slug>/ (refuses to overwrite without --force)")
    parser.add_argument("-p", "--project", help="Project name for --persist (default: DIR name)")
    parser.add_argument("--page", help="With --persist: also create pages/<page>.md override scaffold")
    parser.add_argument("--force", action="store_true", help="With --persist/--out: overwrite existing files (otherwise refuse)")
    parser.add_argument("--skill-root", help="Skill directory (default: parent of scripts/)")
    args = parser.parse_args()
    root = Path(args.skill_root).resolve() if args.skill_root else Path(__file__).resolve().parent.parent
    sys.exit(run_query(root, args))


if __name__ == "__main__":
    main()
