<div align="center">

# skinbone（AI的skills）

**皮骨方法库 · 一个会自己长大的网页设计方法库**

把好看的网页拆成**皮**与**骨**，沉淀成可迁移、可检索、可混搭的方法卡，再套用到新页面上。

[![Python 3](https://img.shields.io/badge/Python-3.x-3776AB?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![Agent Skill](https://img.shields.io/badge/Agent-Skill-6f42c1?style=flat-square)](SKILL.md)
[![Offline Gallery](https://img.shields.io/badge/Gallery-offline-1f883d?style=flat-square&logo=html5&logoColor=white)](gallery.html)
[![GitHub stars](https://img.shields.io/github/stars/zs-221-w/skinbone?style=flat-square&logo=github&label=Stars&color=0969DA)](https://github.com/zs-221-w/skinbone/stargazers)
[![PRs Welcome](https://img.shields.io/badge/PRs-welcome-1f883d?style=flat-square)](CONTRIBUTING.md)
[![Issues](https://img.shields.io/github/issues/zs-221-w/skinbone?style=flat-square)](https://github.com/zs-221-w/skinbone/issues)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow?style=flat-square)](LICENSE)

**语言 / Language：** [简体中文](README.md) · [English](README.en.md)

</div>

> 希望各位可以逐渐完善此 skill：这是我一个想法——通过学习现在的其他网页，不断累积的前端设计库。

> **它不是收藏夹。** 收藏夹存链接和截图，skinbone 存的是「换个题材还能不能成立」的规则。

## 目录

- [亮点](#亮点)
- [工作流](#工作流)
- [快速开始](#快速开始)
- [怎么用](#怎么用)
- [三层分工](#三层分工)
- [卡片体系](#卡片体系)
- [常用命令](#常用命令)
- [项目结构](#项目结构)
- [当前状态与路线图](#当前状态与路线图)
- [参与贡献](#参与贡献)
- [已知限制](#已知限制)
- [许可证与第三方内容](#许可证与第三方内容)

## 亮点

- **皮骨分离**：把参考网页拆成**皮**（配色、字体、质感、动效）与**骨**（结构、导航、信息层级、交互），只留下能迁移的规则，不存原样代码或截图。
- **按用途和感觉找卡**：按 `scene` / `slot` 精确筛选，也可以直接描述感觉，例如「后台 表格 深色」「克制 排版」。
- **越用越准**：每次套用都回填结果、反馈与问题标签；生成后默认记为 `unrated`，只有用户确认或测试通过（带验证方式与证据）才算成功，`proven` 只统计已验证的真实项目成功。
- **可验证**：每张深卡都要过质量三关和迁移小样；置信度（`confidence`）与证据完整度（`evidence`）分开记录。
- **本地优先**：核心脚本只用 Python 标准库；单文件 [gallery.html](gallery.html) 离线可看，不依赖任何外部资源。
- **跨页面复用**：既能单卡取骨换皮，也能把选中的规则固化成项目级设计系统（`design-system/`）。

## 工作流

一次完整的页面工作 = **需求侦察 → 选卡 → UX 规则 → 方案实现 → 经验回填**。

```mermaid
flowchart LR
    A["发现参考网页"] --> B["采集与拆解"]
    B --> C{"质量三关 + 迁移小样"}
    C -->|通过| D["写入深卡 + 更新索引"]
    C -->|未通过| E["轻卡草稿 / 学习队列"]
    D --> F["按需检索与混搭"]
    F --> G["套用到新页面"]
    G --> H["回填使用记录"]
    H --> D
```

- **学习模式**：看到一个好看的网页，走「抓取 → 拆解 → 质量三关 → 迁移小样 → 写深卡 → 更新索引」。
- **应用模式**：要做页面时，先读口味档案与已知坑，再按用途/感觉或 `--id` 精确选 1–2 张卡；按任务分级控制流程（`quick` 直接改、`standard` 写 5 行内联 Brief、`deep` 才走完整五阶段与项目 DS），最后回填使用记录。
- **反馈闭环**：`feedback.py log` 记录使用（默认 `unrated`，成功需 `--verified-by user|test --evidence`），`review` 汇总，`reconcile` 对账，`promote` 在证据足够后升级置信度；卡片与 index 原子写入，失败不留不一致。

## 快速开始

**环境要求**：Python 3（核心脚本仅用标准库）；只在需要渲染动态页面或截图时，准备本机 Chrome / Edge 即可。

```bash
git clone https://github.com/zs-221-w/skinbone.git
cd skinbone

# 体检方法库（首次应看到 0 errors / 0 warnings）
python scripts/validate.py

# 重新生成单文件离线画廊，然后在浏览器打开 gallery.html
python scripts/gallery.py
```

## 怎么用

**作为 Agent Skill 使用**：把整个目录放进所用 Agent 的技能目录（例如 WorkBuddy 的 `~/.workbuddy/skills/skinbone/`，或 `~/.agents/skills/`、`~/.claude/skills/`）。脚本不假设固定安装路径：日常优先用与 skinbone 同级的 `frontend-design` / `ui-ux-pro-max`，找不到再回退内嵌的 `vendor/` 快照。装好后直接在对话里说：

| 你说 | 它会做 |
|---|---|
| 「学一下 https://ponytail.dev」 | 走学习模式：抓取 → 拆解 → 质量三关 → 迁移小样 → 写深卡 → 更新索引 |
| 「这个好看，先记一下」 | 10 秒写一张轻卡到 `references/drafts.md` |
| 「这几个链接先存着」 | 放进 `references/inbox.md` 队列 |
| 「按深色科技风做个落地页」 | 选卡（感觉词检索或 `--id` 点名）→ 读约束 → 按任务分级写 Brief（`standard` 5 行内联 / `deep` 完整）→ 生成代码 → 回填使用记录（生成后先 `unrated`，确认后再记成功） |
| 「库里有什么」「找后台表格的卡」 | 按用途/标签检索并展示 |
| 「整理一下库」「体检」 | 跑校验、清理草稿与队列 |

## 三层分工

| 层 | 负责什么 | 在哪 |
|---|---|---|
| 基底 | 通用配色、字体、UX、无障碍规则 | 内嵌的 [`vendor/ui-ux-pro-max/`](vendor/ui-ux-pro-max/) |
| 方法库 | 个人口味与可迁移方法 | [`references/`](references/) + [`scripts/`](scripts/) |
| 生成层 | 设计计划、反模板自检、生成与复盘 | [`references/application-guide.md`](references/application-guide.md)，校准思路来自 [`vendor/frontend-design/`](vendor/frontend-design/) |

## 卡片体系

### 轻卡与深卡

| 档位 | 位置 | 门槛 |
|---|---|---|
| 轻卡 | [`references/drafts.md`](references/drafts.md) 一行 | 来源 + 一句话观察 + 2–5 个受控标签 + 日期，10 秒写完 |
| 深卡 | `references/patterns/<id>.md` + `index.md` 一行 | 质量三关 + 迁移小样通过 |

- **轻卡永不直接套用**，只作灵感；正式选卡只从深卡里选。
- **升格**：写深卡 → 更新 `references/index.md` → 删 drafts 行 → 跑 `python scripts/validate.py`。
- **收录门槛**：≥2 条可迁移规则；至少一个适用场景和一个慎用场景；有迁移小样；来源与日期可追溯；与旧卡有明显差异，否则合并。整页卡与模块卡分开。

### 用途分类

深卡用两个受控字段回答「用在哪」，写在 frontmatter 并同步到 `references/index.md` 的「用途」列：

- **`scene`（页面用途）**：`landing` `website` `app-ui` `admin` `dashboard` `docs` `content` `commerce` `portfolio` `auth` `pricing`
- **`slot`（模块用途，仅 `type: section`）**：`nav` `hero` `features` `pricing` `testimonial` `cta` `footer` `table` `toolbar` `form` `upload` `empty-state` `stats` `faq`
- **`tags`** 只放色调、气质、结构、手段，不塞用途词。

### 两套置信度

- **`confidence`**：规则可迁移度，`draft` → `stable` → `proven`。
- **`evidence`**：证据完整度，`full` / `partial` / `minimal`。

两者独立：一张 `stable` 卡也可能只是 `partial` 证据。`evidence` 不完整时只借规则，不照搬精确色值、字体、间距或动效参数。V2 可选元数据（受众、设备、技术栈、交互、响应式、无障碍、迁移成本、局限）见 [`references/card-template.md`](references/card-template.md)。

## 常用命令

在仓库根目录执行。Windows 下若 `python` 不可用，可改用 `py -3` 或 `python3`。

### 检索与设计系统

```bash
# 精确选卡：--id 精确匹配 frontmatter id，不走关键词评分；找不到返回非零并列出相近 ID
python scripts/query.py --id linear-landing --json

# 按感觉检索（命中理由可解释，不代表用户点名了某张卡）
python scripts/query.py "深色 克制 技术感"
python scripts/query.py "落地页 深色" --scene landing
python scripts/query.py --scene admin --slot table
python scripts/query.py --list

# 设计旋钮：只对已命中的卡片再排序
python scripts/query.py "深色 科技" --variance 3 --motion 2 --density 4

# 机器可读输出：--id、关键词查询、用途/标签筛选和 --list 都支持 --json
python scripts/query.py --id ponytail-dev --json
python scripts/query.py --scene landing --json

# 导出设计令牌 / 写入项目设计系统脚手架（已有文件默认拒绝覆盖，确认覆盖加 --force）
python scripts/query.py --id linear-landing --tokens css
python scripts/query.py --id linear-landing --tokens dtcg
python scripts/query.py --id linear-landing --tokens css --out tokens.css
python scripts/query.py --id linear-landing --persist <项目根目录> -p "项目名" --page home
```

`--persist` 生成的是设计系统**脚手架**（`MASTER.md`、`tokens`、`pages/<page>.md`），`COMPONENTS.md`、`UX-RULES.md` 与 Design Brief 仍需人工补齐，脚本会明确提示还缺什么。`--id` 与关键词同时出现时 `--id` 优先；归档卡片会明确标注且默认不参与导出（确需导出加 `--include-archived`）。

### 学习与体检

```bash
# 抓取网页（SPA 用 --render，并顺便截图）
python scripts/fetch_page.py <url> --out report.json
python scripts/fetch_page.py <url> --render --screenshots shots/ --out report.json

# 方法库体检、同步 README 统计块、刷新画廊
python scripts/validate.py
python scripts/sync_readme.py
python scripts/gallery.py

# 项目设计系统体检（MASTER / tokens / 页面继承 / 卡片引用）
python scripts/validate_project.py <项目根目录>

# 引用完整性审计（文件引用、markdown 链接、脚本语法、画廊新鲜度、评测用例）
python scripts/audit_refs.py
python scripts/audit_refs.py --vendor-drift   # 自动探测已安装 Skill，对比 vendor 快照漂移

# 核心脚本只读回归测试（测试临时目录会自动清理）
python -m unittest discover -s tests -v
```

### 反馈闭环

```bash
# 刚生成页面：默认 unrated，只记用过，不计入成功/proven
python scripts/feedback.py log ponytail-dev --project "项目名" --purpose "落地页首屏" --taken "取骨：一屏一个数字；皮换成暖色纸感" --feedback "具体现象" --issue "问题标签"

# 用户明确确认或测试通过后，才记成功（必须带验证方式与证据）
python scripts/feedback.py log ponytail-dev --project "项目名" --purpose "落地页首屏" --taken "取骨：一屏一个数字" --result success --verified-by user --evidence "用户确认已采用" --feedback "具体现象"
python scripts/feedback.py log ponytail-dev --project "项目名" --purpose "落地页首屏" --taken "取骨：一屏一个数字" --result success --verified-by test --evidence "测试链接/验收记录" --feedback "具体现象"

# 汇总、对账、在证据足够后升级（proven 只统计已验证的真实项目成功）
python scripts/feedback.py review
python scripts/feedback.py reconcile
python scripts/feedback.py promote <card-id> --to proven
```

更多能力（项目级设计系统、多页面 `--persist`、V2 元数据与维护规则）见 [`SKILL.md`](SKILL.md)。

## 项目结构

```text
skinbone/
├── SKILL.md                    # 技能入口与五阶段工作流
├── README.md                   # 本文件（简体中文）
├── README.en.md                # English README
├── CONTRIBUTING.md             # 双语贡献指南
├── CODE_OF_CONDUCT.md          # 双语社区行为准则
├── LICENSE                     # MIT License
├── gallery.html                # 生成的单文件离线画廊（改库后重跑 gallery.py）
├── .github/                    # Issue / PR 模板
├── evals/evals.json            # 场景评测用例
├── references/
│   ├── index.md                # 词表 + 深卡索引 + 配方 + 已知坑
│   ├── drafts.md               # 轻卡草稿
│   ├── inbox.md                # 学习队列
│   ├── taste.md                # 口味档案与雷区
│   ├── anti-patterns.md        # 反例库
│   ├── style-library.md        # 风格/组件库灵感索引
│   ├── skill-roles.md          # 三 Skills 职责、冲突优先级与 vendor 策略
│   ├── card-template.md        # 深卡/轻卡模板
│   ├── extraction-guide.md     # 学习拆解框架
│   ├── application-guide.md    # 应用与混搭规则
│   └── patterns/               # 深卡
├── templates/                  # Design Brief、项目 MASTER、页面覆盖模板
├── scripts/
│   ├── fetch_page.py           # 抓取 + 可选无头渲染/截图（含 SSRF 防护与响应上限）
│   ├── query.py                # 检索、用途筛选、tokens、设计系统持久化
│   ├── validate.py             # 方法库体检
│   ├── validate_project.py     # 项目设计系统体检
│   ├── audit_refs.py           # 引用与 vendor 漂移审计
│   ├── feedback.py             # 使用记录 log / review / reconcile / promote
│   ├── sync_readme.py          # 同步 README 统计块
│   └── gallery.py              # 生成画廊
├── tests/
│   └── test_skinbone.py        # 核心脚本回归测试（unittest）
└── vendor/
    ├── ui-ux-pro-max/          # 内嵌的基底技能与本地数据
    └── frontend-design/        # 内嵌的审美指南原文
```

## 当前状态与路线图

<!-- stats:start -->
| 维度 | 现状 |
|---|---|
| 深卡 | 4 张（stable 4 / proven 0 / draft 0）：`ascii-dither-effect-layer`、`linear-landing`、`pointer-tilt-card`、`ponytail-dev` |
| 轻卡 / 待学队列 / 配方 / 已知坑 | 0 / 0 / 0 / 0 |
| 体检 | `validate.py` 0 错误 0 警告；`audit_refs.py` 通过 |
| 配套 | 反馈学习闭环、项目级设计系统模板与体检、单文件离线画廊、核心脚本回归测试 |
| 迁移小样与参考截图 | 保存在 `../web-design-library-workspace/`，不在本仓库 |
<!-- stats:end -->

**接下来优先收录**（详见 [`references/index.md`](references/index.md) 的「研究重点」）：

- `app-ui`：专业工具软件工作台
- `admin`：高质量管理后台
- `dashboard`：数据密集型仪表盘
- `docs`：技术文档网站
- `commerce`：产品购买与结账页面
- `section`：`table` / `nav` / `toolbar` / `upload` / `empty-state` 模块

> `landing` 已有覆盖，暂不作为新增重点；库还小，欢迎投喂真实网页。高频场景缺口见 [`references/index.md`](references/index.md) 的「高频场景覆盖矩阵」。

## 参与贡献

欢迎所有人一起补全方法库、改进脚本、翻译文档或分享真实项目的使用经验。完整指引见 [`CONTRIBUTING.md`](CONTRIBUTING.md)，参与前请阅读 [`CODE_OF_CONDUCT.md`](CODE_OF_CONDUCT.md)。

| 想做的事 | 入口 |
|---|---|
| 发现好看的网页、暂时没时间拆解 | [投喂网页 Issue](https://github.com/zs-221-w/skinbone/issues/new?template=feed-a-site.yml) |
| 想新增一张深卡 | [新增方法卡 Issue](https://github.com/zs-221-w/skinbone/issues/new?template=new-card.yml) |
| 脚本报错或文档有问题 | [Bug 反馈 Issue](https://github.com/zs-221-w/skinbone/issues/new?template=bug-report.yml) |
| 提交卡片、代码或文档 | Fork → 建分支 → PR（见 [`CONTRIBUTING.md`](CONTRIBUTING.md)） |

快速步骤：

1. Fork 本仓库，新建分支，例如 `feat/add-dashboard-card`。
2. 新增或修改卡片前，先读 [`SKILL.md`](SKILL.md) 和 [`references/card-template.md`](references/card-template.md)，遵守受控词表、质量三关和迁移小样。
3. 按需运行 `feedback.py log` 回填使用记录；长期偏好才写入 `references/taste.md`，一次反馈不改全局口味。
4. 不要随意改 `vendor/` 快照；要升级须按 [`vendor/versions.md`](vendor/versions.md) 同步版本、文件数与树哈希。
5. 提交前运行校验，并在 PR 里说明取了哪张卡、为什么、哪些不采用：

```bash
python scripts/validate.py
python scripts/audit_refs.py
python scripts/gallery.py
python -m unittest discover -s tests -v
```

提交信息建议沿用 `feat:` / `fix:` / `docs:` / `refactor:` 前缀（参考 `git log`）。如果只是发现了一张好看的网页、还没有时间拆解，开个 Issue 丢进队列也算实实在在的贡献。

## 已知限制

- 库还小，检索经常 0 命中；这不是 bug，需要继续投喂真实网页。
- `fetch_page.py` 的截图是视口尺寸，不是整页拼接；长页面底部要补截。
- 超大字阶与复杂动效编排尚未逐帧核对，相关卡片的 `evidence` 标为 `partial`。
- `anti-patterns.md` 目前是给模型的自律清单，还没有程序化审计。

## 许可证与第三方内容

本仓库采用 [MIT License](LICENSE)，欢迎使用、修改、再分发与商用（保留版权与许可声明即可）。

- `vendor/frontend-design/` 随附 [Apache License 2.0](vendor/frontend-design/LICENSE.txt)。
- `vendor/ui-ux-pro-max/` 及其他第三方内容的版本、来源、同步日期与树哈希记录在 [`vendor/versions.md`](vendor/versions.md)，各自遵循原始项目的许可。

---

<div align="center">

**皮骨分离：皮是视觉层，骨是结构层。套用时默认取骨换皮，也可以借骨不抄皮。**

如果 skinbone 帮你少走了一点设计弯路，欢迎点个 Star、投喂一个你觉得好看的网页，或者开个 PR 一起把它做大。

</div>
