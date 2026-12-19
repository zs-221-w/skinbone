# 项目设计系统 MASTER（模板）

多页面项目共用一份，放在 `<项目根>/design-system/<slug>/MASTER.md`。`query.py --persist` 会生成初稿；按下面结构补齐。单页任务可只用 Design Brief，不必建整棵目录。

```text
design-system/<project-slug>/
├── MASTER.md            # 本文件：全局唯一真源
├── tokens.css           # 设计 token（:root 变量）
├── tokens.json          # DTCG（可选，卡片有 tokens 时由脚本导出）
├── COMPONENTS.md        # 组件约定（按钮/输入/表格/弹窗…）
├── UX-RULES.md          # 本项目 UX 规则（表单、导航、状态、无障碍、动效）
└── pages/<page>.md      # 页面级覆盖（继承 MASTER；只写不同点）
```

## 模板正文

```md
# <项目名> · 设计系统（MASTER）

> 生成/更新日期：YYYY-MM-DD · 维护者：
> 页面覆盖文件只写与 MASTER 不同的决定，其余继承本文件。

## 1. 产品与用户
- 产品定位：
- 目标用户：
- 核心任务：
- 主要设备（desktop / tablet / mobile）：

## 2. 技术与约束
- 技术栈 / 框架：
- 路由结构：
- 组件库 / 样式方案：
- 现有代码约束（不能动的部分）：

## 3. 设计 Token
- 品牌色 / 语义色（见 tokens.css）：
- 字体与角色（标题 / 正文 / 数据 / 等宽）：
- 间距尺度：
- 圆角 / 阴影 / 边框 / 层级（z-index）：
- Token 只写本项目已确定的值；未定写「待定」，不要抄卡片示例值。

## 4. 布局与导航
- 页面骨架 / 栅格：
- 导航形态与规则（桌面 / 移动）：
- 响应式断点与各断点行为：

## 5. 组件规范
详见 COMPONENTS.md。此处只写全局原则：
- 按钮层级：
- 表单 / 表格 / 弹窗：
- 图标风格：

## 6. 状态与反馈
- loading / empty / error / disabled / success 的统一写法：
- 空态与错误文案规则：

## 7. 动效
- 允许的动效与时长：
- prefers-reduced-motion 策略：
- 全页唯一动效高潮在哪里：

## 8. 无障碍基线
- 对比度、焦点样式、语义、alt、aria-label、触控目标：

## 9. 选定的 skinbone 卡片与来源
| 卡片 ID | 类型 | 置信度 | 证据 | 取了什么（骨 / 皮 / 规则） | 卡片路径 |
|---|---|---|---|---|---|

- 旋钮（variance / motion / density）：
- 明确不采用的套路（对照 anti-patterns.md）：

## 10. 页面清单
| 页面 | 路由 | 覆盖文件 | 状态（草稿 / 已实现） |
|---|---|---|---|
```

## 规则

- MASTER 只记项目级决定；单页差异写在 `pages/<page>.md`，不要回头污染 MASTER。
- `design-system/` 存在时，任何页面生成前先读 MASTER 与对应 page spec；冲突时项目 DS 优先于 skinbone 卡片默认（见 `references/skill-roles.md`）。
- token 名称写进 `tokens.css` 后，组件与页面通过 `var(--token)` 引用，不散落硬编码色值。
- 检查完整性：`python scripts/validate_project.py <项目根目录>`。
