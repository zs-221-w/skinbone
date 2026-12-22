<div align="center">

# skinbone (AI Skills)

**Skin & Bone · A web design method library that grows itself**

Break great web pages down into **Skin** and **Bone**, distill them into transferable, searchable, remixable method cards, and apply them to new pages.

[![Python 3](https://img.shields.io/badge/Python-3.x-3776AB?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![Agent Skill](https://img.shields.io/badge/Agent-Skill-6f42c1?style=flat-square)](SKILL.md)
[![Offline Gallery](https://img.shields.io/badge/Gallery-offline-1f883d?style=flat-square&logo=html5&logoColor=white)](gallery.html)
[![GitHub stars](https://img.shields.io/github/stars/zs-221-w/skinbone?style=flat-square&logo=github&label=Stars&color=0969DA)](https://github.com/zs-221-w/skinbone/stargazers)
[![PRs Welcome](https://img.shields.io/badge/PRs-welcome-1f883d?style=flat-square)](CONTRIBUTING.md)
[![Issues](https://img.shields.io/github/issues/zs-221-w/skinbone?style=flat-square)](https://github.com/zs-221-w/skinbone/issues)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow?style=flat-square)](LICENSE)

**Language / 语言：** [English](README.en.md) · [简体中文](README.md)

</div>

> The idea behind this project: let everyone gradually complete this skill together — a frontend design library built up by learning from real web pages.

> **It is not a bookmark collection.** Bookmarks store links and screenshots; skinbone stores rules that still hold when you change the subject.

## Contents

- [Highlights](#highlights)
- [Workflow](#workflow)
- [Quick Start](#quick-start)
- [Usage](#usage)
- [Three-Layer Architecture](#three-layer-architecture)
- [Card System](#card-system)
- [Common Commands](#common-commands)
- [Project Structure](#project-structure)
- [Current Status & Roadmap](#current-status--roadmap)
- [Contributing](#contributing)
- [Known Limitations](#known-limitations)
- [License & Third-Party Content](#license--third-party-content)

## Highlights

- **Skin / Bone separation**: split a reference page into **Skin** (color, typography, texture, motion) and **Bone** (structure, navigation, information hierarchy, interaction). Keep only transferable rules — no copied code or screenshots.
- **Find cards by purpose or by feel**: filter precisely by `scene` / `slot`, or just describe the vibe, e.g. "dark admin table" or "restrained typography".
- **Gets sharper with use**: every application is logged with results, feedback, and issue tags. Generated pages start as `unrated`; success only counts after user confirmation or a passing test (with verification method and evidence). `proven` only counts verified successes in real projects.
- **Verifiable**: every deep card must pass the quality gates and a transfer sample; `confidence` (transferability) and `evidence` (completeness) are tracked separately.
- **Local-first**: core scripts use only the Python standard library; the single-file [gallery.html](gallery.html) works fully offline with no external resources.
- **Reusable across pages**: take the bone and swap the skin from one card, or codify a curated set of rules into a project-level design system (`design-system/`).

## Workflow

A complete page task = **Recon → Select cards → UX rules → Implement → Log what you learned**.

```mermaid
flowchart LR
    A["Find a reference page"] --> B["Fetch & decompose"]
    B --> C{"Quality gates + transfer sample"}
    C -->|Pass| D["Write deep card + update index"]
    C -->|Fail| E["Light card draft / inbox queue"]
    D --> F["Search & remix on demand"]
    F --> G["Apply to a new page"]
    G --> H["Log usage & feedback"]
    H --> D
```

- **Learning mode**: spot a great page → fetch → decompose → quality gates → transfer sample → write a deep card → update the index.
- **Application mode**: read the taste profile and known pitfalls, pick 1–2 cards by purpose/feel or exact `--id`, scope the process by task size (`quick` edits directly, `standard` writes a 5-line inline Brief, `deep` runs the full five stages plus a project design system), then log the outcome.
- **Feedback loop**: `feedback.py log` records usage (default `unrated`; success requires `--verified-by user|test --evidence`), `review` summarizes, `reconcile` checks the books, and `promote` raises confidence once evidence is sufficient. Cards and the index are written atomically so a failure never leaves them inconsistent.

## Quick Start

**Requirements**: Python 3 (core scripts use only the standard library). Install Chrome / Edge locally only if you need dynamic rendering or screenshots.

```bash
git clone https://github.com/zs-221-w/skinbone.git
cd skinbone

# Check the library health (first run should show 0 errors / 0 warnings)
python scripts/validate.py

# Regenerate the single-file offline gallery, then open gallery.html in a browser
python scripts/gallery.py
```

## Usage

**As an Agent Skill**: place the whole directory into your agent's skills folder (for example `~/.workbuddy/skills/skinbone/` in WorkBuddy, or `~/.agents/skills/`, `~/.claude/skills/`). Scripts do not assume a fixed install path: they prefer sibling `frontend-design` / `ui-ux-pro-max` skills when available, and fall back to the bundled `vendor/` snapshots otherwise. Once installed, just say:

| You say | What it does |
|---|---|
| "Learn from https://ponytail.dev" | Learning mode: fetch → decompose → quality gates → transfer sample → write deep card → update index |
| "This looks nice, save it for later" | Writes a 10-second light card to `references/drafts.md` |
| "Keep these links for now" | Adds them to the `references/inbox.md` queue |
| "Build a dark tech landing page" | Picks cards (by feel or `--id`) → reads constraints → writes a right-sized Brief (`standard` 5 lines inline / `deep` full) → generates code → logs usage (`unrated` first, success only after confirmation) |
| "What's in the library?" / "Find an admin table card" | Searches by purpose/tag and shows the matches |
| "Tidy up the library" / "Run a health check" | Runs validation, cleans drafts and the inbox queue |

## Three-Layer Architecture

| Layer | Responsibility | Location |
|---|---|---|
| Foundation | General color, typography, UX and accessibility rules | Bundled [`vendor/ui-ux-pro-max/`](vendor/ui-ux-pro-max/) |
| Method library | Personal taste and transferable methods | [`references/`](references/) + [`scripts/`](scripts/) |
| Generation layer | Design planning, anti-template checks, implementation and review | [`references/application-guide.md`](references/application-guide.md), calibrated with [`vendor/frontend-design/`](vendor/frontend-design/) |

## Card System

### Light cards and deep cards

| Tier | Where | Bar to pass |
|---|---|---|
| Light card | One line in [`references/drafts.md`](references/drafts.md) | Source + one-sentence observation + 2–5 controlled tags + date; written in 10 seconds |
| Deep card | `references/patterns/<id>.md` + one line in `index.md` | Quality gates + transfer sample passed |

- **Light cards are never applied directly** — inspiration only. Formal selection always draws from deep cards.
- **Promotion**: write the deep card → update `references/index.md` → remove the drafts line → run `python scripts/validate.py`.
- **Acceptance criteria**: ≥2 transferable rules; at least one "good for" and one "avoid for" scenario; a passing transfer sample; traceable source and date; clearly distinct from existing cards, otherwise merge. Full-page cards and section cards are kept separate.

### Purpose classification

Deep cards answer "where do I use this" with two controlled fields in frontmatter, mirrored in the "用途" column of `references/index.md`:

- **`scene` (page purpose)**: `landing` `website` `app-ui` `admin` `dashboard` `docs` `content` `commerce` `portfolio` `auth` `pricing`
- **`slot` (section purpose, `type: section` only)**: `nav` `hero` `features` `pricing` `testimonial` `cta` `footer` `table` `toolbar` `form` `upload` `empty-state` `stats` `faq`
- **`tags`** hold only tone, mood, structure and technique — never purpose words.

### Two independent scales

- **`confidence`**: how transferable the rules are — `draft` → `stable` → `proven`.
- **`evidence`**: how complete the evidence is — `full` / `partial` / `minimal`.

These are independent: a `stable` card may still have `partial` evidence. When evidence is incomplete, borrow the rules only; do not copy exact color values, fonts, spacing or motion parameters. Optional V2 metadata (audience, device, tech stack, interaction, responsive, accessibility, adaptation cost, limitations) is documented in [`references/card-template.md`](references/card-template.md).

## Common Commands

Run from the repository root. On Windows, use `py -3` or `python3` if `python` is unavailable.

### Search & design systems

```bash
# Exact selection: --id matches frontmatter id directly, no keyword scoring;
# a miss exits non-zero and lists nearby IDs
python scripts/query.py --id linear-landing --json

# Feel-based search (explainable matches, not an explicit card pick)
python scripts/query.py "深色 克制 技术感"
python scripts/query.py "落地页 深色" --scene landing
python scripts/query.py --scene admin --slot table
python scripts/query.py --list

# Design knobs: re-rank only among cards already matched
python scripts/query.py "深色 科技" --variance 3 --motion 2 --density 4

# Machine-readable output: --id, keyword queries, purpose/tag filters and --list all support --json
python scripts/query.py --id ponytail-dev --json
python scripts/query.py --scene landing --json

# Export design tokens / scaffold a project design system
# (existing files are protected unless --force is passed)
python scripts/query.py --id linear-landing --tokens css
python scripts/query.py --id linear-landing --tokens dtcg
python scripts/query.py --id linear-landing --tokens css --out tokens.css
python scripts/query.py --id linear-landing --persist <project-root> -p "Project Name" --page home
```

`--persist` generates a design system **scaffold** (`MASTER.md`, `tokens`, `pages/<page>.md`); `COMPONENTS.md`, `UX-RULES.md` and the Design Brief still need to be filled in by hand, and the script tells you what is missing. `--id` takes precedence over keywords. Archived cards are clearly flagged and excluded from export by default (add `--include-archived` if you really need them).

### Learning & health checks

```bash
# Fetch a page (use --render for SPAs, with optional screenshots)
python scripts/fetch_page.py <url> --out report.json
python scripts/fetch_page.py <url> --render --screenshots shots/ --out report.json

# Validate the library, sync README stats blocks, refresh the gallery
python scripts/validate.py
python scripts/sync_readme.py
python scripts/gallery.py

# Validate a project design system (MASTER / tokens / page inheritance / card refs)
python scripts/validate_project.py <project-root>

# Audit references (paths, markdown links, script syntax, gallery freshness, evals)
python scripts/audit_refs.py
python scripts/audit_refs.py --vendor-drift   # detect installed skills and compare vendor snapshots

# Read-only regression tests for core scripts (temp dirs are cleaned up)
python -m unittest discover -s tests -v
```

### Feedback loop

```bash
# Right after generating a page: defaults to unrated, does not count as success/proven
python scripts/feedback.py log ponytail-dev --project "Project" --purpose "Hero section" --taken "Bone: one big number per screen; skin swapped to warm paper" --feedback "Concrete observations" --issue "issue-tag"

# Only after user confirmation or passing tests (verification method and evidence required)
python scripts/feedback.py log ponytail-dev --project "Project" --purpose "Hero section" --taken "Bone: one big number per screen" --result success --verified-by user --evidence "User confirmed adoption" --feedback "Concrete observations"
python scripts/feedback.py log ponytail-dev --project "Project" --purpose "Hero section" --taken "Bone: one big number per screen" --result success --verified-by test --evidence "Test link / acceptance record" --feedback "Concrete observations"

# Summarize, reconcile, and promote once evidence is sufficient
python scripts/feedback.py review
python scripts/feedback.py reconcile
python scripts/feedback.py promote <card-id> --to proven
```

For more (project-level design systems, multi-page `--persist`, V2 metadata and maintenance rules), see [`SKILL.md`](SKILL.md).

## Project Structure

```text
skinbone/
├── SKILL.md                    # Skill entry point and five-stage workflow
├── README.md                   # 中文 README
├── README.en.md                # English README (this file)
├── CONTRIBUTING.md             # Bilingual contribution guide
├── CODE_OF_CONDUCT.md          # Bilingual community guidelines
├── LICENSE                     # MIT License
├── gallery.html                # Generated single-file offline gallery (rerun gallery.py)
├── .github/                    # Issue / PR templates
├── evals/evals.json            # Scenario evaluation cases
├── references/
│   ├── index.md                # Controlled vocab + deep card index + recipes + pitfalls
│   ├── drafts.md               # Light card drafts
│   ├── inbox.md                # Learning queue
│   ├── taste.md                # Taste profile and dislikes
│   ├── anti-patterns.md        # Anti-pattern catalog
│   ├── style-library.md        # Style / component inspiration index
│   ├── skill-roles.md          # Three-skill responsibilities, priorities and vendor policy
│   ├── card-template.md        # Deep / light card templates
│   ├── extraction-guide.md     # Decomposition framework
│   ├── application-guide.md    # Application and remixing rules
│   └── patterns/               # Deep cards
├── templates/                  # Design Brief, project MASTER, page override templates
├── scripts/
│   ├── fetch_page.py           # Fetch + optional headless render/screenshots (SSRF guard, size caps)
│   ├── query.py                # Search, purpose filters, tokens, design system persistence
│   ├── validate.py             # Library health check
│   ├── validate_project.py     # Project design system health check
│   ├── audit_refs.py           # Reference and vendor drift audit
│   ├── feedback.py             # Usage log / review / reconcile / promote
│   ├── sync_readme.py          # Sync README stats blocks
│   └── gallery.py              # Generate the gallery
├── tests/
│   └── test_skinbone.py        # Core script regression tests (unittest)
└── vendor/
    ├── ui-ux-pro-max/          # Bundled foundation skill and local data
    └── frontend-design/        # Bundled aesthetic guide snapshot
```

## Current Status & Roadmap

<!-- stats:start -->
| Dimension | Current state |
|---|---|
| Deep cards | 4 (stable 4 / proven 0 / draft 0): `ascii-dither-effect-layer`, `linear-landing`, `pointer-tilt-card`, `ponytail-dev` |
| Light cards / Queue / Recipes / Known pitfalls | 0 / 0 / 0 / 0 |
| Validation | `validate.py` 0 errors 0 warnings; `audit_refs.py` passes |
| Tooling | Feedback loop, project-level design system templates & validation, single-file offline gallery, core regression tests |
| Transfer samples & reference screenshots | Stored in `../web-design-library-workspace/`, outside this repo |
<!-- stats:end -->

**Next priorities to collect** (see "研究重点" in [`references/index.md`](references/index.md)):

- `app-ui`: professional tool workbenches
- `admin`: high-quality admin panels
- `dashboard`: data-dense dashboards
- `docs`: technical documentation sites
- `commerce`: product purchase and checkout flows
- `section`: `table` / `nav` / `toolbar` / `upload` / `empty-state` components

> `landing` is already covered and is not a priority for now. The library is still small — feed it real pages! See the "高频场景覆盖矩阵" in [`references/index.md`](references/index.md) for the highest-impact gaps.

## Contributing

Everyone is welcome to help grow the library, improve the scripts, translate docs, or share real-world usage. Start with [CONTRIBUTING.md](CONTRIBUTING.md) — or just open an Issue using one of the templates:

| Want to... | Use |
|---|---|
| Share a great page you have no time to decompose yet | [Feed a website](https://github.com/zs-221-w/skinbone/issues/new?template=feed-a-site.yml) |
| Propose a new deep card | [Propose a pattern card](https://github.com/zs-221-w/skinbone/issues/new?template=new-card.yml) |
| Report a script bug or doc problem | [Bug report](https://github.com/zs-221-w/skinbone/issues/new?template=bug-report.yml) |
| Submit code, cards or docs | Fork → branch → PR (see [CONTRIBUTING.md](CONTRIBUTING.md)) |

Quick version:

1. Fork the repo and create a branch, e.g. `feat/add-dashboard-card`.
2. Before adding or editing a card, read [`SKILL.md`](SKILL.md) and [`references/card-template.md`](references/card-template.md) — follow the controlled vocabulary, quality gates and transfer sample.
3. Log usage with `feedback.py log` where relevant; only long-term preferences go into `references/taste.md`, never a single piece of feedback.
4. Do not casually change `vendor/` snapshots; when upgrading, sync versions, file counts and tree hashes per [`vendor/versions.md`](vendor/versions.md).
5. Run the checks below before opening a PR, and explain in the PR which card you used, why, and what you deliberately left out:

```bash
python scripts/validate.py
python scripts/audit_refs.py
python scripts/gallery.py
python -m unittest discover -s tests -v
```

Commit messages follow `feat:` / `fix:` / `docs:` / `refactor:` (see `git log`). If you only spotted a nice page and don't have time to break it down, open an Issue to put it in the queue — that is a real contribution too. Please also read [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) before participating.

## Known Limitations

- The library is still small, so searches often return 0 hits — that is not a bug; keep feeding it real pages.
- `fetch_page.py` captures viewport-sized screenshots, not full-page stitched captures; long pages need extra bottom shots.
- Very large type scales and complex motion choreography have not been checked frame by frame; related cards are marked `evidence: partial`.
- `anti-patterns.md` is currently a self-discipline checklist for models, not yet a programmatic audit.

## License & Third-Party Content

This project is licensed under the [MIT License](LICENSE) — use, modify, redistribute and build on it freely, as long as the copyright and license notice is preserved.

- `vendor/frontend-design/` ships with [Apache License 2.0](vendor/frontend-design/LICENSE.txt).
- `vendor/ui-ux-pro-max/` and other third-party content are documented (version, source, sync date, tree hash) in [`vendor/versions.md`](vendor/versions.md) and follow their original licenses.

---

<div align="center">

**Skin / Bone separation: Skin is the visual layer, Bone is the structural layer. By default, borrow the bone and swap the skin — or borrow the structure without copying the look.**

If skinbone saved you a design detour, star the repo, feed it a page you love, or open a PR. Everyone is welcome.

</div>
