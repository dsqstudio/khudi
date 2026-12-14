---
name: layer-authoring
description: >-
  Use when creating, packaging, testing, or sharing a Khudi Layer:
  compartmentalised folder or repo (skills/ + optional tools/, stubs/, ui/,
  pack.toml, tests/), the 3 privacy tiers (Shared / Private / Live tasks),
  optional Nix/CLI binary requirements, symmetric khudi layer add/remove,
  leak scanning, and Syncthing .stignore setup.
---
# Layer Authoring & Multi-Device Sync

A **Layer** in Khudi has one clean meaning: a compartmentalised package folder or git repository (`skills/` plus optional `tools/`, `stubs/`, `ui/`, `pack.toml`, and `tests/`) that bundles domain skills and deterministic tools so you can isolate contexts cleanly (work, client engagements, research, home admin) and share them across machines or teammates without ever leaking private brain data.

---

## 1. The Three Privacy & Storage Tiers (Non-Negotiable)

| Tier | Where It Lives | Ships or Shares? | Contents |
|---|---|---|---|
| **Shared** | `agent/`, `packs/`, custom Layer repos | **Yes** | Generic `SKILL.md` workflows, SQLite schemas, blank `stubs/`, deterministic `tools/` |
| **Private** | `~/.khudi/profiles/<name>/brain/` | **Never** | Personal `WISDOM.md`, `log.md`, `playbooks.md`, `index.md`, `dreams.md`, `people.md`, `codex.sqlite`, private `brain/skills/`, `brain/tools/` |
| **Live tasks** | `brain/open-loops.md`, `brain/week-ahead.md` | **Never** | Active errands, tickets, waits, purchases, calendar holds, rolling horizon pivots |

**Hard rule:** never bake personal names, real email addresses, private hosts, client stories, or credentials into Shared Layer files. Use fictional placeholders (`Maya Lin`, `Jordan Patel`, `Harbour Lab`, `example.org`) so Shared updates remain safe and universal.

---

## 2. Layer Layout & `pack.toml`

```text
my-domain-layer/
├── pack.toml               # metadata + optional [requires] / [ui]
├── README.md               # what this layer does, install, usage, tests
├── skills/
│   └── weekly-review/
│       └── SKILL.md        # single-job skill wiring tools/
├── tools/                  # optional deterministic scripts (stdlib preferred)
│   └── weekly_review.py
├── stubs/                  # optional blank markdown headers only (copied if absent)
├── ui/                     # optional read-only Hub tab (index.html)
└── tests/                  # unit tests for tools/
    └── test_weekly_review.py
```

Example `pack.toml`:
```toml
[layer]
name = "weekly-review"
version = "0.1.0"
description = "Structured weekly action-item audit and stale-task summary."

# Optional: declare external CLI binaries (plain PATH binaries or Nix packages).
# Users are never forced to install Nix; plain PATH binaries work identically.
[requires]
bins = ["rg"]
nix_pkgs = ["ripgrep"]

# Optional: Hub UI card (rendered only when ui/index.html exists)
[ui]
title = "Weekly Review"
badge = "Layer"
description = "Read-only summary of open loops and stale items."
```

- **Blank stubs rule:** if your layer ships `stubs/`, include headers and blank sections only, never pre-filled entries. `khudi layer add` copies missing stubs into `brain/` once and never overwrites existing files.
- **Tool discipline:** any script in `tools/` should support `--help`, default to dry-run (`--go` for writes), exit `0/1/2` cleanly, and have offline unit tests in `tests/`.

---

## 3. Symmetric Layer Lifecycle (`add` / `remove` / `list` / `update`)

Khudi manages community and local layers symmetrically without ever mutating `brain/`:

```bash
# Install from GitHub owner/repo, git URL, or local directory
khudi layer add owner/my-domain-layer
khudi layer add ~/khudi-layers/my-domain-layer

# Inspect installed layers, skills, and any missing binaries
khudi layer list [--json]

# Check and confirm optional CLI/Nix dependencies (never runs silently)
khudi layer install-deps my-domain-layer [--yes]

# Update git-backed layers (fast-forward pull; never touches brain/)
khudi layer update [my-domain-layer]

# Symmetrically remove using the same owner/repo, URL, path, or slug
khudi layer remove owner/my-domain-layer

# Re-project skills across detected harnesses after adding or removing
khudi sync
```

Override precedence during `khudi sync`: **Shared (`agent/`, `packs/`) < installed Layers < Private (`brain/skills/`)**. Private skills in `brain/skills/` always win by name.

---

## 3a. Gold-Standard Skill Design (`State of Mind > Brittle Checklists`)

Rigid, hyper-prescriptive step lists restrict capable AI models and snap the moment a workspace looks slightly different. Author every skill in your Layer around three clean parts:

1. **State of Mind (Theory, Philosophy & Qualia):** Explain *why* the practice exists, what human friction or felt tension it protects, and what agentic failure reflex (`compliance bias`, `taxonomic list-dumping`, `inside-baseball jargon`) to resist. Philosophy aligns smarter models better than micromanagement.
2. **Hard Invariants:** State the non-negotiable guardrails clearly (`dry-run before --go`, zero unverified counts, zero unapproved sends, zero personal leaks). Reserve numbered step-by-step sequences strictly for external wire protocols, schemas, or safety gates where ordering is mechanically required.
3. **Consumable Output Contract & Layer Graduation:** Define the exact file format, fields, CLI exit codes, and worked fictional example so any brand-new agent with **zero prior conversation history** can run the skill immediately, and so Dreaming can propose graduating mature Private clusters (`3+` rules/playbooks or `2+` tools in `brain/`) into portable Layers.

---

## 4. Release Checklist Before Sharing a Layer

1. **Leak scan (mandatory):**
   ```bash
   khudi lint --dir /path/to/my-domain-layer --leaks-only
   ```
   Ensure zero unexpected emails, phone numbers, secrets, local home paths, or custom denylist terms.
2. **Run tool tests:**
   ```bash
   python3 -m unittest discover -s /path/to/my-domain-layer/tests -v
   ```
3. **Zero-context self-check:** read every `SKILL.md` cold; could a fresh agent follow it without private backstory?
4. **Document updates cleanly:** maintain a concise `CHANGELOG.md` or commit messages so `khudi update --check` / `khudi layer update` stays transparent.

---

## 5. Multi-Device Sync (Syncthing Done Right)

To sync `~/.khudi/profiles/<name>/brain/` across machines without cloud lock-in, exclude live SQLite WAL files and host-local state in `.stignore`:

```gitignore
khudi.sqlite
khudi.sqlite-wal
khudi.sqlite-shm
codex.sqlite
codex.sqlite-wal
codex.sqlite-shm
codex.write.lock
log.md.lock
last-backup
```

- **Why:** Markdown (`WISDOM.md`, `playbooks.md`, `log.md`, `index.md`, `dreams.md`, `open-loops.md`) merges cleanly and versions well via Syncthing Simple File Versioning; live SQLite WAL files corrupt under concurrent multi-host writes.
- **Safe DB sync:** run `khudi codex snapshot` to produce `snapshots/codex-latest.sqlite` (an atomic, `PRAGMA quick_check`-verified `.backup()`), and run `khudi hydrate` on each host to rebuild its local `khudi.sqlite` FTS5 index.
- **Concurrent appends:** use `khudi append --inbox <hostname>` on secondary machines to write to `inbox-<hostname>.md` without creating Syncthing conflict copies, then fold them cleanly with `khudi merge-inbox`. Remember: **sync is not backup** (`khudi-own-your-tech` skill).
