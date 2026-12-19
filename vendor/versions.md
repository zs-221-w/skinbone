# vendor 快照版本记录

运行源是已安装的独立 Skill；本目录只是离线回退快照。不要在这里无记录地改上游规则。

| 快照 | 来源 | 版本 / commit | 同步日期 | 文件数 | 树哈希（sha256） | 本地修改 |
|---|---|---|---|---|---|---|
| `vendor/ui-ux-pro-max/` | 本地已安装副本 `~/.workbuddy/skills/ui-ux-pro-max/`（上游包 `ui-ux-pro-max-skill`，SKILL.md 自述数据量：80 styles / 194 palettes / 141 UX guidelines / 105 icons / 25 charts / 23 stacks） | unknown（副本无版本号或 `.git`） | 2026-12-19 | 83 | `d1a5adc3d15dfc4ca0d292906c0b8efbba4e30f8d8b642a423cb74b57c4875cb` | 无 |
| `vendor/frontend-design/` | 本地已安装副本 `~/.workbuddy/skills/frontend-design/`（含 `LICENSE.txt`） | unknown（副本无版本号或 `.git`） | 2026-12-19 | 2 | `e7edfc0cd1111b1ca145d416234a13df0fcd7b720cc6b2ee8650af2301895c9e` | 无 |

树哈希口径：按相对路径排序，对「相对路径 + 文件字节」逐个喂给 sha256，跳过 `__pycache__`。

## 规则

- 日常调用按 `references/skill-roles.md`：优先已安装 Skill，不可用或离线才回退本目录，并在交付里写明回退。
- 更新快照的步骤：同步文件 → 跑 `python scripts/audit_refs.py --vendor-drift` 看与已安装副本差异 → 更新上表的同步日期、文件数、树哈希、版本 → 跑 `python scripts/validate.py`。
- 若必须本地修改上游文件：在「本地修改」列写清改了哪个文件、改了什么、为什么；没有记录视为漂移，`validate.py` 会对照本表哈希报警。
- 版本拿不到就写 `unknown`，不编造 commit。
