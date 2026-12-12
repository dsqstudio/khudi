# 06 · Onboarding (30 Seconds to Start)

## Option 1 — Paste One Prompt Into Any Agentic Tool
Already inside an agentic tool with local file and terminal access (Claude Code, Cursor, Antigravity, Codex, T3 Code, Hermes, OpenClaw, Rakazo, or Claude Desktop with MCP)? Copy this prompt:

> **Clone `https://github.com/dsqstudio/khudi`, inspect it carefully and see how it will work for me. If it works for my environment and will help, set it up for me.**

Your agent inspects the repo, verifies it fits your environment, runs `./khudi init`, checks `./khudi doctor`, and walks through the 3 onboarding questions in `packs/onboarding/SKILL.md`. Plain browser-only chat windows without local file/terminal access cannot run Khudi directly.

## Option 2 — Two Lines in Your Terminal

```bash
git clone https://github.com/dsqstudio/khudi.git && cd khudi
./khudi init
```

Check your environment or upstream improvements any time with:

```bash
./khudi doctor
./khudi update
```

## Automatic Hydration & Cron-Free Nudges (`khudi hook` & `khudi sync`)
Running `./khudi init` or `./khudi sync` projects always-on alignment rules (`khudi.mdc` / `khudi.md`) across all 8 supported harnesses and wires a `UserPromptSubmit` hook (`./khudi hook`) in Claude Code (`~/.claude/settings.json`).

Whenever `khudi hook`, `khudi hydrate`, or MCP `khudi_hydrate` runs, Khudi also checks:
- Whether a separate, self-reflective **Dreaming** pass is due (7+ days or 5+ new `log.md` entries since the last pass in `dreams.md`).
- Whether upstream Layer 1 has newer commits via a daily cached check (`~/.khudi/update-check.json`).

If either is due, it emits a single footer nudge so you do not need cron or background daemons on non-Rakazo setups.

## Bring Your Past With You (`khudi import`)
Don't throw away months of context trapped inside old chat histories:

```bash
# ChatGPT or Claude export (conversations.json), or any Markdown notes folder
./khudi import ~/Downloads/conversations.json
```

This creates `import-staging.md` inside your `brain/` folder with secrets and contact details scrubbed. Ask your agent to run a **Seed Dreaming** pass (`agent/dreaming/SKILL.md`) over it.

## Connect MCP (`khudi mcp`)
Point any MCP-capable client (Rakazo, Claude Code, Cursor, Codex, Antigravity) at:

```json
{
  "mcpServers": {
    "khudi": {
      "command": "/path/to/khudi/khudi",
      "args": ["mcp"]
    }
  }
}
```

This gives your agent three live tools: `khudi_hydrate`, `khudi_append`, and `khudi_lint`.

## View Your Brain (`khudi ui`)

```bash
./khudi ui
```

Open `http://127.0.0.1:8420` on desktop or phone to browse your log, corrections, principles, playbooks, and dreaming passes in the **Two-Voice Hub UI**, or visit `/codex/` to explore your **Codex** relationships, organisations, rooms, warm paths, and gaps (Pixel, Mint, and Paper themes).

## Back It Up (`rclone`)
Cloud sync mirrors mistakes as fast as edits — **sync is not backup**. Back up `~/.khudi/` weekly using `tar` or an encrypted `rclone` remote:

```bash
rclone copy ~/.khudi crypt-remote:khudi-backup/$(date +%F) && touch ~/.khudi/last-backup
```
