# 06 · Making It Yours: Layers, Tools & Skill Migration

Khudi is built to grow around you, not to box you inside someone else's template. Every starter rule, built-in skill, local script, and installable layer follows a clean separation between **what is packaged** and **what stays private**.

## What a Layer Is (And Three Privacy Tiers)

Conventional skill managers (`skills.sh` or single-app `.claude/` and `.cursor/` drops) act like static file copiers: they paste isolated `SKILL.md` files into one app and overwrite your edits whenever an author pushes an update.

In Khudi, **Layer** means strictly one thing: a compartmentalised package folder or git repository (`skills/` plus optional `tools/`, `stubs/`, `ui/`, and `pack.toml`) that bundles **skills + tools** to isolate domains cleanly (for example work, client engagements, research, or home admin) and share across machines and AI harnesses.

Meanwhile, all state lives across three explicit privacy and storage tiers:

| Tier | Where it lives | Ships or shares? | Contents |
| :--- | :--- | :--- | :--- |
| **Shared** | `agent/`, `packs/`, `~/.khudi/layers/` | Yes | Built-in single-job skills and installed compartmentalised layers |
| **Private** | `~/.khudi/profiles/<name>/brain/` | **Never** | `WISDOM.md`, `playbooks.md`, `log.md`, `codex.sqlite`, `brain/skills/`, `brain/tools/` |
| **Live tasks** | `brain/open-loops.md` | **Never** | Active errands, waiting-on threads, and short-horizon schedule holds |

Skill resolution follows strict precedence (`Shared built-ins < Installed Layers < Private brain/skills/`), so upstream updates never overwrite your personal edits:

```text
Core Khudi (Shared — updated by `khudi update`)
└── agent/ + packs/           24 built-in skills (never edit directly)

~/.khudi/
├── khudi.toml                your config & disabled skills            [BACK UP]
├── layers/<slug>/            installed community/team layers          [RE-INSTALLABLE]
│
└── profiles/<name>/brain/    100% YOURS (updates never touch this)    [BACK UP + SYNCTHING]
    ├── WISDOM.md / playbooks.md / log.md / index.md / open-loops.md
    ├── codex.sqlite          (+ snapshots/codex-latest.sqlite for sync)
    └── skills/ + tools/      private overrides & bespoke scripts

~/my-layers/<domain>/         YOUR portable zero-context layers        [GIT / SHAREABLE]
└── pack.toml + skills/ + tools/ + tests/
```

## Managing Layers Symmetrically (`khudi layer`)

Install a layer, pull updates, or remove it using the exact same identifier:

```bash
# Install the neutral weekly-review example layer (skills + deterministic tool + tests)
khudi layer add dsqstudio/khudi-layer-example

# List installed layers, active skills, Hub UI routes, and binary status
khudi layer list

# Pull upstream layer improvements without touching your Private brain/ files
khudi layer update dsqstudio/khudi-layer-example

# Remove cleanly and symmetrically (also accepts the short slug khudi-layer-example)
khudi layer remove dsqstudio/khudi-layer-example
```

If a layer ships an optional `ui/index.html` alongside `[ui]` metadata in `pack.toml`, `khudi ui` automatically mounts it as a live card on `/` and serves its read-only page at `/layers/<slug>/`.

## Optional Binary Checks (`[requires]` in `pack.toml`)

Some layers call external command-line tools (`jq`, `rclone`, `sqlite3`, `ffmpeg`). Instead of guessing what is installed or silently modifying your machine, declare optional binaries in `pack.toml`:

```toml
[layer]
name = "weekly-review"
version = "0.1.0"
description = "Compartmentalised weekly review layer combining a skill with a deterministic CLI."
author = "dsq.studio"

[requires]
bins = ["python3"]
```

Whenever `khudi layer add` or `khudi doctor` runs:

1. Khudi checks `$PATH` first so already-installed binaries cause zero noise.
2. For any missing binary, Khudi prints a plain install hint (preferring `nix profile install nixpkgs#<pkg>` when Nix is available, with `brew` and `apt` fallbacks).
3. Nothing installs silently: Khudi runs an install only when you explicitly confirm `khudi layer install-deps <layer>`.

## Migrate Existing Skills Into Khudi (`migrate-my-skills`)

If you already have custom prompts, `.cursor/rules`, Claude Code skills, MCP snippets, or helper scripts scattered across harnesses, use the `khudi-migrate-my-skills` skill:

1. Inventory existing rules, skills, and scripts in your current tools.
2. Separate general domain workflows (into a clean layer with `skills/` + `tools/` + `pack.toml`) from personal rules (into `log.md` / `brain/skills/`).
3. Run `khudi sync` to project them across all detected harnesses without duplicating copies, and run `khudi lint --leaks-only` to verify zero secrets or private contacts slipped in.

## Override Any Built-In or Layer Skill (`brain/skills/`)

Never edit files directly inside **Shared** folders (`agent/`, `packs/`, or `~/.khudi/layers/`), because updates can overwrite or conflict with them. Whenever you want to adapt a skill or keep a private domain skill:

1. Write or ask your AI to save `~/.khudi/profiles/<name>/brain/skills/<skill-name>/SKILL.md`.
2. Run `khudi sync` so Khudi projects your copy over **Shared** and community layers across every detected harness.
3. Run `khudi update --apply` or `khudi layer update` anytime, knowing **Private** `brain/skills/` stays untouched.

## Isolate Work and Personal Contexts With Profiles

When you want complete separation between your day job, a client studio, and personal life, create separate named profiles:

```bash
khudi init --profile personal
khudi init --profile studio
```

Each profile keeps its own **Private** `brain/` directory, `khudi.sqlite` recall index, and `codex.sqlite` graph under `~/.khudi/profiles/<name>/`. Switch anytime via `--profile <name>` or `KHUDI_PROFILE=<name>`.

## Build Small Tested Tools (`make-the-tool` & `cli-and-tool-testing`)

Treat the eight starter wisdoms in `WISDOM.md` (`khudi-starter-wisdoms` skill) as an inspectable, editable baseline, not dogma. Tell your AI to supersede any entry with your real decision via `khudi append` or `khudi_supersede`.

When a workflow repeats two or three times, `khudi-make-the-tool` and `khudi-cli-and-tool-testing` enforce four disciplined habits:

1. **Meta-analyse first:** hydrate active rules, check existing scripts in `brain/tools/`, and ask 1 to 3 clarifying questions before writing code.
2. **Dry-run by default + `--go`:** read live state, guard against duplicates (`>= 0.6` word overlap), back up before mutation, and mutate only when `--go` is passed.
3. **Strict exit codes (`0/1/2/3`) & offline fixtures:** validate inputs before network calls, stop cleanly on auth errors, stay quiet on no-ops, and prove behaviour with offline unit tests and positive controls.
4. **Stay small and stdlib-only:** put focused Python scripts in `brain/tools/` (or a layer's `tools/`), where `khudi hydrate` indexes them automatically.

## Fork the Starter Template, Design Gold-Standard Skills & Graduate Layers

To package and share a domain workflow cleanly, inspect or fork [`dsqstudio/khudi-layer-example`](https://github.com/dsqstudio/khudi-layer-example), and follow the `khudi-layer-authoring` skill. It ships a focused `weekly-review` example (`pack.toml`, `skills/weekly-review/SKILL.md`, `tools/weekly_review.py`, `tests/test_weekly_review.py`, and a concise `README.md`).

* **Gold-standard skill structure (`State of Mind -> Hard Invariants -> Consumable Output Contract`):** Intelligent models perform far worse when micromanaged like step-following puppets. Write each skill in your Layer around *why the practice exists and what agentic failure reflex it guards against* (State of Mind), non-negotiable safety rules (Hard Invariants), and exact output/CLI schemas (Consumable Output Contract) so any zero-context agent succeeds immediately.
* **Layer Graduation (proposal habit, not an auto-compiler):** During Dreaming, once a Private domain grows `3+` related rules/playbooks or `2+` scripts in `brain/tools/`, Dreaming proposes graduating it into your own portable zero-context Layer so you can scaffold and verify it cleanly with `khudi-layer-authoring`.

Before publishing any layer, run Khudi's built-in leak check (keeping private names or domains in `~/.khudi/leak-denylist.txt`) so zero personal data ever leaves your machine:

```bash
khudi lint --dir . --leaks-only
```

Now that your layers, tools, and profiles are shaped cleanly, [Chapter 07 · Keeping It Safe: Syncing, Backups & Updates](07-sync-backups-and-updates.md) shows how to sync across devices, snap encrypted backups with restore tests, and pull upstream improvements safely.
