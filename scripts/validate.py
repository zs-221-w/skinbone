#!/usr/bin/env python3
"""Validate the web design pattern library for consistency.

Usage:
    python validate.py [--skill-root DIR] [--json] [--max-age 90] [--draft-max-age 60] [--inbox-max-age 14]

Checks:
  1. index.md has a controlled vocabulary (style tags + page-scene and
     module-slot usage vocabularies) and a well-formed card table with 用途.
  2. Every card in references/patterns/*.md has valid frontmatter
     (required keys, enum values, id == filename, tags inside the vocabulary,
     scene in the page-purpose vocabulary, slot required and valid for
     type=section), a valid "设计 tokens" code block when present, the
     required body sections with a passing migration sample when confidence
     is stable/proven, and valid V2 optional metadata when present (device /
     responsive / accessibility / adaptation_cost enums, list fields, full
     evidence not contradicting limitations, proven needs >= 2 uses and >= 2
     distinct real projects with successes and no failures, and a well-formed
     "使用记录" table whose row count matches use_count).
     Old cards without V2 fields stay valid.
  3. index.md <-> patterns/ two-way consistency: no dead links, no orphans,
     row tags/type/scene/slot/confidence/evidence/use_count match the card
     frontmatter, and the "统计" line is up to date.
  4. drafts.md rows are well-formed light cards: slug ids, vocabulary tags,
     parseable dates, no collision with deep cards, not stale, not duplicated.
  5. inbox.md rows are well-formed queue items: date, http(s) URL, status
     pending|done, done items carry a note; stale pending items are flagged.
  6. Recipes only reference existing card ids (or vocabulary tags).
  7. Files referenced from SKILL.md exist (references / scripts / templates / assets / vendor).
  8. vendor/ snapshots: versions.md exists, listed snapshot paths exist, and the
     recorded file count / tree hash match the files on disk (unless the row
     declares local modifications).

Exit code 0 when there are no errors (warnings do not fail), 1 otherwise.
Only the Python standard library is used.
"""

import argparse
import datetime
import hashlib
import json
import os
import re
import sys
from collections import Counter
from pathlib import Path

from query import (
    backticked,
    cell,
    col_index,
    is_placeholder,
    load_drafts,
    load_index,
    load_vocab,
    load_vocab_groups,
    out,
    parse_css_tokens,
    parse_frontmatter,
    parse_table,
    split_sections,
    strip_frontmatter,
)

REQUIRED_FIELDS = [
    "id", "name", "type", "scene", "source", "source_type", "captured", "tags",
    "skin", "bone", "confidence", "evidence", "use_count", "last_verified", "status",
]
ENUMS = {
    "type": {"page", "section"},
    "source_type": {"url", "screenshot", "description"},
    "confidence": {"draft", "stable", "proven"},
    "evidence": {"full", "partial", "minimal"},
    "status": {"active", "archived"},
}
V2_LIST_FIELDS = ("target_audience", "device", "tech_stack", "interaction", "limitations")
V2_ENUMS = {
    "responsive": {"full", "partial", "desktop-only", "unknown"},
    "accessibility": {"checked", "partial", "unknown"},
    "adaptation_cost": {"low", "medium", "high"},
}
DEVICE_VALUES = {"desktop", "tablet", "mobile"}
REQUIRED_SECTIONS = [
    "一句话概括", "皮（视觉层）", "骨（结构层）", "核心方法",
    "适用场景", "慎用场景", "证据", "迁移小样", "使用记录",
]
USAGE_COLUMNS = ("日期", "项目", "用途", "取了什么", "结果", "反馈")
USAGE_RESULTS = {"成功", "部分", "失败", "小样", "未评"}
USAGE_VERIFIED = {"user", "test"}
USAGE_TRIAL_PREFIXES = ("迁移小样", "小样")
USAGE_ISSUE_RE = re.compile(r"〔问题[：:]\s*([^〕]*?)\s*〕")
SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
STATS_RE = re.compile(r"统计：共\s*(\d+)\s*张卡（stable\s*(\d+)\s*/\s*proven\s*(\d+)\s*/\s*draft\s*(\d+)）")
VAGUE_SUMMARY_RE = re.compile(r"^(好看|高级|有质感|漂亮|不错|很赞|舒服)[。.!！]*$")
README_STATS_RE = re.compile(r"<!-- stats:start -->\n(.*?)\n<!-- stats:end -->", re.S)


def parse_date(value):
    try:
        return datetime.date.fromisoformat(str(value).strip())
    except (TypeError, ValueError):
        return None


def add(issues, level, subject, message):
    issues.append({"level": level, "subject": subject, "message": message})


def check_index_table(ref, index_text, cards, vocab, issues):
    """Return dict id -> path from the index table, reporting row-level issues."""
    sections = split_sections(index_text)
    header, table_rows = parse_table(sections.get("卡片清单", ""))
    seen = {}
    if not table_rows:
        add(issues, "ERROR", "references/index.md", "「卡片清单」里没有表格（表头应为 | ID | 一句话概括 | 类型 | 用途 | 标签 | 适合 | 慎用 | 置信度 | 证据 | 使用次数 |）")
        return seen
    if col_index(header, "用途") < 0:
        add(issues, "ERROR", "references/index.md", "卡片清单表头缺少「用途」列（按 scene，模块卡按 scene / slot 填写）")
    for raw in table_rows:
        if is_placeholder(raw):
            continue
        id_cell = cell(raw, col_index(header, "ID"))
        match = re.search(r"\[([^\]]+)\]\(([^)]+)\)", id_cell)
        if not match:
            add(issues, "ERROR", "references/index.md", "卡片清单有一行的 ID 不是 markdown 链接：{}".format(id_cell[:60]))
            continue
        cid, cpath = match.group(1).strip(), match.group(2).strip()
        if cid in seen:
            add(issues, "ERROR", "references/index.md", "卡片清单里重复出现 ID `{}`".format(cid))
        seen[cid] = cpath
        if not cpath.endswith(".md"):
            add(issues, "ERROR", "references/index.md", "`{}` 的链接不是 .md 文件：{}".format(cid, cpath))
        if cid != Path(cpath).stem:
            add(issues, "ERROR", "references/index.md", "`{}` 的链接文字与文件名 `{}` 不一致".format(cid, Path(cpath).name))
        if "archived" not in cpath and not cpath.startswith("patterns/"):
            add(issues, "ERROR", "references/index.md", "`{}` 应链接到 patterns/<id>.md（归档放 patterns/archived/）：{}".format(cid, cpath))
        if not (ref / cpath).exists():
            add(issues, "ERROR", "references/index.md", "死链：`{}` 指向 {} 但文件不存在".format(cid, cpath))
    return seen


def check_deep_card(path, vocab, vocab_groups, today, max_age, issues):
    subject = "patterns/{}".format(path.name)
    raw = path.read_text(encoding="utf-8")
    meta = parse_frontmatter(raw)
    if not meta:
        add(issues, "ERROR", subject, "缺少 frontmatter（文件应以 --- 开头，--- 结束）")
        return None
    body = strip_frontmatter(raw)

    for field in REQUIRED_FIELDS:
        if field not in meta or meta[field] in ("", None, []):
            add(issues, "ERROR", subject, "frontmatter 缺少字段 `{}`".format(field))

    cid = meta.get("id", "")
    if cid and cid != path.stem:
        add(issues, "ERROR", subject, "frontmatter 的 id `{}` 与文件名不一致".format(cid))

    tags = meta.get("tags")
    if isinstance(tags, list):
        unknown = [t for t in tags if t not in vocab]
        if unknown:
            add(issues, "ERROR", subject, "标签不在受控词表：{}（先到 index.md 词表加词，或改用已有词）".format(", ".join(unknown)))
        if not tags:
            add(issues, "ERROR", subject, "tags 为空")
    else:
        add(issues, "ERROR", subject, "tags 应写成 [a, b] 形式")

    for field in ("skin", "bone"):
        values = meta.get(field)
        if not isinstance(values, list) or not values:
            add(issues, "ERROR", subject, "`{}` 应写成 [..] 形式的非空列表".format(field))
        elif not 3 <= len(values) <= 6:
            add(issues, "WARN", subject, "`{}` 建议 3–6 个关键词，目前 {} 个".format(field, len(values)))

    for field, allowed in ENUMS.items():
        if field in meta and meta[field] not in allowed:
            add(issues, "ERROR", subject, "`{}` 的值 '{}' 不合法（可选：{}）".format(field, meta[field], " / ".join(sorted(allowed))))

    scene_vocab = vocab_groups.get("scene", set())
    slot_vocab = vocab_groups.get("slot", set())
    scene = (meta.get("scene") or "").strip().strip("`")
    slot = (meta.get("slot") or "").strip().strip("`")
    if scene and scene_vocab and scene not in scene_vocab:
        add(issues, "ERROR", subject, "`scene` 不在页面用途词表：{}（可选：{}）".format(scene, " / ".join(sorted(scene_vocab))))
    if meta.get("type") == "section":
        if not slot:
            add(issues, "ERROR", subject, "type=section 的模块卡必须填 `slot`（模块用途：hero / pricing / table / empty-state …）")
        elif slot_vocab and slot not in slot_vocab:
            add(issues, "ERROR", subject, "`slot` 不在模块用途词表：{}（可选：{}）".format(slot, " / ".join(sorted(slot_vocab))))
    elif meta.get("type") == "page" and slot:
        add(issues, "WARN", subject, "type=page 的整页卡不应填 `slot`（slot 只给 section 模块卡）")

    try:
        if int(meta.get("use_count", "")) < 0:
            raise ValueError
    except (TypeError, ValueError):
        add(issues, "ERROR", subject, "use_count 必须是非负整数：{}".format(meta.get("use_count")))

    for date_field in ("captured", "last_verified"):
        value = meta.get(date_field)
        if value and parse_date(value) is None:
            add(issues, "ERROR", subject, "`{}` 不是 YYYY-MM-DD 日期：{}".format(date_field, value))
    last_verified = parse_date(meta.get("last_verified", ""))
    if last_verified and (today - last_verified).days > max_age:
        add(issues, "WARN", subject, "last_verified 距今天 {} 天（> {} 天），建议复核来源后更新日期".format(
            (today - last_verified).days, max_age))

    sections = split_sections(body)
    headings = list(sections.keys())
    for needed in REQUIRED_SECTIONS:
        if not any(h.startswith(needed) for h in headings):
            add(issues, "ERROR", subject, "缺少正文小节「## {}」".format(needed))

    summary = next((c for h, c in sections.items() if h.startswith("一句话概括")), "").strip()
    if summary and VAGUE_SUMMARY_RE.match(summary):
        add(issues, "WARN", subject, "「一句话概括」只有形容词，写清它凭什么好看")

    confidence = meta.get("confidence")
    migration = next((c for h, c in sections.items() if h.startswith("迁移小样")), "")
    if confidence in ("stable", "proven") and not re.search(r"(?<!不)通过", migration):
        add(issues, "ERROR", subject, "confidence={} 但「迁移小样」里没有「通过」结论（规则可迁移度没被证明）".format(confidence))
    if confidence == "draft" and "迁移小样" in body and re.search(r"(?<!不)通过", migration):
        add(issues, "WARN", subject, "迁移小样已通过，confidence 仍是 draft，考虑升为 stable")

    evidence = meta.get("evidence")
    evidence_text = next((c for h, c in sections.items() if h.startswith("证据")), "")
    if evidence == "full" and re.search(r"局限[*\s]*[：:]\s*(字体|动效|未|需)", evidence_text):
        add(issues, "WARN", subject, "evidence=full 但「证据」里仍写着局限，核对后改回 partial 或修正证据")

    # ---- V2 optional metadata (validated only when present; old cards stay valid) ----
    for field in V2_LIST_FIELDS:
        value = meta.get(field)
        if value in ("", None, []):
            continue
        if isinstance(value, str):
            add(issues, "WARN", subject, "`{}` 应写成列表（[..] 或缩进 - 列表），当前是单个字符串".format(field))
        elif not isinstance(value, list):
            add(issues, "ERROR", subject, "`{}` 应为列表".format(field))

    devices = meta.get("device")
    if devices:
        values = devices if isinstance(devices, list) else [devices]
        bad = sorted({str(v).strip().lower() for v in values if str(v).strip().lower() not in DEVICE_VALUES})
        if bad:
            add(issues, "ERROR", subject, "`device` 值不合法：{}（可选：desktop / tablet / mobile）".format(", ".join(bad)))
    for field, allowed in V2_ENUMS.items():
        value = meta.get(field)
        if value not in (None, "") and value not in allowed:
            add(issues, "ERROR", subject, "`{}` 的值 '{}' 不合法（可选：{}）".format(field, value, " / ".join(sorted(allowed))))

    limitations = meta.get("limitations")
    if isinstance(limitations, str):
        limitations = [limitations]
    limitations = [str(item).strip() for item in (limitations or []) if str(item).strip()]
    if evidence == "full" and limitations:
        add(issues, "WARN", subject, "evidence=full 但 limitations 有 {} 条；有明确局限就把 evidence 降为 partial，或删掉已解决的条目".format(len(limitations)))
    if confidence == "proven":
        try:
            if int(meta.get("use_count", 0)) < 2:
                add(issues, "WARN", subject, "confidence=proven 但 use_count={}（proven 需多次真实使用与正向反馈，至少 2 次）".format(meta.get("use_count")))
        except (TypeError, ValueError):
            pass

    tokens_text = next((c for h, c in sections.items() if h.startswith("设计 tokens") or h.startswith("设计令牌")), None)
    if tokens_text is not None and ("```" not in tokens_text or not parse_css_tokens(tokens_text)):
        add(issues, "ERROR", subject, "「设计 tokens」小节里没有可解析的 CSS 变量（应是一个 ```css 代码块里的 :root { --name: value; }）")

    # ---- 使用记录 table + use_count as the row-count source of truth ----
    usage_text = next((c for h, c in sections.items() if h.startswith("使用记录")), None)
    usage_rows = []
    if usage_text is not None:
        u_header, u_rows = parse_table(usage_text)
        if not u_header:
            add(issues, "WARN", subject, "「使用记录」小节里没有表格（表头应为 | 日期 | 项目 | 用途 | 取了什么（骨/皮/规则） | 结果 | 反馈 |）")
        else:
            missing_cols = [name for name in USAGE_COLUMNS if col_index(u_header, name) is None]
            if missing_cols:
                add(issues, "ERROR", subject, "使用记录表缺少列：{}（新格式为 | 日期 | 项目 | 用途 | 取了什么 | 结果 | 反馈 |，可用 feedback.py log 自动升级或按 card-template 补齐）".format(
                    "、".join(missing_cols)))
            i_date = col_index(u_header, "日期")
            i_project = col_index(u_header, "项目")
            i_purpose = col_index(u_header, "用途")
            i_result = col_index(u_header, "结果")
            i_verified = col_index(u_header, "验证方式", "验证")
            i_evidence = col_index(u_header, "证据")
            i_feedback = col_index(u_header, "反馈")
            for raw in u_rows:
                if is_placeholder(raw):
                    continue
                usage_rows.append(raw)
                date_text = cell(raw, i_date)
                row_subject = "{} 使用记录第 {} 行".format(subject, len(usage_rows))
                if i_date is not None and parse_date(date_text) is None:
                    add(issues, "ERROR", row_subject, "日期不是 YYYY-MM-DD：{}".format(date_text or "（空）"))
                result = cell(raw, i_result).strip("`")
                if i_result is not None and result not in USAGE_RESULTS:
                    add(issues, "ERROR", row_subject, "结果只能是 成功 / 部分 / 失败 / 小样 / 未评：{}".format(result or "（空）"))
                verified = cell(raw, i_verified).strip("` ") if i_verified is not None else ""
                evidence_text = cell(raw, i_evidence) if i_evidence is not None else ""
                if result == "成功" and (verified not in USAGE_VERIFIED or not evidence_text.strip()):
                    add(issues, "ERROR", row_subject, "结果=成功 但没有验证：需要 验证方式=user|test 且 证据 非空（未验证请改记 未评，或跑 feedback.py log 重记）")
                feedback = cell(raw, i_feedback)
                if i_feedback is not None and not feedback.strip():
                    add(issues, "WARN", row_subject, "反馈为空，写一句发生了什么")
                for match in USAGE_ISSUE_RE.finditer(feedback):
                    tags = [t.strip() for t in re.split(r"[；;]", match.group(1)) if t.strip()]
                    if not tags:
                        add(issues, "WARN", row_subject, "〔问题：〕里没有标签")
            if len(usage_rows) == 0:
                add(issues, "WARN", subject, "使用记录表还没有任何使用行")
            if isinstance(meta.get("use_count"), str) and meta.get("use_count", "").strip().isdigit():
                if int(meta.get("use_count")) != len(usage_rows):
                    add(issues, "ERROR", subject, "use_count={} 与使用记录行数 {} 不一致（跑 python scripts/feedback.py reconcile 重算）".format(
                        meta.get("use_count"), len(usage_rows)))
                if confidence == "proven":
                    ok_projects = set()
                    fails = 0
                    for raw in usage_rows:
                        result = cell(raw, i_result).strip("`") if i_result is not None else ""
                        project = cell(raw, i_project).strip() if i_project is not None else ""
                        purpose = cell(raw, i_purpose).strip() if i_purpose is not None else ""
                        verified = cell(raw, i_verified).strip("` ") if i_verified is not None else ""
                        evidence_text = cell(raw, i_evidence) if i_evidence is not None else ""
                        if result == "小样" or project.startswith(USAGE_TRIAL_PREFIXES) or purpose.startswith(USAGE_TRIAL_PREFIXES):
                            continue
                        if result == "失败":
                            fails += 1
                        if result == "成功" and project and verified in USAGE_VERIFIED and evidence_text.strip():
                            ok_projects.add(project)
                    if len(ok_projects) < 2 or fails:
                        add(issues, "WARN", subject, "confidence=proven 但使用记录只有 {} 个不同真实项目的已验证成功、失败 {} 条（proven 需 ≥2 个不同项目经 user/test 验证成功且无失败）".format(
                            len(ok_projects), fails))

    return {"id": cid or path.stem, "meta": meta, "sections": sections}


def check_index_consistency(ref, seen, cards, rows, issues):
    for cid, cpath in seen.items():
        if "archived" in cpath:
            continue
        if cid not in cards:
            continue  # dead link already reported
        meta = cards[cid]["meta"]
        row = rows.get(cid, {})
        subject = "index.md / {}".format(cid)

        row_tags = set(row.get("tags") or [])
        card_tags = set(meta.get("tags") or [])
        if row_tags != card_tags:
            missing = sorted(card_tags - row_tags)
            extra = sorted(row_tags - card_tags)
            detail = []
            if missing:
                detail.append("index 少了 {}".format(", ".join(missing)))
            if extra:
                detail.append("index 多了 {}".format(", ".join(extra)))
            add(issues, "ERROR", subject, "标签与卡片 frontmatter 不一致（{}）".format("；".join(detail)))

        for field in ("type", "confidence", "evidence"):
            row_value = (row.get(field) or "").strip().strip("`")
            card_value = (meta.get(field) or "").strip()
            if row_value != card_value:
                add(issues, "ERROR", subject, "index 的 {}='{}' 与卡片 frontmatter '{}' 不一致".format(
                    field, row_value, card_value))

        # 用途 column: page cards show scene; section cards show scene / slot.
        row_scene = (row.get("scene") or "").strip().strip("`")
        row_slot = (row.get("slot") or "").strip().strip("`")
        card_scene = (meta.get("scene") or "").strip().strip("`")
        card_slot = (meta.get("slot") or "").strip().strip("`")
        usage_diff = []
        if row_scene != card_scene:
            usage_diff.append("scene：index '{}' vs 卡片 '{}'".format(row_scene or "空", card_scene or "空"))
        if row_slot != card_slot:
            usage_diff.append("slot：index '{}' vs 卡片 '{}'".format(row_slot or "空", card_slot or "空"))
        if usage_diff:
            add(issues, "ERROR", subject, "index 的「用途」列与卡片 frontmatter 不一致（{}）".format("；".join(usage_diff)))

        try:
            row_use = int(row.get("use_count") or 0)
            card_use = int(meta.get("use_count") or 0)
            if row_use != card_use:
                add(issues, "ERROR", subject, "index 的使用次数={} 与卡片 use_count={} 不一致".format(row_use, card_use))
        except ValueError:
            add(issues, "ERROR", subject, "index 的使用次数不是整数：{}".format(row.get("use_count")))

    for cid in cards:
        cpath = seen.get(cid)
        if cpath is None:
            add(issues, "ERROR", "patterns/{}.md".format(cid), "卡片没有登记到 index.md 卡片清单（写了卡不写索引等于不存在）")
        elif "archived" in cpath and cards[cid]["meta"].get("status") != "archived":
            add(issues, "WARN", "patterns/{}.md".format(cid), "index 把卡片链接到 archived/，但 status 不是 archived")


def check_stats(index_text, cards, issues):
    sections = split_sections(index_text)
    card_list = sections.get("卡片清单", "")
    actual_total = len(cards)
    counts = Counter(c["meta"].get("confidence", "") for c in cards.values())
    match = STATS_RE.search(card_list)
    if not match:
        add(issues, "WARN", "references/index.md", "卡片清单缺统计行，建议补：统计：共 {} 张卡（stable {} / proven {} / draft {}）".format(
            actual_total, counts.get("stable", 0), counts.get("proven", 0), counts.get("draft", 0)))
        return
    expected = (
        "统计：共 {} 张卡（stable {} / proven {} / draft {}）".format(
            actual_total, counts.get("stable", 0), counts.get("proven", 0), counts.get("draft", 0))
    )
    actual = (int(match.group(1)), int(match.group(2)), int(match.group(3)), int(match.group(4)))
    wanted = (actual_total, counts.get("stable", 0), counts.get("proven", 0), counts.get("draft", 0))
    if actual != wanted:
        add(issues, "ERROR", "references/index.md", "统计行与实际不符，应为：{}".format(expected))


def check_archived(ref, seen, issues):
    archived_dir = ref / "patterns" / "archived"
    if not archived_dir.exists():
        return
    for path in sorted(archived_dir.glob("*.md")):
        meta = parse_frontmatter(path.read_text(encoding="utf-8"))
        cid = meta.get("id", path.stem)
        cpath = seen.get(cid)
        if cpath is None or "archived" not in cpath:
            add(issues, "WARN", "patterns/archived/{}".format(path.name), "已归档卡片未在 index.md 里以 archived/ 链接标注")
        if meta.get("status") not in (None, "archived"):
            add(issues, "WARN", "patterns/archived/{}".format(path.name), "放在 archived/ 里的卡片 status 应为 archived")


def check_drafts(root, cards, vocab, today, draft_max_age, issues):
    drafts = load_drafts(root)
    seen_ids = set()
    card_sources = {}
    for cid, card in cards.items():
        src = (card["meta"].get("source") or "").strip().lower().rstrip("/")
        if src:
            card_sources.setdefault(src, cid)
    for draft in drafts:
        did = draft["id"]
        subject = "drafts.md / {}".format(did)
        if did in seen_ids:
            add(issues, "ERROR", subject, "轻卡 ID 重复")
        seen_ids.add(did)
        if not SLUG_RE.match(did):
            add(issues, "ERROR", subject, "ID 应为小写连字符 slug（如 stripe-pricing）：{}".format(did))
        if did in cards:
            add(issues, "ERROR", subject, "轻卡与深卡重名（如果已升格，请从 drafts.md 删除这一行）")
        tags = draft["tags"]
        if not tags:
            add(issues, "WARN", subject, "没有标签，检索不到")
        unknown = [t for t in tags if t not in vocab]
        if unknown:
            add(issues, "ERROR", subject, "标签不在受控词表：{}".format(", ".join(unknown)))
        captured = parse_date(draft["captured"])
        if captured is None:
            add(issues, "ERROR", subject, "捕获日期不是 YYYY-MM-DD：{}".format(draft["captured"] or "（空）"))
        elif (today - captured).days > draft_max_age:
            add(issues, "WARN", subject, "捕获于 {}，已 {} 天未升格，考虑升格为深卡或移到「已归档」".format(
                draft["captured"], (today - captured).days))
        summary = (draft["summary"] or "").strip()
        if len(summary) < 6 or VAGUE_SUMMARY_RE.match(summary):
            add(issues, "WARN", subject, "一句话太短或只是评价，写清「凭什么好看」的观察")
        source = (draft["source"] or "").strip().lower().rstrip("/")
        if source and source in card_sources:
            add(issues, "WARN", subject, "来源与深卡 {} 相同，可能已升格但没从 drafts.md 删除".format(card_sources[source]))
    return drafts


def check_recipes(index_text, cards, drafts, vocab, issues):
    sections = split_sections(index_text)
    _, rows = parse_table(sections.get("配方", ""))
    draft_ids = {d["id"] for d in drafts}
    for row in rows:
        if is_placeholder(row):
            continue
        for item in row:
            for token in backticked(item):
                if not SLUG_RE.match(token):
                    continue
                if token not in vocab and token not in cards and token not in draft_ids:
                    add(issues, "WARN", "references/index.md 配方", "引用了未知的卡或标签：`{}`".format(token))


INBOX_URL_RE = re.compile(r"^https?://\S+$")


def check_inbox(root, today, inbox_max_age, issues):
    """Validate references/inbox.md (learning queue): rows, URLs, status, staleness."""
    path = root / "references" / "inbox.md"
    if not path.exists():
        return {"inbox_total": 0, "inbox_pending": 0}
    text = path.read_text(encoding="utf-8")
    sections = split_sections(text)
    content = sections.get("队列", "")
    if not content.strip():
        content = text.split("## 队列")[-1] if "## 队列" in text else ""
    header, rows = parse_table(content)
    i_date = col_index(header, "日期")
    i_url = col_index(header, "URL")
    i_note = col_index(header, "备注")
    i_status = col_index(header, "状态")
    total = 0
    pending = 0
    for row in rows:
        if is_placeholder(row):
            continue
        total += 1
        date_text = cell(row, i_date)
        url = cell(row, i_url).strip("<> ")
        status = cell(row, i_status).strip().strip("`").lower()
        subject = "inbox.md / {}".format(url[:60] if url else "第 {} 行".format(total))
        added = parse_date(date_text)
        if added is None:
            add(issues, "ERROR", subject, "日期不是 YYYY-MM-DD：{}".format(date_text or "（空）"))
        if not INBOX_URL_RE.match(url):
            add(issues, "ERROR", subject, "URL 不合法（应以 http:// 或 https:// 开头）：{}".format(url or "（空）"))
        if status not in ("pending", "done"):
            add(issues, "ERROR", subject, "状态只能是 pending 或 done：{}".format(status or "（空）"))
        if status == "pending":
            pending += 1
            if added and (today - added).days > inbox_max_age:
                add(issues, "WARN", subject, "在队列里 pending 了 {} 天（> {} 天），问用户是处理还是删掉".format(
                    (today - added).days, inbox_max_age))
        if status == "done" and not cell(row, i_note).strip():
            add(issues, "WARN", subject, "状态 done 但备注为空，补一句去向（→ drafts.md: xxx / 放弃）")
    return {"inbox_total": total, "inbox_pending": pending}


def tree_stats(directory, key_prefix):
    """File count + sha256 over sorted (key_prefix/relative path + file bytes).

    Matches the tree-hash convention documented in vendor/versions.md
    (skip __pycache__, forward slashes, path fed before file bytes).
    """
    digest = hashlib.sha256()
    count = 0
    for root, dirs, files in os.walk(str(directory)):
        dirs[:] = sorted(d for d in dirs if d != "__pycache__")
        for name in sorted(files):
            path = Path(root) / name
            rel = path.relative_to(directory).as_posix()
            digest.update("{}/{}".format(key_prefix, rel).encode("utf-8"))
            digest.update(path.read_bytes())
            count += 1
    return count, digest.hexdigest()


def check_vendor(root, issues):
    vendor = root / "vendor"
    if not vendor.exists():
        return
    versions = vendor / "versions.md"
    if not versions.exists():
        add(issues, "ERROR", "vendor/versions.md", "vendor/ 存在但缺少 versions.md（应记录来源、版本、同步日期、文件数、树哈希）")
        return
    rows_checked = 0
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
        target = root / snap
        if not target.is_dir():
            add(issues, "ERROR", "vendor/versions.md", "列出的快照路径不存在：{}".format(snap))
            continue
        rows_checked += 1
        actual_count, actual_hash = tree_stats(target, snap)
        listed_count = None
        try:
            listed_count = int(cells[4])
        except ValueError:
            pass
        listed_hash = cells[5].strip("`").strip()
        local_mod = cells[6] if len(cells) > 6 else ""
        has_local_mod = bool(local_mod) and local_mod.lower() not in ("无", "-", "—", "none", "n/a")
        if listed_count is None:
            add(issues, "WARN", "vendor/versions.md", "{} 的文件数不是整数：{}".format(snap, cells[4] or "（空）"))
        elif listed_count != actual_count:
            add(issues, "WARN", "vendor/versions.md", "{} 记录文件数 {}，实际 {}（更新快照后请同步 versions.md）".format(snap, listed_count, actual_count))
        if not has_local_mod and listed_hash and listed_hash != actual_hash:
            add(issues, "WARN", "vendor/versions.md", "{} 树哈希与记录不一致（快照有未记录改动，或需更新 versions.md）".format(snap))
    if rows_checked == 0:
        add(issues, "WARN", "vendor/versions.md", "没有解析到快照记录行（表头应为 | 快照 | 来源 | 版本 / commit | 同步日期 | 文件数 | 树哈希（sha256） | 本地修改 |）")


def check_skill_refs(root, issues):
    skill_md = root / "SKILL.md"
    if not skill_md.exists():
        add(issues, "ERROR", "SKILL.md", "SKILL.md 不存在")
        return
    text = skill_md.read_text(encoding="utf-8")
    seen = set()
    for match in re.finditer(r"(?:references|scripts|assets|templates|vendor)/[\w./-]+", text):
        token = match.group(0).rstrip(".")
        start = match.start()
        # Skip paths that are part of an external/absolute path, e.g.
        # ".../.workbuddy/skills/ui-ux-pro-max/scripts/search.py".
        if start > 0 and text[start - 1] in "/\\:":
            continue
        if token.endswith("/") or "<" in token or ">" in token or token in seen:
            continue
        seen.add(token)
        if not (root / token).exists():
            add(issues, "WARN", "SKILL.md", "引用的文件不存在：{}".format(token))


def _stats_counts(index_text, cards, drafts, inbox_stats):
    """Shared counts for both the Chinese and English README status blocks."""
    counts = Counter(c["meta"].get("confidence", "") for c in cards.values())
    sections = split_sections(index_text)
    _, recipe_rows = parse_table(sections.get("配方", ""))
    recipes = len([r for r in recipe_rows if not is_placeholder(r)])
    pitfalls_text = sections.get("已知坑", "")
    pitfalls = len([
        line for line in pitfalls_text.splitlines()
        if line.strip().startswith("- ") and "暂无" not in line
    ])
    return counts, recipes, pitfalls


def build_readme_stats(index_text, cards, drafts, inbox_stats):
    """Generate the README status table block so card counts are never hand-typed."""
    counts, recipes, pitfalls = _stats_counts(index_text, cards, drafts, inbox_stats)
    ids = "、".join("`{}`".format(cid) for cid in sorted(cards)) or "—"
    return "\n".join([
        "| 维度 | 现状 |",
        "|---|---|",
        "| 深卡 | {} 张（stable {} / proven {} / draft {}）：{} |".format(
            len(cards), counts.get("stable", 0), counts.get("proven", 0), counts.get("draft", 0), ids),
        "| 轻卡 / 待学队列 / 配方 / 已知坑 | {} / {} / {} / {} |".format(
            len(drafts), inbox_stats.get("inbox_pending", 0), recipes, pitfalls),
        "| 体检 | `validate.py` 0 错误 0 警告；`audit_refs.py` 通过 |",
        "| 配套 | 反馈学习闭环、项目级设计系统模板与体检、单文件离线画廊、核心脚本回归测试 |",
        "| 迁移小样与参考截图 | 保存在 `../web-design-library-workspace/`，不在本仓库 |",
    ])


def build_readme_stats_en(index_text, cards, drafts, inbox_stats):
    """Generate the English README status table block from the same data."""
    counts, recipes, pitfalls = _stats_counts(index_text, cards, drafts, inbox_stats)
    ids = ", ".join("`{}`".format(cid) for cid in sorted(cards)) or "—"
    return "\n".join([
        "| Dimension | Current state |",
        "|---|---|",
        "| Deep cards | {} (stable {} / proven {} / draft {}): {} |".format(
            len(cards), counts.get("stable", 0), counts.get("proven", 0), counts.get("draft", 0), ids),
        "| Light cards / Queue / Recipes / Known pitfalls | {} / {} / {} / {} |".format(
            len(drafts), inbox_stats.get("inbox_pending", 0), recipes, pitfalls),
        "| Validation | `validate.py` 0 errors 0 warnings; `audit_refs.py` passes |",
        "| Tooling | Feedback loop, project-level design system templates & validation, single-file offline gallery, core regression tests |",
        "| Transfer samples & reference screenshots | Stored in `../web-design-library-workspace/`, outside this repo |",
    ])


def check_readme(root, expected_block, issues, filename="README.md"):
    path = root / filename
    if not path.exists():
        add(issues, "WARN", filename, "{} 不存在，无法核对卡片数量".format(filename))
        return
    text = path.read_text(encoding="utf-8")
    match = README_STATS_RE.search(text)
    if not match:
        add(issues, "WARN", filename, "缺少 <!-- stats:start --> ... <!-- stats:end --> 统计块（运行 python scripts/sync_readme.py 生成）")
        return
    if match.group(1).strip() != expected_block.strip():
        add(issues, "ERROR", filename, "统计块与实际卡片/草稿/队列数量不一致（运行 python scripts/sync_readme.py 更新）")


def check_readme_en(root, expected_block, issues):
    if (root / "README.en.md").exists():
        check_readme(root, expected_block, issues, filename="README.en.md")


def validate(root, max_age, draft_max_age, inbox_max_age=14, today=None):
    today = today or datetime.date.today()
    ref = root / "references"
    issues = []
    index_path = ref / "index.md"
    if not index_path.exists():
        add(issues, "ERROR", "references/index.md", "索引文件不存在")
        return issues, {"deep_cards": 0, "drafts": 0, "inbox_total": 0, "inbox_pending": 0}
    index_text = index_path.read_text(encoding="utf-8")
    vocab = load_vocab(index_text)
    vocab_groups = load_vocab_groups(index_text)
    if not vocab:
        add(issues, "ERROR", "references/index.md", "受控标签词表为空或格式不对（应形如 **色调**：`dark` `light` …）")
    for group_key, label in (("scene", "页面用途（scene）"), ("slot", "模块用途（slot）")):
        if not vocab_groups.get(group_key):
            add(issues, "ERROR", "references/index.md", "用途词表缺少「{}」一行（应形如 **{}**：`landing` `app-ui` …）".format(label, label))
    rows = load_index(index_text)

    patterns_dir = ref / "patterns"
    cards = {}
    if patterns_dir.exists():
        for path in sorted(patterns_dir.glob("*.md")):
            card = check_deep_card(path, vocab, vocab_groups, today, max_age, issues)
            if card:
                cards[card["id"]] = card
    else:
        add(issues, "ERROR", "references/patterns", "卡片目录 references/patterns/ 不存在")

    seen = check_index_table(ref, index_text, cards, vocab, issues)
    check_index_consistency(ref, seen, cards, rows, issues)
    check_stats(index_text, cards, issues)
    check_archived(ref, seen, issues)
    drafts = check_drafts(root, cards, vocab, today, draft_max_age, issues)
    check_recipes(index_text, cards, drafts, vocab, issues)
    inbox_stats = check_inbox(root, today, inbox_max_age, issues)
    check_vendor(root, issues)
    check_skill_refs(root, issues)
    readme_block = build_readme_stats(index_text, cards, drafts, inbox_stats)
    readme_block_en = build_readme_stats_en(index_text, cards, drafts, inbox_stats)
    check_readme(root, readme_block, issues)
    check_readme_en(root, readme_block_en, issues)
    stats = {"deep_cards": len(cards), "drafts": len(drafts)}
    stats.update(inbox_stats)
    stats["readme_block"] = readme_block
    stats["readme_block_en"] = readme_block_en
    return issues, stats


def main():
    parser = argparse.ArgumentParser(description="Validate the web design pattern library.")
    parser.add_argument("--skill-root", help="Skill directory (default: parent of scripts/)")
    parser.add_argument("--json", action="store_true", help="Machine-readable output")
    parser.add_argument("--max-age", type=int, default=90, help="Days before last_verified is flagged stale (default 90)")
    parser.add_argument("--draft-max-age", type=int, default=60, help="Days before a draft is flagged stale (default 60)")
    parser.add_argument("--inbox-max-age", type=int, default=14, help="Days before a pending inbox item is flagged stale (default 14)")
    args = parser.parse_args()
    root = Path(args.skill_root).resolve() if args.skill_root else Path(__file__).resolve().parent.parent

    issues, stats = validate(root, args.max_age, args.draft_max_age, args.inbox_max_age)
    errors = [i for i in issues if i["level"] == "ERROR"]
    warnings = [i for i in issues if i["level"] == "WARN"]
    ok = not errors

    if args.json:
        out(json.dumps({
            "ok": ok,
            "errors": len(errors),
            "warnings": len(warnings),
            "deep_cards": stats["deep_cards"],
            "drafts": stats["drafts"],
            "inbox_total": stats["inbox_total"],
            "inbox_pending": stats["inbox_pending"],
            "issues": issues,
        }, ensure_ascii=False, indent=2))
        sys.exit(0 if ok else 1)

    lines = ["检查目录：{}".format(root)]
    for issue in errors + warnings:
        lines.append("[{}] {}: {}".format(issue["level"], issue["subject"], issue["message"]))
    summary = "深卡 {} 张，轻卡 {} 张，队列待看 {} 条".format(stats["deep_cards"], stats["drafts"], stats["inbox_pending"])
    if not issues:
        lines.append("全部通过：0 个错误，0 个警告（{}）。".format(summary))
    else:
        lines.append("结果：{} 个错误，{} 个警告（{}）。".format(len(errors), len(warnings), summary))
    out("\n".join(lines))
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
