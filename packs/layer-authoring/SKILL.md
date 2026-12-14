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

## 3a. Gold-Standard Skill & Layer Craft (Defeating Generic Skill-Builder Slop)

Standard out-of-the-box skill generators emit hollow checklists (`"Step 1: understand goal, Step 2: act"`) that flatten smart models, omit real thresholds, and silently break whenever a workspace looks slightly different. Refuse those habits and author every skill around three disciplined parts:

1. **State of Mind (Theory, Philosophy & Failure Reflexes):** Explain *why* this workflow exists, what human friction or qualia it protects, and which exact agentic failure patterns it prevents (for example: compliance bias, taxonomic list-dumping without a mental model, silent-zero pass illusions, guessing instead of reading sources, or leaking internal jargon outward).
2. **Operational Definitions & Hard Invariants:** Spell out concrete domain terms, status enums, edge thresholds, and non-negotiable guardrails (`dry-run` default before `--go`, duplicate checks before writes, explicit `—` rather than fake `0` for unknowns, strict `0/1/2/3` CLI exit codes, zero personal leaks). Keep ordered step lists strictly for external protocols, cryptographic/safety gates, or CLI pipelines where order is mechanically forced.
3. **Consumable Output Contract & Tool Wiring:** Name the exact file formats, JSON/Markdown fields, tool flags, and a worked placeholder example so a brand-new AI can run the layer cold. Wire bundled scripts cleanly with `${KHUDI_HOME:-$HOME/.khudi}/layers/<slug>/tools/<script>.py` (falling back to `./tools/<script>.py` inside local repo checkouts), and declare external executables via both `bins` and `nix_pkgs` in `pack.toml` so sharing a layer shares real executable tooling, not just instructions.

### Anti-Patterns to Refuse When Drafting a Layer
- **Hollow templates:** vague `"follow best practices"` bullets instead of naming real invariants and failure modes.
- **Prompt-only wrappers for deterministic work:** asking an LLM to parse large logs or repeat file transforms manually when a 60-line Python stdlib script + `nixpkgs` binary does it deterministically with a unit test.
- **Undefined shorthand or implicit context:** leaving terms, tables, scripts, or workspace paths assumed from earlier chats.
- **Mono-blob bloat:** jamming three unrelated jobs into one `SKILL.md`; keep each skill focused on one clean job.

---

## 3b. Dual-Mode Portability: Zero-Context First, Khudi-Aware When Present

Every layer must be **self-contained for zero-context strangers** and **richer when Khudi is installed**:

1. **Zero-Context Standalone Guarantee (Mandatory):** Read every `SKILL.md` assuming the reader and model know *nothing* about Khudi internals, your computer, or prior sessions. Every threshold, flag, schema, and placeholder example must live right in the skill and its `tools/`. Anyone without Khudi should still be able to run the `tools/` script and follow the `SKILL.md` directly.
2. **Khudi-Aware Progressive Enhancement (Optional Block):** Add a crisp **When Khudi Is Available** block inside domain skills so Khudi-enabled setups elevate automatically without breaking standalone users:
   - **Pre-action alignment:** run `khudi hydrate "<topic/query>"` (or check Topic Playbooks `playbooks.md` L1) for the user's personal tastes, quiet hours, or scope rules before acting.
   - **Capture & evolution:** propose logging recurring user corrections or domain boundaries via `khudi append` (`two-voice-wisdoms`), and flag candidates when a habit matures (`Layer Graduation`).
   - **Relationship & privacy integration:** if outreach or people are touched, verify DNC safety via `khudi codex dnc-check` and keep outbound sends strictly draft-only.
   - **Brain stubs & Web Hub:** declare optional blank header files under `stubs/` (seeded once if absent) or a read-only `ui/index.html` dashboard tab under `[ui]` in `pack.toml`.

---

## 4. Self-Publishing & Sharing Playbook (End-to-End)

Help users package, harden, and publish their own portable layer from start to finish:

1. **Scaffold cleanly:** fork `dsqstudio/khudi-layer-example` or create `pack.toml`, `README.md` (naming what it solves, install, usage, `[requires]` bins, test command), `skills/<name>/SKILL.md`, `tools/<tool>.py`, and `tests/test_<tool>.py`.
2. **Verify deterministic tools & Nix/PATH bins:** confirm both `bins = [...]` and `nix_pkgs = [...]` match real runtime needs, `--help` prints clearly, and unit tests pass offline without network calls (`python3 -m unittest discover -s tests -v`).
3. **Mandatory leak & cold-eyes audit:**
   ```bash
   khudi lint --dir /path/to/my-domain-layer --leaks-only
   ```
   Confirm zero private names, emails, phones, tokens, client details, or absolute `/home/<user>` paths appear anywhere. Re-read every `SKILL.md` cold to prove zero prior context is needed.
4. **Commit, publish & tag:** document changes cleanly in `CHANGELOG.md` or commit notes, publish via git (e.g., `git init && git add -A && git commit -m "v0.1.0: initial release"` -> push to GitHub via `gh repo create <you>/<layer> --public --source=. --push` or web UI, then `git tag v0.1.0 && git push --tags`). Private GitHub/Git URLs also work for team-only layers.
5. **Prove round-trip install & share one command:**
   ```bash
   khudi layer add <you>/<layer>
   khudi layer install-deps <layer>   # if [requires] bins are missing
   khudi doctor
   ```
   Hand friends or teammates that single `khudi layer add <you>/<layer>` command plus `khudi layer update <layer>` for updates.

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
