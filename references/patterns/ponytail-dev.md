---
id: ponytail-dev
name: Ponytail 5 的终端式数字叙事落地页
type: page
scene: landing
source: https://ponytail.dev
source_type: url
captured: 2026-12-19
tags: [dark, tech, minimal, editorial, typography-led, grid]
skin: [近黑底, 暖白文字, 全息渐变高光, 等宽字体, 代码字形拼成的大数字]
bone: [左侧章节编号栏, 一屏一个量化主张, 数字配证据行, 结尾两行安装]
confidence: stable
evidence: partial
use_count: 2
last_verified: 2026-12-19
status: active
---

## 一句话概括

用代码字形拼成的超大数字当每屏主角，左侧只留编号和短标签导航，一个章节只证明一个指标。

## 皮（视觉层）

- **配色**：近黑底 `--bg: #070606`，暖白文字 `--ink: #efe9dd`；次级文字用 `#cfc8ba` / `#9a9284` / `#6a6358` 四级退晕；描边 `rgba(239,233,221,.1)`。强调色是一段全息渐变 `--holo: linear-gradient(120deg,#7fe3f5,#b49cff,#ff9fd8)`，只出现在大数字和少数关键词上，界面其余部分保持无彩。
- **字体**：正文走系统无衬线栈（`system-ui, -apple-system, Segoe UI, Roboto, Helvetica Neue`），代码和大数字走 `JetBrains Mono`（`@font-face` 抓到字重范围 100–800）。`font-family: var(--mono)` 在渲染后的 CSS 里出现 24 次，说明等宽字体是主角，不是点缀。
- **质感**：终端感来自密集字符、细到几乎看不见的网格与描边，不靠卡片阴影或拟物。大数字由代码字形拼出，形式本身就是论据。
- **动效**：抓到 13 条 transition、2 条 animation、keyframes `blink`，时长 2s / 45s / 15s / 3s / 4s / 25s，缓动 `steps(1)` 与 `cubic-bezier(.2,.8,.2,1)`。首屏有 `❚❚ Pause motion` 与 `↻ replay`，CSS 写了 `prefers-reduced-motion: reduce`——动效是可选的，不是强迫观看。
- **留白与密度**：章节之间留大片暗场；正文紧凑，数字极疏。桌面 1440×2400 截图可见每屏几乎只有一个主张。

## 骨（结构层）

- **导航**：顶部极细一行，左侧小写 logo `ponytail`，右侧 `How it works / Review / Band / Benchmark / Install / More / Stories / soon / GitHub`，不抢首屏。
- **章节节奏**：9 个 section，左侧固定窄栏放 `01 BENCHMARK`、`02 TESTS`、`03 BEFORE / AFTER`、`06 TASK TO PR` 等编号+标签；右侧只讲一件事。顺序是「总论 → benchmark → 测试 → 前后对比 → 浏览器取依赖 → 逐级停止 → review → task to PR → 安装」。
- **信息层级**：每个章节的超大数字是绝对主角（53%、98%、10、100%），标题用两句对仗短句（「Half the code. And yet better.」），正文退成灰色小字。
- **网格与响应式**：桌面是「左编号栏 + 右内容」两列；断点 `(max-width:760px)` 出现 4 次，`(max-width:900px)` 3 次，`(max-width:640px)` 2 次，移动端改为单列、编号栏上移。
- **交互套路**：`Pause motion` 切换动效、`replay` 重播、`copy` 复制安装命令；证据行可扫描但不展开，结论先行。

## 核心方法（可迁移规则）

1. **一屏只证明一个数字**：把最想让人记住的指标做成超大字阶主角，并用内容自身的材料构成它（这里是代码字形，换题材就用书脊、票数、足迹）。标题只解释数字，不另起炉灶。
2. **左侧编号栏替代彩色导航**：每个章节用一个两位编号 + 一个短标签定位，靠顺序和字阶建立层级；不要靠色块、胶囊标签或进度条抢注意力。
3. **数字旁边必须放证据**：指标不能只报结论。用「左侧小数字 / 右侧代码或对照值」的并排行，文字压到可读的最低对比度，让人想看时能看到、扫过时不被打扰。
4. **中性色系 + 一处高光**：全页只用一个近黑/暖白体系，把渐变高光留给超大数字与关键词。换到暖色题材时保留「只高亮一处」的结构，颜色可整套换掉。
5. **动效可关**：提供暂停/重播入口，并在 CSS 里响应 `prefers-reduced-motion`。动效服务于理解，不设置成默认值不可改。

## 适用场景

开发者工具、AI 编程助手、技术产品的营销/宣传页，尤其适合需要把性能、成本、正确率等量化指标讲清楚的场景。也适合「用数据说话」的年度报告。

## 慎用场景

- 消费品牌、情绪驱动的生活方式页面——冷硬终端感会显疏离。
- 图片/视频主导的作品集、摄影、电商——本模式把图像压到次要位置。
- 信息密集的后台或文档——超大数字和章节式叙事会妨碍高密度操作。
- 严肃金融、医疗、法律语境里，全息渐变会显得轻浮，应改成单一稳定强调色。

## 证据

- 来源：https://ponytail.dev，抓取 2026-12-19，渲染后 DOM 53,090 字节（`render.used=true`，`msedge.exe`，无 warnings）。
- 实测 CSS 变量 9 个（含 `--bg`、`--ink`、`--holo`、`--sans`、`--mono`）；颜色统计含 `#0a0909`、`#3b352d`、`#b49cff`、`#d6a8ee` 等。
- 字体：`@font-face` 抓到 JetBrains Mono（字重 100–800）；`font_stacks` 显示 `var(--mono)` 出现 24 次、`var(--sans)` 1 次。字号采样 15px / 14px / 12px / 2.5rem / 2rem 等；圆角 999px、18px、4px、8px；断点 760 / 900 / 640 / 700 / 800 / 560px。
- 动效：13 条 transition、2 条 animation、keyframes `blink`，时长 2s/45s/15s 等，响应 `prefers-reduced-motion: reduce`。
- 截图：`web-design-library-workspace/iteration-2/reference-screenshots/ponytail-dev-desktop.png`（1440×2400）与 `ponytail-dev-mobile.png`（390×1600），另补拍 1440×5600 长图核对下半部分。
- **局限**：超大数字的实际字阶由 `clamp()` / `vw` 生成，未逐值核对；动效编排（45s 等长时长具体作用于哪些元素）未逐帧验证；渲染 DOM 的标题带装饰字符，正文提取有噪声。故 `evidence: partial`。

## 设计 tokens

只收录 2026-12-19 实测的 CSS 变量与字体栈；未核对的字阶、间距、动效时长不写进来。

```css
:root {
  --bg: #070606;
  --ink: #efe9dd;
  --soft: #cfc8ba;
  --muted: #9a9284;
  --faint: #6a6358;
  --line: rgba(239,233,221,.1);
  --holo: linear-gradient(120deg,#7fe3f5 0%,#b49cff 50%,#ff9fd8 100%);
  --sans: system-ui,-apple-system,"Segoe UI",Roboto,"Helvetica Neue",sans-serif;
  --mono: "JetBrains Mono",ui-monospace,"SF Mono",Menlo,Consolas,monospace;
}
```

## 迁移小样

- 换的题材：社区旧书店 2025 年报（与 AI 编程工具毫不相干）。产物：`web-design-library-workspace/iteration-2/migration-test/coffee-report.html`。
- 规则 1（一屏一个数字）：**成立**。改成 73% / 120 / 4 三个指标，数字仍是章节主角，背景纹理换成书脊线条。
- 规则 2（左侧编号栏）：**成立**。保留 01/02/03 与短标签，移动端上移为单列。
- 规则 3（数字配证据）：**成立**。右侧代码换成迷你进度条与对照值，仍可扫读。
- 规则 4（一处高光）：**成立**。全息渐变换成陶土色单一强调色，但「只高亮一处」的结构没变——说明颜色属于皮，可换。
- 规则 5（动效可关）：**成立**。加了「暂停动效」按钮并响应 `prefers-reduced-motion`。
- 失效了什么：原站的「代码字形」是皮层表达，换题材后必须替换成该题材自身的材料（书脊），否则只是装饰。
- 结论：**通过**。5 条规则全部自然成立，confidence 从 `draft` 升为 `stable`。

## 使用记录

| 日期 | 项目 | 用途 | 取了什么（骨/皮/规则） | 结果 | 验证方式 | 证据 | 反馈 |
|---|---|---|---|---|---|---|---|
| 2026-12-19 | 迁移小样 | 迁移小样：社区旧书店年报 | 取全部 5 条方法规则；皮层换成暖色纸感与书脊纹理 | 小样 | - | - | 5 条规则成立；代码字形属于皮，换题材后需替换 |
| 2026-12-19 | 旅行者号深空遥测档案页 | 深空遥测档案页 | 取全部 5 条骨层规则；借 linear-landing 首屏只做一件事；皮层把全息渐变换成冷蓝极光、只落在数字内部 | 未评 | - | - | 5 条规则自然成立；粉紫全息渐变照搬会撞雷区，收窄为冷色后更像遥测读数；编号栏做了真实高亮反馈（旧记录未验证，按新规则记为未评，不计入 proven） |
