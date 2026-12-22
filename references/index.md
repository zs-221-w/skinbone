# 设计方法库索引

本文件是每次套用/检索的入口。先读它，再按需打开单张卡片。卡片正文在 `patterns/`，不要在检索阶段一次全读。
卡片多起来以后（> 15 张）优先跑 `python scripts/query.py "<关键词>"` 做筛选，它同时读这里的表格、卡片 frontmatter 和 `drafts.md` 的轻卡，比通读全表更省也更准。

## 受控标签词表

新卡只能用下表里的标签。需要新词时，先在这里加一行（含含义），再用在卡片上——防止同义词泛滥导致检索失效。

**色调**：`dark` `light` `high-contrast` `muted` `warm` `cool` `monochrome` `vivid`

**气质**：`minimal` `bold` `editorial` `brutalist` `playful` `luxury` `tech` `organic` `retro` `swiss`

**结构**：`single-column` `split-screen` `bento` `grid` `timeline` `full-bleed` `sidebar` `card-stack`

**手段**：`typography-led` `image-led` `motion-led` `data-dense` `negative-space` `outline` `glass`

### 用途词表（不进 tags）

「用来做什么」单独成两个维度，写在 frontmatter 的 `scene` / `slot` 字段，并填进卡片清单的「用途」列。`tags` 只放上面的色调/气质/结构/手段。

**页面用途（scene）**：`landing`（产品/服务落地页） `website`（品牌官网、企业站） `app-ui`（产品内界面） `admin`（后台、控制台） `dashboard`（数据看板） `docs`（文档、帮助中心） `content`（博客、文章、资讯） `commerce`（电商、商品、结账） `portfolio`（作品集、个人站） `auth`（登录、注册、引导） `pricing`（定价、套餐页）

**模块用途（slot）**：`nav`（导航） `hero`（首屏） `features`（功能/卖点） `pricing`（价格表） `testimonial`（评价/案例） `cta`（行动号召） `footer`（页脚） `table`（表格/列表） `toolbar`（工具栏/筛选栏） `form`（表单） `upload`（上传区域/拖放区） `empty-state`（空态/错误态） `stats`（数字指标） `faq`（常见问题）

- `type: page` 的卡必填 `scene`，不填 `slot`；`type: section` 的卡两个都填（`scene` 写它通常用在什么页面，`slot` 写它是哪一块）。
- 需要新用途时，先加到上面两行词表里再用，别在卡片里自造。旧「场景」标签（`landing` `dashboard` …）已并入这里，不再写进 `tags`。

## 研究重点（收录优先级）

学习新网页时优先收集下列用途的卡；`landing` 已有深色技术感卡片覆盖，不再作为新增重点（见下方覆盖矩阵）。

| 类型 | 重点收录 | 对应字段 |
|---|---|---|
| app-ui | 专业工具软件工作台 | `scene: app-ui` |
| admin | 高质量管理后台 | `scene: admin` |
| dashboard | 数据密集型仪表盘 | `scene: dashboard` |
| docs | 技术文档网站 | `scene: docs` |
| commerce | 产品购买与结账页面 | `scene: commerce` |
| section | 表格、导航栏、工具栏、上传区域、空状态 | `type: section` + `slot: table / nav / toolbar / upload / empty-state` |

## 高频场景覆盖矩阵

先补不同场景，不再继续增加相似的深色科技落地页。每张新卡仍必须有迁移小样、适用/慎用场景和可追溯来源。

| 场景 | 需要的卡 | 当前状态 | 必须覆盖的要点 |
|---|---|---|---|
| admin + table | `scene: admin` + `slot: table` | 缺卡 | 筛选、批量操作、空态、加载、错误 |
| admin + form | `scene: admin` + `slot: form` | 缺卡 | 复杂表单、校验、危险操作 |
| dashboard + stats | `scene: dashboard` + `slot: stats` | 缺卡 | 指标层级、图表、异常状态 |
| app-ui + nav/toolbar | `scene: app-ui` + `slot: nav` / `toolbar` | 缺卡 | 专业工具工作台 |
| docs + nav | `scene: docs` + `slot: nav` | 缺卡 | 文档导航、搜索、代码示例 |
| commerce + pricing/form | `scene: commerce` + `slot: pricing` / `form` | 缺卡 | 购买与结账 |

## 卡片清单

深卡（完整卡）在这里；轻卡草稿在 [`drafts.md`](drafts.md)，不走这张表。`类型` 列：`page`=整页风格卡，`section`=局部模块卡。`用途` 列：整页卡写 `scene`；模块卡写 `scene / slot`（如 `landing` / `hero`）。`证据` 列：`full` / `partial` / `minimal`。

| ID | 一句话概括 | 类型 | 用途 | 标签 | 适合 | 慎用 | 置信度 | 证据 | 使用次数 |
|---|---|---|---|---|---|---|---|---|---|
| [linear-landing](patterns/linear-landing.md) | 用透明度阶梯建层级，把功能讲成四步流程，超大标题主导首屏 | page | `landing` | `dark` `tech` `minimal` `high-contrast` `typography-led` `negative-space` | 开发者工具/SaaS 落地页；已验证可迁移到人文题材 | 消费品牌、图片主导、信息密集后台 | stable | partial | 1 |
| [ponytail-dev](patterns/ponytail-dev.md) | 用代码字形拼成的超大数字当主角，左侧编号栏导航，一屏只证明一个指标 | page | `landing` | `dark` `tech` `minimal` `editorial` `typography-led` `grid` | 开发者工具/AI 产品的指标型落地页、数据年报 | 消费情绪品牌、图片主导、信息密集后台 | stable | partial | 2 |
| [pointer-tilt-card](patterns/pointer-tilt-card.md) | 作品卡片跟指针轻微 3D 倾斜，横向拖动逐帧旋转同一 3D 物体，相邻帧用 60px 软边遮罩交叉淡化 | section | `app-ui` / `features` | `motion-led` `image-led` `tech` `dark` `grid` | 3D 模型画廊、商品 360° 展示、作品卡片墙 | 没有多视角素材、信息密集列表、纯触屏无 hover、同屏大量卡片 | stable | partial | 1 |
| [ascii-dither-effect-layer](patterns/ascii-dither-effect-layer.md) | 把指定图片/视频就地重编码成 ASCII 字符画或 Bayer 点阵，七参数共享对象 + 三点垂直遮罩 + 实时面板 | section | `auth` / `hero` | `light` `tech` `image-led` `motion-led` `typography-led` `grid` | 登录页视觉区、作品集背景、图片/视频封面加质感 | 承载关键信息的图片、高频细节照片、性能敏感长列表、电商主图 | stable | partial | 1 |

统计：共 4 张卡（stable 4 / proven 0 / draft 0）

## 配方

记录验证过的卡组合。格式：`A 取骨 + B 取皮 → 用于什么 → 冲突时听谁的`。

| 配方 | 用途 | 冲突裁决 |
|---|---|---|
| _(暂无)_ | | |

## 已知坑

从「使用记录」里反复出现的问题沉淀而来。每条写清：现象、原因、规避方法。

- _(暂无)_
