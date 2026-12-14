---
name: starter-wisdoms
description: >-
  Reference guide to Khudi's eight inspectable, editable starter defaults
  seeded on khudi init: why each exists, how Two-Voice logging works with
  clean anonymised examples (Maya Lin, Jordan Patel, Harbour Lab), and how
  to bend, supersede, or replace any starter rule.
---
# Starter Wisdoms (Inspectable, Editable Baseline)

Most AI memory systems start completely empty and feel unhelpful for weeks. `khudi init` seeds **eight non-personal starter defaults** into `WISDOM.md` and `log.md` so your assistant operates with high craft on Day 0.

**These eight principles are a baseline, never dogma.** Every starter rule belongs to you to keep, refine, supersede, disable, or delete as your real preferences emerge.

---

## 1. The Eight Built-In Starter Defaults

1. **Answer first** (`2026-01-01-starter-answer-first`): Put the verdict and action list first, details underneath, and say each fact once.
2. **Verify before speaking** (`2026-01-01-starter-verify-first`): Check primary sources, date live facts, and label guesses explicitly (`agent/verify-first/SKILL.md`).
3. **Draft until confirm** (`2026-01-01-starter-draft-until-confirm`): Outbound emails stay drafts until the user approves that exact text; direct messages stay human (`agent/outbox-and-gates/SKILL.md`).
4. **Build the tool on the second repeat** (`2026-01-01-starter-make-the-tool`): Turn recurring chores into small tested scripts in `brain/tools/` instead of fragile prompt loops (`agent/make-the-tool/SKILL.md`).
5. **Super KISS** (`2026-01-01-starter-super-kiss`): Tighten and delete before adding; lead with one clear 80/20 recommendation.
6. **Guard attention; fewer, better things** (`2026-01-01-starter-guard-attention`): Sweep feeds eyes-only so your hands and eyes stay free to explore, create, and choose.
7. **Check peer-reviewed consensus on empirical claims** (`2026-01-01-starter-consensus-science`): Reach for Consensus (`consensus.app`) or primary meta-analyses and RCTs for health, nutrition, science, and psychology claims instead of blog lore (`packs/consensus-research/SKILL.md`).
8. **Khudi is yours: reshape it and back it up weekly** (`2026-01-01-starter-sovereign-ownership`): Bend or replace any starter default whenever it does not fit, and back up `~/.khudi/` weekly with tested restores (`packs/own-your-tech/SKILL.md`).

---

## 2. Two-Voice Logging Examples (Anonymised Baseline)

Khudi separates the **user's verbatim words** from the **agent's labelled interpretation (`**Read:**`)** in `log.md` (`agent/two-voice-wisdoms/SKILL.md`). Never blend the two voices.

### Example A — Capturing a Collaboration Taste
```markdown
### 2026-05-12-harbour-lab-draft-tone · Harbour Lab brief-first tone
meta: taste · task: clear-writing · scope: harbour-lab · lanes: all · tags: comms, tone, drafting · people: — · status: active
by: Maya Lin · source: chat · supersedes: —

> "When I write to Jordan Patel at Harbour Lab, skip the formal preamble — open straight with the test result and one concrete next step."

**Read:** *Agent's read — interpretation, not the user's words.* For external correspondence with Harbour Lab collaborators, lead with the verified outcome first and keep the ask to one clear action (`clear-writing`), keeping outbound messages as drafts until Maya approves.
```

### Example B — Partially Superseding a Starter Default
When a user narrows or overrides part of a starter rule, **celebrate the refinement**, log their exact preference via `khudi append`, add a scoped `supersedes:` clause, and leave the target `status: active` (only mark `status: superseded` when replacing an entire entry):

```markdown
### 2026-05-18-override-prose-over-bullets · Prose over bullets in design memos
meta: rule · task: clear-writing · scope: global · lanes: all · tags: style, writing · people: — · status: active
by: Maya Lin · source: chat · supersedes: 2026-01-01-starter-answer-first (bullet formatting clause only)

> "Actually, for design memos I prefer two tight narrative paragraphs rather than bullet lists — still keep the verdict in the first sentence."

**Read:** *Agent's read — interpretation, not the user's words.* Keep the verdict-first principle active, but use flowing short paragraphs rather than bullets when drafting design memos; mark only the bullet-formatting expectation on `2026-01-01-starter-answer-first` superseded.
```

---

## 3. How to Bend, Override, or Remove Any Starter Rule
- **Supersede a rule:** tell your agent *"Update my preference on X"*, log the verbatim decision with `khudi append`, and set `status: superseded` (or a scoped `supersedes:` line) on the superseded entry.
- **Shadow a Shared skill:** place your own version in `~/.khudi/profiles/<name>/brain/skills/<skill-name>/SKILL.md` and run `khudi sync`.
- **Disable a skill:** add it to `disabled_skills` in `~/.khudi/khudi.toml` and run `khudi sync`.
- **Build a custom domain package:** move specialised workflows into your own Layer (`packs/layer-authoring/SKILL.md`).
