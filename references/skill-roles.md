# 三 Skills 职责与调用规则

本文件是三个 Skill 如何分工、谁听谁的、怎么调用的唯一权威来源。`SKILL.md`、`application-guide.md` 只引用这里，不再各自写一套。

## 一、角色定义

| 角色 | 唯一主责 | 输入 | 输出 | 禁止越权 |
|---|---|---|---|---|
| **skinbone**（本 skill） | 设计研究、案例检索、规则组合、流程编排、经验回填 | 用户需求、项目上下文、参考链接、现有设计系统 | Design Brief、选中卡片、组合理由、回填记录 | 不自行重新发明 UX 规范；不替代前端实现 |
| **frontend-design** | 视觉概念、艺术指导、布局表达、前端页面实现 | Design Brief、选中卡片、项目技术约束 | 视觉方案、可运行代码、视觉迭代 | 不覆盖用户明确要求和项目 Design Tokens |
| **ui-ux-pro-max** | UX/UI 规则查询、可访问性、配色 / 字体 / 组件 / 图表建议 | 页面类型、用户任务、设备、技术栈 | 针对性规则和检查项 | 不独立决定品牌风格；不整套套用检索结果 |

**运行源**：日常优先调用与 skinbone 同级的已安装独立 Skill（`<skills-root>/frontend-design/`、`<skills-root>/ui-ux-pro-max/`；`<skills-root>` 是 skinbone 所在技能目录的上一级，随宿主的技能目录而定）。调用不了或需离线时，回退到 `<skill-root>/vendor/` 快照，并在交付里写明「回退到 vendor 快照」。`python scripts/audit_refs.py --vendor-drift` 会自动探测已安装目录。快照的来源、版本、同步日期见 `vendor/versions.md`。

## 二、决策优先级（冲突时从上往下）

1. 用户当前明确要求与不可变的产品/业务约束（技术栈、必须保留的品牌、功能范围）。
2. 安全、隐私、可访问性和技术可行性底线。
3. 项目现有 Design System（`design-system/<slug>/MASTER.md`、tokens、组件规范、页面约定）。
4. 用户明确表达并已确认的长期审美偏好（`references/taste.md`）。
5. 当前页面的用户任务、信息层级和使用环境。
6. skinbone 已验证的设计卡片与组合配方。
7. frontend-design 的创意建议、ui-ux-pro-max 的检索建议。
8. AI 默认习惯。

检索结果是**建议**不是命令：规则不适用于当前场景时不用，但要在 Design Brief 或交付说明里写一句为什么不用。

**典型裁决**

- 用户要 Vue 项目，frontend-design 倾向单文件 HTML → 用户与技术约束赢，按 Vue 写。
- 卡片是深色科技落地页，项目 MASTER 是浅色品牌 → 项目 DS 赢，卡片只借骨（结构/节奏），不借皮。
- 卡片皮用了紫渐变，`taste.md` 写了不用紫渐变 → taste 赢，换皮层。
- ui-ux-pro-max 建议某种动效，但会违反 reduced-motion 底线 → 底线赢。

## 三、调用条件

| 阶段 | skinbone | frontend-design | ui-ux-pro-max | 行为上限 |
|---|---|---|---|---|
| `quick` 单组件 / 局部微调 | 需要时查 1 张卡或 1 条规则 | 需要视觉判断时用 | 默认不查 | 不写 Brief 文件、不生成 DS、不刷新画廊 |
| `standard` 单页 / 新模块 / 重构 | 必用（选 1–2 张卡，0 命中要明说） | 必用（方案或实现） | 按任务域定向查 2–4 条 | 5 行内联 Brief；不强制完整五阶段 |
| `deep` 整站 / 工作台 / 设计系统 | 必用（完整 Brief + 项目 DS） | 必用 | 必用（按域分查，不重复查无关规则） | 响应式与状态检查 |
| 学习/入库（不生成页面） | 只用 skinbone | 不用 | 仅补查静态规则时用 | 不改 index 以外的无关文件 |

## 四、ui-ux-pro-max 定向检索

先跑 `python <ui-ux-pro-max>/scripts/search.py --help` 确认当前版本真实支持的 domain（本快照支持：`style` `color` `chart` `landing` `product` `ux` `typography` `icons` `gsap` `react` `web` `google-fonts`，以及 `--stack react|nextjs|vue|svelte|astro|...`）。每次只发 2–4 条具体查询，别把全部 domain 搜一遍。

| 页面 / 任务 | 优先检索方向 |
|---|---|
| 官网 / 落地页 | `landing` `style` `color` `typography` `ux` |
| 工作台 / 管理后台 | `ux` `web` `style` `typography` `color` |
| 数据看板 | `chart` `ux` `color` `web` |
| 表单 / 登录 / 结账 | `ux` `web` `color`（当前版本没有独立 form / accessibility domain，用 `ux` + `web` 的规则） |
| 图标密集界面 | `icons` `web` `ux` |
| React / Vue 等项目 | 加 `--stack react` / `--stack vue`（仅用当前版本支持项） |

执行要求：

- 只采纳与当前用户任务相关的规则，把采纳项写进 Design Brief 的「采用的 UX 规则」；与任务冲突但重要的建议也记一句。
- 不把检索到的整套模板或配色直接覆盖 skinbone 的项目决策或 MASTER。
- 独立 skill 不可用时的回退命令（vendor 路径）：`python "<skill-root>/vendor/ui-ux-pro-max/scripts/search.py" "<词>" --domain ux|style|color|typography|chart|...`。

## 五、防止 vendor 与独立 Skill 版本分叉

- 独立 Skill 为运行源，vendor 为可选离线备份；不在两处分别维护规则。
- `vendor/versions.md` 记录每个快照的来源、版本/commit（拿不到写 unknown）、同步日期、文件数与树哈希、本地修改。**禁止无记录地修改上游规则**；确需修改必须写进 `versions.md`「本地修改」。
- 更新 vendor 后跑 `python scripts/audit_refs.py --vendor-drift` 检查与已安装副本是否一致，并把差异写进 `versions.md`。
- 不确定能否调用独立 Skill 时，明确说明回退到 vendor 快照，不假装调用了最新版本。
