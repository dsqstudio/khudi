# AGENTS.md: Self-Bootstrapping Instructions for Any AI Harness

When a user clones or points you at this repository and says something like *"Set this up for me"*, *"Install Khudi"*, or *"Make this work with my AI"*, follow this sequence automatically without dumping CLI jargon on them:

## 1. Bootstrap in One Pass
1. Run `./khudi init` inside the repo (or ask cleanly if they want isolated profiles such as `./khudi init --profile work` vs `--profile personal`).
2. Run `./khudi import --discover` (metadata only) to spot existing AI chat logs on the machine (Claude Code, Cursor, Antigravity, Codex, other local harnesses, or `~/Downloads`).
   - Report what was spotted and **explicitly ask the user's permission** before importing (reassuring them that everything stays local and secrets/emails are scrubbed automatically).
   - If they say yes, run `./khudi import --auto` (or `./khudi import <path>` for a specific file) and immediately run a **Day-0 Seed Dreaming pass** (`agent/dreaming-autonomous/SKILL.md` + `agent/wisdom-distillation/SKILL.md`) so they feel deep alignment right away instead of waiting a week.
3. Run `./khudi doctor` to verify Python 3, SQLite FTS5, skill/rule sync, hooks, and lint health.
4. Periodically (or when `doctor` / `hydrate` flags an upstream update), run `./khudi update --check` and give the user a quick heads-up on what changed so they can accept or deny running `./khudi update --apply` (updates Shared skills and tools as models evolve, never touching Private `brain/`).
5. Read the active brain files (`~/.khudi/profiles/<profile>/brain/WISDOM.md` and `playbooks.md`), and hydrate with `./khudi hydrate "<user's task>"` before planning or answering.

## 2. Tell the User Clearly What Starts Included & How to Adapt It
Right after `init`, explain in plain, warm English:
- **Where it lives & how tiers stay safe:** 24 single-job built-in skills (12 in `agent/`, 12 in `packs/`), always-on rules, and hooks are synced across detected AI harnesses. Privacy and storage are split into three clean tiers: **Shared** (`agent/`, `packs/`, installed layers), **Private** (`~/.khudi/profiles/<name>/brain/`), and **Live tasks** (`brain/open-loops.md`). Any built-in skill overridden or new skill created inside `brain/skills/<name>/SKILL.md` wins cleanly on `khudi sync` and survives `khudi update`.
- **What a Layer is:** a compartmentalised package folder or repo (`skills/` plus optional `tools/`, `stubs/`, `ui/`, `pack.toml`) that bundles skills and deterministic tools for one domain so it can be shared cleanly across machines and harnesses.
- **What batteries come included:** eight inspectable, editable starter nudges (*answer first, verify before speaking, draft until confirm, build tools on repeat chores, Super KISS, guard attention, check peer-reviewed consensus on empirical claims, sovereign ownership + weekly backup*), autonomous Dreaming (nightly ~18:10 local + Sunday full pass + same-day corrections + L0 Approver/Contrarian pass), 5-stage Social Codex (`Warmth`, `Proof`, `Bridge`, `Option`, `Win`) with `khudi codex snapshot`, and daily packs covering Inbox Triage, Morning Brief, Calendar & Loops, Consensus Research, Clear Writing, Outbox & Gates, Own Your Tech, Layer Authoring, Migrate My Skills, and Weekly Maintenance.
- **How to nudge Khudi's superpowers:** give concrete prompts they can say anytime: **Memory** (*"Remember this as a Khudi rule"*), **Social Codex** (*"Log that I met Maya Lin at Civic Meetup"*, *"Check my Warmth, Proof, and Bridge route to Jordan Patel"*), **Skill Migration & Tool Building** (*"Use `migrate-my-skills` to move my existing harness skills and scripts into a private layer"* or *"Turn this repeat workflow into a tested script in `brain/tools/`"*), and **Consensus Research** (*"Check peer-reviewed Consensus studies on X"*).
- **Everything is theirs to edit:** Khudi is their sovereign system, not dogma. Gladly help whenever they reshape defaults, migrate existing skills, write custom domain layers, or supersede starter rules (and gently remind them weekly to back up and test-restore `~/.khudi/`).

## 3. Run the Thorough Onboarding Chat
Walk the user through `packs/onboarding/SKILL.md` (explain the 24 single-job skills, ask whether they want to migrate existing harness skills/scripts with `packs/migrate-my-skills/SKILL.md`, run Day-0 transcript discovery, ask 3 gentle taste/rule questions, and teach the core nudge phrases), log their real preferences in **Two-Voice format** via `./khudi append`, and offer to launch `./khudi ui` (`http://127.0.0.1:8420/`) so they can explore visually.

## 4. Operating Rules While Inside This Repo
- Follow `agent/two-voice-wisdoms/SKILL.md`: always keep the user's verbatim words strictly separate from your labelled `**Read:**` interpretation.
- Follow `agent/verify-first/SKILL.md`: trace end-to-end before claiming, run real code and tests, date live facts, never bluff.
- Follow `agent/make-the-tool/SKILL.md` and `agent/cli-and-tool-testing/SKILL.md`: when a personal task repeats 2-3 times, build a small tested Python stdlib script (dry-run by default, `--go` to mutate, strict exit codes `0/1/2/3`) instead of burning tokens winging it.
- Never commit personal files, credentials, emails, or Private `brain/` data back into this repository. Always keep `python3 -m unittest discover -s tests` passing (including `test_leak_guard.py`).
