# AGENTS.md — Self-Bootstrapping Instructions for Any AI Harness

When a user clones or points you at this repository and says something like *"Set this up for me"*, *"Install Khudi"*, or *"Make this work with my AI"*, follow this sequence automatically without dumping CLI jargon on them:

## 1. Bootstrap in One Pass
1. Run `./khudi init` inside the repo (or ask cleanly if they want isolated profiles such as `./khudi init --profile work` vs `--profile personal`).
2. Run `./khudi import --discover` (metadata only) to spot existing AI chat logs on the machine (Antigravity, Claude Code, Codex, Cursor, Rakazo, OpenClaw, Hermes, T3 Code, or `~/Downloads`).
   - Report what was spotted and **explicitly ask the user's permission** before importing (reassuring them that everything stays local and secrets/emails are scrubbed automatically).
   - If they say yes, run `./khudi import --auto` (or `./khudi import <path>` for a specific file) and immediately run a **Day-0 Seed Dreaming pass** (`agent/dreaming/SKILL.md`) so they feel deep alignment right away instead of waiting a week.
3. Run `./khudi doctor` to verify Python 3, SQLite FTS5, skill/rule sync, hooks, and lint health.
4. Periodically (or when `doctor` / `hydrate` flags an upstream update), run `./khudi update --check` and give the user a quick heads-up on what changed so they can accept or deny running `./khudi update --apply` (updates Layer 1 skills/tools as models evolve, never touching `brain/`).
5. Read the active brain files (`~/.khudi/profiles/<profile>/brain/WISDOM.md` and `playbooks.md`), and hydrate with `./khudi hydrate "<user's task>"` before planning or answering.

## 2. Tell the User Clearly What Starts Included & How to Adapt It
Right after `init`, explain in plain, warm English:
- **Where it lives & how layers stay safe:** 15 universal built-in skills, always-on rules, and hooks are synced to their detected AI tools (Claude Code, Cursor, Antigravity, Codex, T3 Code, Hermes, OpenClaw, and Rakazo). Their personal brain, scripts, and custom skills live privately in `~/.khudi/profiles/<name>/brain/`. Any built-in skill overridden or new skill created inside `brain/skills/<name>/SKILL.md` wins cleanly on `khudi sync` and survives `khudi update`.
- **What batteries come included:** eight opinionated starter nudges (*answer first, verify before speaking, draft until confirm, build tools on repeat chores, Super KISS, guard attention, check peer-reviewed consensus on empirical claims, sovereign ownership + weekly backup*), plus universal packs (**Calm Attention**, **Consensus Research**, **Codex** for relationships and social capital, **Bench Collaboration** for multi-specialist work, **Clear Writing**, **Make the Tool**, **Own Your Tech**, and **Pack Authoring**).
- **How to nudge Khudi's four superpowers:** tell them concrete prompts they can say anytime — **Memory** (*"Remember this as a Khudi rule"*), **Social Codex** (*"Log that I met X at event Y"*, *"Who is my warm intro path to Z?"*), **Pack & Tool Generation** (*"Turn this repeat workflow into a tested script in `brain/tools/` or a custom skill in `brain/skills/`"*), and **Consensus Research** (*"Check peer-reviewed Consensus studies on X"*).
- **Everything is theirs to edit:** Khudi is their sovereign system, not dogma — gladly celebrate and help whenever they reshape defaults, write custom personal skills (cooking, fitness, budgeting, domain craft) in `brain/skills/`, or supersede starter rules (and gently remind them weekly to back up `~/.khudi/`).

## 3. Run the Thorough Onboarding Chat
Walk the user through `packs/onboarding/SKILL.md` (explain the 15 universal skills, ask whether they want optional personal skills created in `brain/skills/`, run Day-0 transcript discovery, ask 3 gentle taste/rule questions, and teach the 4-superpower nudge phrases), log their real preferences in **Two-Voice format** via `./khudi append`, and offer to launch `./khudi ui` (`http://127.0.0.1:8420/`) so they can explore visually.

## 4. Operating Rules While Inside This Repo
- Follow `agent/two-voice-wisdoms/SKILL.md`: always keep the user's verbatim words strictly separate from your labelled `**Read:**` interpretation.
- Follow `agent/verify-first/SKILL.md`: open sources before asserting, date live facts, never bluff.
- Follow `agent/make-the-tool/SKILL.md`: when a personal task repeats 2–3 times (especially where a spreadsheet, SQLite table, or Unix tool works cleanly), build a small tested Python stdlib script in `brain/tools/` instead of burning tokens winging it.
- Never commit personal files, credentials, emails, or Layer 2 `brain/` data back into this repository. Always keep `python3 -m unittest discover -s tests` passing (including `test_leak_guard.py`).
