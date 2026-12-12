# خودی · Khudi

<p align="center">
  <img src="assets/khudi-hero.png" alt="khudi. Agnostic recursive self alignment harness." style="max-width: 100%; border-radius: 10px;" />
</p>

*Agnostic recursive self-alignment harness. Built by [DSQ Studio](https://github.com/dsqstudio), licensed under MPL-2.0.*

Khudi turns your AI workflow into a local system you own. It works with any tool or model and steadily aligns to you. Under the hood it is intentionally lean: a small local CLI and MCP tool, a local SQLite FTS5 search index (with an extensible store interface for future vector backends), and structured agent skills.

## Quick Start

Paste this into any agentic tool on your machine:

> **Clone `https://github.com/dsqstudio/khudi`, inspect it carefully and see how it will work for me. If it works for my environment and will help, set it up for me.**

Your agent reads `AGENTS.md`, checks your environment, runs setup, syncs your packs, and walks through three short onboarding questions.

> **Requirements & restrictions:** Khudi needs an **agentic environment with local file and terminal access** (Claude Code, Claude Desktop with MCP, ChatGPT Desktop / Codex, Antigravity, Cursor, Rakazo, or T3 Code) and Python 3.9+. It does not run inside a plain browser-only chat window that cannot touch local files.

Or run it in two terminal lines (zero `pip install`, Python 3 standard library only):

```bash
git clone https://github.com/dsqstudio/khudi.git && cd khudi
./khudi init
./khudi ui
```

## Where to Read Next

- [01 · Philosophy: خودی (Khudi)](01-philosophy.md) — why sovereign selfhood beats AI autopilot.
- [02 · Two-Voice Wisdoms](02-two-voice-wisdoms.md) — verbatim user quotes vs. labelled agent reads, plus `Limits:` and `Counterexample:`.
- [03 · Dreaming](03-dreaming.md) — NREM steering meta-analysis, REM lateral synthesis, and research lineage.
- [04 · Make the Tool](04-make-the-tool.md) — when to use SaaS vs. local scripts, spreadsheets, and Unix tools.
- [05 · Packs & Profiles](05-packs-and-profiles.md) — where packs install, batteries included (`codex`, `calm-attention`, etc.), and editing rules.
- [06 · Onboarding](06-onboarding.md) — importing history, MCP setup, and encrypted `rclone` backups.
- [07 · Authoring & Sharing Packs](07-authoring-packs.md) — Layer 1/2/3 packaging, Syncthing multi-device sync, and leak checks.
