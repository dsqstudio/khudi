---
name: onboarding
description: >-
  Use when a person is setting up Khudi for the first time or connecting a new
  tool: ask work/personal/both focus to enable the right skill layers, explain
  every active and disabled layer clearly, run permission-checked transcript
  discovery for Day-0 Seed Dreaming, and teach how to nudge their agent on
  Khudi's Memory, Social Codex, Pack/Tool Generation, and Research.
---
# Onboarding (Thorough, Warm & Zero Jargon)

Welcome! Khudi turns your AI tools into one sovereign system you own on *your* machine so every tool and model aligns to you from Day 0 instead of forgetting every time you switch apps.

Walk through these five calm steps with the user. Never dump raw CLI jargon without translating what it does for them.

---

## Step 1 — Ask **Work**, **Personal**, or **Both** (Layer Focus Selection)
Before or during setup, ask gently:
> **"Should we set this up primarily for *work*, *personal life*, or *both*?"**

Translate their choice directly into `--focus`:
- **`both` (default):** turns on every alignment layer (Memory & Dreaming, Social Codex, Consensus & Deep Research, Writing, Tool & Pack Building, Calm Attention, Smart Shopper, and Groceries & Meals).
- **`work`:** `./khudi init --focus work` — keeps household packs (`groceries-and-meals`, `smart-shopper`) disabled so work contexts stay crisp around coding, writing, Consensus/primary research, Social Codex relationships, and Pack/Tool building.
- **`personal`:** `./khudi init --focus personal` — keeps multi-engineer code-bench workflow (`bench-collaboration`) quiet while spotlighting personal memory, relationships/Codex, calm attention, meal/shopping sanity, research, and custom personal tools.

**Always disclose what is now active vs. paused** right after `init`:
- Tell them clearly which focus mode ran, which skill packs are active vs. paused, that they can flip anytime via `./khudi sync --focus work|personal|both` (or separate profiles `./khudi init --profile work --focus work`), and that every file lives safely in `~/.khudi/profiles/<name>/brain/`.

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
2. **What is draining your week right now?** (Inbox noise, keeping up with people/events, spending/errands, research rabbit holes, or repetitive digital chores?)
3. **What is strictly off-limits?** (Hard rules: e.g. never send emails without `"send"`, never auto-post on social media, or workspace-specific constraints.)

Record each real answer verbatim alongside your labelled `**Read:**` via `./khudi append`.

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
3. **Pack & Tool Building (`make-the-tool` + `pack-authoring`):**
   - Nudge with: *"We do this every week — check requirements first and turn it into a small tested Python script in `brain/tools/`"*, or *"Package this workflow as a reusable Khudi pack."*
4. **Evidence-First & Consensus Research (`verify-first` + `consensus-research`):**
   - Nudge with: *"Check Consensus and peer-reviewed meta-analyses before recommending this supplement/protocol"*, or *"Run a primary-source deep dive on [topic] with dated links."*

---

## Step 5 — Verify & Open the Nocturnal Hub
- Run `./khudi doctor` to confirm harnesses, rules, FTS5, and lint health.
- Offer to launch `./khudi ui` (`http://127.0.0.1:8420/`) so they can browse their **Wisdoms**, 6-tab **Codex**, **Social Loop**, and **Dreaming & Backup** status visually.
- Remind them calmly that **everything is theirs to bend, supersede, or delete**, and to back up `~/.khudi/` weekly (`rclone` or `tar`).
