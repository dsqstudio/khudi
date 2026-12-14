# 01 · Day 0: Install, Setup & Import Your Past

Getting started with Khudi takes roughly two minutes. By the end of this chapter, you will have Khudi installed, synced across every supported AI tool on your machine, seeded with past context if you wish, and visible in your own local browser hub.

## Before You Begin

Khudi needs an **agentic environment with local file and terminal access** plus **Python 3.9 or newer**. It works seamlessly with Claude Code, Cursor, Antigravity, Codex, Claude Desktop (via local stdio MCP), and compatible local AI apps. Plain browser-only chat tabs that cannot read local files or execute commands cannot run Khudi directly.

If you run a persistent Linux machine or workstation where you want a custom root directory, point Khudi at durable storage before installing:

```bash
export KHUDI_HOME=/workspace/.khudi
```

## Choose How You Want to Install

Pick whichever route feels easiest for your setup. All four routes end up storing your **Private** files cleanly in `~/.khudi/`.

### Route A: Let Your AI Inspect and Install It

If you are already sitting inside Claude Code, Cursor, Antigravity, Codex, or a similar coding agent, paste this prompt:

> **Clone `https://github.com/dsqstudio/khudi`, inspect it carefully and see how it will work for me. If it works for my environment and will help, set it up for me.**

Your agent reads the repository instructions (`AGENTS.md`), checks Python and SQLite FTS5, runs the initialiser, verifies health, asks if you want to migrate existing skills or add custom ones in `brain/skills/`, and guides you through a 60-second onboarding chat.

### Route B: Install Globally With `uv tool` or `pip`

If you want `khudi` permanently on your terminal `$PATH` without keeping a cloned folder around:

```bash
uv tool install khudi && khudi init
```

If you do not use `uv`, standard `pip` works identically because Khudi has zero third-party dependencies:

```bash
pip install khudi && khudi init
```

### Route C: Install as a Plugin or Agent Skill

If you prefer installing directly through a plugin directory or skills CLI:

```bash
# Claude Code 2.1.275+ (1-step plugin marketplace install)
/plugin install khudi --marketplace dsqstudio/khudi

# Open Agent Skills directory (skills.sh — installs skills only, not the CLI or MCP server)
npx skills add dsqstudio/khudi
```

Know the difference between install routes:
* **Full CLI + hooks (`khudi init`):** installs the `khudi` CLI, always-on alignment rules, and Claude Code's `SessionStart` and `UserPromptSubmit` hooks.
* **Plugin install (`/plugin install`):** surfaces first-time onboarding automatically on your first MCP `khudi_hydrate` call. Run `khudi init` later if you also want terminal hooks and always-on local rules.
* **Agent Skills (`npx skills add`):** installs the 24 Markdown skill files only (no CLI or MCP server).

### Route D: Clone Directly From GitHub

If you enjoy reading the source or pulling updates via git:

```bash
git clone https://github.com/dsqstudio/khudi.git && cd khudi
./khudi init
```

## Starting Universal & Keeping Private Skills (`brain/skills/`)

Out of the box, Khudi ships **24 single-job built-in skills** (12 under `agent/` and 12 under `packs/`) plus 8 editable starter defaults in `WISDOM.md`. Every built-in skill and starter rule is simply an inspectable baseline meant to adapt to you.

Khudi separates privacy and storage into three clean tiers: **Shared** (built-in skills and installed layers), **Private** (`~/.khudi/profiles/<name>/brain/`), and **Live tasks** (`brain/open-loops.md`). When you want to bend a built-in skill to match your style, or add purely personal domain skills (cooking, fitness, budgeting, or routines unique to your job), put them inside your **Private** folder at `~/.khudi/profiles/<name>/brain/skills/<skill-name>/SKILL.md` and run `khudi sync`:

* Any matching name inside `brain/skills/` overrides the **Shared** built-in version across all synced AI tools.
* Upstream updates via `khudi update` never touch `brain/skills/`, so your personalisations never cause merge conflicts or disappear.
* During onboarding, your AI will also ask if you want to use `migrate-my-skills` to bring existing rules, prompts, or scripts from other AI apps into a clean private layer.

## Verify Everything Works (`khudi doctor`)

Right after installation, run a quick health check:

```bash
khudi doctor
```

You should see clean `[ok]` checks for Python, SQLite FTS5, your active skill count (including any custom `brain/skills/` overrides), your synced AI tools, and core brain files. Whenever you are unsure which profile or skills are enabled on a machine, `khudi doctor` answers in one glance.

## Optional: Liberate Your Past on Day 0 (`khudi import`)

Most people have months of useful decisions, preferences, and corrections buried inside past AI conversations. Instead of waiting a week for Khudi to learn how you think from scratch, you can import local histories safely right on Day 0.

First, ask Khudi to scan metadata only so you can see what transcripts exist on your computer:

```bash
khudi import --discover
```

Once you choose what to include, run the importer (or point it at a ChatGPT `conversations.json` export, Claude export, or Markdown notes folder):

```bash
khudi import --auto
# Or specify one export file or folder directly:
khudi import ~/Downloads/conversations.json
```

Everything happens strictly on your own machine, and Khudi automatically scrubs API tokens and contact details before saving a staging summary to `import-staging.md`. From there, tell your AI:

> *"Run a Day-0 Seed Dreaming pass over `import-staging.md` so my real preferences become active Khudi rules."*

Your AI reads that staging file, extracts genuine tastes and hard boundaries using `khudi append`, and builds your starter index and playbooks straight away.

## Optional: Connect Local Stdio MCP (`khudi mcp`)

If you use Claude Desktop or another local client that prefers connecting via stdio MCP instead of shell commands, add this block to your MCP configuration:

```json
{
  "mcpServers": {
    "khudi": {
      "command": "uvx",
      "args": ["khudi", "mcp"]
    }
  }
}
```

If you installed Khudi globally with `uv tool install khudi` or `pip install khudi`, you can also point `"command"` straight at `"khudi"` with `"args": ["mcp"]`. That exposes a **15-tool** stdio JSON-RPC MCP server (plus MCP Resources and Prompts) so shell-less MCP clients can read and write Memory, Open Loops, Dreaming state, Codex, Doctor, and Layers without needing bash.

## Open Your Local Web Hub (`khudi ui`)

To see everything visually in your browser (on your laptop or over your private network on your phone), start the read-only local hub:

```bash
khudi ui
```

Or simply ask your AI: *"Open my Khudi Web Hub."* Point your browser at `http://127.0.0.1:8420` to explore five built-in views (plus a live layers strip and custom cards for any installed layers that ship optional `ui/index.html` views):

* **`/` (Hub Launcher):** a quiet overview showing live health across Wisdoms, Codex, Social Loop, Live Tasks, system diagnostics, and installed layers (including non-UI layers in the layers strip).
* **`/wisdoms/` (Two-Voice Wisdoms):** your verbatim decisions side by side with the agent's labelled reads, playbooks, dreams, and lint status.
* **`/wisdoms/#open-loops` (Live Tasks):** your active errands, waits, and schedule holds rendered from `open-loops.md` with Codex person links where present.
* **`/codex/` (Master-Detail Codex Workspace):** a 3-pane workspace across Contacts, Organisations, Rooms, Intros, Pipeline, and Hygiene (run `khudi codex init` first if you want to explore the relationship database).
* **`/social/` (Social Capital Loop):** your platform-agnostic `Warmth -> Proof -> Bridge -> Option -> Win` summary.
* **`/layers/<slug>/` (Layer Views):** optional read-only views provided by layers that include `ui/index.html`.

Now that Khudi is running and visible, [Chapter 02 · Your First Hour: Skills, Slash Commands & Prompts](02-first-hour-skills-and-prompts.md) gives you the complete map of all 24 single-job skills, commands, and copy-paste prompts so you can feel it working right away.
