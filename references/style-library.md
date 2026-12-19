# 风格与组件库灵感索引

记录从几个公开模板/组件库里学到的经验。用途是**挑皮层风格和组织方式**，不是复制它们的页面。挑中某一种风格后，仍要用方法库里的骨层规则重新排版，别照搬模板。

来源：
- [beautiful_web_template](https://github.com/luoqianshi/beautiful_web_template) — HTML 落地页风格合集
- [elegant-website](https://github.com/jinhui257/elegant-website) — Next.js 单站模板
- [Magic UI](https://github.com/magicuidesign/magicui) / [文档](https://magicui.design/docs)
- [Aceternity UI](https://ui.aceternity.com/) — 注意：`github.com/aceternity/ui` 已 404，官网是 `ui.aceternity.com`
- [Motion Primitives](https://github.com/ibelick/motion-primitives) / [文档](https://motion-primitives.com/docs)

## 一、从模板库学到的：风格要能被“一句话定义”

`beautiful_web_template` 的画廊每条风格都是 **3 张截图 + 一句风格定义**。这比收藏一堆链接有用得多：一句话写清「它凭什么成立」，以后才能选得准。下面是从 README 里摘出的风格名与皮层关键词，按原文归纳。

| 风格 | 皮层关键词 |
|---|---|
| Academia | 学院派、老图书馆、暖纸、传统衬线、金/绯红点缀 |
| Anime Ink Scarlet | 墨黑/米纸双底、猩红单强调、展示体 + 等宽标签、glitch/扫描线动效 |
| Art Deco | 1920 年代、几何精准、金属金、建筑式对称 |
| Aurora Mesh | 流动网格渐变、极光、鲜明色彩过渡、现代初创感 |
| Bauhaus | 圆/方/三角、三原色、硬黑边、硬阴影、构成主义不对称 |
| Bold Typography | 巨型排版主导、超大标题、极致对比、海报式留白 |
| Botanical | 有机形态、大圆角、纸张颗粒、柔和大地色、精致衬线 |
| Brutalist Pixel | 像素化、硬边、原始感、复古数字美学 |
| Claymorphism | 超写实 3D 黏土、多层阴影、糖果色、有机漂浮 |
| Coze Serif Cream | 暖纸奶油分节、宋体负字距大标题、七色徽章头像、黑胶囊按钮 |
| Cyberpunk | 黑底高对比霓虹、故障动画、等宽终端字体 |
| Cursor Light Warmth | 三层暖纸白、暖墨黑胶囊、油画策展舞台、4px 圆角产品窗、朱砂橙单点强调 |
| SaaS | 电光蓝渐变、双字体搭配、动画首屏、反差色区块、微交互 |
| Sketch | 摇摆边框、手写体、纸张质感、马克笔/铅笔的不完美 |
| Swiss Minimalist | 客观无衬线、数学网格、黑白红、非对称、精准可读 |
| Terminal | 原始命令行、高对比、等宽精准、闪烁光标 |
| Trae Matrix Mint | 薄荷灰白、森林绿单点强调、绿野跑道弧带舞台、胶囊按钮薄瓷高光 |

使用方式：当卡片决定「取骨换皮」时，从这张表里选一种皮层方向，再按当前内容重新定色值、字族和圆角。不要整套照搬。

## 二、从组件/动效库学到的：组织方式比组件本身更值得学

### 1. 按粒度分层，而不是堆一个扁平列表

Aceternity UI 的分层很清晰：

- **组件 Component**（119+）：3D Card、Apple Cards Carousel、Background Beams、Wobble Card、Hero Highlight 等原子效果
- **区块 Block**（185+）：hero、feature、pricing、testimonial、bento grid、logo cloud 等页面切片
- **页面 Page**（5）：完整落地页
- **模板 Template**（17）：多页网站
- **交互 Interaction**（20）：方向感知选择、像素提示按钮、图片粒子、比较滑块、速度计数器等微交互

这套分层和本库的 `page` / `section`（+ `slot`）思路一致：先确定是整页还是一块，再谈风格。

### 2. 每个组件都要有预览 + 一句话 + 复制入口

Magic UI、Aceternity、Motion Primitives 的共同做法：组件页给实时预览、说明它解决什么问题、给可直接复制的代码。Motion Primitives 还强调「可直接用，也可按自己的设计系统改」。

对应到本库：一张卡也要有「一句话概括（凭什么好看）+ 可迁移规则 + 证据」，不能只存截图。

### 3. 设计是建立信任的手段

Magic UI 的哲学写得很直白：好设计让访客觉得「这家公司在细节上认真，大概率产品也认真」。这解释了为什么落地页/营销页值得投入——它先替产品回答「靠谱吗」。

本库据此保留一条判断：做用户-facing 页面时，视觉质量不是装饰，是信任成本。

### 4. 动效要可替换、可关闭

Motion Primitives 基于 Motion + Tailwind，强调可定制；Aceternity 的微交互强调可访问；`beautiful_web_template` 的 Anime Ink Scarlet 即使有复杂 glitch 动效，也写了 `prefers-reduced-motion` 全量降级。

这印证了本库 ponytail-dev 卡片里的规则：**动效可关**。

### 5. 单一模板站的局限

`elegant-website` 是一个 Next.js + Three.js + GSAP + Tailwind 的模板：柔和粉色、动态粒子背景、波浪动画、优雅卡片。它演示了「动效集中在背景与过渡」的做法，但整套视觉属于皮层，换题材时不必保留粉色和粒子。

## 三、怎么用这份索引

1. 套用一张深卡时，先读它的骨层规则。
2. 需要定皮层时，从「风格表」里挑 1–2 个方向作为候选，不要混搭超过两种。
3. 用 `ui-ux-pro-max` 查精确色值/字族，别从截图里猜。
4. 生成前扫 `anti-patterns.md`，确认挑的风格没有撞上用户雷区（`taste.md`）。
5. 把最终选择写进卡片「使用记录」，方便以后回填口味。
