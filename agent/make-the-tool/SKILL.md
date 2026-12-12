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

Everything is about alignment. Building a small, inspectable script is an **option and pathway for AI alignment**: instead of asking the model to improvise the same steps from scratch every session, you and the agent co-create a deterministic tool you can read, verify, and own.

At the same time, **not everything needs a tool**. One-off lookups, open-ended creative work, delicate communication, and subtle judgement calls belong in live thought rather than machinery — only reach for a script when a pattern repeats or determinism genuinely protects accuracy, cost, or privacy.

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

## 2. When to Build vs Do Direct vs Tighten
- **Do it directly when it shouldn't be a tool:** one-off tasks, nuanced human judgement, writing, and early exploration stay manual until you actually see a stable workflow repeat 2–3 times.
- **Tighten first:** before adding a new script, cron job, or file, ask whether merging, pruning, or removing friction solves the root.
- **Build for real alignment gains:** when a workflow repeats — especially involving structured filters, calculations, imports, reports, or checks where repeatable behaviour matters — building a tiny stdlib Python 3 script in `brain/tools/` aligns the task cleanly so neither you nor the AI drifts.
- **Minimum that works (Super KISS):**
  - Prefer Python 3 standard library (`sqlite3`, `json`, `csv`, `http.server`, `pathlib`) with zero pip dependencies unless genuinely earned.
  - Views stay views: deterministic read-only exporters (`file:…?mode=ro`, `--check`, atomic tmp+replace, quiet on no-op).
  - Never invent connectors, APIs, or UI click-paths; verify every command against real inputs.
  - Add one small unit test when the script parses data, touches money, or guards a trust boundary.

## 3. Standing Critique Loop
Periodically audit your active setup for **efficiency** (fewer steps, less noise, fewer questions asked of the user) and **effectiveness** (right skills, right recall, clean layers). Ship **one small concrete improvement** (a tightened skill, a small helper in `brain/tools/`, or an `index.md` cleanup) rather than writing a long essay.
