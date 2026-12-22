---
name: skinbone
description: 个人网页设计方法库与设计工作流：把参考网页拆成可迁移的规则（皮=配色、字体、质感、动效；骨=结构、导航、交互），按用途或感觉检索、混搭并生成或改造页面，产出与维护项目设计系统、design tokens。适用于学习或记录参考网页、按某种风格做/改页面、找某类页面或模块的卡、定设计规范，或用户提到 design reference、frontend design、design system、design tokens、screenshot style extraction；不用于纯后端或与界面视觉无关的任务。
---

# Skinbone 设计工作流

活体知识库 + 工作流编排：存抽象后的方法规则，不存网页快照或原样代码。一次完整的页面工作 = 需求侦察 → 选卡 → UX 规则 → 方案实现 → 经验回填。

## 三角色（谁做什么）

- **skinbone**（本 skill）：设计研究、选卡、规则组合、流程编排、经验回填。不重新发明 UX 规范，不替前端写代码。
- **frontend-design**：视觉概念、艺术指导、前端实现。优先用与 skinbone 同级的已安装 Skill（`<skills-root>/frontend-design/SKILL.md`），不可用才回退 `<skill-root>/vendor/frontend-design/`。
- **ui-ux-pro-max**：UX / 可访问性 / 配色 / 字体 / 图表规则检索。优先用同级的已安装 Skill（`<skills-root>/ui-ux-pro-max/scripts/search.py`），不可用才回退 `<skill-root>/vendor/ui-ux-pro-max/scripts/search.py`；先 `--help` 看真实 domain，按任务域查 2–4 条。

`<skill-root>` 是本文件所在目录，`<skills-root>` 是它上一级的技能目录；不假设固定安装路径或特定宿主。职责边界、检索路由、**冲突优先级**（用户要求 > 安全/可访问性底线 > 项目 Design System > taste > 页面任务 > 卡片 > 检索建议 > AI 默认）见 `references/skill-roles.md`。检索结果是建议不是命令；不适用就不用，但写明原因。

## 任务分级

不确定就按 `standard`。级别是**行为上限**，不是“能多做就多做”；不是每次都要把三个 Skill 全跑一遍。

| 级别 | 应该做什么 | 不应该做什么 |
|---|---|---|
| `quick` | 单组件、局部样式/文案/间距修复：直接修改；必要时查 1 张卡或 1 条规则 | 不写 Brief 文件、不生成项目设计系统、不刷新画廊、不跑完整五阶段 |
| `standard` | 单页、新模块、既有页重构：选 1–2 张卡，写 5 行内联 Brief（页面类型 / 用户与任务 / 采用的卡与规则 / 唯一主角 / 不采用的套路），定向查 UX 规则 | 不强制完整五阶段、不建项目 `design-system/`（除非是多页项目） |
| `deep` | 整站、复杂工作台、设计系统、多页改版：完整 Brief、项目 DS、响应式与状态检查 | 不重复检索无关规则；只查与当前任务域相关的 UX 条目 |

## 五阶段流程

五阶段是 `deep` 的完整路径；`standard` 取其中 B → D 并内联 Brief；`quick` 直接改，按需查 1 张卡/1 条规则即可。

### A 侦察

页面用途（scene）、用户 / 核心任务 / 设备、技术栈与已有组件库、是否有 `design-system/`（有就先读 `MASTER.md` 与 `pages/<page>.md`）、现有代码能运行先运行别直接重写。信息不全用明确假设写进 Design Brief，不反复追问。

### B 选卡（skinbone）

读 `references/taste.md`、`index.md` 已知坑、`references/anti-patterns.md` → 检索 → 通常只选 1–2 张（一张骨架卡 + 必要时模块卡；`quick` 最多查 1 张，`deep` 可再加皮层方向）。

```bash
python scripts/query.py --id linear-landing --json          # 点名卡片：精确匹配 ID，不走关键词评分
python scripts/query.py "<关键词，如：后台 表格 深色>"
python scripts/query.py --scene admin --slot table
python scripts/query.py "落地页 深色" --scene landing
python scripts/query.py "<关键词>" --variance 8 --motion 3 --density 6
```

- 用户点名卡片/参考时用 `--id <id>`，先 `--list` 确认 ID：精确匹配 frontmatter `id`，与关键词同时出现时 `--id` 优先（关键词被忽略并提示）；找不到时返回非零并列出相近 ID。归档卡会明确提示，且默认不参与 tokens 导出 / persist（确需导出加 `--include-archived`）。
- 只描述感觉（「深色、克制、技术感」）时按关键词结果挑最贴的 1–2 张并说明命中理由，不要把感觉词硬当成某张点名卡。
- 优先 `stable`/`proven`；`evidence: partial/minimal` 只借规则，不照搬精确值（色值/字族/动效参数）。
- 0 命中加 `--include-drafts` 看轻卡（仅灵感），仍没有就如实说没有，转外部研究或通用判断，不硬凑。
- 输出「取哪张的什么、为什么、哪些不采用」。收录重点是 app-ui / admin / dashboard / docs / commerce 与 table / nav / toolbar / upload / empty-state 模块（见 index.md「研究重点」）。

### C UX 规则定向检索（ui-ux-pro-max）

```bash
python "<ui-ux-pro-max>/scripts/search.py" "<任务关键词>" --domain ux      # 域：style/color/typography/chart/web/icons/landing...
python "<ui-ux-pro-max>/scripts/search.py" "<词>" --stack react            # React/Vue 等按项目技术栈
```

域路由表见 `skill-roles.md`（当前版本没有独立 form/accessibility domain，用 `ux` + `web`）。只采纳与本任务相关的规则；采纳项和重要冲突写进 Design Brief；不整套覆盖 skinbone 或项目决定。

### D 方案与实现（frontend-design）

1. 先写 **Design Brief**（`templates/design-brief.md`）：页面类型、用户/任务、技术约束、现有 DS、采用的卡片与 UX 规则、视觉概念、唯一主角、布局与信息顺序、关键状态、明确不采用的套路。
2. 先读已有代码 / 组件 / tokens，优先增量修改；先立 tokens 再写页面。多页面项目用 `--persist` 生成设计系统脚手架，再补齐空白项（见下）。
3. 默认单文件 HTML；用户项目是 Vue/React 等则遵循项目技术栈，不擅自切单文件。
4. 不把所有内容做成等样式卡片；每页一个视觉主角；动效有目的且支持 `prefers-reduced-motion`；关键操作不靠 hover 出现；默认态之外考虑 loading / empty / error / disabled / success。
5. 皮层方向查 `references/style-library.md` 挑 1–2 个（不混搭超过两种）；皮骨组合、反模板自检、文案规则见 `references/application-guide.md`，避雷以 `references/anti-patterns.md` 为准。

### E 回填

- 不要每次生成后立刻自我记成功，等用户说“这版可以”或验收测试通过后再回填。
- 页面刚生成 / 只记录用过：`--result unrated`（默认值，仅计 `use_count`，不计入成功或 `proven`）；迁移小样用 `--result trial --project "迁移小样：xxx"`。
- 只有用户明确认可或测试通过才能记成功：`python scripts/feedback.py log <card-id> --project "项目名" --purpose "用途" --taken "取了什么" --result success --verified-by user --evidence "用户确认已采用" --feedback "具体现象" [--issue "问题标签"]`；验收测试用 `--verified-by test --evidence "测试链接/验收记录"`。模型自己的“感觉不错”不能当验证。
- 汇总与升级：`python scripts/feedback.py review` 看已验证成功 / 未验证成功 / 失败 / 未评、proven 候选（**只统计经 user/test 验证的真实项目成功**：≥2 个不同真实项目成功且无失败，确认后 `promote <id> --to proven`）、慎用/复核、单次负反馈、重复问题标签（≥2 次才考虑进「已知坑」/`anti-patterns.md`）；`reconcile` 修正 use_count。
- 项目专属的颜色 / 组件 / 行为约定 → 项目 `MASTER.md` / tokens；用户明确、稳定的长期偏好 → `references/taste.md`（单次反馈只写项目记录或卡片慎用，不改全局）。
- 一次成功不等于 `proven`；改库后跑 `validate.py` 与 `gallery.py`。

## 项目设计系统（多页面项目）

```bash
python scripts/query.py --id linear-landing --persist <项目根> -p "项目名" --page home
python scripts/query.py --id linear-landing --tokens css --out tokens.css
python scripts/validate_project.py <项目根>
```

`--persist` 生成的是**设计系统脚手架**：`design-system/<slug>/` 下的 `MASTER.md`、`tokens.css`（必要时含 `tokens.json`）与 `pages/<page>.md`，还不是完整规范。`COMPONENTS.md`、`UX-RULES.md`、MASTER 的「设计计划」与页面覆盖都需人工补齐（脚本会明确提示还缺什么），不要对外说“设计规范已完成”。新页面先读 MASTER 与 `pages/<page>.md`（有覆盖按覆盖）。`--out` 和 `--persist` 共用安全写入：已有文件默认拒绝并保持原样，确认覆盖才加 `--force`。模板见 `templates/project-master.md`、`templates/page-spec.md`。`evidence: partial/minimal` 的卡缺的 token 按同气质重选，不假装有；`validate_project.py` 会检查 token 引用、页面继承与卡片是否存在。

## 学习与入库

| 档位 | 位置 | 门槛 |
|---|---|---|
| 轻卡 | `references/drafts.md` 一行 | 来源 + 一句话观察 + 2–5 个受控标签 + 日期 |
| 深卡 | `references/patterns/<id>.md` + `index.md` 一行 | 质量三关 + 迁移小样通过 |

- 轻卡永不直接套用；正式选卡只从深卡选。升格：写深卡 → 更新 index.md → 删 drafts 行 → 跑 `validate.py`。
- 用途字段：`scene`（`landing` `website` `app-ui` `admin` `dashboard` `docs` `content` `commerce` `portfolio` `auth` `pricing`）+ `slot`（仅 `type: section`：`nav` `hero` `features` `pricing` `testimonial` `cta` `footer` `table` `toolbar` `form` `upload` `empty-state` `stats` `faq`）。`tags` 只放色调/气质/结构/手段。
- 两套置信度独立：`confidence`（draft→stable→proven）看方法可迁移度；`evidence`（full/partial/minimal）看证据完整度。V2 可选元数据（受众/设备/技术栈/交互/响应式/无障碍/迁移成本/局限）见 `card-template.md`。
- 收录门槛：≥2 条可迁移规则；至少一个适用和一个慎用场景；有迁移小样；来源与日期可追溯；与旧卡有明显差异否则合并；整页卡与模块卡分开。
- 时间告警：轻卡 60 天、深卡 90 天、队列 pending 14 天，validate.py 会报。

**速记**：起小写连字符 ID → `drafts.md` 加一行（来源、观察、标签、日期，不填用途）→ 只改这一处 → 回一句已记下。
**入队**：`inbox.md` 加一行 `| 日期 | URL | 用户原话/为什么值得看 | pending |`，不抓取不猜。处理队列：逐条定 深挖/轻卡/放弃 → 状态改 `done` 并补去向；超 5 条先说方案。
**学习（深卡）**：按 `extraction-guide.md` 采集（`fetch_page.py <url> --out <tmp>/report.json`，SPA/需截图加 `--render --screenshots <dir>`，注意看 `warnings` 与 `render.used`）→ 提炼皮/骨/方法/边界 → 质量三关 → 迁移小样（换题材最小页，自然成立才入库）→ 写卡 + 更新索引 → `python scripts/validate.py` 0 错误。`type: page` 填 `scene`；`type: section` 填 `scene` + `slot`；实测值写进可选 `## 设计 tokens`（没核对不写）。禁止凭截图编造精确字体/间距/动效。

## 检索与维护

- 全库：`python scripts/query.py --list`（加 `--include-drafts` 带轻卡），`python scripts/gallery.py` 刷新画廊。
- 按 ID：`python scripts/query.py --id <id>`（精确匹配，找不到返回非零并给相近 ID）；按感觉：`python scripts/query.py "<关键词>"`，讲清命中卡的适合/慎用；按用途：`--scene` / `--slot` / `--type section` / `--device` / `--audience`；筛不到明说没有。脚本不可用退回读 index.md。
- 维护：先 `python scripts/validate.py` 按 ERROR/WARN 处理（一致性、词表、V2 字段、迁移记录、引用完整性、vendor 快照、草稿/队列/复核日期）；去重合并；过时卡重抓升级日期；失效卡移到 `patterns/archived/` 不删；反复问题提炼进「已知坑」/`anti-patterns.md`；改库后重跑 `gallery.py`。
- 文件引用体检：`python scripts/audit_refs.py`（含 `--vendor-drift` 对比已安装 Skill）。

## 资源文件

- `references/index.md` — 词表 + 用途词表 + 深卡索引 + 研究重点 + 配方 + 已知坑。
- `references/skill-roles.md` — 三 Skills 职责、冲突优先级、ui-ux-pro-max 域路由、vendor 策略。
- `references/application-guide.md` — Design Brief、皮骨组合、生成流水线、文案。
- `references/anti-patterns.md` — 反例唯一权威。
- `references/taste.md` — 长期偏好与雷区（只记明确稳定的全局偏好）。
- `references/style-library.md` — 风格/组件库灵感（皮层方向）。
- `references/extraction-guide.md` — 学习拆解与证据采集。
- `references/card-template.md` — 深卡模板（含 V2 可选字段）+ 轻卡行格式。
- `references/drafts.md` / `references/inbox.md` — 轻卡 / 队列。
- `references/patterns/` — 深卡；归档在 `patterns/archived/`。
- `templates/` — `design-brief.md`、`project-master.md`、`page-spec.md`。
- `scripts/` — `fetch_page.py`（采集，含 SSRF 防护）、`query.py`（精确 `--id`/检索/旋钮/安全写入/tokens/persist 脚手架）、`validate.py`（库体检）、`validate_project.py`（项目 DS 体检）、`audit_refs.py`（引用与 vendor 漂移）、`feedback.py`（unrated 使用记录 / 验证成功 / 汇总 / 对账 / 升级）、`gallery.py`（画廊）、`sync_readme.py`（同步 README 统计块）。
- `vendor/` — 离线快照（`versions.md` 记来源/版本/哈希）；`gallery.html` — 生成的画廊。
