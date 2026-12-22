#!/usr/bin/env python3
"""Feedback loop for skinbone cards: log usage, review it, reconcile and promote.

Usage:
    python feedback.py log <card-id> --project NAME --purpose TEXT --taken TEXT \
        --feedback TEXT [--result unrated|success|partial|fail|trial] \
        [--verified-by user|test --evidence TEXT] [--issue TAG ...] [--date YYYY-MM-DD]
    python feedback.py review [--json]
    python feedback.py reconcile [--dry-run] [--json]
    python feedback.py promote <card-id> --to proven|stable [--force]

What `log` does:
  - appends one row to the card's "## 使用记录" table
    (| 日期 | 项目 | 用途 | 取了什么（骨/皮/规则） | 结果 | 验证方式 | 证据 | 反馈 |),
    upgrading a legacy table in place when needed;
  - defaults --result to `unrated` (未评): a freshly generated page only records
    "used", not "succeeded";
  - only accepts `success` when the caller supplies --verified-by user|test and
    a non-empty --evidence (the model's own "looks good" is not verification);
  - sets frontmatter `use_count` and the index.md "使用次数" cell to the number
    of rows in that table (so the table is the single source of truth);
  - writes the card and index atomically (rollback on failure, so they never
    drift apart);
  - stores issue tags as a trailing `〔问题：tag1；tag2〕` inside the feedback
    cell so `review` can cluster repeated problems without a new column.

What `review` does:
  - aggregates rows per card: verified success / unverified success / partial /
    fail / unrated / trial counts, distinct real projects, last used date,
    issue clusters across cards;
  - counts only verified successes (`--verified-by` + `--evidence`) toward
    `proven`; suggests `proven` only when a stable card has >= 2 distinct real
    projects with verified successes and no failures;
  - suggests a 慎用/复核 when failures repeat, and keeps single failures visible
    as "single negative" (never auto-global);
  - flags unverified success rows, use_count mismatches, low-evidence cards and
    repeated issue tags (candidates for index.md 已知坑 / anti-patterns.md,
    human decides).

What `reconcile` does:
  - rewrites frontmatter `use_count` and the index cell to the table row count
    (use --dry-run to preview); card and index writes are atomic.

What `promote` does:
  - changes confidence in the card and index (stable -> proven, draft -> stable),
    refreshes the index stats line, and refuses when the evidence does not meet
    the standard unless --force is given.

Exit code 0 on success, 1 on errors. Only the Python standard library is used.
"""

import argparse
import datetime
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

from query import (
    atomic_write_many,
    cell,
    col_index,
    err,
    is_placeholder,
    out,
    parse_frontmatter,
    parse_table,
    split_sections,
)

USAGE_HEADER = ["日期", "项目", "用途", "取了什么（骨/皮/规则）", "结果", "验证方式", "证据", "反馈"]
RESULT_VALUES = {"成功", "部分", "失败", "小样", "未评"}
RESULT_ALIASES = {
    "成功": "成功", "success": "成功", "ok": "成功", "通过": "成功",
    "部分": "部分", "部分成功": "部分", "partial": "部分", "mixed": "部分",
    "失败": "失败", "fail": "失败", "failed": "失败",
    "小样": "小样", "迁移小样": "小样", "trial": "小样",
    "未评": "未评", "unrated": "未评", "待验证": "未评",
}
VERIFIED_VALUES = {"user", "test"}
VERIFIED_ALIASES = {
    "user": "user", "用户": "user", "用户确认": "user",
    "test": "test", "测试": "test", "验收": "test",
}
ISSUE_RE = re.compile(r"〔问题[：:]\s*([^〕]+?)\s*〕")
TRIAL_PROJECT_PREFIXES = ("迁移小样", "小样")
UNNAMED_PROJECTS = {"", "未注明", "未注明项目"}
FM_RE = re.compile(r"^(---\s*\n)(.*?)(\n---\s*(?:\n|$))", re.S)


# ---------------------------------------------------------------- helpers

def cell_text(value):
    """Make a value safe for a markdown table cell."""
    text = re.sub(r"\s+", " ", str(value or "")).strip()
    return text.replace("|", "／").strip()


def normalize_result(raw):
    key = (raw or "").strip().lower()
    return RESULT_ALIASES.get(key, RESULT_ALIASES.get(raw.strip(), ""))


def normalize_verified(raw):
    key = (raw or "").strip().lower()
    return VERIFIED_ALIASES.get(key, VERIFIED_ALIASES.get((raw or "").strip(), ""))


def is_verified(row):
    """A row only counts as a real success with user/test verification + evidence."""
    return (
        row.get("result") == "成功"
        and (row.get("verified_by") or "").strip().lower() in VERIFIED_VALUES
        and bool((row.get("evidence") or "").strip())
    )


def valid_date(raw):
    try:
        datetime.date.fromisoformat(str(raw).strip())
        return True
    except (TypeError, ValueError):
        return False


def frontmatter_replace(text, field, value):
    match = FM_RE.match(text)
    if not match:
        raise ValueError("卡片缺少 frontmatter")
    block = match.group(2)
    pattern = re.compile(r"(?m)^{}\s*:.*$".format(re.escape(field)))
    if not pattern.search(block):
        raise ValueError("frontmatter 缺少字段 `{}`".format(field))
    block = pattern.sub("{}: {}".format(field, value), block, count=1)
    return match.group(1) + block + match.group(3) + text[match.end():]


def usage_section(card_text):
    sections = split_sections(card_text)
    for heading, content in sections.items():
        if heading.startswith("使用记录"):
            return content
    return None


def infer_legacy_result(purpose, feedback):
    if (purpose or "").startswith(TRIAL_PROJECT_PREFIXES):
        return "小样"
    text = feedback or ""
    if any(word in text for word in ("不成立", "失败", "翻车", "不可用", "不通过")):
        return "失败"
    if "部分" in text:
        return "部分"
    return "成功"


def parse_usage_rows(card_text):
    """Return list of row dicts parsed from the card's 使用记录 table."""
    content = usage_section(card_text)
    if not content or "|" not in content:
        return []
    header, raw_rows = parse_table(content)
    if not header:
        return []
    i_date = col_index(header, "日期")
    i_project = col_index(header, "项目")
    i_purpose = col_index(header, "用途")
    i_taken = col_index(header, "取了什么", "取")
    i_result = col_index(header, "结果")
    i_verified = col_index(header, "验证方式", "验证")
    i_evidence = col_index(header, "证据")
    i_feedback = col_index(header, "反馈")
    rows = []
    for raw in raw_rows:
        if is_placeholder(raw):
            continue
        purpose = cell(raw, i_purpose)
        feedback = cell(raw, i_feedback)
        result = cell(raw, i_result) if i_result is not None else infer_legacy_result(purpose, feedback)
        if i_project is not None:
            project = cell(raw, i_project)
        else:
            project = "迁移小样" if result == "小样" else "未注明"
        issues = [t.strip() for t in ISSUE_RE.findall(feedback) for t in t.split("；") if t.strip()]
        verified_by = cell(raw, i_verified).strip("` ") if i_verified is not None else ""
        evidence_text = cell(raw, i_evidence) if i_evidence is not None else ""
        rows.append({
            "date": cell(raw, i_date),
            "project": project,
            "purpose": purpose,
            "taken": cell(raw, i_taken),
            "result": result or "",
            "verified_by": verified_by,
            "evidence": evidence_text,
            "feedback": feedback,
            "issues": issues,
        })
    return rows


def is_trial(row):
    project = (row.get("project") or "").strip()
    purpose = (row.get("purpose") or "").strip()
    return (
        row.get("result") == "小样"
        or project.startswith(TRIAL_PROJECT_PREFIXES)
        or purpose.startswith(TRIAL_PROJECT_PREFIXES)
    )


def render_usage_table(rows):
    lines = [
        "| " + " | ".join(USAGE_HEADER) + " |",
        "|" + "|".join(["---"] * len(USAGE_HEADER)) + "|",
    ]
    for row in rows:
        lines.append("| " + " | ".join([
            cell_text(row.get("date")),
            cell_text(row.get("project")),
            cell_text(row.get("purpose")),
            cell_text(row.get("taken")),
            cell_text(row.get("result")),
            cell_text(row.get("verified_by") or "-"),
            cell_text(row.get("evidence") or "-"),
            cell_text(row.get("feedback")),
        ]) + " |")
    return lines


def set_usage_rows(card_text, rows):
    """Rewrite (or create) the 使用记录 section table in the card text."""
    table = render_usage_table(rows)
    lines = card_text.splitlines()
    head_idx = None
    for idx, line in enumerate(lines):
        if re.match(r"^##\s+使用记录", line):
            head_idx = idx
            break
    if head_idx is None:
        base = card_text.rstrip("\n")
        return base + "\n\n## 使用记录\n\n" + "\n".join(table) + "\n"

    end_idx = len(lines)
    for idx in range(head_idx + 1, len(lines)):
        if lines[idx].startswith("## "):
            end_idx = idx
            break
    table_start = None
    table_end = None
    for idx in range(head_idx + 1, end_idx):
        if lines[idx].strip().startswith("|"):
            if table_start is None:
                table_start = idx
            table_end = idx + 1
        elif table_start is not None and lines[idx].strip():
            break
    if table_start is None:
        insert_at = head_idx + 1
        new_lines = lines[:insert_at] + [""] + table + [""] + lines[insert_at:]
    else:
        new_lines = lines[:table_start] + table + lines[table_end:]
    result = "\n".join(new_lines)
    if card_text.endswith("\n"):
        result += "\n"
    return result


# ---------------------------------------------------------------- index helpers

def find_index_row(index_text, card_id):
    """Return (lines, row_index, header_cells, cells) for the card's row."""
    lines = index_text.splitlines()
    in_section = False
    header = None
    for idx, line in enumerate(lines):
        if line.startswith("## "):
            in_section = line[3:].strip().startswith("卡片清单")
            header = None
            continue
        if not in_section or not line.strip().startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if all(re.fullmatch(r":?-{2,}:?", c) for c in cells if c):
            continue
        if header is None:
            header = cells
            continue
        link = re.search(r"\[([^\]]+)\]\(([^)]+)\)", cells[0] if cells else "")
        if link and link.group(1).strip() == card_id:
            return lines, idx, header, cells
    return lines, None, header, None


def update_index(index_text, card_id, use_count=None, confidence=None):
    lines, row_idx, header, cells = find_index_row(index_text, card_id)
    if row_idx is None:
        raise ValueError("index.md 卡片清单里找不到 `{}` 的行".format(card_id))
    if use_count is not None:
        idx = col_index(header, "使用次数")
        if idx is None or idx >= len(cells):
            raise ValueError("index.md 卡片清单缺少「使用次数」列")
        cells[idx] = str(use_count)
    if confidence is not None:
        idx = col_index(header, "置信度")
        if idx is None or idx >= len(cells):
            raise ValueError("index.md 卡片清单缺少「置信度」列")
        cells[idx] = confidence
    lines[row_idx] = "| " + " | ".join(cells) + " |"

    # Recompute the stats line from the table we just edited.
    i_conf = col_index(header, "置信度")
    counts = Counter()
    total = 0
    in_table = False
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("## "):
            in_table = stripped[3:].strip().startswith("卡片清单")
            continue
        if not in_table or not stripped.startswith("|"):
            continue
        row = [c.strip() for c in stripped.strip("|").split("|")]
        if all(re.fullmatch(r":?-{2,}:?", c) for c in row if c):
            continue
        if row == header:
            continue
        if i_conf is not None and i_conf < len(row):
            counts[row[i_conf].strip().strip("`")] += 1
            total += 1
    stats = "统计：共 {} 张卡（stable {} / proven {} / draft {}）".format(
        total, counts.get("stable", 0), counts.get("proven", 0), counts.get("draft", 0))
    for idx, line in enumerate(lines):
        if line.strip().startswith("统计："):
            lines[idx] = stats
            break
    result = "\n".join(lines)
    if index_text.endswith("\n"):
        result += "\n"
    return result


def card_path(root, card_id, archived=False):
    if archived:
        return root / "references" / "patterns" / "archived" / "{}.md".format(card_id)
    return root / "references" / "patterns" / "{}.md".format(card_id)


def load_index_rows(index_text):
    rows = {}
    lines = index_text.splitlines()
    in_section = False
    header = None
    for line in lines:
        if line.startswith("## "):
            in_section = line[3:].strip().startswith("卡片清单")
            header = None
            continue
        if not in_section or not line.strip().startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if all(re.fullmatch(r":?-{2,}:?", c) for c in cells if c):
            continue
        if header is None:
            header = cells
            continue
        link = re.search(r"\[([^\]]+)\]\(([^)]+)\)", cells[0] if cells else "")
        if not link:
            continue
        rows[link.group(1).strip()] = {
            "confidence": cell(cells, col_index(header, "置信度")).strip("`"),
            "evidence": cell(cells, col_index(header, "证据")).strip("`"),
            "use_count": cell(cells, col_index(header, "使用次数")),
        }
    return rows


def load_cards(root):
    cards = []
    patterns = root / "references" / "patterns"
    for path in sorted(patterns.glob("*.md")):
        cards.append(read_card(root, path, archived=False))
    archived = patterns / "archived"
    if archived.is_dir():
        for path in sorted(archived.glob("*.md")):
            cards.append(read_card(root, path, archived=True))
    return cards


def read_card(root, path, archived):
    text = path.read_text(encoding="utf-8")
    meta = parse_frontmatter(text)
    rows = parse_usage_rows(text)
    try:
        declared = int(meta.get("use_count", ""))
    except (TypeError, ValueError):
        declared = None
    return {
        "id": meta.get("id", path.stem),
        "path": path,
        "archived": archived,
        "meta": meta,
        "rows": rows,
        "declared_use_count": declared,
    }


# ---------------------------------------------------------------- analytics

def card_stats(card):
    rows = card["rows"]
    real = [r for r in rows if not is_trial(r)]
    trials = [r for r in rows if is_trial(r)]
    results = Counter(r["result"] for r in real)
    verified_success_rows = [r for r in real if is_verified(r)]
    unverified_success = [r for r in real if r["result"] == "成功" and not is_verified(r)]

    def named_projects(source):
        return sorted({(r["project"] or "").strip() for r in source
                       if (r["project"] or "").strip() and (r["project"] or "").strip() not in UNNAMED_PROJECTS},
                      key=str.casefold)

    projects = named_projects(real)
    verified_projects = named_projects(verified_success_rows)
    dated = [r["date"] for r in rows if valid_date(r["date"])]
    success = len(verified_success_rows)
    partial = results.get("部分", 0)
    fail = results.get("失败", 0)
    meta = card["meta"]
    return {
        "id": card["id"],
        "archived": card["archived"],
        "confidence": meta.get("confidence", ""),
        "evidence": meta.get("evidence", ""),
        "declared_use_count": card["declared_use_count"],
        "rows": len(rows),
        "trials": len(trials),
        "real_rows": len(real),
        "success": success,
        "verified_success": success,
        "unverified_success": len(unverified_success),
        "partial": partial,
        "fail": fail,
        "unrated": results.get("未评", 0),
        "unknown_results": sorted(r["result"] for r in real if r["result"] not in RESULT_VALUES),
        "projects": projects,
        "real_projects": len(projects),
        "verified_projects": verified_projects,
        "verified_project_count": len(verified_projects),
        "last_used": max(dated) if dated else "",
        "issues": Counter(t for r in rows for t in r["issues"]),
    }


def review_data(root, today=None):
    cards = load_cards(root)
    index_path = root / "references" / "index.md"
    index_rows = load_index_rows(index_path.read_text(encoding="utf-8")) if index_path.exists() else {}
    stats = [card_stats(c) for c in cards]
    promote, progress, review, single_negative, mismatch, low_evidence, unverified = [], [], [], [], [], [], []
    issue_usage = defaultdict(lambda: {"rows": 0, "card_set": set(), "cards": []})

    for card, st in zip(cards, stats):
        cid = st["id"]
        idx = index_rows.get(cid, {})
        problems = []
        if st["declared_use_count"] != st["rows"]:
            problems.append("卡片 use_count={} vs 记录 {} 行".format(st["declared_use_count"], st["rows"]))
        try:
            idx_count = int(idx.get("use_count", ""))
        except (TypeError, ValueError):
            idx_count = None
        if idx.get("use_count") not in (None, "") and idx_count != st["rows"]:
            problems.append("index 使用次数={} vs 记录 {} 行".format(idx.get("use_count"), st["rows"]))
        if problems:
            mismatch.append({"id": cid, "problems": problems})

        if st["unverified_success"]:
            unverified.append({
                "id": cid,
                "reason": "有 {} 条「成功」记录缺少验证方式/证据，不计入 proven；补 `--verified-by user|test --evidence \"...\"`，或核对后改为 unrated".format(
                    st["unverified_success"]),
            })

        if st["confidence"] == "stable" and not st["archived"]:
            verified_projects = st["verified_project_count"]
            eligible = verified_projects >= 2 and st["success"] >= 2 and st["fail"] == 0
            if eligible:
                promote.append({
                    "id": cid,
                    "reason": "{} 个不同真实项目的已验证成功（成功 {} / 部分 {} / 失败 {}），可升 proven".format(
                        verified_projects, st["success"], st["partial"], st["fail"]),
                })
            elif st["success"] >= 1 and st["fail"] == 0:
                need = max(0, 2 - verified_projects)
                progress.append({
                    "id": cid,
                    "reason": "已有 {} 个真实项目的已验证成功（成功 {} / 部分 {}）；升 proven 还需 {} 个不同项目的已验证成功且无失败".format(
                        verified_projects, st["success"], st["partial"], need or 1),
                })

        if st["confidence"] in ("stable", "proven") and st["real_rows"] > 0:
            bad = st["fail"] + st["partial"]
            if st["fail"] >= 2 or (bad >= 2 and bad / st["real_rows"] >= 0.5):
                review.append({
                    "id": cid,
                    "reason": "真实使用 {} 条里失败 {}、部分 {}，考虑回写「慎用场景」或复核置信度".format(
                        st["real_rows"], st["fail"], st["partial"]),
                })
            elif bad >= 1:
                detail = "1 条失败记录" if st["fail"] == 1 else "{} 条部分成功记录".format(st["partial"])
                single_negative.append({
                    "id": cid,
                    "reason": "{}；先记在卡片，不自动改全局 taste 或 anti-patterns，重复出现再升级".format(detail),
                })

        if st["evidence"] == "minimal":
            low_evidence.append({"id": cid, "reason": "evidence=minimal，证据偏少"})
        elif st["evidence"] == "partial" and st["success"] >= 2 and st["fail"] == 0:
            low_evidence.append({"id": cid, "reason": "已有多次成功使用但 evidence 仍是 partial，建议复抓补齐字族/动效/移动端证据"})
        if st["confidence"] == "draft" and st["success"] >= 1:
            low_evidence.append({"id": cid, "reason": "迁移小样之外已有成功使用，但 confidence 仍是 draft"})

        for row in card["rows"]:
            for tag in row["issues"]:
                item = issue_usage[tag]
                item["rows"] += 1
                if cid not in item["card_set"]:
                    item["card_set"].add(cid)
                    item["cards"].append(cid)

    clusters = []
    for tag, item in sorted(issue_usage.items(), key=lambda kv: (-kv[1]["rows"], kv[0])):
        clusters.append({
            "tag": tag,
            "rows": item["rows"],
            "cards": item["cards"],
            "repeated": item["rows"] >= 2 or len(item["cards"]) >= 2,
        })
    repeated = [c for c in clusters if c["repeated"]]
    singles = [c for c in clusters if not c["repeated"]]

    summary = {
        "cards": len(cards),
        "records": sum(s["rows"] for s in stats),
        "success": sum(s["success"] for s in stats),
        "unverified_success": sum(s["unverified_success"] for s in stats),
        "partial": sum(s["partial"] for s in stats),
        "fail": sum(s["fail"] for s in stats),
        "unrated": sum(s["unrated"] for s in stats),
        "trials": sum(s["trials"] for s in stats),
        "projects": sorted({p for s in stats for p in s["projects"]}, key=str.casefold),
        "verified_projects": sorted({p for s in stats for p in s["verified_projects"]}, key=str.casefold),
    }
    return {
        "ok": True,
        "date": (today or datetime.date.today()).isoformat(),
        "summary": summary,
        "cards": stats,
        "suggestions": {
            "promote": promote,
            "proven_progress": progress,
            "review": review,
            "single_negative": single_negative,
            "unverified_success": unverified,
            "repeated_issues": repeated,
            "single_issues": singles,
            "mismatch": mismatch,
            "low_evidence": low_evidence,
        },
    }


def render_review(data):
    s = data["summary"]
    lines = [
        "使用汇总（{}）：深卡 {} 张，使用记录 {} 条（已验证成功 {} / 未验证成功 {} / 部分 {} / 失败 {} / 未评 {} / 小样 {}），覆盖真实项目 {} 个（已验证成功项目 {} 个）".format(
            data["date"], s["cards"], s["records"], s["success"], s["unverified_success"],
            s["partial"], s["fail"], s["unrated"], s["trials"],
            len(s["projects"]), len(s["verified_projects"])),
        "",
    ]
    for st in data["cards"]:
        if st["rows"] == 0 and st["archived"]:
            continue
        flag = "（已归档）" if st["archived"] else ""
        lines.append("- {}{}：{} / {}，use_count={}，记录 {} 条（成功 {} / 未验证成功 {} / 部分 {} / 失败 {} / 未评 {} / 小样 {}），已验证成功项目 {} 个，最近 {}".format(
            st["id"], flag, st["confidence"], st["evidence"], st["declared_use_count"],
            st["rows"], st["success"], st["unverified_success"], st["partial"], st["fail"], st["unrated"], st["trials"],
            st["verified_project_count"], st["last_used"] or "—"))
    sug = data["suggestions"]
    lines.append("")
    lines.append("建议与动作")
    action_lines = []
    for item in sug["promote"]:
        action_lines.append("- [可升 proven] {}：{}；确认后跑 `python scripts/feedback.py promote {} --to proven`".format(
            item["id"], item["reason"], item["id"]))
    for item in sug["proven_progress"]:
        action_lines.append("- [proven 进度] {}：{}".format(item["id"], item["reason"]))
    for item in sug["review"]:
        action_lines.append("- [慎用/复核] {}：{}".format(item["id"], item["reason"]))
    for item in sug["single_negative"]:
        action_lines.append("- [单次负反馈] {}：{}".format(item["id"], item["reason"]))
    for item in sug.get("unverified_success", []):
        action_lines.append("- [未验证成功] {}：{}".format(item["id"], item["reason"]))
    for item in sug["repeated_issues"]:
        action_lines.append("- [重复问题] `{}` 出现 {} 次（卡：{}）→ 考虑写入 index.md「已知坑」或 anti-patterns.md（人工确认）".format(
            item["tag"], item["rows"], "、".join(item["cards"])))
    for item in sug["single_issues"]:
        action_lines.append("- [单次问题] `{}` 只出现 1 次（{}）：先观察，不升级".format(item["tag"], "、".join(item["cards"])))
    for item in sug["mismatch"]:
        action_lines.append("- [数据不一致] {}：{} → 跑 `python scripts/feedback.py reconcile`".format(
            item["id"], "；".join(item["problems"])))
    for item in sug["low_evidence"]:
        action_lines.append("- [证据/置信度] {}：{}".format(item["id"], item["reason"]))
    if not action_lines:
        action_lines.append("- 暂无需要动作的建议。继续用 `feedback.py log` 记录使用即可。")
    lines.extend(action_lines)
    return "\n".join(lines)


# ---------------------------------------------------------------- commands

def cmd_log(root, args):
    cid = args.card.strip()
    path = card_path(root, cid)
    if not path.exists():
        alt = card_path(root, cid, archived=True)
        if alt.exists():
            raise ValueError("`{}` 已归档（{}），不记录使用".format(cid, alt.relative_to(root).as_posix()))
        raise ValueError("找不到卡片：{}（先确认 ID，python scripts/query.py --list）".format(
            path.relative_to(root).as_posix()))
    if not valid_date(args.date):
        raise ValueError("--date 不是 YYYY-MM-DD：{}".format(args.date))
    result = normalize_result(args.result)
    if not result:
        raise ValueError("--result 只能是 unrated / success / partial / fail / trial（或 未评 / 成功 / 部分 / 失败 / 小样）")
    raw_verified = (getattr(args, "verified_by", None) or "").strip()
    verified_by = ""
    if raw_verified:
        verified_by = normalize_verified(raw_verified)
        if not verified_by:
            raise ValueError("--verified-by 只能是 user 或 test（用户确认 / 验收测试）")
    evidence_text = cell_text(getattr(args, "evidence", None) or "")
    if result == "成功":
        if verified_by not in VERIFIED_VALUES or not evidence_text:
            raise ValueError(
                "result=success 需要同时提供 --verified-by user|test 与 --evidence \"...\"；"
                "刚生成或只有模型自评时请用 --result unrated（未评）"
            )
    elif result in ("未评", "小样"):
        if verified_by or evidence_text:
            raise ValueError("--result {} 不应带 --verified-by / --evidence；验证信息只在确认成功时记录".format(result))
    for field, value in (("--project", args.project), ("--purpose", args.purpose),
                         ("--taken", args.taken), ("--feedback", args.feedback)):
        if not str(value).strip():
            raise ValueError("{} 不能为空".format(field))

    feedback = cell_text(args.feedback)
    issues = [cell_text(t) for t in (args.issue or []) if cell_text(t)]
    if issues and not ISSUE_RE.search(feedback):
        feedback = "{} 〔问题：{}〕".format(feedback, "；".join(issues))

    card_text = path.read_text(encoding="utf-8")
    rows = parse_usage_rows(card_text)
    rows.append({
        "date": args.date,
        "project": cell_text(args.project),
        "purpose": cell_text(args.purpose),
        "taken": cell_text(args.taken),
        "result": result,
        "verified_by": verified_by,
        "evidence": evidence_text,
        "feedback": feedback,
        "issues": issues,
    })

    index_path = root / "references" / "index.md"
    if not index_path.exists():
        raise ValueError("references/index.md 不存在")
    index_text = index_path.read_text(encoding="utf-8")
    # Fail before writing anything when the index row is missing.
    update_index(index_text, cid, use_count=len(rows))

    new_card = frontmatter_replace(card_text, "use_count", len(rows))
    new_card = set_usage_rows(new_card, rows)
    new_index = update_index(index_text, cid, use_count=len(rows))
    # Atomic pair write: if the index write fails the card is rolled back too.
    atomic_write_many([(path, new_card), (index_path, new_index)], force=True)

    out("已记录使用：{}（{}，{}）".format(cid, args.date, result))
    out("  项目：{} · 用途：{}".format(cell_text(args.project), cell_text(args.purpose)))
    if result == "成功":
        out("  验证：{} · 证据：{}".format(verified_by, evidence_text))
    elif result == "未评":
        out("  说明：未评只表示「生成过/用过」，不计入 proven；用户确认或测试通过后再记成功。")
    out("  使用次数：{}（卡片与 index 已同步；以使用记录表行数为准）".format(len(rows)))
    if issues:
        out("  问题标签：{}（review 会按标签汇总，重复出现才建议升级）".format("、".join(issues)))
    out("下一步：python scripts/feedback.py review 查看汇总；python scripts/validate.py 体检。")


def cmd_review(root, args):
    data = review_data(root)
    if args.json:
        out(json.dumps(data, ensure_ascii=False, indent=2))
    else:
        out(render_review(data))


def cmd_reconcile(root, args):
    index_path = root / "references" / "index.md"
    index_text = index_path.read_text(encoding="utf-8")
    changes = []
    pending_writes = {}
    for path in sorted((root / "references" / "patterns").glob("*.md")):
        card = read_card(root, path, archived=False)
        cid = card["id"]
        rows = len(card["rows"])
        card_text = path.read_text(encoding="utf-8")
        if card["declared_use_count"] != rows:
            changes.append({"id": cid, "target": "card use_count",
                            "from": card["declared_use_count"], "to": rows})
            if not args.dry_run:
                card_text = frontmatter_replace(card_text, "use_count", rows)
                pending_writes[path] = card_text
        idx = load_index_rows(index_text).get(cid)
        if idx is not None:
            try:
                idx_count = int(idx.get("use_count", ""))
            except (TypeError, ValueError):
                idx_count = None
            if idx_count != rows:
                changes.append({"id": cid, "target": "index 使用次数",
                                "from": idx.get("use_count"), "to": rows})
                if not args.dry_run:
                    index_text = update_index(index_text, cid, use_count=rows)
                    pending_writes[index_path] = index_text
    if not args.dry_run and pending_writes:
        atomic_write_many([(path, text) for path, text in pending_writes.items()], force=True)

    if args.json:
        out(json.dumps({"ok": True, "dry_run": args.dry_run, "changes": changes}, ensure_ascii=False, indent=2))
        return
    if not changes:
        out("全部一致：use_count 与使用记录行数相等，无需修正。")
        return
    verb = "将修正" if args.dry_run else "已修正"
    for ch in changes:
        out("{} {}：{} {} → {}".format(verb, ch["id"], ch["target"], ch["from"], ch["to"]))
    out("共 {} 处{}。{}".format(len(changes), verb, "（--dry-run 未写入）" if args.dry_run else "跑 validate.py 确认。"))


def proven_eligible(st):
    return st["verified_project_count"] >= 2 and st["success"] >= 2 and st["fail"] == 0


def cmd_promote(root, args):
    cid = args.card.strip()
    path = card_path(root, cid)
    if not path.exists():
        raise ValueError("找不到卡片：{}".format(cid))
    card_text = path.read_text(encoding="utf-8")
    meta = parse_frontmatter(card_text)
    current = (meta.get("confidence") or "").strip()
    target = args.to
    if current == target:
        out("{} 已经是 {}，无需变更。".format(cid, target))
        return
    if target == "proven" and current != "stable":
        raise ValueError("只有 stable 的卡才能升 proven（{} 当前是 {}）".format(cid, current))
    if target == "stable" and current != "draft":
        raise ValueError("stable 升级只用于 draft → stable（{} 当前是 {}）".format(cid, current))

    reasons = []
    if target == "proven":
        st = card_stats(read_card(root, path, archived=False))
        if not proven_eligible(st):
            reasons.append("需要 ≥2 个不同真实项目的已验证成功（--verified-by user|test + --evidence）且无失败，目前 {} 个项目 / 已验证成功 {} / 未验证成功 {} / 失败 {}".format(
                st["verified_project_count"], st["success"], st["unverified_success"], st["fail"]))
        try:
            if int(meta.get("use_count", 0)) < 2:
                reasons.append("use_count={}（需 ≥2）".format(meta.get("use_count")))
        except (TypeError, ValueError):
            reasons.append("use_count 不是整数")
    else:
        migration = next((c for h, c in split_sections(card_text).items() if h.startswith("迁移小样")), "")
        if not re.search(r"(?<!不)通过", migration):
            reasons.append("迁移小样里没有「通过」结论")

    if reasons and not args.force:
        raise ValueError("不满足升级条件：{}。如确认要破例，加 --force（不建议，会跳过上述检查）".format("；".join(reasons)))

    index_path = root / "references" / "index.md"
    index_text = index_path.read_text(encoding="utf-8")
    new_card = frontmatter_replace(card_text, "confidence", target)
    new_index = update_index(index_text, cid, confidence=target)
    atomic_write_many([(path, new_card), (index_path, new_index)], force=True)
    out("已升级 {}：{} → {}{}".format(cid, current, target, "（--force 破例）" if reasons else ""))
    if target == "proven":
        out("提示：卡片 frontmatter、index 置信度与统计行已更新；重跑 python scripts/gallery.py 刷新画廊。")
    out("下一步：python scripts/validate.py 体检。")


def main():
    parser = argparse.ArgumentParser(description="skinbone feedback loop: log / review / reconcile / promote usage of cards.")
    parser.add_argument("--skill-root", help="Skill directory (default: parent of scripts/)")
    sub = parser.add_subparsers(dest="command", required=True)

    p_log = sub.add_parser("log", help="Append one usage row to a card and sync use_count")
    p_log.add_argument("card", help="Card id (e.g. ponytail-dev)")
    p_log.add_argument("--project", required=True, help="Project name (use '迁移小样：xxx' or --result trial for migration trials)")
    p_log.add_argument("--purpose", required=True, help="What the card was used for (page / module / scene)")
    p_log.add_argument("--taken", required=True, help="What was taken from the card (bone / skin / rules)")
    p_log.add_argument("--result", default="unrated",
                       help="unrated | success | partial | fail | trial (or 未评 / 成功 / 部分 / 失败 / 小样); default: unrated")
    p_log.add_argument("--verified-by", choices=["user", "test"],
                       help="Required for --result success: user confirmation or passing test")
    p_log.add_argument("--evidence", help="Required for --result success: user confirmation note or test/acceptance link or record")
    p_log.add_argument("--feedback", required=True, help="What happened; keep it concrete")
    p_log.add_argument("--issue", action="append", help="Reusable problem tag; repeatable (stored as 〔问题：...〕 in the feedback cell)")
    p_log.add_argument("--date", default=datetime.date.today().isoformat(), help="YYYY-MM-DD (default: today)")

    p_review = sub.add_parser("review", help="Aggregate usage records and print suggestions")
    p_review.add_argument("--json", action="store_true", help="Machine-readable output")

    p_reconcile = sub.add_parser("reconcile", help="Sync use_count with the number of 使用记录 rows")
    p_reconcile.add_argument("--dry-run", action="store_true", help="Preview changes without writing")
    p_reconcile.add_argument("--json", action="store_true", help="Machine-readable output")

    p_promote = sub.add_parser("promote", help="Change confidence (draft -> stable or stable -> proven)")
    p_promote.add_argument("card", help="Card id")
    p_promote.add_argument("--to", required=True, choices=["stable", "proven"], help="Target confidence")
    p_promote.add_argument("--force", action="store_true", help="Bypass the evidence check (not recommended)")

    args = parser.parse_args()
    root = Path(args.skill_root).resolve() if getattr(args, "skill_root", None) else Path(__file__).resolve().parent.parent

    try:
        if args.command == "log":
            cmd_log(root, args)
        elif args.command == "review":
            cmd_review(root, args)
        elif args.command == "reconcile":
            cmd_reconcile(root, args)
        elif args.command == "promote":
            cmd_promote(root, args)
    except ValueError as exc:
        err("错误：{}".format(exc))
        sys.exit(1)


if __name__ == "__main__":
    main()
