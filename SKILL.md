---
name: web-design-library
description: 会自己长大的网页设计方法库。把好看的网页拆成可复用的设计方法（皮=配色/字体/动效，骨=结构/导航/交互），分成 10 秒写完的轻卡草稿和过了迁移小样的深卡，按页面用途（scene）/模块用途（slot）与标签分类，之后能按用途或感觉检索、混搭并直接生成前端页面。当用户说「学一下这个网页」「这个页面好看，存起来」「先记一下这个链接」「记下这个设计」「这个好看」「做个像 XXX 那样的页面」「按深色科技风做个落地页」「参考这个网站做个页面」「我的设计库里有什么」「套用刚才那个风格」「换个皮但保留结构」等任何涉及参考网页、学习设计、套用风格的场景时，务必使用本 Skill——哪怕用户没有明确说「模式库」或「Skill」。也适用于用户发来 URL、截图或描述「我喜欢这种感觉」的前端设计任务。
---

# Web Design Library

一个会随使用不断积累的网页设计方法库。它是活体知识库，不是收藏夹：存的是**抽象后的方法**，不是网页快照或原样代码。

## 三层分工

本库只负责中间一层——沉淀你认可的设计方法。它不重造别人的轮子：

- **基底（通用设计法规）**：配色、字体、无障碍、UX 规则等静态知识，用本包内嵌的 `ui-ux-pro-max`（`<skill-root>/vendor/ui-ux-pro-max/`）按 domain 检索：`python "<skill-root>/vendor/ui-ux-pro-max/scripts/search.py" "<关键词>" --domain ux|style|color|typography|…`。`<skill-root>` 是本 skill 所在目录（安装时为 `~/.workbuddy/skills/web-design-library`）。它没覆盖的再退回本库的 `application-guide.md` 质量底线与 `anti-patterns.md` 红线；本库只引用它的机制，不改动它的原始数据。
- **方法库（本 skill）**：卡片（轻卡 + 深卡）+ 索引 + 口味档案 + 使用反馈，是你的个人口味，会随投喂和套用持续壮大。
- **生成层（手艺）**：设计计划 → 反模板自检 → 生成 → 截图复盘，规则见 `references/application-guide.md`。其中反默认套路的校准思路取自 `frontend-design` skill（本包内嵌在 `<skill-root>/vendor/frontend-design/SKILL.md`，需要原文时可查）。

选中卡片后，用基底补精确规则、用生成层约束产出，三者配合而不是互相替代。

## 核心心智模型：皮骨分离

所有模式卡都把设计拆成两层，这是整套库能复用的前提。

- **皮（视觉层）**：配色系统、字体选择、质感与纹理、动效节奏、留白密度、边框与圆角语言。
- **骨（结构层）**：导航形态、章节节奏、信息层级、网格系统、交互套路、内容叙事方式。

套用时可以换皮不换骨、借骨不抄皮。如果一层试图直接照搬另一层的原样代码，就失去了抽象的意义——要问「它为什么这样做」，把答案写成规则。

## 卡片体系：先记轻卡，验证过再升深卡

投喂的门槛必须足够低，库才能长大；但能拿来套用的必须是验证过的方法。所以卡片分两档：

| 档位 | 存放位置 | 门槛 | 什么时候写 |
|---|---|---|---|
| **轻卡（草稿）** | `references/drafts.md` 表格里的一行 | 无门槛：来源 + 一句话观察 + 标签 + 日期 | 用户随手丢来「好看」的网页、说「先记一下 / 回头再看」，或你直觉觉得值得记 |
| **深卡（完整卡）** | `references/patterns/<id>.md` + `index.md` 一行 | 必须过质量三关 + 迁移小样 | 用户说「学一下 / 研究一下 / 做成卡 / 照着这个做」，或轻卡被确认值得深挖 |

- **升格**：轻卡 → 深卡 = 按完整流程写深卡、更新 `index.md`、从 `drafts.md` 删掉那一行、跑 `validate.py`。不需要先有轻卡才能写深卡。
- 轻卡永远不被当作已验证方法直接套用（最多当灵感参考）；正式选卡只从深卡里选。
- **用途分类**：深卡按「用在哪」分两个受控字段——`scene`（页面用途：`landing` `website` `app-ui` `admin` `dashboard` `docs` `content` `commerce` `portfolio` `auth` `pricing`）和 `slot`（模块用途，仅 `type: section`：`nav` `hero` `features` `pricing` `testimonial` `cta` `footer` `table` `form` `empty-state` `stats` `faq`）。`tags` 只放色调/气质/结构/手段，不再塞用途词。词表在 `index.md`，新用途先加词再入卡。
- 时间提醒：轻卡超过 60 天未升格、深卡超过 90 天未复核、队列 `pending` 超过 14 天，`validate.py` 都会告警。

## 路由：先判断用户要什么

| 用户意图 | 模式 | 去做 |
|---|---|---|
| 「这个好看，先记一下」+ 你已经看得出它凭什么好看 | 速记 | 写轻卡到 `drafts.md` |
| 丢来链接只说「这个也好看 / 看看这个 / 以后参考」、一次丢多个链接、或明确说「先存着链接」 | 入队 | 只往 `references/inbox.md` 追加一行（`pending`，零加工） |
| 说「看看队列」「处理一下队列」「把之前存的链接看看」 | 处理队列 | 逐条消费 `inbox.md` → 轻卡 / 深卡 / 放弃 |
| 发来 URL / 截图，说「学一下」「研究一下」「做成卡」 | 学习 | 走「学习模式（深卡）」 |
| 说「做个像 X 那样的」「按 Y 风格做」「套用」 | 套用 | 走「套用模式」 |
| 问「库里有什么」「有哪些深色模式」「找一下 XX 风格」 | 检索 | 走「检索模式」 |
| 说「整理一下库」「去重」「体检」「更新那个卡」「清理草稿 / 队列」 | 维护 | 走「维护模式」 |

拿不准是速记还是深研时，先问一句「先记成轻卡，还是现在仔细学？」用户没耐心就直接速记；如果用户紧接着要套用（「学一下这个，然后照着做个我的版本」），直接走深卡，别只写轻卡交差。
用户一句话里可能有两种意图（例如「学一下这个，然后照着我的产品做个版本」）。先学习，再套用，用刚生成的卡片。

## 速记模式（轻卡）

目标：10 秒记下线索，不打断对话。

1. 生成 ID：小写连字符短 slug（`stripe-pricing`、`vercel-hero`），确认 `patterns/` 和 `drafts.md` 里没有重名。
2. 在 `references/drafts.md` 的「草稿清单」表末尾加一行：来源（URL 或 `截图:…`）、一句话观察、标签、今天日期。
   - 一句话写**观察**——它做了什么导致好看（「用一张对比表把三档价格讲完，推荐档只靠字重和描边区分」），不写评价（「很高级」）。这是以后能想起来、能升格的唯一线索。
   - 标签从 `index.md` 受控词表里选 2–5 个（反引号包裹），只选色调/气质/结构/手段；没有合适的词先加进词表再用。轻卡不填用途（`scene`/`slot`），升格成深卡时再定。
3. 不要抓网页、不要写深卡、不要更新 `index.md`。只改 `drafts.md` 一处。
4. 回一句话告诉用户已记下，并提一句「要现在深挖的话说一声」。

用户顺手给了截图或 URL，来源如实记；之后升格时再补抓取。

## 学习队列（inbox）

用户只是丢来链接、没说怎么处理（「这个也好看」「看看这个」「以后参考」），或一次丢来好几个链接，或链接你还没看过写不出观察时——**不写卡、不抓取、不猜**，只在 `references/inbox.md` 的「队列」表末尾追加一行：

```
| 2026-12-19 | https://example.com/design | 用户原话：这个好看，以后参考 | pending |
```

日期、URL、备注（用户原话/为什么值得看）、状态 `pending`。一行一条，零加工。回一句话告诉用户已放入队列即可。

用户说「看看队列 / 处理一下队列 / 把之前存的链接看看」时：

1. 读 `inbox.md` 里 `pending` 的行。
2. 逐条决定：值得深挖 → 学习模式（深卡）；有观察但先存着 → 速记模式（轻卡，写进 `drafts.md`）；不要了 → 放弃。
3. 处理完把状态改 `done`，备注后补去向（`→ drafts.md: xxx` / `→ patterns/xxx.md` / `放弃：原因`）。
4. 超过 5 条先按主题分组，一句话告诉用户你打算怎么处理再动手。

超过 14 天仍 `pending` 的，`validate.py` 会告警。

## 学习模式（深卡）

### 1. 获取素材

有 URL 时，尽量同时拿到三样东西——缺一样也要继续，不要因为抓不到就放弃：

1. 用网页抓取工具取正文与结构，重点看标题、章节、导航文案、主要 CTA。
2. 跑 `python scripts/fetch_page.py <url> --out <临时目录>/report.json`：静态抓 HTML/CSS，输出 CSS 变量、`@font-face`、字族与 `font_stacks` / `font_variables`（会把 `font-family: var(--font-sans)` 这类变量链解析成真实字族，解析不了的保留原样并在 `families` 留空）、字号/圆角/断点、颜色统计、标题层级、CTA 文案、结构标签计数、动效（transition/animation 声明数、keyframes、时长、缓动）与是否响应 `prefers-reduced-motion`。这一步能拿到正文提取常丢掉的精确色值、字阶和动效参数。
3. 站点是 SPA / 强依赖 JS，或需要截图核对布局时，加浏览器渲染：

   ```bash
   python scripts/fetch_page.py <url> --render --screenshots <临时目录>/shots --out <临时目录>/report.json
   ```

   `--render` 用本机 Chrome/Edge 无头模式执行 JS 后再抓 DOM 与样式（报告里 `render.used` 标明是否成功）；`--screenshots DIR` 额外存两张 PNG：桌面 1440×2400、移动 390×1600（隐含 `--render`，路径写在报告的 `screenshots` 里）。截图是视口尺寸、覆盖前两屏左右，不是整页拼接——长页面底部要另截或手动补。
   - 自动探测 Chrome/Edge/Chromium；找不到时自动退回静态抓取，并在 `warnings` 里说明原因。可用 `--browser <路径>` 或环境变量 `WDL_BROWSER` 指定。用自己惯用的抓取/浏览器工具截图也行，不强制走脚本。
   - 只有截图时（用户没给 URL），直接从截图观察，跳过脚本。

拿到报告后先看 `warnings` 与 `render.used`：渲染/截图失败不代表不能学，把缺的那部分写进「局限」，并据此定 `evidence`（色值、字族、动效都核对到才配 `full`）。
如果这个网页已经有轻卡在 `drafts.md`，直接用它记的来源与标签作起点，升格完成后删掉那一行。

### 2. 提炼

按 `references/extraction-guide.md` 的框架拆解。核心问题：

- 皮：主色/背景/强调色是什么关系？字体为什么这么选？动效在表达什么（不是炫技）？
- 骨：页面怎么分段？导航在哪？信息按什么顺序出现？用户能做什么操作？
- 方法：它凭什么好看？哪一条规则最能代表它？
- 边界：什么场景适合这套？什么场景用了会翻车？

### 3. 质量门槛

不是所有好看的网页都值得入库。入库前必须过三关，任一不过就只在对话里分析，不写深卡：

1. **可抽象**：能说出至少一条可迁移到别的页面的规则，而不只是「配色好看」。
2. **有差异化**：和 `references/index.md` 里已有卡片不是同一套方法。重复就合并到已有卡，别新建。
3. **信息完整**：来源、日期、皮、骨、适用场景都填得出来。

三关都过，再做一次**迁移小样**：用提炼出的规则换一个完全不同的题材做个最小页面。规则自然成立才写卡入库；套不上或要改一半，说明记的是样子不是方法，回到方法层重写，或只在对话里分析。这是区分方法库和收藏夹的关键，不能省。

告诉用户这张卡入库了还是被合并了，以及理由。

### 4. 写卡并更新索引

用 `references/card-template.md` 作为格式，写到 `references/patterns/<简短英文标识>.md`。文件名用小写连字符，例如 `ponytail-dev.md`、`linear-landing.md`。

- `confidence` 是**规则可迁移度**：新卡从 `draft` 起，迁移小样通过才写 `stable`，多次套用反馈好再升 `proven`。
- `evidence` 是**证据完整度**，如实标 `full` / `partial` / `minimal`——别把「规则能迁移」和「证据齐全」混为一谈。
- **定用途**：填 `scene`（从「页面用途」词表选一个）；只学了一块（比如只是一个 hero 或 pricing 板块）写 `type: section` 并再填 `slot`（从「模块用途」词表选一个），整页方法写 `type: page`（不填 `slot`）。用途决定检索时能不能被 `--scene` / `--slot` 精确筛出来。
- 把核实过的色值/字族/圆角写进可选的 `## 设计 tokens` 小节（规范见 `card-template.md`）：只放实测值，没核对的宁可不写——套用时 `query.py --tokens` 会从这里导出，`validate.py` 也会校验格式。

写完立刻更新 `references/index.md`：加一行卡片索引（链接、一句话、类型、用途、标签、适合、慎用、置信度、证据、使用次数；「用途」列整页卡写 `scene`，模块卡写 `scene` / `slot`）、必要的标签、以及适用/慎用场景。如果这张卡和别的卡能组成有用的搭配，在「配方」区加一条。最后更新「统计」行并跑 `python scripts/validate.py`，0 错误再交付。

索引是每次套用的入口，卡片是按需加载的细节。索引写了但卡片没写，等于坏链；卡片写了但索引没写，等于不存在——`validate.py` 会替你查这两件事。

## 套用模式

### 1. 读约束，检索选卡

先读 `references/index.md` 的「已知坑」和 `references/taste.md`（用户的口味档案与雷区——优先级高于卡片默认），再跑检索脚本：

```bash
python scripts/query.py "<用户关键词，比如：深色 克制 技术感>"
python scripts/query.py "落地页 深色" --scene landing          # 关键词 + 用途筛
python scripts/query.py --scene admin --slot table            # 不带关键词，直接按用途列
python scripts/query.py --scene landing --type section        # 只看落地页的模块卡
```

脚本会读索引表、卡片 frontmatter 与正文规则，把中文感觉词映射到受控标签与用途（`落地页→landing`、`首屏→hero` 等）、对冲突气质降权，输出 top 卡、路径、命中理由与置信度。选 1–3 张：

- 用户点名参考 → 直接定位那张卡（`query.py --list` 可查全部 ID）。
- 用户只描述感觉 → 用脚本结果挑最贴的；优先 `confidence` 为 `stable`/`proven` 的；注意「证据」列，`partial`/`minimal` 的卡其皮层精确值要当心。
- 脚本 0 命中 → 按提示加 `--include-drafts` 再看一眼轻卡（只当灵感，不当已验证方法）；仍然没有就坦诚说库里没有，问用户要不要投喂新参考，或基于通用设计判断先做并说明这次没用库里的卡。
- 脚本不可用时，退回直接读 `index.md` 按标签匹配。

**可选：设计旋钮**（借鉴 `ui-ux-pro-max` 的 dials）。能从需求判断出页面该偏克制还是大胆、偏留白还是密集时，把 1–10 的旋钮叠上去，只对已命中的卡做再排序，不会凭空造出匹配；输出里会写明旋钮怎么起作用的：

```bash
python scripts/query.py "<关键词>" --variance 8 --motion 3 --density 6
```

- `--variance`：1 居中克制 → 10 大胆不对称（影响 `minimal/swiss/single-column` 与 `bold/brutalist/bento` 的取舍）
- `--motion`：1 只做交互反馈微动效 → 10 复杂编排（对 `motion-led` 的卡加减分）
- `--density`：1 大留白 → 10 信息密集（影响 `negative-space` 与 `data-dense` 的取舍）

用户没提、你也判断不出来时别乱设，按卡片默认即可。

### 2. 开工三问

选卡前先确认三件事（取自 `frontend-design` 的 brief 思路），它们决定「取骨还是取皮」以及哪里可以破例：

1. **题材**：这个产品/页面到底是什么？行业、内容的真实材料、行话是什么？
2. **受众**：谁在看，在什么设备、什么心情下看？
3. **唯一任务**：这个页面最想促成的一件事是什么？

用户没说清就自己给出一个具体假设并明说，不要停下来反复追问。

### 3. 加载卡片详情并混搭

读选中卡片的完整内容。按 `references/application-guide.md` 的混搭规则组合：

- 默认取骨、换皮：保留结构智慧和交互套路，配色字体按用户内容和品牌调整。
- 用户明确要「那种感觉」时，皮也可以保留，但仍要重新排版以适配新内容。
- 模块卡（`type: section`）只取它覆盖的那一块，不当整页方案用。
- 多卡混搭时，明确写出「这张卡取什么、那张取什么」，避免风格打架。

### 4. 生成

生成前先扫一眼 `references/anti-patterns.md` 的避雷清单（AI 味模板腔、常见视觉/交互/文案坑、无障碍红线），再核对 `taste.md` 里的雷区都已避开。

按 `references/application-guide.md` 的三步流水线走：先写设计计划（含「主角声明」），再用反模板清单自检并改掉最像默认套路的一处，最后写代码。

直接产出可运行的前端代码（默认单文件 HTML，除非用户要特定框架）。生成时：

- 把卡片里的规则翻译成具体设计决策，并简短说明用了哪几张卡、为什么。
- 保留可访问性和响应式，这是套用时的底线，不因为「原站没做」就省掉。
- 若用户没说内容，用合理的占位内容把结构撑起来，方便他自己替换。
- 精确的配色/字体/UX 规则：跑 `python "<skill-root>/vendor/ui-ux-pro-max/scripts/search.py" "<关键词>" --domain ux|style|color|typography` 查本包内嵌的 `ui-ux-pro-max`；它没覆盖的按 `application-guide.md` 质量底线来。本库不改动它的静态数据。

### 5. 写进项目设计系统（可选，多页面/持续项目时用）

同一个项目要做多个页面时，把这次选定的卡 + 旋钮固化成项目里的设计系统（借鉴 `ui-ux-pro-max` 的 MASTER + 页级覆盖思路），别每次重选：

```bash
python scripts/query.py "<关键词>" --persist <项目根目录> -p "项目名" --page home
python scripts/query.py "<关键词>" --tokens css --out tokens.css   # 只要 token 文件
python scripts/query.py "<关键词>" --tokens dtcg                    # W3C DTCG JSON
```

- `--persist` 在 `<项目根目录>/design-system/<slug>/` 下写：`MASTER.md`（选定卡 + 旋钮 + 设计计划表 + 页面清单）、`tokens.css`、`tokens.json`（首选命中卡有「设计 tokens」小节时才写）、`pages/<page>.md` 覆盖模板。
- **已存在的文件默认跳过，不加 `--force` 覆盖**；只有用户明确同意才加，别冲掉之前定下的决定。
- 之后做这个项目的其他页面，先读 `MASTER.md`；有 `pages/<page>.md` 就按它覆盖。
- token 只导出卡片里实测过的值。`evidence: partial/minimal` 的卡缺字族/间距，按同气质重新选值，别假装有。

### 6. 回填

生成完成后，在做用到的卡片上同步三处：

1. 卡片「使用记录」区追加一行：日期、用途、取了什么、反馈；
2. 卡片 frontmatter 的 `use_count` +1；
3. `index.md` 对应行的「使用次数」+1（两者必须一致），再跑 `python scripts/validate.py` 确认。

这是库产生权重的方式——以后检索时，被验证好用的卡优先推荐。
用户明确表达不满时，把问题记进卡片的「慎用」字段并说明原因；如果是用户的普遍偏好（「以后都别用紫渐变」），同时写进 `references/taste.md`。

## 检索模式

- 想看全库：`python scripts/query.py --list`（加 `--include-drafts` 连轻卡一起看），或让用户直接看画廊——跑 `python scripts/gallery.py` 生成/刷新 `gallery.html`（单文件离线可开，带搜索、按用途筛和按标签筛）。
- 找特定感觉：`python scripts/query.py "<关键词>"`，把命中的卡连同适合/慎用讲给用户。
- 按用途找：`python scripts/query.py --scene landing`、`--scene admin --slot table`、`--scene landing --type section`；不带关键词但带筛选条件时直接列出命中的卡，筛不到就明说没有。
- 用户没限定范围时，按用途分类展示全库概览（先 `--list` 看卡片清单的「用途」列或读 `index.md`）；问得具体时，只给最相关的几张，并主动提供「要不要直接套用」的下一步。
- 脚本不可用时退回读 `index.md`。

## 维护模式

先跑体检：`python scripts/validate.py`，按 ERROR / WARN 逐条处理：

- **卡片一致性**：缺字段、标签越界、`scene`/`slot` 不在用途词表或与 index「用途」列不一致、index 与卡片不一致、死链、孤儿卡、统计行过期、「设计 tokens」小节格式坏 → 改到 0 错误。
- **草稿清理**：`drafts.md` 里超 60 天未升格的轻卡，问用户「升格、归档还是删掉」；已升格的删行。
- **队列清理**：`inbox.md` 里 `pending` 超 14 天的链接，问用户「处理还是删掉」；处理完的把状态改 `done` 并补去向。
- **去重**：发现两张卡方法雷同，合并成一张，保留信息更全的，索引里删掉多余条目。
- **更新**：网页改版导致卡片过时，重新抓取核对，在卡片里更新并改日期，必要时标注「原站已变」；`last_verified` 超 90 天的会被 `validate.py` 告警。
- **归档**：彻底失效或不再认同的卡，移到 `references/patterns/archived/`，`status` 改 `archived`，索引链接改到 `patterns/archived/…`，不要直接删——历史判断也有价值。
- **校准**：定期把「使用记录」里反复出现的问题提炼成索引顶部的「已知坑」；用户反复表达的偏好写进 `references/taste.md`；反复翻车的模式补进 `references/anti-patterns.md`。
- **刷新画廊**：卡片、索引、草稿或队列有改动就重跑 `python scripts/gallery.py`。

维护完成后跑一遍 `validate.py`，确认 0 错误。

## 资源文件

- `references/index.md` — 受控标签词表 + 用途词表（页面用途 `scene` / 模块用途 `slot`）、深卡索引（含「用途」列）、配方、已知坑。检索入口，每次先读。
- `references/drafts.md` — 轻卡草稿区（10 秒速记的一行卡片）。
- `references/inbox.md` — 学习队列：随手丢来的链接先排队（零加工），处理时再转轻卡/深卡/放弃。
- `references/taste.md` — 用户口味档案与雷区，套用前必读。
- `references/anti-patterns.md` — 反例库/避雷清单（AI 味模板腔、视觉、交互、文案、无障碍红线 + 真实翻车记录），生成前扫一遍。
- `references/card-template.md` — 深卡模板（含可选「设计 tokens」小节规范）+ 轻卡行格式 + 字段说明。
- `references/extraction-guide.md` — 学习拆解框架：轻卡速记、皮、骨、方法、边界的具体提问清单。
- `references/application-guide.md` — 套用混搭规则：读约束、旋钮、开工三问、保真度、冲突处理、文案与质量底线、持久化。
- `references/patterns/` — 深卡存放处，按需加载单张，不要一次全读；归档卡在 `patterns/archived/`。
- `vendor/ui-ux-pro-max/` — 内嵌的基底技能（原始数据 + 检索脚本 `search.py`），按需查配色/字体/UX/图表/技术栈规则；本包整体拷走时它仍在。
- `vendor/frontend-design/` — 内嵌的审美指南原文，反模板清单的校准来源。
- `gallery.html` — 由脚本生成的库画廊（搜索 + 按用途筛 + 按标签筛 + 轻卡/学习队列/配方/已知坑），给人看的视图；每次改库后重跑 `scripts/gallery.py`。
- `scripts/fetch_page.py` — 抓页面并提取设计线索（CSS 变量、@font-face、`font_stacks`/`font_variables` 解析 var 链、字阶、圆角、断点、颜色、标题、CTA、结构标签、动效）；`--render` 用本机 Chrome/Edge 无头渲染 SPA，`--screenshots DIR` 存桌面/移动截图，无浏览器时自动回退静态。
- `scripts/query.py` — 按关键词或用途检索卡片并返回命中理由；`--scene` / `--slot` 按页面/模块用途筛选（可单独用），`--type` 筛整页/模块，`--list` 列全库，`--include-drafts` 带轻卡，`--variance/--motion/--density` 设计旋钮，`--tokens css|dtcg` 导出令牌，`--persist` 写项目级 `design-system/MASTER.md`。
- `scripts/validate.py` — 库体检：用途（scene/slot）与标签词表、索引与卡片一致性、字段、草稿过期、队列过期、统计行、tokens 小节格式、SKILL.md 引用。
- `scripts/gallery.py` — 把 `references/` 渲染成单文件 `gallery.html`。
