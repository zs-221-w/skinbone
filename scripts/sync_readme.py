#!/usr/bin/env python3
"""Regenerate the README.md / README.en.md stats blocks from the actual library contents.

Usage:
    python sync_readme.py [--skill-root DIR] [--check]

The block between `<!-- stats:start -->` and `<!-- stats:end -->` is generated
from references/index.md, references/patterns/*.md, references/drafts.md and
references/inbox.md, so README card counts are never hand-typed.
With --check, exit 1 when either README is out of date without writing anything.
"""

import argparse
import re
import sys
from pathlib import Path

from query import out, safe_write
from validate import README_STATS_RE, validate


def sync(root, check=False):
    _, stats = validate(root, 10**6, 10**6, 10**6)
    targets = [
        (root / "README.md", stats["readme_block"]),
        (root / "README.en.md", stats["readme_block_en"]),
    ]
    targets = [(path, expected) for path, expected in targets if path.exists()]
    if not targets:
        raise ValueError("README.md 不存在：{}".format(root / "README.md"))
    stale = []
    for path, expected in targets:
        text = path.read_text(encoding="utf-8")
        match = README_STATS_RE.search(text)
        if not match:
            raise ValueError("{} 缺少 <!-- stats:start --> ... <!-- stats:end --> 标记".format(path.name))
        new_text = text[:match.start(1)] + expected + text[match.end(1):]
        if new_text == text:
            continue
        if check:
            stale.append(path.name)
        else:
            safe_write(path, new_text, force=True)
            out("已更新 {} 统计块。".format(path.name))
    if check:
        if stale:
            out("{} 统计块已过期；运行 python scripts/sync_readme.py 更新。".format("、".join(stale)))
            return 1
        out("README 统计块与实际一致。")
        return 0
    if not stale:
        out("README 统计块已是最新。")
    return 0


def main():
    parser = argparse.ArgumentParser(description="Sync README.md / README.en.md stats blocks with the library.")
    parser.add_argument("--skill-root", help="Skill directory (default: parent of scripts/)")
    parser.add_argument("--check", action="store_true", help="Check only; exit 1 if README is stale")
    args = parser.parse_args()
    root = Path(args.skill_root).resolve() if args.skill_root else Path(__file__).resolve().parent.parent
    try:
        sys.exit(sync(root, check=args.check))
    except ValueError as exc:
        out("错误：{}".format(exc))
        sys.exit(1)


if __name__ == "__main__":
    main()
