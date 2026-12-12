---
name: onboarding
description: >-
  Use when a person is setting up Khudi for the first time or connecting a new
  tool: 60-second setup with zero jargon, optional history import from ChatGPT,
  Claude, or Markdown notes, and 3 quick questions to seed their brain.
---
# Onboarding (60 Seconds to Your Own Brain)

Welcome! You don't need to learn any framework to start. Khudi keeps your decisions, preferences, and working notes in plain Markdown files on *your* machine so every AI tool you use knows you from day one.

## Step 1 — Create your brain (or import your past)
If you haven't run `khudi init` yet:
```bash
./khudi init
```
Already have months of useful chats in ChatGPT, Claude, or a folder of Markdown notes? Liberate them in one command:
```bash
./khudi import ~/Downloads/conversations.json
```
Then ask your AI: *"Run a Seed Dreaming pass over `import-staging.md` and save only my real rules, tastes, and decisions into `log.md` via `khudi append`."*

## Step 2 — Three gentle questions (if starting fresh)
Ask the user these three plain-English questions — **one short exchange, never an interrogation**:
1. **How do you like replies to sound?** (Short bullet lists vs warm prose? British or US spelling? Direct calls vs options?)
2. **What is cluttering your week right now?** (Inbox overload, too many tabs/open tasks, meal planning, spending clarity, or keeping up with people?)
3. **What is off-limits?** (Any hard rules: e.g. never send emails without "send", never post on social media, never spend over X without asking.)

Capture each real preference with `khudi append` (using `> "exact words" — User`) and run a quick Dreaming pass so `index.md` and `WISDOM.md` stay tidy.

## Step 3 — See it live
- Check health: `./khudi doctor`
- Open your read-only Two-Voice Hub UI in a browser: `./khudi ui` (visit `http://127.0.0.1:8420`).
- You're ready! From here, pick any pack on the table: `starter-wisdoms`, `calm-attention`, `codex`, `smart-shopper`, `groceries-and-meals`, or `own-your-tech`.
