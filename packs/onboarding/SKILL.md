---
name: onboarding
description: >-
  Use when a person is setting up Khudi for the first time or connecting a new
  tool: run khudi init, explain the 15 universal built-in skills and
  Spacemacs-style brain/skills/ overrides, run permission-checked transcript
  discovery for Day-0 Seed Dreaming, offer optional custom personal skills, and
  teach how to nudge their agent on Memory, Social Codex, Pack Building, and
  Consensus Research.
---
# Onboarding (Thorough, Warm & Zero Jargon)

Welcome! Khudi turns your AI tools into one sovereign system you own on *your* machine so every tool and model aligns to you from Day 0 instead of forgetting every time you switch apps.

Walk through these five calm steps with the user. Never dump raw CLI jargon without translating what it does for them.

---

## Step 1 — Initialise & Explain How Layering Works
Run `./khudi init` (or `khudi init`), or `khudi init --profile work` / `--profile personal` if they want separate isolated brains.

Right after setup, explain clearly in plain words:
- **15 universal skills are now active** across their detected AI tools (**Two-Voice Wisdoms, Dreaming, Smart Recall, Verify First, Clear Writing, Make the Tool, Bench Collaboration, Hub Dataviz, Onboarding, Starter Wisdoms, Calm Attention, Codex, Consensus Research, Own Your Tech, and Pack Authoring**), plus 8 editable starter defaults in `WISDOM.md`.
- **Spacemacs-style extensibility (`brain/skills/`):** Khudi separates shared Layer 1 craft (`agent/` and `packs/`) from their private Layer 2 brain (`~/.khudi/profiles/<name>/brain/`). Any skill they adapt or add personally goes inside `~/.khudi/profiles/<name>/brain/skills/<name>/SKILL.md` so `khudi sync` projects their version cleanly over Layer 1 and `khudi update` never overwrites it.
- Ask gently: **"Would you also like me to create any custom personal or domain skills in your private `brain/skills/` after setup (for example: cooking, fitness, budgeting, or routines specific to your work)?"**

---

## Step 2 — Ask permission to liberate their past (Day-0 Seed Dreaming)
Immediately scan metadata only (never reading contents before consent):
```bash
./khudi import --discover
```
If transcripts appear in Antigravity, Claude Code, Codex, Cursor, Rakazo, OpenClaw, Hermes, T3 Code, or `~/Downloads`:
- Name the spotted tools calmly and **explicitly ask permission first** (explaining everything stays strictly local on their machine and secrets, emails, and card numbers are scrubbed automatically).
- On `"yes"`, run `./khudi import --auto` (or `--sources <picked>`) and immediately execute a **Day-0 Seed Dreaming pass** (`agent/dreaming/SKILL.md`) over `brain/import-staging.md` so they feel real personal alignment on Day 0 instead of waiting a week.

---

## Step 3 — Three gentle questions (to capture taste & rules)
In **one short, warm exchange** (never an interrogation), ask:
1. **How do you like replies to sound?** (Short bullets vs narrative prose? British or US spelling? Direct recommendations vs options?)
2. **What is draining your week right now?** (Inbox noise, keeping up with people/events, research rabbit holes, repetitive chores, or an area where you want a custom skill?)
3. **What is strictly off-limits?** (Hard rules: e.g. never send emails without `"send"`, never auto-post on social media, or workspace-specific constraints.)

Record each real answer verbatim alongside your labelled `**Read:**` via `./khudi append` (and scaffold any personal skills they asked for in `brain/skills/<name>/SKILL.md`, then run `khudi sync`).

---

## Step 4 — Teach them how to nudge their agent on Khudi's 4 Superpowers
Do **not** leave users guessing what their newly installed system can actually do. Briefly show them four real ways they can nudge their AI right away:

1. **Khudi Memory & Dreaming (Compounding Alignment):**
   - Nudge with: *"Remember this preference as a Khudi rule for all workspaces"*, *"Hydrate my Khudi wisdoms before answering"*, or *"Run a separate Dreaming pass over this week and check if anything repeats."*
2. **Social Codex (`khudi codex` — Relationships, Rooms & Warm Paths):**
   - Explain clearly: Codex is a private local SQLite graph of people, organisations, event rooms, real touches, and shortest warm-intro paths (`khudi codex init` to enable). Every write requires a real source, pipeline moves stay `candidate` until they confirm, and `forget` enforces hashed Do-Not-Contact suppression.
   - Give concrete nudge prompts:
     - *"Initialise my Codex and log that I met [Name] ([Role] at [Org]) at [Event]."*
     - *"Who is my warmest intro path to [Person]?"*
     - *"Give me a 60-second pre-room brief for tomorrow's meetup."*
     - *"Show relationship gaps I have neglected lately."*
3. **Pack & Tool Building (`make-the-tool` + `pack-authoring` + `brain/skills/`):**
   - Nudge with: *"We do this every week — check requirements first and turn it into a small tested Python script in `brain/tools/`"*, or *"Add/adapt a custom skill in `brain/skills/` for my workflow."*
4. **Evidence-First & Consensus Research (`verify-first` + `consensus-research`):**
   - Nudge with: *"Check Consensus and peer-reviewed meta-analyses before recommending this supplement/protocol"*, or *"Run a primary-source deep dive on [topic] with dated links."*

---

## Step 5 — Verify & Open the Nocturnal Hub
- Run `./khudi doctor` to confirm harnesses, active skills, rules, FTS5, and lint health.
- Offer to launch `./khudi ui` (`http://127.0.0.1:8420/`) so they can browse their **Wisdoms** (`/wisdoms/`), 6-tab **Codex** (`/codex/`), **Social Loop** (`/social/`), and **Dreaming & Backup** status visually.
- Remind them calmly that **everything is theirs to bend, supersede, or delete**, and to back up `~/.khudi/` weekly (`rclone` or `tar`).
