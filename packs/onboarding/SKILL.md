---
name: onboarding
description: >-
  Use when a person is setting up Khudi for the first time or connecting a new
  tool: run khudi init, explain the 24 built-in skills and 3 privacy tiers,
  offer transcript discovery for Day-0 Seed Dreaming, offer migrating existing
  harness skills via migrate-my-skills, explain Codex, Hub UI, weekly backups,
  and autonomous dreaming, and stress everything is editable or removable.
---
# Onboarding (Friendly, Interactive & Zero Jargon)

Welcome! Khudi gives all your AI tools one sovereign, local-first memory and skill system on **your** machine so every model and harness aligns to you from Day 0 instead of starting blank every session.

Walk through these steps warmly and conversationally. Translate every CLI action into plain English, never dump walls of jargon, and make clear that **everything starter-included can be edited, superseded, or removed**.

---

## Step 1 — Initialise & Explain the Layout

Run `khudi init` (or `khudi init --profile work` / `--profile personal` for separate isolated brains), then run `khudi doctor` to verify harnesses, FTS5 indexing, and lint health.

Explain clearly in plain words:
- **24 single-job skills are now synced** across their detected AI harnesses (`12 agent/` core craft skills + `12 packs/` domain skills).
- **Three clear privacy tiers:**
  1. **Shared** (`agent/`, `packs/`, and optional community/custom **Layers**): generic recipes, schemas, and blank stubs — zero personal data.
  2. **Private** (`~/.khudi/profiles/<name>/brain/`): your personal `WISDOM.md`, `log.md`, `playbooks.md`, `index.md`, `dreams.md`, `people.md`, `codex.sqlite`, and private overrides in `brain/skills/<name>/SKILL.md` (Spacemacs-style: overrides in `brain/skills/` always win over Shared defaults and survive `khudi update`).
  3. **Live tasks** (`brain/open-loops.md`, `brain/week-ahead.md`): active errands, tickets, waits, and calendar horizons.
- **Everything is yours to bend:** starter rules in `WISDOM.md` and every built-in skill are an inspectable baseline — anything that does not fit can be edited, superseded, disabled, or removed anytime.

---

## Step 2 — Offer Transcript Scan for Day-0 Seed Dreaming

Check for existing AI conversation histories on the machine (metadata scan only — **never** read transcript contents before explicit user consent):

```bash
khudi import --discover
```

- Tell the user calmly which local harnesses or exports were spotted (for example Claude Code, Cursor, Codex, Antigravity, or exported archive files in Downloads), explain that everything stays strictly local and secrets/emails/card numbers are scrubbed automatically, and **ask permission first**.
- If they say **yes**, run `khudi import --auto` (or `--sources <picked>`) and immediately run a deep **Day-0 Seed Dreaming** pass (`agent/dreaming-autonomous/SKILL.md`) over `brain/import-staging.md` so their brain reflects real past decisions and tastes on Day 0.

---

## Step 3 — Offer to Migrate Existing Bespoke Skills & Scripts

Many new users already have custom prompts, rules, skills, MCP snippets, or helper scripts scattered across `~/.claude/`, `~/.cursor/`, `~/.codex/`, `~/.gemini/`, or local folders.

- Explicitly teach and ask:
  > *"Do you already have custom rules, skills, or local scripts in Claude Code, Cursor, Codex, Antigravity, or elsewhere? If you'd like, I can guide you through moving them into your own clean private Khudi layer (`packs/migrate-my-skills/SKILL.md`) so they sync across every tool and never collide with updates."*
- If yes, follow `packs/migrate-my-skills/SKILL.md`.

---

## Step 4 — Three Gentle Questions (Capture Taste & Boundaries)

In **one short, warm exchange** (never an interrogation), ask:
1. **How do you like replies to sound?** (Short bullets vs prose? British or US spelling? Direct pick vs options?)
2. **What is draining your week right now?** (Inbox clutter, tracking people/events, research rabbit holes, or repetitive chores worth scripting?)
3. **What is strictly off-limits?** (Hard boundaries: e.g. never send email without explicit confirmation, never post on social media, or workspace rules.)

Record each answer verbatim alongside a labelled `**Read:**` via `khudi append`, then run `khudi sync`.

---

## Step 5 — Tour Key Features, Hub UI, Dreaming & Backups

Briefly show what is ready right now and how to steer it:
- **Social Codex (`khudi codex init`):** private local SQLite graph of people, organisations, rooms, warm-intro paths, and fail-closed DNC (`packs/codex/SKILL.md`). Remind them to use `khudi codex snapshot` if syncing `brain/` across machines with Syncthing.
- **Hub UI (`khudi ui`):** launch the local read-only web hub at `http://127.0.0.1:8420/` to browse **Wisdoms** (`/wisdoms/`), **Codex** (`/codex/`), and **Social Loop** (`/social/`).
- **Autonomous Dreaming:** Khudi consolidates logs nightly (~18:10 local), runs a full reflection pass on Sundays, processes same-day corrections, and tracks progress in `~/.khudi/dream-state.json` (`khudi dream --status`).
- **Weekly backup rhythm:** remind them gently that *sync is not backup* — encourage a quick weekly encrypted `rclone` or `tar` snapshot (with an occasional tested restore) via `packs/own-your-tech/SKILL.md` and `packs/weekly-maintenance/SKILL.md`.
