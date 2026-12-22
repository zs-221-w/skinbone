# Contributing to skinbone / 参与贡献

**Language / 语言：** [English](#english) · [简体中文](#简体中文)

skinbone is a living web design method library: it grows by learning from real pages, testing the rules on new topics, and logging what actually worked. Every contribution counts — a URL in the queue is just as valuable as a polished deep card.

skinbone 是一个会自己长大的网页设计方法库：从真实网页学规则、换题材验证、再回填真实使用结果。每一份贡献都有价值——往队列里投一个链接，和写一张完整的深卡同样重要。

---

## English

### Ways to contribute

| Way | How |
|---|---|
| **Feed a website** | Found a page worth learning? Open the [Feed a website](https://github.com/zs-221-w/skinbone/issues/new?template=feed-a-site.yml) issue. No decomposition needed — we'll queue it. |
| **Propose a deep card** | Use [Propose a pattern card](https://github.com/zs-221-w/skinbone/issues/new?template=new-card.yml), or open a PR following the workflow below. |
| **Report a bug / improve docs** | Use [Bug report](https://github.com/zs-221-w/skinbone/issues/new?template=bug-report.yml). Translations, typo fixes and clearer examples are all welcome. |
| **Share real usage** | Run `python scripts/feedback.py log ...` to record what you took from a card and what happened. Verified results help `proven` mean something. |
| **Code, scripts & tests** | Fix a script, add a regression test, or improve the offline gallery. |

### Before you add a card

Read [`SKILL.md`](SKILL.md), [`references/card-template.md`](references/card-template.md) and [`references/extraction-guide.md`](references/extraction-guide.md). The short version:

1. **Skin / Bone separation**: **Skin** = color, typography, texture, motion; **Bone** = structure, navigation, hierarchy, interaction. Keep rules that survive a change of content topic; drop exact copies of code, layouts or screenshots.
2. **Quality gates**: at least 2 transferable imperative rules; clearly distinct from existing cards (merge if not); source, date, Skin, Bone, "good for" and "avoid for" all filled in; `type: page` for whole-page methods, `type: section` + `slot` for a single component.
3. **Transfer sample (hard gate)**: apply the extracted rules to a minimal page on a *different* topic. If they hold naturally, promote `confidence` from `draft` to `stable`; if half the rules need rewriting, go back to the method layer; if they don't apply, don't add the card.
4. **Controlled vocabulary**: pick `scene` / `slot` / `tags` from [`references/index.md`](references/index.md). `tags` describe tone, mood, structure and technique — never purpose.
5. **Light cards first**: a quick one-line note goes into [`references/drafts.md`](references/drafts.md). Never apply a light card directly; promote it to a deep card before selection.

### Pull request workflow

1. Fork the repo and create a topic branch, e.g. `feat/add-dashboard-card` or `docs/en-readme`.
2. Make your change. If adding a deep card, update **both** `references/patterns/<id>.md` **and** `references/index.md` (usage column, stats line, vocabulary if needed, recipes if useful), and remove the corresponding line from `references/drafts.md` if promoted. An index row without a card is a broken link; a card without an index row is invisible.
3. Run `python scripts/sync_readme.py` so the stats blocks in `README.md` and `README.en.md` match the library.
4. Keep `vendor/` snapshots untouched unless upgrading a bundled skill — then follow [`vendor/versions.md`](vendor/versions.md) to sync versions, file counts and tree hashes.
5. Only long-term preferences belong in `references/taste.md`; a single piece of feedback should not rewrite global taste.
6. Run all checks before opening a PR:

```bash
python scripts/validate.py
python scripts/audit_refs.py
python scripts/sync_readme.py --check
python scripts/gallery.py
python -m unittest discover -s tests -v
```

7. Fill in the [PR template](.github/PULL_REQUEST_TEMPLATE.md): say which card you used, why, and what you deliberately did **not** adopt. Commit messages use `feat:` / `fix:` / `docs:` / `refactor:` prefixes (see `git log`).

Please read [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) before participating.

---

## 简体中文

### 可以怎么参与

| 方式 | 怎么做 |
|---|---|
| **投喂网页** | 发现好看的网页，开一个 [投喂网页 Issue](https://github.com/zs-221-w/skinbone/issues/new?template=feed-a-site.yml)，不用自己拆解，先入队就行。 |
| **新增深卡** | 用 [新增方法卡 Issue](https://github.com/zs-221-w/skinbone/issues/new?template=new-card.yml) 提议，或按下面的流程直接提 PR。 |
| **报 Bug / 改文档** | 用 [Bug 反馈 Issue](https://github.com/zs-221-w/skinbone/issues/new?template=bug-report.yml)。翻译、错字修正、把例子写清楚都很欢迎。 |
| **分享真实使用** | 跑 `python scripts/feedback.py log ...` 记录你取了什么、效果如何；经过验证的成功才会让 `proven` 有意义。 |
| **脚本与测试** | 修脚本、补回归测试、改进离线画廊。 |

### 新增卡片前先确认

先读 [`SKILL.md`](SKILL.md)、[`references/card-template.md`](references/card-template.md) 和 [`references/extraction-guide.md`](references/extraction-guide.md)。要点：

1. **皮骨分离**：**皮** = 配色、字体、质感、动效；**骨** = 结构、导航、信息层级、交互。只留「换个题材还成立」的规则，不存原样代码、布局或截图。
2. **质量门槛**：至少 2 条可迁移的祈使句规则；与已有卡有明显差异（重复就合并）；来源、日期、皮、骨、适用场景、慎用场景齐全；整页方法写 `type: page`，单个模块写 `type: section` + `slot`。
3. **迁移小样（硬门槛）**：把规则用到一个**完全不同题材**的最小页面上。自然成立才把 `confidence` 从 `draft` 升到 `stable`；要改一半才成立就回炉重写方法层；套不上就不入库。
4. **受控词表**：`scene` / `slot` / `tags` 从 [`references/index.md`](references/index.md) 里选；`tags` 只放色调、气质、结构、手段，不塞用途词。
5. **先记轻卡**：一句话观察写进 [`references/drafts.md`](references/drafts.md)。轻卡只作灵感，不能直接套用，必须先升格成深卡。

### PR 流程

1. Fork 本仓库，新建分支，例如 `feat/add-dashboard-card` 或 `docs/en-readme`。
2. 做改动。新增深卡时，**同时**更新 `references/patterns/<id>.md` 与 `references/index.md`（用途列、统计行、必要的新词表、有价值的配方）；若由轻卡升格，删掉 `references/drafts.md` 对应行。索引写了卡没写是坏链，卡写了索引没写等于不存在。
3. 运行 `python scripts/sync_readme.py`，让 `README.md` 与 `README.en.md` 的统计块和实际库内容一致。
4. 不要随意改 `vendor/` 快照；确需升级内嵌 Skill 时按 [`vendor/versions.md`](vendor/versions.md) 同步版本、文件数与树哈希。
5. 只有长期偏好才写入 `references/taste.md`，一次反馈不改全局口味。
6. 提 PR 前跑完所有检查：

```bash
python scripts/validate.py
python scripts/audit_refs.py
python scripts/sync_readme.py --check
python scripts/gallery.py
python -m unittest discover -s tests -v
```

7. 填写 [PR 模板](.github/PULL_REQUEST_TEMPLATE.md)，说明取了哪张卡、为什么、哪些套路刻意不使用。提交信息沿用 `feat:` / `fix:` / `docs:` / `refactor:` 前缀（参考 `git log`）。

参与前请阅读 [`CODE_OF_CONDUCT.md`](CODE_OF_CONDUCT.md)。
