# خودی · Khudi

<p align="center">
  <img src="assets/khudi-hero.png" alt="khudi. Agnostic recursive self alignment harness." style="max-width: 100%; border-radius: 10px;" />
</p>

*Agnostic recursive self-alignment harness. Built by [dsq.studio](https://dsq.studio), licensed under MPL-2.0.*

Khudi turns your AI workflow into a local system you own. It works across any agentic tool or model and steadily aligns to you. Under the hood it stays lean: a Python standard-library CLI and MCP server, a local SQLite FTS5 search index (with an extensible store interface for future vector backends), a local relationship graph (`khudi codex`), and structured skills.

## Quick Start

Paste this into any agentic tool on your machine:

> **Clone `https://github.com/dsqstudio/khudi`, inspect it carefully and see how it will work for me. If it works for my environment and will help, set it up for me.**

Your agent reads `AGENTS.md`, checks your environment, runs `./khudi init`, syncs skills and always-on rules across detected harnesses, and walks through three short onboarding questions.

Or run it directly in your terminal:

```bash
uv tool install khudi && khudi init --focus both
# Or clone locally: git clone https://github.com/dsqstudio/khudi.git && cd khudi && ./khudi init
khudi codex init   # optional: local relationship, room, and intro-path graph
khudi ui           # opens /, /codex/, and /social/ locally
```

> **Requirements & restrictions:** Khudi needs an **agentic environment with local file and terminal access** (Claude Code, Cursor, Antigravity, Codex, T3 Code, Hermes, OpenClaw, Rakazo, or Claude Desktop with MCP) and Python 3.9+. It does not run inside a plain browser-only chat window that cannot touch local files.

## Where to Read Next

- [01 · Philosophy: خودی (Khudi)](01-philosophy.md): why sovereign selfhood beats AI autopilot.
- [02 · Two-Voice Wisdoms](02-two-voice-wisdoms.md): verbatim user quotes vs. labelled agent reads, plus `Limits:` and `Counterexample:`.
- [03 · Dreaming](03-dreaming.md): separate self-reflective NREM meta-analysis, REM synthesis, cron-free nudges, and research lineage.
- [04 · Make the Tool](04-make-the-tool.md): when to use SaaS vs. deterministic local scripts, SQLite (`khudi` + `codex`), hooks, and the 3-view Web Hub.
- [05 · Packs & Profiles](05-packs-and-profiles.md): 8-harness skill/rule projection, batteries included (`calm-attention`, `clear-writing`, `codex`, `pack-authoring`), and isolated profiles.
- [06 · Onboarding](06-onboarding.md): quick setup, automatic hydration hooks, `khudi import`, MCP wiring, and encrypted `rclone` backups.
- [07 · Authoring, Sharing & Syncing Packs](07-authoring-packs.md): Layer 1/2/3 packaging, Syncthing multi-device sync, and leak checks.
