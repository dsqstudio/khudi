# 06 · Making It Yours: Layers, Tools & Custom Packs

Khudi is built to grow around you, not to box you inside someone else's template. Every starter rule, built-in skill, local script, and community layer follows a modular architecture inspired by **Spacemacs** so you can mix capabilities, customise defaults, and pull updates cleanly.

## Why Khudi Layers Beat Plain Skill Managers

Conventional skill managers (`skills.sh`, single-app `.claude/` or `.cursor/` drops) act like static file copiers: they paste isolated `SKILL.md` files into one app and overwrite your edits whenever an author pushes an update.

Khudi turns skills into **first-class layers**:

* **More than text prompts:** one Khudi layer (`pack.toml`) can bundle `skills/`, starter `stubs/`, deterministic helper scripts in `tools/`, a read-only Hub UI page (`ui/index.html`), and explicit `[requires]` declarations for CLI tools and MCP servers.
* **Synced once to 8 harnesses:** adding a layer projects its skills across Claude Code, Cursor, Antigravity, Codex, T3 Code, Hermes, OpenClaw, and Rakazo simultaneously and indexes both skills and tools into SQLite FTS5.
* **Three clear precedence layers (`Layer 1 < Community Layers < Layer 2 brain/skills/`):** shared upstream layers never stomp on your personal modifications, because your private `brain/skills/` folder always wins.

## Managing Layers Symmetrically (`khudi layer`)

Try a community or local layer, pull updates, or remove it using the exact same name you passed to add it:

```bash
# Install the official example layer (skills, starter stub, and Hub UI card)
khudi layer add dsqstudio/khudi-layer-example

# List installed layers, active skills, Hub UI routes, and binary status
khudi layer list

# Pull upstream layer improvements without touching your brain/ files
khudi layer update dsqstudio/khudi-layer-example

# Remove cleanly and symmetrically (also accepts the short slug khudi-layer-example)
khudi layer remove dsqstudio/khudi-layer-example
```

If a layer ships a `ui/index.html` alongside `[ui]` metadata in `pack.toml`, `khudi ui` automatically mounts it as a live card on `/` and serves its read-only page at `/layers/<slug>/`.

## Reproducible Binaries & the Beauty of Nix (`pack.toml`)

Real-world capabilities often depend on proven command-line utilities (`jq`, `rclone`, `sqlite3`, `ffmpeg`, `cloudflared`). Instead of either guessing what is broken or silently installing software behind your back, Khudi uses declarative `[requires]` checks inside `pack.toml`:

```toml
[layer]
name = "my-media-layer"
version = "0.1.0"
description = "Audio transcription and local note archive layer."

[requires]
bins = ["jq", "ffmpeg"]
nix_pkgs = ["jq", "ffmpeg"]
mcp = []
```

Whenever `khudi layer add` or `khudi doctor` runs:

1. Khudi checks `$PATH` first so already-installed binaries cause zero noise.
2. For any missing binary, Khudi prints a clean hint preferring the **standalone Nix package manager** (`nix profile install nixpkgs#jq`), which gives identical, reproducible binaries across Linux, macOS, and WSL without forcing anyone onto NixOS or flakes, while falling back cleanly to `brew` or `apt`.
3. Nothing installs silently: Khudi executes those installs only when you explicitly confirm via `khudi layer install-deps <layer>`.

## Override Any Built-In or Layer Skill (`brain/skills/`)

Never edit files directly inside Layer 1 (`agent/`, `packs/`) or `~/.khudi/layers/`, because updates can overwrite or conflict with them. Whenever you want to adapt a skill or create a brand-new personal skill (cooking, fitness, study routines, or team processes):

1. Write or ask your AI to save `~/.khudi/profiles/<name>/brain/skills/<skill-name>/SKILL.md`.
2. Run `khudi sync` so Khudi projects your copy over Layer 1 and community layers across every detected harness.
3. Run `khudi update --apply` or `khudi layer update` anytime, knowing `brain/skills/` stays untouched.

## Isolate Work and Personal Lives With Profiles

When you want **total separation** between your day job, a client studio, and private household notes, create separate named profiles:

```bash
khudi init --profile personal
khudi init --profile studio
```

Each profile keeps its own `brain/` directory, `khudi.sqlite` recall index, and `codex.sqlite` graph under `~/.khudi/profiles/<name>/`. Switch anytime via `--profile <name>` or `KHUDI_PROFILE=<name>`.

## Edit Starter Defaults & Build Small Local Tools (`make-the-tool`)

Treat the eight starter wisdoms in `WISDOM.md` (`packs/starter-wisdoms/SKILL.md`) as a warm starting point, not dogma. Tell your AI to supersede any entry with your real decision via `khudi append` or `khudi_supersede`, and run `khudi lint` to check health.

When a workflow repeats two or three times, `agent/make-the-tool/SKILL.md` steps through four alignment checks before writing code:

1. **Check the self first:** hydrate active rules and inspect existing scripts in `brain/tools/`.
2. **Weigh simpler paths:** ask whether deleting a step, using a spreadsheet or Unix CLI (`sqlite3`, `rclone`, `rg`, `jq`), or integrating with a SaaS service already fits better.
3. **Align on requirements:** propose one tight 80/20 design and ask only the 1 to 3 forks that genuinely change what gets built.
4. **Stay small and read-only where viewing:** put focused Python stdlib scripts in `brain/tools/` (which `khudi hydrate` indexes automatically).

## Fork the Template & Share Your Own Layer

To share a workflow with friends, your team, or the community, click **Use this template** on [`dsqstudio/khudi-layer-example`](https://github.com/dsqstudio/khudi-layer-example). It ships with a Spacemacs-templated `README.md`, `pack.toml`, example `skills/`, `stubs/`, and `ui/index.html`.

| Layer | Where it lives | Ships or shares? | Contents |
| :--- | :--- | :--- | :--- |
| **Layer 1 · Core & Community Layers** | `agent/`, `packs/`, `~/.khudi/layers/` | Yes | `pack.toml`, `skills/`, `tools/`, `ui/`, blank `stubs/` |
| **Layer 2 · Your Private Brain** | `~/.khudi/profiles/<name>/brain/` | **Never** | `WISDOM.md`, `playbooks.md`, `log.md`, `codex.sqlite`, `brain/skills/`, `brain/tools/` |
| **Layer 3 · Open Loops** | `brain/open-loops.md` | **Never** | Active errands, waiting-on threads, and calendar holds |

Before publishing any custom layer or pack, run Khudi's built-in leak check (keeping private names or domains in `~/.khudi/leak-denylist.txt`) so zero personal data ever leaves your machine:

```bash
khudi lint --dir . --leaks-only
```

Now that your layers, tools, and profiles are shaped cleanly, [Chapter 07 · Keeping It Safe: Syncing, Backups & Updates](07-sync-backups-and-updates.md) shows how to sync across devices, snap encrypted backups, and pull upstream improvements safely.
