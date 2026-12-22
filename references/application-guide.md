# 套用指南：从库到页面

本文件只管「怎么把卡变成页面」。三 Skills 谁听谁的看 `skill-roles.md`；反例与硬底线看 `anti-patterns.md`（唯一权威）。

## 一、读约束并选卡（阶段 B）

先读 `index.md` 的「已知坑」、`taste.md` 的偏好与雷区、`anti-patterns.md` 的避雷清单，以及项目已有的 `design-system/<slug>/MASTER.md`（如有）。优先级按 `skill-roles.md` 的决策链，不在这里另定。然后用脚本检索：

```bash
python scripts/query.py --id linear-landing --json    # 点名卡片：精确匹配 ID，不走关键词评分
python scripts/query.py "<关键词>"                    # 默认 top 3，带命中理由
python scripts/query.py "<关键词>" --top 5
python scripts/query.py --scene admin --slot table    # 直接按页面/模块用途筛（可不带关键词）
python scripts/query.py "<关键词>" --scene landing --type section   # 只看落地页的模块卡
python scripts/query.py --list                        # 看全库
python scripts/query.py "<关键词>" --include-drafts   # 0 命中时带上轻卡
python scripts/query.py "<关键词>" --variance 8 --motion 3 --density 6   # 叠加设计旋钮
```

`--id` 与关键词同时出现时 `--id` 优先，关键词被忽略并提示；找不到 ID 会返回非零并列出相近 ID；归档卡片会明确标注且默认不参与 tokens 导出 / persist（确需导出加 `--include-archived`）。tokens、persist、JSON 与普通检索共用同一个选卡入口。

**设计旋钮**（借鉴 `ui-ux-pro-max` 的 dials）：1–10 的整数，只对已命中的卡做再排序，不凭空造匹配。能从需求判断倾向时再用，判断不出来就留给卡片默认。

| 旋钮 | 1 端 | 10 端 | 影响的标签 |
|---|---|---|---|
| `--variance` | 居中、对称、克制版式 | 大胆、非对称、强尺度对比 | `minimal/swiss/single-column` ↔ `bold/brutalist/bento` |
| `--motion` | 只做交互反馈微动效 | 复杂编排（滚动驱动等，全页仅一个高潮） | `motion-led` 加减分 |
| `--density` | 大留白营销页 | 紧凑信息密集（后台/数据页） | `negative-space` ↔ `data-dense` |

选卡规则：

- 用户点名参考 → 用 `--id <id>` 直接定位到那张卡（不确定 ID 先 `--list`）；不要用“深色 科技”这类感觉词去猜用户指的是哪张卡。
- 用户只描述感觉（「深色、克制、技术感」）→ 按脚本排序挑最贴的 1–2 张，讲清命中理由，优先 `confidence` 为 `stable`/`proven` 的。
- 按任务分级控制投入：`quick` 直接改，必要时查 1 张卡/1 条规则，不写 Brief 文件、不建 DS、不刷新画廊；`standard` 选 1–2 张卡 + 5 行内联 Brief + 定向查 UX，不强制完整五阶段；`deep` 才走完整 Brief、项目 DS、响应式与状态检查。
- 按用途找：`--scene` 找页面，`--slot` 找模块（可配 `--type section`）。查询里点到的用途没命中时脚本会扣分并如实报「没有该用途的卡」，不要硬凑。
- 看「证据」列：`partial`/`minimal` 的卡，其皮层精确值（色值、字族、动效参数）要谨慎——规则可借用，具体数值按同气质重新选。
- 0 命中 → 加 `--include-drafts` 看轻卡（只当灵感）；仍然没有就坦诚说库里没有，转入外部研究或通用设计判断，并在 Brief 写明本次没用库卡。
- 脚本不可用 → 退回直接读 `index.md` 表格按标签匹配。

## 二、开工三问（写进 Design Brief）

取自 `frontend-design` 的 brief 思路——独特的设计来自题材本身，不来自风格标签。模板见 `templates/design-brief.md`：

1. **题材**：这个产品/页面到底是什么？行业、内容的真实材料、行话是什么？
2. **受众与场景**：谁在看、在什么设备上、带着什么任务？
3. **唯一任务**：这个页面最想促成的一件事（注册？理解？购买？找到文档？）

用户没说清就自己定一个具体假设并明说，别停下来反复追问。三问的答案决定取骨还是取皮、哪里可以破例。

## 三、皮骨组合

默认**取骨换皮**：保留结构和交互套路，配色字体按用户的内容和品牌重做。用户明确要「那种感觉」时，皮也可以保留，但仍要重新排版适配新内容。

多卡混搭时，明确写出「这张卡取什么、那张取什么」，避免风格打架：

- 皮骨冲突：以用户点名的那张卡为主，另一张只借一层。
- 两张皮都想留：只保留主色关系和字族角色，其余按主卡重做。
- 骨与骨冲突：选信息层级更贴合内容的那套，另一套降级为局部手段。
- **模块卡（`type: section`）**：只取它覆盖的那一块（hero / nav / pricing / table / 空态…），不把它当整页方案。整页卡定节奏，模块卡替换对应切片。
- **冲突裁决**：统一按 `skill-roles.md` 的决策优先级（用户要求 > 底线 > 项目 DS > taste > 页面任务 > 卡片 > 检索建议 > AI 默认），这里不另立规则。

## 四、生成流水线（阶段 D）

1. **Design Brief + 计划**：`deep` 用 `templates/design-brief.md` 写一屏简报（页面类型、用户与任务、技术约束、采用的卡片与 UX 规则、视觉概念、**唯一主角声明**、布局与信息顺序、关键状态、不采用的套路）；`standard` 只写 5 行内联 Brief；`quick` 不写 Brief 文件。卡片的「设计 tokens」可直接取用：`query.py --id <id> --tokens css --out tokens.css` 或 `--tokens dtcg`（已有文件默认拒绝覆盖，确认覆盖加 `--force`）；多页面项目才用 `--persist` 落项目设计系统脚手架。
2. **反模板自检**：对照 `anti-patterns.md` 第一节逐项看，并问自己：**把当前计划想象套在任意另一个主题上——如果照样成立，说明它是默认套路，不是为这个内容做的选择。** 像默认就改掉最显眼的那一处，并说出改了什么。别把清单当反向教条：判断标准是「这是为这个内容做的选择吗」，用户明确点名某种风格时照用户说的做。
3. **生成代码**：按 Brief 写。已有项目先读现有代码 / 组件 / tokens，优先增量修改；先立颜色、字体、间距、圆角、阴影等 tokens 再写页面。默认单文件 HTML（用户项目是 Vue/React 等则遵循项目技术栈，不擅自切换）。用户没说内容就用合理占位撑结构，但占位也要像真的。

### 视觉与状态要求

- 每页只有一个主要视觉主角，其余元素服务于内容；不把所有内容做成等样式卡片。
- 动效有目的，支持 `prefers-reduced-motion`；关键操作常驻可见，不依赖 hover。
- 默认态之外考虑 loading / empty / error / disabled / success。
- 对比度、焦点、alt、aria-label、触控目标、行宽、字号等硬底线不在这里重复，以 `anti-patterns.md` 红线为准，生成时就要满足。
- 静态规则（配色、字族、UX、图表、图标）用 `ui-ux-pro-max` 按域检索，路由见 `skill-roles.md`；它没覆盖的按 `anti-patterns.md`。

### 文案规则

文案是设计内容，不是装饰（取自 `frontend-design`）：

- 从用户视角命名：用用户懂的话，不用系统内部术语（「管理通知」不是「Webhook 配置」）。
- 主动语态；CTA 说清点了会发生什么（「保存修改」不是「提交」）；同一动作全流程同名（按钮「发布」→ 提示「已发布」）。
- 错误与空状态给方向而不是情绪：说清发生了什么、怎么修，不道歉、不含糊；空状态是邀请行动。
- 口语、动词优先、sentence case、不加废话；语气跟品牌和受众匹配。

### 写进项目设计系统（多页面项目）

```bash
python scripts/query.py --id linear-landing --persist <项目根目录> -p "项目名" --page home
python scripts/validate_project.py <项目根目录>
```

`--persist` 产出的是**设计系统脚手架**，不是规范完成品：`<项目根目录>/design-system/<slug>/` 下的 `MASTER.md`、`tokens.css`、`tokens.json`（首选卡有 tokens 时）、`pages/<page>.md`。`COMPONENTS.md`、`UX-RULES.md`、MASTER 的「设计计划」仍需按 `templates/project-master.md` 补齐。结构说明见 `templates/project-master.md` 与 `templates/page-spec.md`。

- **安全写入**：`--out` 与 `--persist` 共用原子安全写入；目标文件已存在时默认**拒绝并保持原文件不变**（非零退出并提示），确认覆盖才加 `--force`。向用户汇报时必须说明这是“脚手架”，列出还需要填写的文件/条目。
- 做新页面前先读 `MASTER.md` 与 `pages/<page>.md`；有覆盖文件以覆盖为准，没有就继承 MASTER。
- tokens 只是起点：`evidence: partial/minimal` 的卡缺的值（字族、间距、动效时长）按同气质重新选，不假装有。

## 五、回填（阶段 E）

用 `scripts/feedback.py` 跑反馈闭环，不要手改卡片、`use_count`、`index.md` 三处（表是唯一真源）：

```bash
# 刚从卡生成页面：只记用过，不记成功（--result 默认 unrated）
python scripts/feedback.py log <card-id> --project "项目名" --purpose "页面/模块用途" \
  --taken "取了什么（骨/皮/规则）" --feedback "具体现象" [--issue "问题标签"]
# 用户确认已采用 / 验收测试通过后才记成功，必须带验证方式与证据
python scripts/feedback.py log <card-id> --project "项目名" --purpose "页面/模块用途" \
  --taken "取了什么（骨/皮/规则）" --result success --verified-by user \
  --evidence "用户确认已采用" --feedback "具体现象"
python scripts/feedback.py review      # 汇总：已验证成功/未验证成功/部分/失败/未评、proven 候选、单次/重复问题、数据不一致
python scripts/feedback.py reconcile   # 按「使用记录」行数重算 use_count 与 index 使用次数
python scripts/feedback.py promote <card-id> --to proven   # 需 ≥2 个不同真实项目的已验证成功且无失败
python scripts/validate.py
```

- `--result`：`unrated`（默认，未评/只表示用过）/ `partial` / `fail` / `trial`（迁移小样用 `--result trial --project "迁移小样：xxx"`，不算真实项目）/ `success`。`success` 必须同时提供 `--verified-by user|test` 与 `--evidence`；模型自评、刚生成就自记成功都不算，`proven` 只统计经验证的真实项目成功。反馈不必每次生成后立即写入，等用户说“这版可以”后再记成功。
- 卡片与 index 的写入是成对原子的：写入失败会回滚，不留下卡片与索引不一致。
- `--issue` 可重复；会以 `〔问题：标签〕` 写进反馈单元格。`review` 只把出现 ≥2 次的标签列为「重复问题」，再由人决定写进 `index.md`「已知坑」或 `anti-patterns.md`；单次问题只留档。
- 单次失败 → 记在该卡「慎用场景」或项目记录，不自动改全局 `taste.md`、不直接进 `anti-patterns.md`；用户明确、稳定的长期偏好（「以后都别用紫渐变」）才写 `references/taste.md`，项目专属偏好写项目 MASTER。
- `proven` 需多次真实项目使用 + 正向反馈（`review` 的「可升 proven」候选，或 `promote` 检查通过）；一次成功不自动升。
- 项目专属的颜色 / 组件 / 行为约定 → 项目 `MASTER.md` / tokens，不塞进全局卡。
- 库有改动后重跑 `python scripts/gallery.py` 刷新 `gallery.html`。
