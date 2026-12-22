## What changed / 改了什么

<!-- Describe the change in 1–3 sentences. Link the related Issue if any. / 一两句话说明改动，关联 Issue 请写明。 -->

## Why / 为什么

<!-- Which card did you use or add, what did you take (Bone / Skin), and what did you deliberately NOT adopt? / 用了或新增哪张卡，取了什么（骨 / 皮），哪些套路刻意不采用？ -->

## Type of change / 改动类型

- [ ] New deep card / 新增深卡
- [ ] Light card / inbox / 轻卡或入队
- [ ] Script / test / 脚本或测试
- [ ] Docs / translation / 文档或翻译
- [ ] Bug fix / 修 Bug
- [ ] Gallery / tooling / 画廊或工具

## Checklist / 自查

- [ ] Read [CONTRIBUTING.md](../CONTRIBUTING.md) and [CODE_OF_CONDUCT.md](../CODE_OF_CONDUCT.md) / 已读贡献指南与行为准则
- [ ] Card follows the controlled vocabulary, quality gates and transfer sample (if adding a card) / 卡片符合受控词表、质量门槛与迁移小样
- [ ] `references/patterns/<id>.md` and `references/index.md` are updated together (and `drafts.md` cleaned if promoted) / 深卡与索引同步更新
- [ ] Ran `python scripts/sync_readme.py` so both README stats blocks are current / 已同步双语 README 统计块
- [ ] Did not modify `vendor/` snapshots unless upgrading per `vendor/versions.md` / 未随意改动 vendor 快照
- [ ] Checks below pass locally / 以下检查已在本地通过

```bash
python scripts/validate.py
python scripts/audit_refs.py
python scripts/sync_readme.py --check
python scripts/gallery.py
python -m unittest discover -s tests -v
```
