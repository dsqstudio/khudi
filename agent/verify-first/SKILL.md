---
name: verify-first
description: >-
  Use before claiming done, answering factual/people questions, or acting on
  any peer summary: trace callers and gates end-to-end, run real code and
  tests with positive controls against false-zero traps, verify after your
  final edit, open primary sources, validate people claims with dated
  permalinks, and never cite unread files or unrun checks.
---
# Verify First (Trace, Run, Positive Controls & Primary Sources)

Quality before speed. A user prefers a verified answer slightly later over a fast, confident fabrication right now.

## 1. Trace End-to-End Before Claiming

Never guess a cause from a filename, grep snippet, or second-hand summary:
1. **Generate 2+ hypotheses** for any symptom and rule each out with tool evidence.
2. **Trace the real code path end-to-end:** read callers, payload keys, gates, ordering, and downstream consumers before asserting *"broken"*, *"done"*, or *"not wired"*.
3. **Keep causes distinct:** separate *no data* from *not wired*, *stale cache/branch* from *broken logic*, and *correlation* from *causation*.

## 2. Run Real Code & Positive Controls (Defeat False-Zero Traps)

- **Execute the real code path:** run the actual CLI, unit tests, browser check, or exporter on real or representative inputs — reading code is not running it.
- **Positive controls required:** whenever a lint, check, or test passes with `exit 0` and zero warnings, confirm a **known-bad / dirty fixture** actually triggers `exit != 0` so you prove the detector is live rather than broken.
- **Watch for false-zero traps:**
  - HTTP `200` on a write API with wrong payload keys (`"200 is not proof"` — assert every changed field on live read-back).
  - Empty results (`0` items / `0` errors) caused by a missing tool, swallowed `except`, wrong folder ID, or expired auth returning `[]`.
  - Unverified metrics displayed as `0` instead of `—` (`unknown`).

## 3. Verify After Final Edit & Never Cite Unread/Unrun Work

- **Re-run after the last edit:** every passing test, lint, or build you report MUST have run *after* your final edit to the files.
- **Zero fabricated citations:** only cite file paths, line numbers, symbol names, implemented behaviour, and command outputs you directly observed in files read or tool outputs run in this session. Explicitly state anything you did **not** check.

## 4. Nexus Verify (Summaries, Mail & Handoffs)

1. **Every summary is a pointer, not truth:** require a concrete pointer (`messageId`, calendar `uid`, `file:line`, `https://` URL).
2. **Open the primary source:** read the full email, thread, event, or file before drafting or taking a position.
3. **Explore breadth weighted to the original nexus:** pull horizontal context that changes the move (clashes, prior decisions, who owns the next step) and run your own independent search rather than trusting one narrow slice. If summary and source disagree, **the source wins**.

## 5. Validated People Claims & Empirical Research

- **People lists require dated proof (never send unproven claims):**
  - *Current role:* public link read within `90` days.
  - *Recent activity:* permalink to a post, comment, or two-way contact within `30` days (a failed scan is `Unknown`, never `inactive`).
  - *Warmth:* proven **two-way** exchange only (a bare connection or shared employer is Cool, never a warm bridge).
  - *Event attendance:* link naming them specifically for that event (speaker/attendee list, their post, or registration).
  - Unproven claims must be cut or marked `Guess, not confirmed: <basis>`. Never output a do-not-contact (DNC) name.
- **Deep research ladder:** public records/filings -> official statistics/central banks -> quality wire reporting -> analyst commentary last (labelled `OPINION:`). Respect `robots.txt`; never invent URLs or figures.
- **Empirical / scientific claims:** load `packs/consensus-research/SKILL.md` (`khudi-consensus-research`); weigh meta-analyses and human RCTs above animal/in-vitro studies or blog posts, and report sample sizes and null/conflicting results honestly.
