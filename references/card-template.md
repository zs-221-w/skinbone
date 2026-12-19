# 卡片模板

库里有两级卡片，按「值不值得投入」分流：

| 档位 | 放哪 | 投入 | 用来干嘛 |
|---|---|---|---|
| **轻卡**（草稿） | `references/drafts.md` 表格里的一行 | 10 秒 | 先记下来，保住「当时为什么觉得好看」的线索 |
| **深卡**（完整卡） | `references/patterns/<id>.md` | 认真拆解 + 迁移小样 | 套用和混搭时真正被检索、被加载的对象 |

轻卡可以随时升格成深卡（写完深卡后从 `drafts.md` 删掉那一行）；深卡不需要先做轻卡。

---

## 一、深卡模板

复制本模板到 `references/patterns/<简短英文标识>.md`，文件名用小写连字符（如 `linear-landing.md`）。
frontmatter 给机器读（`query.py` / `validate.py`），正文给人读。两者都要填，缺一项就是坏卡。

```yaml
---
id: linear-landing
name: Linear 落地页的深色技术感
type: page                # page | section
scene: landing            # 页面用途，从 index.md「页面用途（scene）」词表选
# slot: hero              # type: section 时必填：模块用途，从「模块用途（slot）」词表选（nav/hero/features/pricing/testimonial/cta/footer/table/toolbar/form/upload/empty-state/stats/faq）
source: https://linear.app
source_type: url          # url | screenshot | description
captured: 2026-12-19
tags: [dark, tech, minimal, high-contrast, negative-space, typography-led]
skin: [近黑底, 单一冷白文字, 极细描边, 无衬线, 克制动效]
bone: [居中单栏, 大标题主导, 四步流程叙事, 三段式价值递进]
confidence: stable        # draft | stable | proven
evidence: full            # full | partial | minimal
use_count: 1              # 等于「使用记录」表行数，由 feedback.py log 自动维护
last_verified: 2026-12-19
status: active            # active | archived

# ---- V2 可选元数据（先可选；不确定就写 unknown 或不填，禁止编造）----
# target_audience: [开发者, 专业操作人员]
# device: [desktop]              # desktop | tablet | mobile
# tech_stack: [html, css]        # 仅记录来源或迁移样例真实涉及的技术，不把框架写成方法成立的前提
# interaction: [sidebar-navigation, command-search]
# responsive: partial            # full | partial | desktop-only | unknown
# accessibility: partial         # checked | partial | unknown
# adaptation_cost: medium        # low | medium | high（迁移到新项目所需修改量，不是质量评分）
# limitations:                   # 行内 [..] 或缩进列表都行
#   - 移动端布局只核对首屏
#   - 动效参数未完整采集
---
```

### 字段说明

| 字段 | 怎么填 |
|---|---|
| `id` | 与文件名一致，小写连字符。 |
| `name` | 中文短名，能让人一眼知道是哪套方法。 |
| `type` | `page`=整页风格卡（拿来做一类页面的整体方案）；`section`=局部模块卡（只覆盖一块，如 hero / 定价 / 导航 / 表格 / 空态）。 |
| `scene` | **页面用途**：这张卡服务什么页面。从 `index.md` 的「页面用途（scene）」词表选一个（`landing` / `website` / `app-ui` / `admin` / `dashboard` / `docs` / `content` / `commerce` / `portfolio` / `auth` / `pricing`）。必填。 |
| `slot` | **模块用途**：`type: section` 必填，从「模块用途（slot）」词表选一个（`nav` / `hero` / `features` / `pricing` / `testimonial` / `cta` / `footer` / `table` / `toolbar` / `form` / `upload` / `empty-state` / `stats` / `faq`）。`type: page` 不填。 |
| `source` | 来源 URL；截图写 `screenshot:<描述>`；纯口述写 `description:<描述>`。 |
| `source_type` | `url` / `screenshot` / `description`。 |
| `tags` | 只能从 `index.md` 的受控词表选；新词先加词表再入卡。 |
| `skin` | 皮的关键词，3–6 个，用于粗筛。 |
| `bone` | 骨的关键词，3–6 个，用于粗筛。 |
| `confidence` | **规则可迁移度**：`draft`=未过迁移小样；`stable`=迁移通过；`proven`=多次套用反馈良好。 |
| `evidence` | **证据完整度**：`full`=色值/字族/布局/动效都核对过；`partial`=拿到色值但字体或动效靠猜；`minimal`=只看到截图或口述。和 `confidence` 独立——规则可能很可迁移，但证据只有一半。 |
| `use_count` | 套用次数 = 「使用记录」表里的行数（含迁移小样行），由 `scripts/feedback.py log` 自动 +1；不要手改，不一致时 `feedback.py reconcile` 按表行数重算。 |
| `last_verified` | 最近一次核对来源或复验的日期。超过 90 天 `validate.py` 会提醒复核。 |
| `status` | `active` / `archived`。归档的卡移到 `patterns/archived/` 并在 `index.md` 标注。 |
| `target_audience` | 可选。适用人群关键词列表，例 `[开发者, 专业操作人员]`。 |
| `device` | 可选。`desktop` / `tablet` / `mobile` 列表；只写真正核对过的设备。 |
| `tech_stack` | 可选。来源或迁移样例真实涉及的技术，如 `[html, css]`。只是参考信息，不把框架写成方法成立的前提。 |
| `interaction` | 可选。关键交互套路关键词，如 `[sidebar-navigation, command-search]`。 |
| `responsive` | 可选。`full`（多端都核对过）/ `partial`（只核对部分）/ `desktop-only` / `unknown`。 |
| `accessibility` | 可选。`checked`（键盘/对比度/语义核对过）/ `partial` / `unknown`。 |
| `adaptation_cost` | 可选。迁移到新项目所需修改量：`low` / `medium` / `high`。不是质量评分。 |
| `limitations` | 可选。已知局限列表（行内 `[..]` 或缩进 `- ` 列表）。`evidence: full` 时不应非空；与正文「证据 → 局限」保持一致。 |

**V2 可选字段的底线**：不确定就填 `unknown` 或不填，禁止编造；`evidence`（证据拿到多少）、`confidence`（方法迁移后是否成立）、`adaptation_cost`（迁移成本）是三件不同的事；新字段先可选，旧卡不填也能通过校验。

**收录门槛（硬要求）**：

- 至少 2 条可迁移规则（「核心方法」里写 2–5 条祈使句规则）；
- 至少一个清晰的适用场景和一个慎用场景（不能空着或只写「待验证」）；
- 有迁移小样；`stable` / `proven` 的迁移小样必须写「通过」；`proven` 需 ≥2 个不同真实项目的成功使用、无失败（由 `feedback.py review` 检查，`promote` 升级）；
- 来源与采集日期可追溯；`evidence: full` 不能和局限矛盾；
- 与旧卡方法有明显差异，否则合并；整页卡与模块卡分开，不能用一个 hero 卡代表整页结构。

**用途与标签的分工**：`scene`/`slot` 回答「用在哪」，`tags` 回答「长什么样、什么气质、什么结构」。同一个词不要两边都写（比如 `landing` 只写 `scene`，不写进 `tags`）。`index.md` 的「用途」列要按 `scene`（模块卡写 `scene` / `slot`）同步登记。

正文结构：

## 一句话概括

它凭什么好看？一句话说清，不能用「高级」「有质感」这类形容词。

例：用一个冷灰底 + 单一高亮色把层级压到极少，靠字号和留白而不是边框区分主次。

## 皮（视觉层）

- **配色**：主色 / 背景 / 强调色的关系，各自的用途。写色值，写面积比例。
- **字体**：字族与角色（标题/正文/数据），字阶跨度，字重。
- **质感**：渐变、颗粒、玻璃、阴影、描边——哪些用了，哪些刻意没用。
- **动效**：节奏、时长、触发方式，它替用户回答了什么。
- **留白与密度**：间距尺度、行宽、元素密度。

## 骨（结构层）

- **导航**：形态、位置、是否固定。
- **章节节奏**：分几段、每段职责、顺序为什么这样。
- **信息层级**：最重要的一屏是什么，用什么手段抢到注意力。
- **网格**：栏数、对齐、断点行为。
- **交互套路**：用户能做什么，反馈如何呈现。
- **叙事**：页面在讲一个故事还是陈列功能，第一/第二人称。

## 核心方法（可迁移规则）

**这是整张卡最值钱的部分。** 写 2–5 条能指导决策的规则，每条要能在别的页面上执行。

- 反例：「留白舒服」「配色高级」——形容词，套不上。
- 正例：「全页只用一个强调色，且只出现在可点击元素上；静态信息一律中性色。」

每条规则写清：**什么时候用、为什么、换到别的题材还成立吗**。

## 适用场景

内容类型、行业、用户群、页面目标。越具体越好。

## 慎用场景

什么题材用了会翻车，为什么。这一栏来自真实反馈，宁可先写「待验证」也不要空着猜。

## 证据

- 来源 URL / 截图 / 口述：
- 抓取日期：
- 关键 CSS 变量 / 色值 / 字族（给精确值，便于复现）：
- 局限（抓不到的部分、SPA、登录墙等）：这一栏和 frontmatter 的 `evidence` 必须对得上。

## 设计 tokens

可选，但推荐：把「证据」里**核实过**的数值写成一段 CSS 变量，套用时可直接导出（`query.py "<关键词>" --tokens css|dtcg`）并随 `--persist` 写进项目的 `design-system/`。

```css
:root {
  --color-bg: #000000;
  --color-text: #ffffff;
  --color-surface-soft: #ffffff08;
  --radius-md: 8px;
}
```

- 小节标题写 `## 设计 tokens` 或 `## 设计令牌` 都行，`query.py` 两种都认。
- 代码块里只放一个 `:root { … }`，一行一个 `--name: value;`。
- **只放实测或核对过的值**；没核对过的字族、圆角、间距、动效时长宁可不写，也别编。`evidence: partial` 的卡只写已核实的那部分。
- 变量名用角色命名（bg / text / surface / border / accent / font-display …），原站变量名写在「证据」里，不直接抄进来。

## 迁移小样

入库前必做：用这套规则换个完全不同的题材，做一个最小页面，证明规则不是只对原站有效。

- 换的题材：
- 保留了什么：
- 失效了什么：
- 结论：`通过` / `不通过`（不通过则合并到已有卡或只分析不入库）

## 使用记录

| 日期 | 项目 | 用途 | 取了什么（骨/皮/规则） | 结果 | 反馈 |
|---|---|---|---|---|---|
| 2026-12-19 | 项目名或「迁移小样」 | 用在哪个页面/模块/场景 | 取了骨的哪几条、皮的哪一层、改了哪里 | 成功 / 部分 / 失败 / 小样 | 具体发生了什么；问题标签写成 `〔问题：标签〕` |

- 一行一次使用；由 `scripts/feedback.py log <id> ...` 追加，并同步 `use_count` 与 `index.md` 使用次数，不要只改其中一处。
- `结果` 只能是 `成功` / `部分` / `失败` / `小样`（迁移小样行不算真实项目，不参与 `proven` 判定）。
- 反馈写具体现象，不写「好用」「一般」。反复出现的问题用 `--issue <标签>` 追加 `〔问题：标签〕`，`feedback.py review` 只把出现 ≥2 次的标签列为「考虑进 anti-patterns / 已知坑」，单次问题只留档。
- 单次失败不改全局 `taste.md`，也不直接进 `anti-patterns.md`；先回到卡片「慎用场景」或项目记录，重复出现再升级。

---

## 二、轻卡模板（写在 `references/drafts.md` 的表里，不单独建文件）

| ID | 来源 | 一句话（凭什么好看） | 标签 | 捕获日期 |
|---|---|---|---|---|
| `stripe-pricing` | https://stripe.com/pricing | 用一张对比表把三档价格讲完，推荐档只靠字重和描边区分，不加色块 | `light` `minimal` | 2026-12-20 |

- 一句话要写**观察**（它做了什么），不写评价（「很高级」）。
- 标签同样只能从受控词表选（色调/气质/结构/手段）；想用词表外的新词（比如 `glass` 之外的 `claymorphism`），先把词加进 `index.md` 词表再写卡。
- 轻卡不填 `scene`/`slot`（还没拆到能定用途的程度）；升格成深卡时再定，用途词表见 `index.md`。
- 轻卡没有 `confidence`/`evidence`：它本来就没验证过，检索时会以 `draft` 权重出现并明确标注「轻卡，未验证」。
