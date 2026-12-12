---
name: make-the-tool
description: >-
  Use when a workflow repeats, a manual step causes friction, or you are
  building or auditing skills and personal tools: meta-analyse the self and
  gather user requirements first so everything stays aligned, tighten before
  adding, separate Layer 1 skills from Layer 2 brain data, and build small
  stdlib/Unix tools in brain/tools/ (Super KISS).
---
# Make the Tool (Align First, Super KISS & Layer Discipline)

Everything is about alignment. Normal humans do not need bloated SaaS for every small workflow — nor do they want an over-eager agent building the wrong tool before understanding how they actually work.

## 0. Align Before Building (Meta-Analyse + Gather Requirements)
When entering tool-building mode, **do not jump straight into writing code**:

1. **Meta-analyse the self first:** run `khudi hydrate` for the workflow, read `WISDOM.md`, `playbooks.md`, and list `brain/tools/` so you understand the user's real taste, recurring pain patterns, privacy boundaries, and what already exists.
2. **Consider the simplest aligned path:** before inventing a script, weigh whether tightening/deleting a step, using a spreadsheet or battle-hardened Unix tool (`sqlite3`, `rclone`, `awk`, `rg`), or integrating with an existing SaaS solves the root cleaner.
3. **Gather requirements from the user:** present one crisp aligned proposal (*what problem this removes, proposed 80/20 shape, inputs/outputs, data & privacy boundary*) and ask **only the 1–3 genuine forks** that change what you build. Never interrogate; respect what the user already told you in `log.md`.
4. **Capture new alignment:** whenever the user locks a preference, constraint, or boundary during requirement gathering, record it in Two-Voice format via `khudi append`.

## 1. Three-Layer Separation (non-negotiable)
1. **Layer 1 — System (ships):** generic `SKILL.md` recipes, role descriptions, blank stub templates. Must contain **zero** personal names, emails, phones, addresses, calendar IDs, account IDs, balances, or live tasks.
2. **Layer 2 — Personal (never ships):** `~/.khudi/profiles/<name>/brain/` (`WISDOM.md`, `playbooks.md`, `log.md`, `people.md`, `week-ahead.md`, personal tools/data). Skills load this via config/path parameters, never hardcoded paths.
3. **Layer 3 — Tasks (never ships):** live open loops, daily to-dos, one-off buys. Completing a task never injects personal facts into a Layer 1 skill.

Always run `khudi lint --leak-check` (and repo leak tests) before sharing or publishing any skill pack.

## 2. When to Build vs Tighten
- **Tighten first:** before adding a new script, cron job, or file, ask whether merging, pruning, or automating friction away solves the root.
- **Build for real pains:** if the user repeats a multi-step check, import, filter, or report 2–3 times, write a tiny stdlib Python 3 script in `brain/tools/`.
- **Minimum that works (Super KISS):**
  - Prefer Python 3 standard library (`sqlite3`, `json`, `csv`, `http.server`, `pathlib`) with zero pip dependencies unless genuinely earned.
  - Views stay views: deterministic read-only exporters (`file:…?mode=ro`, `--check`, atomic tmp+replace, quiet on no-op).
  - Never invent connectors, APIs, or UI click-paths; verify every command against real inputs.
  - Add one small unit test when the script parses data, touches money, or guards a trust boundary.

## 3. Standing Critique Loop
Periodically audit your active setup for **efficiency** (fewer steps, less noise, fewer questions asked of the user) and **effectiveness** (right skills, right recall, clean layers). Ship **one small concrete improvement** (a tightened skill, a small helper in `brain/tools/`, or an `index.md` cleanup) rather than writing a long essay.
