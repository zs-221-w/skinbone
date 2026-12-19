#!/usr/bin/env python3
"""Render the pattern library as a standalone, offline-friendly gallery.html.

Usage:
    python gallery.py [--out FILE] [--skill-root DIR]

Reads:
    references/index.md       vocabulary, index table, recipes, known pitfalls
    references/patterns/*.md  deep cards (frontmatter + full body)
    references/drafts.md      light draft cards
    references/inbox.md       learning queue (pending / done links)

Writes one self-contained HTML file (no external fonts, scripts or styles) so
it can be opened from disk or shared as a single file. Only the standard
library is used.
"""

import argparse
import datetime
import html
import re
import sys
from pathlib import Path

from query import (
    is_placeholder,
    load_drafts,
    load_index,
    load_vocab,
    out,
    parse_frontmatter,
    parse_table,
    split_sections,
    strip_frontmatter,
)

TYPE_LABEL = {"page": "整页卡", "section": "模块卡"}


def esc(text):
    return html.escape(str(text or ""), quote=True)


def inline_md(text):
    s = esc(text)
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"\[([^\]]+)\]\((https?://[^)]+)\)", r'<a href="\2" target="_blank" rel="noreferrer">\1</a>', s)
    return s


BLOCK_START_RE = re.compile(r"^(#|```|\||- |\* |\d+[.、]\s*)")


def md_to_html(md):
    """Small markdown subset -> HTML (headings, lists, tables, code, emphasis)."""
    lines = (md or "").splitlines()
    html_parts = []
    i = 0
    n = len(lines)
    while i < n:
        stripped = lines[i].strip()
        if not stripped:
            i += 1
            continue
        if stripped.startswith("```"):
            buf = []
            i += 1
            while i < n and not lines[i].strip().startswith("```"):
                buf.append(lines[i])
                i += 1
            i += 1
            html_parts.append("<pre><code>{}</code></pre>".format(esc("\n".join(buf))))
            continue
        if stripped.startswith("|") and i + 1 < n and "-" in lines[i + 1] and re.match(r"^\s*\|?[\s:|-]+\|?\s*$", lines[i + 1]):
            rows = []
            while i < n and lines[i].strip().startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            rows = [r for r in rows if not all(re.fullmatch(r":?-{2,}:?", c) for c in r if c)]
            if rows:
                head, body = rows[0], rows[1:]
                table = ["<div class=\"table-wrap\"><table><thead><tr>"]
                table.extend("<th>{}</th>".format(inline_md(c)) for c in head)
                table.append("</tr></thead><tbody>")
                for row in body:
                    table.append("<tr>" + "".join("<td>{}</td>".format(inline_md(c)) for c in row) + "</tr>")
                table.append("</tbody></table></div>")
                html_parts.append("".join(table))
            continue
        if stripped.startswith(("- ", "* ")):
            items = []
            while i < n and lines[i].strip().startswith(("- ", "* ")):
                items.append("<li>{}</li>".format(inline_md(lines[i].strip()[2:])))
                i += 1
            html_parts.append("<ul>{}</ul>".format("".join(items)))
            continue
        if re.match(r"^\d+[.、]\s*", stripped):
            items = []
            while i < n and re.match(r"^\d+[.、]\s*", lines[i].strip()):
                text = re.sub(r"^\d+[.、]\s*", "", lines[i].strip())
                items.append("<li>{}</li>".format(inline_md(text)))
                i += 1
            html_parts.append("<ol>{}</ol>".format("".join(items)))
            continue
        if stripped.startswith("#"):
            level = len(stripped) - len(stripped.lstrip("#"))
            text = stripped.lstrip("#").strip()
            tag = "h5" if level >= 3 else "h4"
            html_parts.append("<{0}>{1}</{0}>".format(tag, inline_md(text)))
            i += 1
            continue
        buf = [stripped]
        i += 1
        while i < n and lines[i].strip() and not BLOCK_START_RE.match(lines[i].strip()):
            buf.append(lines[i].strip())
            i += 1
        html_parts.append("<p>{}</p>".format(inline_md(" ".join(buf))))
    return "\n".join(html_parts)


def first_para(section_text):
    for line in (section_text or "").splitlines():
        if line.strip():
            return line.strip()
    return ""


def source_label(source):
    if not source:
        return ""
    if re.match(r"^https?://", source):
        return re.sub(r"^https?://", "", source).rstrip("/")
    return source


def load_cards(root):
    ref = root / "references"
    index_text = (ref / "index.md").read_text(encoding="utf-8") if (ref / "index.md").exists() else ""
    index_rows = load_index(index_text)
    cards = []
    patterns_dir = ref / "patterns"
    if not patterns_dir.exists():
        return cards, index_text
    for path in sorted(patterns_dir.glob("*.md")):
        raw = path.read_text(encoding="utf-8")
        meta = parse_frontmatter(raw)
        body = strip_frontmatter(raw)
        sections = split_sections(body)
        card_id = meta.get("id", path.stem)
        row = index_rows.get(card_id, {})
        cards.append({
            "id": card_id,
            "name": meta.get("name", card_id),
            "type": meta.get("type") or row.get("type") or "page",
            "scene": meta.get("scene") or row.get("scene") or "",
            "slot": meta.get("slot") or row.get("slot") or "",
            "source": meta.get("source", ""),
            "captured": meta.get("captured", ""),
            "tags": meta.get("tags") or row.get("tags") or [],
            "skin": meta.get("skin") or [],
            "bone": meta.get("bone") or [],
            "confidence": meta.get("confidence") or row.get("confidence") or "draft",
            "evidence": meta.get("evidence") or row.get("evidence") or "minimal",
            "use_count": meta.get("use_count") or row.get("use_count") or "0",
            "fit": row.get("fit", ""),
            "avoid": row.get("avoid", ""),
            "summary": first_para(sections.get("一句话概括", "")) or row.get("summary", ""),
            "sections": sections,
            "body": body,
            "path": "references/patterns/{}".format(path.name),
        })
    return cards, index_text


def render_card(card):
    sections = card["sections"]
    rules_md = next((c for h, c in sections.items() if h.startswith("核心方法")), "")
    rest_keys = []
    shown_prefixes = ("一句话概括", "核心方法", "适用场景", "慎用场景", "皮（视觉层）", "骨（结构层）")
    for heading, content in sections.items():
        if heading and not any(heading.startswith(p) for p in shown_prefixes):
            if content.strip():
                rest_keys.append(heading)

    rest_html = []
    for heading in rest_keys:
        rest_html.append("<h5>{}</h5>{}".format(esc(heading), md_to_html(sections[heading])))

    tags_html = "".join('<span class="tag">{}</span>'.format(esc(t)) for t in card["tags"])
    type_label = TYPE_LABEL.get(card["type"], card["type"])
    scene = card.get("scene") or ""
    slot = card.get("slot") or ""
    usage_parts = [p for p in (scene, slot) if p]
    usage_label = " / ".join(usage_parts) or "未标"
    usage_key = " ".join(usage_parts)
    source = card["source"]
    if re.match(r"^https?://", source):
        source_html = '<a href="{}" target="_blank" rel="noreferrer">{}</a>'.format(esc(source), esc(source_label(source)))
    else:
        source_html = esc(source)
    search_blob = " ".join(str(x) for x in [
        card["id"], card["name"], card["summary"], " ".join(card["tags"]),
        scene, slot,
        " ".join(card["skin"]), " ".join(card["bone"]), card["fit"], card["avoid"], card["body"],
    ]).lower()
    search_blob = re.sub(r"\s+", " ", search_blob).strip()[:4000]

    return """
<article class="card" data-tags="{tags_plain}" data-usage="{usage_key}" data-search="{search}">
  <header class="card-head">
    <div>
      <h3>{name}</h3>
      <div class="meta"><code>{id}</code><span class="dot">·</span>{source}</div>
    </div>
    <div class="badges">
      <span class="badge type">{type_label}</span>
      <span class="badge usage">用途 {usage_label}</span>
      <span class="badge conf-{confidence}">{confidence}</span>
      <span class="badge ev-{evidence}">证据 {evidence}</span>
      <span class="badge">用 {use_count}</span>
    </div>
  </header>
  <p class="summary">{summary}</p>
  <div class="tagrow">{tags_html}</div>
  <div class="skinbone">
    <div><h4>皮（视觉）</h4><p>{skin}</p></div>
    <div><h4>骨（结构）</h4><p>{bone}</p></div>
  </div>
  <section class="rules"><h4>核心方法</h4>{rules}</section>
  <div class="fitgrid">
    <div class="fit"><h4>适合</h4><p>{fit}</p></div>
    <div class="fit avoid"><h4>慎用</h4><p>{avoid}</p></div>
  </div>
  <details><summary>展开完整卡片（证据 / 迁移小样 / 使用记录 / 设计 tokens…）</summary><div class="full">{rest}</div></details>
  <footer class="path">{path}</footer>
</article>""".format(
        tags_plain=esc(" ".join(card["tags"])),
        search=esc(search_blob),
        name=esc(card["name"]),
        id=esc(card["id"]),
        source=source_html,
        type_label=esc(type_label),
        usage_label=esc(usage_label),
        usage_key=esc(usage_key),
        confidence=esc(card["confidence"]),
        evidence=esc(card["evidence"]),
        use_count=esc(card["use_count"]),
        summary=inline_md(card["summary"]),
        tags_html=tags_html,
        skin=esc(" · ".join(card["skin"])),
        bone=esc(" · ".join(card["bone"])),
        rules=md_to_html(rules_md),
        fit=esc(card["fit"]),
        avoid=esc(card["avoid"]),
        rest="\n".join(rest_html) or "<p>（正文为空）</p>",
        path=esc(card["path"]),
    )


def render_drafts(drafts):
    if not drafts:
        return '<p class="empty-note">还没有轻卡。遇到「这个好看、先记着」的网页，会先记在 references/drafts.md 里。</p>'
    rows = []
    for d in drafts:
        src = d["source"]
        if re.match(r"^https?://", src):
            src_html = '<a href="{}" target="_blank" rel="noreferrer">{}</a>'.format(esc(src), esc(source_label(src)))
        else:
            src_html = esc(src)
        tags = "".join('<span class="tag">{}</span>'.format(esc(t)) for t in d["tags"])
        rows.append("<tr><td><code>{}</code></td><td>{}</td><td>{}</td><td>{}</td><td class=\"nowrap\">{}</td></tr>".format(
            esc(d["id"]), src_html, inline_md(d["summary"]), tags, esc(d["captured"])))
    return "<div class=\"table-wrap\"><table class=\"drafts\"><thead><tr><th>ID</th><th>来源</th><th>一句话观察</th><th>标签</th><th>捕获日期</th></tr></thead><tbody>{}</tbody></table></div>".format("".join(rows))


def load_inbox(root):
    """Read the pending/done learning queue from references/inbox.md."""
    path = root / "references" / "inbox.md"
    if not path.exists():
        return []
    text = path.read_text(encoding="utf-8")
    sections = split_sections(text)
    content = sections.get("队列", "")
    if not content.strip():
        content = text.split("## 队列")[-1] if "## 队列" in text else ""
    _, rows = parse_table(content)
    items = []
    for row in rows:
        if is_placeholder(row):
            continue
        cells = (row + [""] * 4)[:4]
        items.append({
            "date": cells[0].strip(),
            "url": cells[1].strip().strip("<> "),
            "note": cells[2].strip(),
            "status": cells[3].strip().strip("`").lower(),
        })
    return items


def render_inbox(items):
    if not items:
        return '<p class="empty-note">队列是空的。丢来一个「看看这个」没说怎么处理的链接，会先排在这里。</p>'
    ordered = sorted(items, key=lambda x: (0 if x["status"] == "pending" else 1, x["date"]))
    rows = []
    for it in ordered:
        url = it["url"]
        if re.match(r"^https?://", url):
            url_html = '<a href="{}" target="_blank" rel="noreferrer">{}</a>'.format(esc(url), esc(source_label(url)))
        else:
            url_html = esc(url)
        status = it["status"] or "pending"
        status_html = '<span class="status status-{}">{}</span>'.format(esc(status), esc(status))
        rows.append("<tr><td class=\"nowrap\">{}</td><td>{}</td><td>{}</td><td>{}</td></tr>".format(
            esc(it["date"]), url_html, inline_md(it["note"]), status_html))
    return "<div class=\"table-wrap\"><table class=\"inbox\"><thead><tr><th>日期</th><th>URL</th><th>备注（为什么值得看）</th><th>状态</th></tr></thead><tbody>{}</tbody></table></div>".format("".join(rows))


def render_recipes(index_text):
    sections = split_sections(index_text)
    _, rows = parse_table(sections.get("配方", ""))
    rows = [r for r in rows if not is_placeholder(r)]
    if not rows:
        return '<p class="empty-note">还没有验证过的组合配方。</p>'
    body = "".join("<tr>" + "".join("<td>{}</td>".format(inline_md(c)) for c in r) + "</tr>" for r in rows)
    return "<div class=\"table-wrap\"><table><thead><tr><th>配方</th><th>用途</th><th>冲突裁决</th></tr></thead><tbody>{}</tbody></table></div>".format(body)


def render_pitfalls(index_text):
    sections = split_sections(index_text)
    content = sections.get("已知坑", "").strip()
    # Drop the template hint paragraph and empty placeholders; only real bullets count.
    lines = [
        line for line in content.splitlines()
        if line.strip()
        and "暂无" not in line
        and "沉淀而来" not in line
        and "每条写清" not in line
    ]
    if not lines:
        return '<p class="empty-note">还没有沉淀出已知坑。</p>'
    return md_to_html("\n".join(lines))


CSS = """
:root{--bg:#f5f6f8;--surface:#ffffff;--text:#17191f;--muted:#5e6673;--border:#e2e5ea;--faint:#f0f2f5;--accent:#2f5bea;--accent-soft:#e9efff;--warn:#9a4f08;--warn-soft:#fdf1e3;--ok:#1c6b45;--ok-soft:#e6f4ec}
@media (prefers-color-scheme:dark){:root{--bg:#0f1114;--surface:#16191e;--text:#e7e9ed;--muted:#9aa2ae;--border:#282c33;--faint:#1b1f25;--accent:#8fa8ff;--accent-soft:#1d2747;--warn:#f0b27a;--warn-soft:#2c2118;--ok:#7fd0a3;--ok-soft:#152a20}}
*{box-sizing:border-box}
[hidden]{display:none!important}
body{margin:0;background:var(--bg);color:var(--text);font:14px/1.65 "PingFang SC","Microsoft YaHei",ui-sans-serif,system-ui,-apple-system,"Segoe UI",sans-serif}
.wrap{max-width:1060px;margin:0 auto;padding:36px 24px 72px}
a{color:var(--accent);text-decoration:none}
a:hover{text-decoration:underline}
code{font-family:ui-monospace,"Cascadia Code",Consolas,Menlo,monospace;font-size:12.5px;background:var(--faint);border:1px solid var(--border);border-radius:4px;padding:1px 5px}
h1,h2,h3,h4,h5{margin:0;line-height:1.35;font-weight:600}
h4{font-size:12.5px;color:var(--muted);letter-spacing:.02em;margin-bottom:6px;font-weight:600}
h5{font-size:13px;margin:16px 0 6px}
.top h1{font-size:25px;letter-spacing:-.01em}
.top p{margin:6px 0 0;color:var(--muted)}
.stats{display:flex;flex-wrap:wrap;gap:20px;margin:18px 0 22px;padding:14px 18px;background:var(--surface);border:1px solid var(--border);border-radius:12px}
.stats div{display:flex;flex-direction:column;gap:1px}
.stats b{font-size:20px;font-weight:600;font-variant-numeric:tabular-nums}
.stats span{font-size:12px;color:var(--muted)}
.toolbar{display:flex;flex-direction:column;gap:10px;position:sticky;top:0;z-index:5;background:var(--bg);padding:10px 0 12px;border-bottom:1px solid var(--border);margin-bottom:20px}
.toolbar input{width:100%;max-width:420px;padding:8px 12px;border:1px solid var(--border);border-radius:8px;background:var(--surface);color:var(--text);font:inherit;font-size:13.5px}
.toolbar input:focus-visible{outline:2px solid var(--accent);outline-offset:1px;border-color:transparent}
.tagbar{display:flex;flex-wrap:wrap;gap:6px;align-items:center}
.tagbar .hint{font-size:12px;color:var(--muted);margin-right:4px}
.chip{font:inherit;font-size:12px;line-height:1.4;padding:3px 9px;border-radius:999px;border:1px solid var(--border);background:var(--surface);color:var(--muted);cursor:pointer}
.chip:hover{border-color:var(--accent);color:var(--accent)}
.chip.on{background:var(--accent-soft);border-color:var(--accent);color:var(--accent);font-weight:600}
.chip:focus-visible{outline:2px solid var(--accent);outline-offset:1px}
.resultline{font-size:12.5px;color:var(--muted)}
.cards{display:flex;flex-direction:column;gap:18px}
.card{background:var(--surface);border:1px solid var(--border);border-radius:14px;padding:22px 24px 16px}
.card-head{display:flex;justify-content:space-between;gap:16px;align-items:flex-start;flex-wrap:wrap}
.card-head h3{font-size:18px;letter-spacing:-.01em}
.meta{font-size:12.5px;color:var(--muted);margin-top:4px;display:flex;flex-wrap:wrap;gap:6px;align-items:center}
.dot{opacity:.5}
.badges{display:flex;flex-wrap:wrap;gap:6px}
.badge{font-size:11.5px;line-height:1.4;padding:2px 8px;border-radius:6px;border:1px solid var(--border);color:var(--muted);white-space:nowrap}
.badge.type{color:var(--accent);border-color:var(--accent);background:var(--accent-soft)}
.badge.usage{color:var(--text);border-color:var(--border);background:var(--faint);font-family:ui-monospace,Consolas,monospace;font-size:11px}
.badge.conf-proven,.badge.conf-stable{color:var(--ok);border-color:transparent;background:var(--ok-soft)}
.badge.conf-draft{color:var(--warn);border-color:transparent;background:var(--warn-soft)}
.badge.ev-partial,.badge.ev-minimal{color:var(--warn);border-color:transparent;background:var(--warn-soft)}
.summary{margin:12px 0 10px;font-size:15px;line-height:1.7}
.tagrow{display:flex;flex-wrap:wrap;gap:6px;margin-bottom:16px}
.tag{font-size:12px;color:var(--muted);background:var(--faint);border-radius:5px;padding:1px 7px;font-family:ui-monospace,"Cascadia Code",Consolas,monospace}
.skinbone{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-bottom:16px}
.skinbone>div{background:var(--faint);border-radius:9px;padding:10px 14px}
.skinbone p{margin:0;font-size:13px}
.rules{border-left:3px solid var(--accent);padding:2px 0 2px 14px;margin:0 0 16px}
.rules h4{margin-bottom:4px}
.rules ol,.rules ul{margin:0;padding-left:20px}
.rules li{margin:4px 0}
.fitgrid{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-bottom:14px}
.fit{padding:10px 14px;border-radius:9px;background:var(--ok-soft)}
.fit.avoid{background:var(--warn-soft)}
.fit h4{color:inherit;opacity:.75;margin-bottom:2px}
.fit p{margin:0;font-size:13px}
details{border-top:1px solid var(--border);padding-top:10px}
summary{cursor:pointer;font-size:12.5px;color:var(--muted);font-weight:500}
summary:focus-visible{outline:2px solid var(--accent);outline-offset:2px;border-radius:4px}
.full{padding-top:6px}
.full h5:first-child{margin-top:10px}
.full p{margin:6px 0;font-size:13px}
.full ul,.full ol{margin:4px 0 8px;padding-left:20px;font-size:13px}
.path{margin-top:12px;font-size:12px;color:var(--muted);font-family:ui-monospace,Consolas,monospace}
.table-wrap{overflow-x:auto;margin:4px 0 10px}
table{border-collapse:collapse;width:100%;font-size:13px}
th,td{text-align:left;padding:6px 10px;border-bottom:1px solid var(--border);vertical-align:top}
th{font-size:12px;color:var(--muted);font-weight:600;white-space:nowrap}
.nowrap{white-space:nowrap}
pre{margin:6px 0;padding:12px 14px;background:var(--faint);border-radius:8px;overflow-x:auto;font-size:12.5px;line-height:1.55}
pre code{background:none;border:none;padding:0;font-size:inherit}
.section{margin-top:34px}
.section>h2{font-size:17px;margin-bottom:12px}
.section .box{background:var(--surface);border:1px solid var(--border);border-radius:14px;padding:18px 22px}
.empty-note{color:var(--muted);font-size:13px;margin:0}
.status{display:inline-block;font-size:12px;border-radius:999px;padding:1px 8px;border:1px solid var(--border)}
.status-pending{color:var(--warn);background:var(--warn-soft);border-color:transparent}
.status-done{color:var(--ok);background:var(--ok-soft);border-color:transparent}
.foot{margin-top:40px;padding-top:14px;border-top:1px solid var(--border);font-size:12px;color:var(--muted)}
@media (max-width:720px){.wrap{padding:24px 14px 56px}.skinbone,.fitgrid{grid-template-columns:1fr}.card{padding:18px 16px 14px}}
"""

JS = """
(function(){
  var cards=[].slice.call(document.querySelectorAll('article.card'));
  var tagChips=[].slice.call(document.querySelectorAll('.tagbar .chip[data-tag]'));
  var usageChips=[].slice.call(document.querySelectorAll('.tagbar .chip[data-usage]'));
  var input=document.getElementById('q');
  var count=document.getElementById('visible-count');
  var empty=document.getElementById('empty');
  var activeTag='';
  var activeUsage='';
  function apply(){
    var q=(input.value||'').trim().toLowerCase();
    var shown=0;
    cards.forEach(function(c){
      var okTag=!activeTag||(' '+c.dataset.tags+' ').indexOf(' '+activeTag+' ')>=0;
      var okUsage=!activeUsage||(' '+c.dataset.usage+' ').indexOf(' '+activeUsage+' ')>=0;
      var okQ=!q||c.dataset.search.indexOf(q)>=0;
      var show=okTag&&okUsage&&okQ;
      c.hidden=!show;
      if(show){shown++;}
    });
    count.textContent=shown;
    empty.hidden=shown>0||cards.length===0;
  }
  function wire(list,key){
    list.forEach(function(ch){
      ch.addEventListener('click',function(){
        var current=key==='tag'?activeTag:activeUsage;
        var value=ch.dataset[key]||'';
        var next=(current===value)?'':value;
        if(key==='tag'){activeTag=next;}else{activeUsage=next;}
        list.forEach(function(x){
          var on=(x.dataset[key]||'')===next;
          x.classList.toggle('on',on);
          x.setAttribute('aria-pressed',on?'true':'false');
        });
        apply();
      });
    });
  }
  wire(tagChips,'tag');
  wire(usageChips,'usage');
  input.addEventListener('input',apply);
})();
"""


def build_html(root):
    cards, index_text = load_cards(root)
    drafts = load_drafts(root)
    inbox = load_inbox(root)
    pending_inbox = len([i for i in inbox if i["status"] != "done"])
    vocab = load_vocab(index_text)
    today = datetime.date.today().isoformat()

    all_tags = sorted({t for c in cards for t in c["tags"]} | {t for d in drafts for t in d["tags"]})
    chips = ['<button type="button" class="chip" data-tag="" aria-pressed="true">全部</button>']
    chips.extend('<button type="button" class="chip" data-tag="{}" aria-pressed="false">{}</button>'.format(esc(t), esc(t)) for t in all_tags)
    all_usage = sorted({c.get("scene") for c in cards if c.get("scene")}) + sorted({c.get("slot") for c in cards if c.get("slot")})
    usage_chips = ['<button type="button" class="chip" data-usage="" aria-pressed="true">全部</button>']
    usage_chips.extend('<button type="button" class="chip" data-usage="{}" aria-pressed="false">{}</button>'.format(esc(u), esc(u)) for u in all_usage)
    cards_html = "\n".join(render_card(c) for c in cards) or '<p class="empty-note">库还是空的：从速记或学习一个网页开始。</p>'

    return """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>网页设计方法库 · {n_cards} 张卡</title>
<style>{css}</style>
</head>
<body>
<div class="wrap">
  <header class="top">
    <h1>网页设计方法库</h1>
    <p>好看网页的皮与骨，拆成能检索、能混搭、能套用的方法卡。更新于 {today}</p>
  </header>
  <div class="stats">
    <div><b>{n_cards}</b><span>深卡（已验证方法）</span></div>
    <div><b>{n_drafts}</b><span>轻卡（待深挖草稿）</span></div>
    <div><b>{n_tags}</b><span>受控标签</span></div>
    <div><b>{n_recipes}</b><span>验证过的配方</span></div>
    <div><b>{n_pending}</b><span>队列待看</span></div>
  </div>

  <div class="toolbar">
    <input id="q" type="search" placeholder="搜感觉、场景、结构、规则关键词，例如：深色 / 留白 / 流程" aria-label="搜索卡片">
    <div class="tagbar"><span class="hint">按用途筛：</span>{usage_chips}</div>
    <div class="tagbar"><span class="hint">按标签筛：</span>{chips}</div>
    <div class="resultline">显示 <b id="visible-count">{n_cards}</b> / {n_cards} 张深卡</div>
  </div>

  <main class="cards">
{cards_html}
  </main>
  <p id="empty" class="empty-note" hidden>没有匹配的卡片，换个关键词或清掉标签筛选。</p>

  <section class="section">
    <h2>轻卡草稿（drafts.md）</h2>
    <div class="box">{drafts_html}</div>
  </section>

  <section class="section">
    <h2>学习队列（inbox.md）</h2>
    <div class="box">{inbox_html}</div>
  </section>

  <section class="section">
    <h2>配方（验证过的卡组合）</h2>
    <div class="box">{recipes_html}</div>
  </section>

  <section class="section">
    <h2>已知坑</h2>
    <div class="box">{pitfalls_html}</div>
  </section>

  <footer class="foot">
    由 <code>python scripts/gallery.py</code> 从 <code>references/</code> 生成 · 单文件离线可用 · 修改库后重新生成即可
  </footer>
</div>
<script>{js}</script>
</body>
</html>
""".format(
        n_cards=len(cards), n_drafts=len(drafts), n_tags=len(vocab),
        n_recipes=count_recipes(index_text), n_pending=pending_inbox, today=today,
        chips="".join(chips), usage_chips="".join(usage_chips), cards_html=cards_html, drafts_html=render_drafts(drafts),
        inbox_html=render_inbox(inbox),
        recipes_html=render_recipes(index_text), pitfalls_html=render_pitfalls(index_text),
        css=CSS, js=JS,
    )


def count_recipes(index_text):
    sections = split_sections(index_text)
    _, rows = parse_table(sections.get("配方", ""))
    return len([r for r in rows if not is_placeholder(r)])


def main():
    parser = argparse.ArgumentParser(description="Render references/ as a single-file gallery.html.")
    parser.add_argument("--out", help="Output HTML file (default: <skill-root>/gallery.html)")
    parser.add_argument("--skill-root", help="Skill directory (default: parent of scripts/)")
    args = parser.parse_args()
    root = Path(args.skill_root).resolve() if args.skill_root else Path(__file__).resolve().parent.parent
    target = Path(args.out).resolve() if args.out else root / "gallery.html"
    target.write_text(build_html(root), encoding="utf-8")
    out("已生成 {}".format(target))


if __name__ == "__main__":
    main()
