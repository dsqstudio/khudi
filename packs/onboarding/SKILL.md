---
name: onboarding
description: >-
  Use when a person is setting up Khudi for the first time or connecting a new
  tool: 60-second setup with zero jargon, permission-checked local transcript
  discovery across AI harnesses for Day-0 Seed Dreaming, and 3 quick questions.
---
# Onboarding (60 Seconds + Day-0 Seed Dreaming)

Welcome! You do not need to learn any framework to start. Khudi keeps your decisions, preferences, and working notes in plain Markdown files on *your* machine so every AI tool you use knows you from Day 0 instead of making you wait a week to feel aligned.

## Step 1 — Create your brain & check for existing histories
If `khudi init` has not run yet:
```bash
./khudi init
```

Immediately check (metadata only, without reading contents yet) what past transcripts already exist across tools on this machine:
```bash
./khudi import --discover
```

## Step 2 — Ask permission to liberate their past (Day-0 Seed Dreaming)
If `--discover` spots transcripts in Antigravity, Claude Code, Codex, Cursor, Rakazo, OpenClaw, Hermes, T3 Code, or `~/Downloads`:
- Tell the user calmly which transcript folders were spotted and **explicitly ask permission first** (explaining that everything stays strictly local on their machine and secrets, emails, and card digits are scrubbed automatically).
- On `"yes"` (or for any specific source they pick), import them and run an immediate **Day-0 Seed Dreaming pass** (`agent/dreaming/SKILL.md`):
  ```bash
  ./khudi import --auto            # or --sources antigravity,claude
  ```
- Walk `brain/import-staging.md` with the 8-step meta-analysis protocol, capture genuine rules/tastes/decisions with `scope:` and `**Context:**` via `./khudi append`, index everything, and write Day 0 in `dreams.md` so the user feels real alignment straight away.

## Step 3 — Three gentle questions (to fill any gaps)
In **one short, warm exchange** (never an interrogation), ask:
1. **How do you like replies to sound?** (Short bullet lists vs warm prose? British or US spelling? Direct calls vs options?)
2. **What is cluttering your week right now?** (Inbox overload, too many tabs/open tasks, meal planning, spending clarity, or keeping up with people?)
3. **What is off-limits?** (Hard rules: e.g. never send emails without `"send"`, never post on social media, or rules tied to a specific workspace vs everywhere.)

Capture each real call in Two-Voice format via `./khudi append` (using `> "exact words" — User`).

## Step 4 — See it live
- Check health: `./khudi doctor`
- Open the Nocturnal Hub in a browser: `./khudi ui` (`http://127.0.0.1:8420/`).
- From here, tune or edit any pack anytime: `starter-wisdoms`, `calm-attention`, `codex`, `pack-authoring`, `smart-shopper`, `groceries-and-meals`, or `own-your-tech`.
