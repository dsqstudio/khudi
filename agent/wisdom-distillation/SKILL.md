---
name: wisdom-distillation
description: >-
  Use during Seed Dreaming, transcript backfills, or reflection passes to distil
  durable user wisdoms without leakage or noise: filter to real human voice,
  code steering signals with hand-verified counts, write explicit skip lists,
  redact private details, fix malformed blocks via -v2, handle partial
  supersedes, record Became outcome markers, and emit per-role briefs.
---
# Wisdom Distillation (General Extraction Method)

Turn raw conversation transcripts and workspace activity into high-signal, privacy-safe `log.md` entries and reflection syntheses. Never write a one-person summary into reusable doctrine: extract the **method**, never someone else's private specifics.

## 1. Human-Only Filter (Strip Noise First)

Before coding any pattern, strip out:
- Inter-agent relays, group-room prompts, and swarm handoffs.
- Automated cron/heartbeat dumps, tool stdout, and stack traces.
- Echoes of built-in agent memory lines.

Read **only** the real human user's direct messages alongside the real workspace outcome (diff, mail, calendar, or file state).

## 2. Hand-Coded Counts + Verbatim Examples

When auditing a window of transcripts:
1. **Code steering signals by hand while reading** (never rely on raw keyword grep counts alone; report hand-coded counts and mark any regex count strictly as a secondary cross-check):
   - **Rhetorical `"why"` + generalise:** *"Why did this fail? Make that a rule everywhere."* -> turn one incident into a cross-task guardrail.
   - **Escalation markers:** repeated `"???"`, *"once again"*, terse impatience -> marks a **repeat miss** where an existing rule was ignored or under-enforced.
   - **Short praise:** *"Thank you. Better."*, *"Good data."* -> lock in what worked so later passes do not over-correct away from it.
   - **Pendulum swings:** structural reversals over time (too noisy -> too quiet -> balanced); keep the newest call active and mark the overruled one `status: superseded`.
2. **Audit classic failure roots:** asserting without opening primary sources, schedule/horizon drift, silent standing work (watches stopping quietly), unread skills, and bot-shaped output leaking internal jargon.
3. **Quote verbatim:** put exact user words in `> "Exact quote, typos kept" — User`. If paraphrased across a relay or redacted heavily, use `quote: house text` + `**Memo text:** …` or `quote: none on file` — **never** fabricate a user quote.

## 3. Explicit Skip Lists (Prevent Re-Reading & Duplicate Noise)

Every distillation pass records what it inspected and **explicitly skipped** in `dreams.md` (or the pass report) under four named buckets:
- **Skipped — too thin:** brief acks (`"ok"`, `"thanks"`), casual small talk, or vague taps with no generalisable rule.
- **Skipped — one-off:** single-errand logistics, ephemeral lookups, or one-time booking/date tweaks.
- **Skipped — already logged:** matches an active `log.md` ID; note the reinforcement without creating a duplicate entry.
- **Skipped — privacy / DNC:** do-not-contact entries or intimate/sensitive personal matters that do not yield a safe general rule.

## 4. Strict Redaction Rules

- **Strip before writing:** dollar amounts and balances (unless the number *is* the decision, marked `meta: … · money: <why>`), card/account digits, API keys/tokens, home/street addresses, emails, phone numbers, and all do-not-contact (DNC) names.
- **Distil private lanes to structural truth:** for sensitive domains (health, personal finance, relationships), record only the behavioural or operational lesson in neutral language, stripping bodily, medical, holding, or intimate specifics.
- **Fail closed:** run `khudi lint --leak-check` after every pass.

## 5. `-v2` Format Fix Protocol (Never Edit Frozen History)

Because `log.md` is append-only (enforced by SHA-256 baseline in `khudi lint`), **never** edit an earlier malformed block in place:
1. Leave the malformed block untouched (except flipping `status: active` -> `status: superseded` if it has a valid `meta:` line).
2. Append a clean `<original-id>-v2` entry via `khudi append` preserving the exact user quote and decision call cleanly.
3. Set `supersedes: <original-id>` (or `supersedes: —` if the earlier block had no parseable `### YYYY-MM-DD-slug` heading, noting the free-form block in `dreams.md` and `index.md` under `## Superseded`).
4. Repoint all `index.md` and `playbooks.md` citations to `<original-id>-v2`.

## 6. Partial Supersede (`supersedes: <id> (<clause> only)`)

When a new decision overturns only **one clause** of an earlier entry (for example changing a polling cadence or one channel) while the rest of the entry stays valid:
- In the new entry's `by:` line, write: `supersedes: <old-id> (<clause> clause only)`.
- Leave `<old-id>` as `status: active` in `log.md` (`khudi lint` recognises the word `only` inside parentheses and keeps `<old-id>` active).
- Record the partial scope explicitly in `index.md` under `## Superseded` (for example `- **<old-id>** (<clause> clause only) -> overruled by <new-id>; rest stands active`).

## 7. `**Became:**` Outcome Markers & Per-Role `briefs/` Updates

- **`**Became:**` markers:** whenever a logged rule or decision is encoded into a script, pre-commit hook, skill section, or linter rule, record `**Became:** <path/to/file § section or check>` on the entry (at append time, or in the follow-on `dreams.md` / `-v2` note) so doctrine stays linked to enforcement.
- **Hydration-gap -> per-role `briefs/` updates:** when distillation reveals that an agent missed an existing rule (a hydration gap) or that a role needs a focused update (such as an L0 proposal for the Chief of Staff or workflow tightening for the Builder), write a concise, cited file in `briefs/YYYY-MM-DD/<role>-brief.md` instead of pinging chat noisily or mutating `WISDOM.md` unilaterally.
