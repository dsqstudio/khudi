# خودی · Khudi

<p align="center">
  <img src="assets/khudi-hero.png" alt="khudi. Self-aligning, self-improving AI memory and portable skills." style="max-width: 100%; border-radius: 10px;" />
</p>

*Self-aligning, self-improving AI memory and portable skills, owned completely by you and easy to share with friends. Open-sourced under MPL-2.0 by [dsq.studio](https://dsq.studio).*

Most AI assistants lock you into an exhausting *"not like that, do it this way"* steering loop. Even tools that remember basic facts still forget the *how*: the nuance, voice, boundaries, and standards you already settled weeks ago. And the moment you try a new editor or model, everything you tuned stays stranded inside someone else's app.

**Khudi** solves the memory problem and then goes a level deeper. It gives your AI a quiet, local system on your own computer that reads between the lines of every misalignment, studies how your taste evolves, and keeps your standards portable across Claude Code, Cursor, Antigravity, Codex, and compatible desktop tools. Everything lives in plain files owned completely by you, alongside **Portable Khudi Layers** (inspired by **Spacemacs layers**) that bundle skills, tested scripts, and optional `nixpkgs` / CLI binaries so sharing a workflow means sharing real working tools, not just dry text.

Under the hood, Khudi stays deliberately simple. It consists of a zero-dependency Python standard-library CLI and stdio MCP server, a local SQLite FTS5 search index (with an extensible interface for future vector backends), a local relationship graph (`khudi codex`), a read-only Web Hub (`khudi ui`), and Spacemacs-inspired **Portable Khudi Layers** (`skills/` + `tools/` + optional `pack.toml` binary declarations).

## Quick Preview

You do not need to learn the internals before you start using it. If you already run an agentic tool with local file and terminal access, paste this prompt straight in:

> **Clone `https://github.com/dsqstudio/khudi`, inspect it carefully and see how it will work for me. If it works for my environment and will help, set it up for me.**

Or install directly in a terminal and open your Web Hub:

```bash
uv tool install khudi && khudi init
khudi doctor
khudi ui
```

> **Requirements:** Khudi runs alongside any agentic environment that can inspect local files and run terminal commands, paired with Python 3.9 or newer. Plain browser-only chat windows without local file or terminal access cannot run Khudi directly.

## How This Book Flows

This book follows the natural order in which a real person meets Khudi, uses it, and makes it their own:

1. **[Day 0: Install, Setup & Import Your Past](01-getting-started.md)** walks you through setting up Khudi, optionally importing old AI transcripts so you do not start from zero, migrating existing skills, and opening the Web Hub.
2. **[Your First Hour: Skills, Slash Commands & Prompts](02-first-hour-skills-and-prompts.md)** lists all 24 single-job skills and manual `/command` shortcuts Khudi installs, explains how to check what is active, and gives you copy-paste prompts for your very first chat.
3. **[Your First Week: Two-Voice Memory](03-two-voice-memory.md)** shows what happens the first time you correct your AI, how your verbatim words stay distinct from the agent's read, and how workspace scoping keeps rules in the right lane.
4. **[End of Week 1: Dreaming & Self-Correction](04-dreaming-and-reflection.md)** explains how Dreaming reflection passes turn scattered corrections into crisp playbooks, fresh connections, and fewer repeated mistakes.
5. **[Everyday Superpowers](05-everyday-superpowers.md)** teaches the daily packs in depth: Social Codex and the 5-stage Social Capital Loop, peer-reviewed Consensus Research, Clear Writing and Outbox Gates, Inbox Triage, Morning Briefs, and Calendar & Loops.
6. **[Making It Yours](06-making-it-yours.md)** shows how Shared, Private, and Live tasks tiers protect your overrides, how to migrate existing skills (`migrate-my-skills`), isolate profiles, co-build small local tools, and author compartmentalised layers.
7. **[Keeping It Safe](07-sync-backups-and-updates.md)** covers Syncthing multi-device sync (including safe `khudi codex snapshot` exports), encrypted `rclone` backups with tested restores, and reviewing upstream updates safely.
8. **[Philosophy & Architecture Under the Hood](08-philosophy-and-architecture.md)** closes with the story behind the name *Khudi* and a clean tour of the code, SQLite index, hooks, and Web Hub architecture.

Start with [Chapter 01 · Day 0: Install, Setup & Import Your Past](01-getting-started.md) to get everything running in a couple of minutes.
