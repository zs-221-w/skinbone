---
name: skinbone
description: 个人网页设计方法库：把参考网页拆成可迁移的规则（皮=视觉，骨=结构），按用途与标签检索、混搭并生成前端页面。适用于用户明确要求学习/记录/参考某个网页、按某风格生成页面、检索设计库，或发来 URL/截图要求分析设计的场景。
---

# Web Design Library

活体知识库：存抽象后的方法规则，不存网页快照或原样代码。

## 三层分工

- **基底**：`<skill-root>/vendor/ui-ux-pro-max/`，`python "<skill-root>/vendor/ui-ux-pro-max/scripts/search.py" "<词>" --domain ux|style|color|typography`。没覆盖的退回本库 `application-guide.md` 质量底线与 `anti-patterns.md` 红线。
- **方法库**（本 skill）：卡片 + 索引 + 口味 + 使用反馈。
- **生成层**：设计计划 → 反模板自检 → 生成 → 截图复盘，见 `references/application-guide.md`；校准思路取自 `<skill-root>/vendor/frontend-design/SKILL.md`。

## 皮骨分离

每张卡把设计拆两层，套用时默认取骨换皮（可换皮不换骨、借骨不抄皮）：
- **皮**：配色、字体、质感、动效节奏、留白密度、边框圆角。
- **骨**：导航形态、章节节奏、信息层级、网格、交互套路、叙事方式。

## 卡片体系

| 档位 | 位置 | 门槛 |
|---|---|---|
| 轻卡 | `references/drafts.md` 一行 | 来源 + 一句话观察 + 标签 + 日期 |
| 深卡 | `references/patterns/<id>.md` + `index.md` 一行 | 质量三关 + 迁移小样通过 |

- 轻卡永不直接套用；正式选卡只从深卡选。
- 升格：写深卡 → 更新 index.md → 删 drafts 行 → 跑 validate.py。
- 用途字段：`scene`（`landing` `website` `app-ui` `admin` `dashboard` `docs` `content` `commerce` `portfolio` `auth` `pricing`）+ `slot`（仅 `type: section`，词表见 index.md：`nav` `hero` `features` `pricing` `testimonial` `cta` `footer` `table` `toolbar` `form` `upload` `empty-state` `stats` `faq`）。`tags` 只放色调/气质/结构/手段。
- 收录优先级见 index.md「研究重点」：`app-ui` / `admin` / `dashboard` / `docs` / `commerce`，以及 `table` `nav` `toolbar` `upload` `empty-state` 模块；`landing` 已有 2 张，不作新增重点。
- 两套置信度独立：`confidence`（draft→stable→proven）、`evidence`（full/partial/minimal）。
- 时间告警：轻卡 60 天、深卡 90 天、队列 pending 14 天，validate.py 会报。

## 路由

| 意图 | 模式 |
|---|---|
| 「先记一下」+ 看得出为什么好看 | 速记 |
| 丢链接说「看看这个 / 以后参考 / 先存着」 | 入队 |
| 「看看队列 / 处理队列」 | 处理队列 |
| 「学一下 / 研究一下 / 做成卡」 | 学习 |
| 「做个像 X 那样的 / 按 Y 风格做」 | 套用 |
| 「库里有什么 / 找 XX 风格」 | 检索 |
| 「整理一下库 / 体检 / 更新」 | 维护 |

拿不准先问「先记轻卡还是仔细学」；用户紧接着要套用就直接走深卡。一句话两种意图时先学习再套用。

## 速记（轻卡）

1. 生成小写连字符 ID，确认不重名。
2. `drafts.md` 清单表加一行：来源、一句话**观察**（做了什么导致好看，不写评价）、2–5 个受控标签、日期。不填用途。
3. 只改 `drafts.md` 一处，不抓取不写深卡。
4. 回一句已记下，提「要深挖说一声」。

## 入队（inbox）

只丢链接没说要干嘛 → `inbox.md` 队列表加一行 `| 日期 | URL | 用户原话/为什么值得看 | pending |`。不抓取不猜，回一句已入队。

**处理队列**：读 pending 行 → 逐条定：深挖 / 轻卡 / 放弃 → 状态改 `done` 并补去向（`→ drafts.md: xxx` / `→ patterns/xxx.md` / `放弃：原因`）。超 5 条先分组说方案。

## 学习（深卡）

### 1. 获取素材

三样尽量都拿，缺一样也继续：网页正文与结构（标题、章节、导航、CTA）；`python scripts/fetch_page.py <url> --out <tmp>/report.json`（CSS 变量、`@font-face`、`font_stacks`/`font_variables`、字阶、圆角、断点、颜色、标题、CTA、结构标签、动效、reduced-motion）；SPA/需截图时加 `--render --screenshots <dir>`（1440×2400、390×1600 视口，非整页；长页底部另补；无浏览器自动回退静态并在 `warnings` 说明）。只有截图时直接观察。

先看 `warnings` 与 `render.used`：失败写进「局限」并据此定 `evidence`（色/字族/动效都核对到才配 `full`）。有对应轻卡则从它的来源与标签起步，升格后删该行。

### 2. 提炼

按 `references/extraction-guide.md`。核心问题：皮（主色/背景/强调色关系、字体理由、动效表达什么）、骨（分段、导航、信息顺序、可操作项）、方法（凭什么好看、最能代表的一条规则）、边界（适合/翻车场景）。

### 3. 质量门槛

任一不过就只在对话里分析，不写深卡：
1. **可抽象**：至少一条可迁移到别的页面的规则。
2. **有差异化**：与 index.md 已有卡不是同一套方法；重复就合并。
3. **信息完整**：来源、日期、皮、骨、适用场景都填得出。

三关都过 → 做**迁移小样**：用提炼的规则换一个完全不同的题材做最小页面。自然成立才入库；套不上或要改一半，说明记的是样子不是方法，重写方法层或只在对话里分析。

告诉用户入库还是合并及理由。

### 4. 写卡并更新索引

用 `references/card-template.md` 写到 `references/patterns/<id>.md`。`confidence` 新卡 `draft`，迁移小样过写 `stable`，多次套用反馈好升 `proven`；`evidence` 如实标。`type: page` 填 `scene`；`type: section` 填 `scene` + `slot`。实测值写进可选 `## 设计 tokens`（`--tokens` 会导出，validate.py 会校验，没核对宁可不写）。

写完立刻更新 `index.md`：卡片索引行（链接、一句话、类型、用途、标签、适合、慎用、置信度、证据、使用次数）、必要标签、适用/慎用；能搭配就加「配方」；更新统计行；跑 `python scripts/validate.py` 到 0 错误。索引与卡片缺一不可——validate.py 会查。

## 套用

### 1. 读约束，检索选卡

先读 `index.md` 已知坑 + `references/taste.md`（口味与雷区，优先于卡片默认），再：

```bash
python scripts/query.py "<关键词，如：深色 克制 技术感>"
python scripts/query.py "落地页 深色" --scene landing
python scripts/query.py --scene admin --slot table
python scripts/query.py --scene landing --type section
```

脚本把中文感觉词映射到受控标签/用途、对冲突气质降权，输出 top 卡、路径、命中理由、置信度。选 1–3 张：点名参考直接定位（`--list` 查全部 ID）；只描述感觉用结果挑最贴的，优先 stable/proven，注意 partial/minimal 的卡皮层精确值要当心；0 命中加 `--include-drafts` 看轻卡（仅灵感），仍没有就坦诚说没有、问要不要投喂，或基于通用判断先做并说明没用库卡；脚本不可用读 index.md 按标签匹配。

**可选设计旋钮**（只对已命中卡再排序，不凭空造匹配）：`--variance 1–10`（居中克制→大胆不对称）、`--motion 1–10`（微动效→复杂编排）、`--density 1–10`（大留白→信息密集）。判断不出就别设。

### 2. 开工三问

题材（产品/行业/真实材料/行话）、受众（谁看、什么设备、什么心情）、唯一任务（最想促成的一件事）。没说清就自己给具体假设并明说，不停下反复追问。

### 3. 加载卡片详情并混搭

读选中卡完整内容，按 `references/application-guide.md` 组合：默认取骨换皮；用户明确要「那种感觉」时皮也可保留但仍要重排适配新内容；模块卡（type: section）只取它覆盖的那块；多卡混搭写明「这张取什么、那张取什么」。

### 4. 生成

生成前扫 `references/anti-patterns.md` 避雷清单，核对 `taste.md` 雷区已避开；定皮层时从 `references/style-library.md` 挑 1–2 个方向（不混搭超过两种），精确色值/字族再查 `search.py`。按 `application-guide.md` 三步流水线：设计计划（含主角声明）→ 反模板自检改掉最像默认套路的一处 → 写代码。

直接产出可运行前端代码（默认单文件 HTML，除非用户要特定框架）。翻译卡片规则为具体设计决策，简短说明用了哪几张卡、为什么。保留可访问性与响应式。用户没说内容就用合理占位撑结构。精确配色/字体/UX 规则跑 `search.py`，没覆盖的按 `application-guide.md` 底线。

### 5. 写进项目设计系统（可选）

```bash
python scripts/query.py "<关键词>" --persist <项目根> -p "项目名" --page home
python scripts/query.py "<关键词>" --tokens css --out tokens.css
python scripts/query.py "<关键词>" --tokens dtcg
```

`--persist` 写 `<根>/design-system/<slug>/`：`MASTER.md`（选定卡 + 旋钮 + 设计计划表 + 页面清单）、`tokens.css`、`tokens.json`（首选卡有「设计 tokens」时）、`pages/<page>.md`。已存在文件默认跳过，不加 `--force`。之后做同项目其他页先读 `MASTER.md`，有 `pages/<page>.md` 按它覆盖。token 只导出实测值，partial/minimal 的卡缺字族/间距按同气质重选。

### 6. 回填

用到卡的三处同步：卡片「使用记录」追加一行；frontmatter `use_count` +1；`index.md` 对应行「使用次数」+1（两者必须一致），跑 `validate.py`。用户明确不满时记进「慎用」并说明原因；普遍偏好同时写进 `taste.md`。

## 检索

- 全库：`python scripts/query.py --list`（加 `--include-drafts` 带轻卡），或 `python scripts/gallery.py` 刷新画廊。
- 特定感觉：`python scripts/query.py "<关键词>"`，讲清命中卡的适合/慎用。
- 按用途：`--scene landing`、`--scene admin --slot table`、`--scene landing --type section`；筛不到明说没有。
- 不限范围时按用途分类展示概览；问得具体只给最相关的几张，主动给「要不要直接套用」。
- 脚本不可用退回读 index.md。

## 维护

先 `python scripts/validate.py`，按 ERROR/WARN 处理：

- **一致性**：缺字段、标签越界、scene/slot 与 index 用途列不一致、index 与卡不一致、死链、孤儿卡、统计行过期、tokens 格式坏 → 改到 0 错误。
- **草稿**：超 60 天未升格问「升格、归档还是删」；已升格删行。
- **队列**：pending 超 14 天问「处理还是删」；处理完改 `done` 补去向。
- **去重**：方法雷同合并成一张，留信息更全的。
- **更新**：改版过时重抓核对，改日期，必要时标「原站已变」；`last_verified` 超 90 天会告警。
- **归档**：失效/不再认同的移到 `references/patterns/archived/`，`status` 改 `archived`，索引链接改 archived 路径，不直接删。
- **校准**：使用记录反复的问题提炼成「已知坑」，反复偏好写 `taste.md`，反复翻车补 `anti-patterns.md`。
- **刷新画廊**：改动后重跑 `python scripts/gallery.py`。

完成后跑 validate.py 确认 0 错误。

## 资源文件

- `references/index.md` — 词表 + 用途词表 + 深卡索引（含用途列）+ 配方 + 已知坑。检索入口。
- `references/drafts.md` — 轻卡。
- `references/inbox.md` — 学习队列。
- `references/taste.md` — 口味档案与雷区，套用前必读。
- `references/anti-patterns.md` — 避雷清单，生成前扫一遍。
- `references/style-library.md` — 风格/组件库灵感索引（皮层方向 + 组织方式）；套用挑皮层时查，别照搬。
- `references/card-template.md` — 深卡模板 + 轻卡行格式。
- `references/extraction-guide.md` — 学习拆解框架。
- `references/application-guide.md` — 套用混搭规则。
- `references/patterns/` — 深卡，按需加载单张；归档在 `patterns/archived/`。
- `vendor/ui-ux-pro-max/` — 内嵌基底（数据 + `search.py`）。
- `vendor/frontend-design/` — 审美指南原文。
- `gallery.html` — 脚本生成的画廊，改库后重跑 gallery.py。
- `scripts/fetch_page.py` — 抓取 + 提取设计线索；`--render` 无头渲染，`--screenshots DIR` 存截图。
- `scripts/query.py` — 检索 + 用途筛选 + 旋钮 + tokens 导出 + `--persist`。
- `scripts/validate.py` — 库体检。
- `scripts/gallery.py` — 渲染画廊。
