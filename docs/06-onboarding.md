# 06 · Onboarding (30 Seconds to Start)

## Option 1: Paste One Prompt Into Any Agentic Tool
Already inside an agentic tool with local file and terminal access (Claude Code, Cursor, Antigravity, Codex, T3 Code, Hermes, OpenClaw, Rakazo, or Claude Desktop with MCP)? Copy this prompt:

> **Clone `https://github.com/dsqstudio/khudi`, inspect it carefully and see how it will work for me. If it works for my environment and will help, set it up for me.**

Your agent inspects the repository, checks Python 3.9+ and your installed tools, asks whether you want Khudi focused for **work**, **personal life**, or **both**, runs `./khudi init --focus ...`, verifies `./khudi doctor`, walks through onboarding (`packs/onboarding/SKILL.md`), and teaches you how to nudge **Memory**, **Social Codex**, **Pack/Tool Generation**, and **Consensus Research**. Plain browser-only chat windows without local file or terminal access cannot run Khudi directly.

## Option 2: Zero-Clone Install (`uv tool` / `pip`), Plugin Marketplaces, or `git clone`

```bash
# Global zero-clone install (keeps `khudi` binary on your $PATH)
uv tool install khudi && khudi init --focus both   # or --focus work / --focus personal
# Without uv: pip install khudi && khudi init --focus both

# Claude Code 2.1.275+ (1-step plugin install) or Agent Skills (skills.sh)
/plugin install khudi --marketplace dsqstudio/khudi
npx skills add dsqstudio/khudi

# Or clone directly
git clone https://github.com/dsqstudio/khudi.git && cd khudi
./khudi init --focus both
```

Even if you install purely as a plugin, `[khudi] First-time setup` triggers automatically on your first hydrated turn so your agent offers the 60-second onboarding straight away instead of waiting passively.

Check your environment or pull upstream updates anytime:

```bash
./khudi doctor
./khudi update
```

## Persistent-VM &amp; Cloud Agents
If you run a personal assistant inside a persistent Linux VM (such as Grok Bot or a containerised desktop agent) without `root`, `./khudi init` or `uvx khudi init` works strictly in user space. If container rebuilds reset `$HOME`, persist your brain on durable workspace storage and keep weekly off-VM backups:

```bash
export KHUDI_HOME=/workspace/.khudi
uvx khudi init --focus both
```

## Four Ways to Nudge Khudi Right After Onboarding
Once Khudi is active across your AI tools, tell your agent naturally:
1. **Memory & Dreaming:** *"Remember this preference as a Khudi rule"* or *"Run a Dreaming pass over this week."*
2. **Social Codex (`khudi codex`):** *"Initialise my Codex and log that I met Maya at Civic Meetup"*, *"Who is my warmest intro path to Jordan?"*, or *"Give me a pre-room brief."*
3. **Pack & Tool Generation:** *"We repeat this every week: check requirements first and turn it into a small tested script in `brain/tools/` (or a reusable Khudi pack)."*
4. **Consensus & Primary Research:** *"Check Consensus and peer-reviewed meta-analyses before recommending X."*

## Automatic Hydration & Cron-Free Nudges (`khudi hook` & `khudi sync`)
Running `./khudi init` or `./khudi sync` projects always-on alignment rules (`khudi.mdc` / `khudi.md`) across all 8 supported harnesses and wires a `UserPromptSubmit` hook (`./khudi hook`) in Claude Code (`~/.claude/settings.json`).

Whenever `khudi hook`, `khudi hydrate`, or MCP `khudi_hydrate` runs, Khudi detects your active workspace (`scope:`), expands short follow-ups (`"yes"`, `"fix that"`) using recent session turns, rotates non-rule wisdoms so multi-turn chats get variety while keeping local hard rules pinned, and also checks:
- Whether a separate, self-reflective **Dreaming** pass is due (7+ days or 5+ new `log.md` entries since the last pass in `dreams.md`).
- Whether a weekly **backup reminder** is due (7+ days since `~/.khudi/last-backup`, or personal entries added with no backup stamp yet).
- Whether upstream Layer 1 has newer commits via a daily cached check (`~/.khudi/update-check.json`).

If any of those are due, it appends one quiet footer nudge so you do not need cron or background daemons on non-Rakazo setups.

## Liberate Your Past on Day 0 (`khudi import`)
You do not have to wait a week to feel aligned. Check which local AI transcripts already exist on your machine (metadata only, ask permission first):

```bash
# Discover transcripts across Antigravity, Claude Code, Codex, Cursor, etc.
./khudi import --discover

# Import approved local histories (secrets scrubbed automatically)
./khudi import --auto

# Or import a specific ChatGPT/Claude export or Markdown folder
./khudi import ~/Downloads/conversations.json
```

This writes `import-staging.md` inside your `brain/` folder with secrets and contact details scrubbed. Ask your agent to run an immediate **Day-0 Seed Dreaming** pass (`agent/dreaming/SKILL.md`) over it.

## Connect MCP (`khudi mcp`)
Point any MCP-capable client (Claude Desktop, Claude Code, Cursor, Codex, Antigravity, Rakazo) at zero-clone `uvx` (or `"command": "khudi"` if installed via `uv tool install khudi` / `pip install khudi`):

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

This exposes three live tools: `khudi_hydrate`, `khudi_append`, and `khudi_lint`.

## View Your Hub (`khudi ui`)

```bash
./khudi codex init   # optional: create codex.sqlite for relationships & rooms
./khudi ui
```

Open `http://127.0.0.1:8420` on desktop or phone to explore:
- **`/` (Two-Voice Wisdoms):** your verbatim calls vs. agent reads, playbooks, dreams, and lint health.
- **`/codex/` (6-tab Codex):** People, Intro (Dijkstra routes), Warmth, Pipeline, Rooms, and Checks (gaps + DNC status).
- **`/social/` (Social Loop):** your platform-agnostic `Warmth → Proof → Bridge → Option → Win` overview.

## Back It Up (`rclone`)
Cloud sync replicates deletes and mistakes as fast as edits: **sync is not backup**. Snapshot `~/.khudi/` weekly using `tar` or an encrypted `rclone` remote:

```bash
rclone copy ~/.khudi crypt-remote:khudi-backup/$(date +%F) && touch ~/.khudi/last-backup
```
