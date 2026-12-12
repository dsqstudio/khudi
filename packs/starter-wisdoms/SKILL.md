---
name: starter-wisdoms
description: >-
  Reference guide to Khudi's six built-in starter nudges seeded on khudi init:
  why they exist, how they give any AI sharper default habits on day one, and
  how to supersede or customise any of them with your own voice.
---
# Starter Nudges (Opinionated Defaults)

Most AI memory setups start completely blank and wait weeks before they become useful. `khudi init` seeds six opinionated, non-personal defaults into `WISDOM.md` and `log.md` so your assistant behaves with high craft immediately:

1. **Answer first** (`2026-01-01-starter-answer-first`): Verdict and action list first, details below, say each fact once.
2. **Verify before speaking** (`2026-01-01-starter-verify-first`): Check primary sources, date live facts, label guesses explicitly.
3. **Draft until confirm** (`2026-01-01-starter-draft-until-confirm`): Outbound emails stay drafts until you approve that exact draft; direct messages stay human.
4. **Build the tool on the second repeat** (`2026-01-01-starter-make-the-tool`): Turn recurring chores into tiny tested local scripts in `brain/tools/` instead of fragile prompt loops.
5. **Super KISS** (`2026-01-01-starter-super-kiss`): Tighten and delete before adding; lead with one clear 80/20 pick.
6. **Guard attention; fewer, better things** (`2026-01-01-starter-guard-attention`): Sweep feeds eyes-only so your hands and eyes stay free to explore, create, and choose.

## Precedent, Not Dogma
Every starter principle includes `Limits:` and `Counterexample:`. Whenever a starter nudge does not fit you, tell your AI directly — it will log your real preference with `khudi append` and mark the starter entry `status: superseded`.
