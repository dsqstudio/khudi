---
name: migrate-my-skills
description: >-
  Use when a user wants to bring existing rules, prompts, skills, MCP snippets,
  or local scripts from Claude Code, Cursor, Codex, Antigravity, Gemini CLI,
  or personal dotfiles into Khudi: repeatable step-by-step inventory,
  deduplication against built-ins, private Layer scaffolding, leak checks,
  and verified cross-harness sync.
---
# Migrate My Skills (Bespoke Harness Setup -> Clean Khudi Layer)

Users arriving at Khudi often already have custom rules, skills, prompt files, MCP server snippets, or helper scripts scattered across `~/.claude/`, `~/.cursor/`, `~/.codex/`, `~/.agents/`, `~/.gemini/`, or personal bin folders. Moving them into a single private **Khudi Layer** eliminates drift across tools while keeping your **Private** brain and **Live tasks** cleanly separated from **Shared** updates.

---

## 1. Choose the Right Destination First (Avoid Duplication)

Before moving anything, classify each existing item into one of four buckets so you do not duplicate Khudi's **24 built-in skills** (`12 agent/` + `12 packs/`):

| Existing Item | Best Home in Khudi | Why |
|---|---|---|
| One-line preference or hard rule (*"Use British English"*, *"Never send mail"*) | `khudi append` (`log.md` -> `WISDOM.md`) | Lives in your Private brain as a Two-Voice rule across all workspaces |
| Tweak to a built-in Khudi skill (e.g. customising `clear-writing` or `morning-brief`) | `~/.khudi/profiles/<name>/brain/skills/<name>/SKILL.md` | Profile-local override: cleanly shadows the Shared skill by name |
| Reusable domain workflow + scripts/tests you want versioned or shared across machines | A **Khudi Layer** (e.g. `~/khudi-layers/my-studio-layer/` with `pack.toml`, `skills/`, `tools/`) | Compartmentalised package managed via `khudi layer add` |
| Functionality already covered by Khudi (`verify-first`, `codex`, `inbox-triage`, etc.) | **Retire or merge** only the missing personal nuances into Private `log.md` | Prevents conflicting duplicate instructions |

---

## 2. Step-by-Step Migration Workflow

### Step 1: Read-Only Inventory Across Local Harnesses
Inspect existing harness directories without modifying or deleting originals yet:
- **Claude Code:** `~/.claude/skills/`, `~/.claude/rules/`, `~/.claude/CLAUDE.md`, `~/.claude/settings.json` (MCP / hooks)
- **Cursor:** `~/.cursor/skills/`, `~/.cursor/rules/*.mdc`, project `.cursor/rules/`
- **Codex / Agents CLI:** `~/.codex/skills/`, `~/.codex/rules/`, `~/.agents/skills/`
- **Antigravity / Gemini CLI:** `~/.gemini/antigravity/skills/`, `~/.gemini/config/rules/`, `~/.gemini/GEMINI.md`
- **Local scripts & MCP helpers:** `~/bin/`, `~/.local/bin/`, or workspace `scripts/`

List each discovered item with: *name*, *purpose*, *overlaps with built-in skill?*, and *contains secrets/PII?*.

### Step 2: Scaffold the Private Layer Folder
Create a clean directory (for example `~/khudi-layers/my-workflows/`) following the Layer layout (`khudi-layer-authoring` skill):

```text
my-workflows/
├── pack.toml
├── skills/
│   └── <single-job-skill>/
│       └── SKILL.md
├── tools/               # optional deterministic Python/shell scripts
│   └── helper.py
├── tests/               # optional unit tests for tools/
│   └── test_helper.py
└── .gitignore
```

Minimal `pack.toml`:
```toml
[layer]
name = "my-workflows"
version = "0.1.0"
description = "Personal migrated workflows and helper tools."

# Optional external CLI binaries (plain PATH binaries or Nix)
# [requires]
# bins = ["jq"]
# nix_pkgs = ["jq"]
```

### Step 3: Convert Rules, Prompts & Scripts Cleanly
- **Skills (`skills/<name>/SKILL.md`):** give each file YAML frontmatter (`name`, `description`) and one crisp single-job structure. Strip harness-specific boilerplate (`alwaysApply: true` goes away because `khudi sync` handles projection) and replace hardcoded paths/tokens with environment variables or `khudi` profile paths.
- **Scripts (`tools/`):** turn recurring prompt workflows into small, stdlib-first scripts with `--help`, dry-run default (`--go` for mutations), clean exit codes (`0/1/2/3`), and unit tests in `tests/`.
- **MCP snippets:** extract only server names, non-secret args, and usage notes into the relevant skill or `[requires].mcp`; keep API keys in `0600` env files or system keychains outside the layer repo.

### Step 4: Check for Leaks & Test Before Registering
1. **Scan for accidental PII, emails, tokens, or hardcoded local home paths:**
   ```bash
   khudi lint --dir ~/khudi-layers/my-workflows --leaks-only
   ```
2. **Run unit tests** for any migrated tools:
   ```bash
   python3 -m unittest discover -s ~/khudi-layers/my-workflows/tests -v
   ```
3. **Check for name collisions:** verify your new skill folder names do not accidentally shadow a built-in `agent/` or `packs/` skill unless overriding intentionally.

### Step 5: Register, Sync & Verify Across Harnesses
```bash
# Register the local layer and verify dependencies
khudi layer add ~/khudi-layers/my-workflows
khudi layer list

# Project across all detected harnesses and refresh the FTS5 index
khudi sync
khudi doctor
khudi hydrate "<topic from migrated skill>" --limit 5
```

Once `khudi doctor` shows every harness synced cleanly and `khudi hydrate` retrieves the migrated skill/tool:
- Archive (move to a dated backup folder, rather than silently deleting immediately) the old duplicate files from `~/.claude/skills/`, `~/.cursor/rules/`, etc., so harnesses do not load stale copies alongside Khudi's synced links.
- Re-run `khudi sync` after archiving to confirm clean symlinks everywhere.
