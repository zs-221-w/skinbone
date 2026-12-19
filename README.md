# skinbone（AI的skills）

> 希望各位可以逐渐完善此skill，这个是我一个想法，通过学习现在的其他网页进行不断累计学习的前端设计库

会自己长大的网页设计方法库：把好看的网页拆成**皮**（配色、字体、动效）与**骨**（结构、导航、交互），沉淀成可迁移、可检索、可混搭的方法卡，再套用到新页面上。

它不是收藏夹——收藏夹存链接和截图，这里存的是「换个题材还能不能成立」的规则。

## 它解决什么

- 看到一个好看的网页，能把它拆成可复用的方法，而不是只记一句「很高级」。
- 下次做页面时，能按**用途**（落地页、后台、文档、首屏、价格表……）和**感觉**（深色、克制、科技感……）找到合适的方法。
- 用得越多，库越准：使用记录、口味档案、反例库都会反过来约束下一次生成。

## 三层分工

| 层 | 负责什么 | 在哪 |
|---|---|---|
| 基底 | 通用配色、字体、UX、无障碍法规 | 内嵌的 `vendor/ui-ux-pro-max/` |
| 方法库 | 个人口味与可迁移方法 | `references/` + `scripts/` |
| 生成层 | 设计计划、反模板自检、生成与复盘 | `references/application-guide.md`，校准思路来自 `vendor/frontend-design/` |

## 怎么用（直接对话）

安装后在 WorkBuddy 里说这些话即可触发：

| 你说 | 它会做 |
|---|---|
| 「学一下 https://ponytail.dev」 | 走学习模式：抓取 → 拆解 → 质量三关 → 迁移小样 → 写深卡 → 更新索引 |
| 「这个好看，先记一下」 | 10 秒写一张轻卡到 `references/drafts.md` |
| 「这几个链接先存着」 | 放进 `references/inbox.md` 队列 |
| 「按深色科技风做个落地页」 | 选卡 → 读约束 → 生成代码 → 回填使用记录 |
| 「库里有什么」「找后台表格的卡」 | 按用途/标签检索并展示 |
| 「整理一下库」「体检」 | 跑校验、清理草稿与队列 |

## 常用命令

在技能根目录（`<skill-root>`，安装时为 `~/.workbuddy/skills/skinbone`）执行：

```bash
# 检索
python scripts/query.py "深色 克制 技术感"
python scripts/query.py "落地页 深色" --scene landing
python scripts/query.py --scene admin --slot table
python scripts/query.py --list

# 设计旋钮（只对已命中卡片再排序）
python scripts/query.py "深色 科技" --variance 3 --motion 2 --density 4

# 导出设计令牌 / 写进项目设计系统
python scripts/query.py "深色 科技" --tokens css
python scripts/query.py "深色 科技" --tokens dtcg
python scripts/query.py "深色 科技" --persist <项目根目录> -p "项目名" --page home

# 抓取网页（SPA 用 --render，顺便截图）
python scripts/fetch_page.py <url> --out report.json
python scripts/fetch_page.py <url> --render --screenshots shots/ --out report.json

# 体检与画廊
python scripts/validate.py
python scripts/gallery.py

# 反馈闭环：记录使用、汇总、对账、升级
python scripts/feedback.py log ponytail-dev --project "项目名" --purpose "落地页首屏" \
  --taken "取骨：一屏一个数字；皮换成暖色纸感" --result success --feedback "具体现象" --issue "问题标签"
python scripts/feedback.py review
python scripts/feedback.py reconcile
python scripts/feedback.py promote <card-id> --to proven

# 项目设计系统体检（检查 MASTER / tokens / 页面继承 / 卡片引用）
python scripts/validate_project.py <项目根目录>

# 引用完整性审计（文件引用、markdown 链接、脚本语法、画廊新鲜度、评测用例）
python scripts/audit_refs.py
python scripts/audit_refs.py --vendor-drift   # 额外对比 vendor 快照与已安装 Skill 的漂移
```

## 卡片体系

| 档位 | 位置 | 门槛 |
|---|---|---|
| 轻卡 | `references/drafts.md` 一行 | 来源 + 一句话观察 + 标签 + 日期，10 秒写完 |
| 深卡 | `references/patterns/<id>.md` + `index.md` 一行 | 质量三关 + 迁移小样通过 |

### 用途分类

深卡用两个受控字段回答「用在哪」，写在 frontmatter 并同步到 `index.md` 的「用途」列：

- `scene`（页面用途）：`landing` `website` `app-ui` `admin` `dashboard` `docs` `content` `commerce` `portfolio` `auth` `pricing`
- `slot`（模块用途，仅 `type: section`）：`nav` `hero` `features` `pricing` `testimonial` `cta` `footer` `table` `toolbar` `form` `upload` `empty-state` `stats` `faq`

`tags` 只放色调、气质、结构、手段，不再塞用途词。

当前收录重点（详见 `references/index.md`「研究重点」）：`app-ui` 专业工具工作台、`admin` 管理后台、`dashboard` 数据仪表盘、`docs` 技术文档站、`commerce` 购买与结账，以及 `table` `nav` `toolbar` `upload` `empty-state` 五类 section 模块；`landing` 已有 2 张，不再作新增重点。

### 两套置信度

- `confidence`：规则可迁移度（`draft` → `stable` → `proven`）。
- `evidence`：证据完整度（`full` / `partial` / `minimal`）。两者独立，不能混为一谈。

## 目录结构

```text
skinbone/
├── SKILL.md                    # 技能入口与流程
├── README.md                   # 本文件
├── gallery.html                # 生成的单文件画廊（改库后重跑 gallery.py）
├── evals/evals.json            # 12 条场景评测用例
├── references/
│   ├── index.md                # 词表 + 深卡索引 + 配方 + 已知坑（检索入口）
│   ├── drafts.md               # 轻卡草稿
│   ├── inbox.md                # 学习队列
│   ├── taste.md                # 口味档案与雷区
│   ├── anti-patterns.md        # 反例库
│   ├── style-library.md        # 风格/组件库灵感索引（挑皮层方向）
│   ├── skill-roles.md          # 三 Skills 职责、冲突优先级与 vendor 策略
│   ├── card-template.md        # 深卡/轻卡模板（含 V2 可选字段）
│   ├── extraction-guide.md     # 学习拆解框架
│   ├── application-guide.md    # 套用混搭规则
│   └── patterns/               # 深卡
├── templates/
│   ├── design-brief.md         # 单页设计简报模板
│   ├── project-master.md       # 项目 MASTER 模板
│   └── page-spec.md            # 页面覆盖（pages/<page>.md）模板
├── scripts/
│   ├── fetch_page.py           # 抓取 + 可选无头渲染/截图（含 SSRF 防护与响应上限）
│   ├── query.py                # 检索、用途筛选、tokens、设计系统持久化
│   ├── validate.py             # 库体检（索引/卡片/词表/vendor 快照）
│   ├── validate_project.py     # 项目设计系统体检（design-system/）
│   ├── audit_refs.py           # 引用/脚本/画廊/评测/ vendor 漂移审计
│   ├── feedback.py             # 使用记录 log / 汇总 review / 对账 reconcile / 升级 promote
│   └── gallery.py              # 生成画廊
└── vendor/
    ├── ui-ux-pro-max/          # 内嵌的基底技能与本地数据
    └── frontend-design/        # 内嵌的审美指南原文
```

## 当前状态

- 深卡 2 张：`linear-landing`（透明度阶梯 + 四步流程）、`ponytail-dev`（代码字形数字 + 章节式证据）
- 轻卡 0、队列 0、配方 0、已知坑 0
- `validate.py`：0 错误 0 警告
- 项目级设计系统：`templates/project-master.md` + `scripts/validate_project.py` 检查 MASTER、tokens、页面继承与卡片引用；`scripts/audit_refs.py` 审计文件引用、脚本语法、画廊新鲜度与 vendor 漂移
- 迁移小样与参考截图保存在 `../web-design-library-workspace/`（不在本仓库内）

## 已知限制

- 库还小，检索经常 0 命中；这不是 bug，需要继续投喂真实网页。
- `fetch_page.py` 的截图是视口尺寸，不是整页拼接；长页面底部要补截。
- 超大字阶与复杂动效编排尚未逐帧核对，相关卡片的 `evidence` 标为 `partial`。
- `anti-patterns.md` 目前是给模型的自律清单，还没有程序化审计。

## 命名

`skinbone` 取自核心心智模型「皮骨分离」：皮是视觉层，骨是结构层。套用时默认取骨换皮，也可以借骨不抄皮。
