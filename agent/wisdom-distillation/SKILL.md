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

> **Gold-standard skill discipline (`State of Mind -> Hard Invariants -> Consumable Output Contract`):** strong models produce shallow, brittle rules when treated like step-following puppets. Read transcripts for human **qualia** and agentic failure patterns first, keep safety/format boundaries non-negotiable, and emit clean structured outputs (`log.md`, `index.md`, `dreams.md`, `briefs/`) that downstream tools and fresh agents consume effortlessly.

## 0. State of Mind: Real Qualia Meta-Analysis vs Checkbox Distillation

Checkbox meta-analysis captures a surface rule (*"never run X without asking"*) while missing **why the human felt rubbed the wrong way** and **what reflex inside the agent misfired**. Real distillation reads between the lines to understand the person's lived qualia so future agents align naturally on unseen tasks.

Apply all **four lenses** before logging any correction or taste signal:

1. **Felt Sense (Qualia):** What did the user actually experience right before writing? *(e.g. "This front page feels like an engineer flexing jargon at me", "We moved so fast I no longer trust we checked the dependency graph", "I see the noun list, not how the pieces connect.")*
2. **Unspoken Worldview & Taste:** What deeper aesthetic, clarity, or sovereignty standard made that friction visible? Humans rarely guard trivialities; irritation almost always protects a coherent core value.
3. **Agentic Failure Flavour:** Name the specific AI reflex that missed so a fresh agent recognises it early next time:
   - *Compliance bias / literalism:* treating a diagnostic question (*"Why is X here?"*) as a blunt deletion order without tracing downstream consumers.
   - *Taxonomic compression:* dumping every required noun/field to satisfy a checklist while omitting the connective mental model or flow diagram.
   - *Context-window narcissism (curse of knowledge):* writing insider acronyms for the current chat instead of a newcomer or a zero-context agent.
   - *Siloed decomposition:* optimising individual sub-files cleanly while missing cross-file synthesis at the system boundary.
   - *Local-patch drift:* fixing the named symptom on one line while leaving the same pattern broken nearby.
   - *Conversational overfitting (literal-echo bias):* echoing the user's most recent wording or specific anecdote straight back into a permanent rule or doc, instead of grasping the deeper intent and writing timeless, general guidance.
4. **Living Polarity (Tension, Not Dogma):** Humans rarely live on one rigid pole; they balance calibrated tensions *(e.g. calm simplicity on the front door alongside rigorous depth inside each skill; autonomous background maintenance alongside never breaking shared dependencies silently)*. Express that balance + boundary inside `**Read:**`; never flatten a living standard into brittle dogma.

### Worked Contrast (Fake Checkbox vs Real Qualia Meta-Analysis)

- **User quote:** *"Why do we have two separate draft folders here? And this milestone note lists six dates without showing which one blocks the launch."* (`Maya Lin`, `Harbour Lab`)
- **Fake checkbox entry (avoid):** `Call: Keep only one draft folder and list the launch-blocking date in milestone notes.` *(Overfits to today's surface nouns; teaches nothing to a brand-new task or folder.)*
- **Real qualia + failure-flavour entry (gold standard):**
  - `**Call:**` Trace downstream consumers before removing any queried folder, and pair every schedule or inventory list with a clear visual marker showing dependencies and blocking order.
  - `**Read:**` *Agent's read (interpretation, not the user's words).* Two agentic reflexes triggered friction here: literal compliance bias (treating a "why?" question as a delete command instead of investigating callers) and taxonomic compression (listing six raw items without showing motion or priority). User values both tidy structure and effortless visual hierarchy; never purchase brevity by stripping the causal link.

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
3. **Quote verbatim:** put exact user words in `> "Exact quote, typos kept" — User`. If paraphrased across a relay or redacted heavily, use `quote: house text` + `**Memo text:** …` or `quote: none on file`; **never** fabricate a user quote.

## 3. Explicit Skip Lists (Prevent Re-Reading & Duplicate Noise)

Every distillation pass records what it inspected and **explicitly skipped** in `dreams.md` (or the pass report) under four named buckets:
- **Skipped (too thin):** brief acks (`"ok"`, `"thanks"`), casual small talk, or vague taps with no generalisable rule.
- **Skipped (one-off):** single-errand logistics, ephemeral lookups, or one-time booking/date tweaks.
- **Skipped (already logged):** matches an active `log.md` ID; note the reinforcement without creating a duplicate entry.
- **Skipped (privacy / DNC):** do-not-contact entries or intimate/sensitive personal matters that do not yield a safe general rule.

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
- **Hydration-gap -> per-role `briefs/` updates:** when distillation reveals that an agent missed an existing rule (a hydration gap) or that a role needs a focused update (such as an L0 proposal for the L0 Approver / main interactive session or workflow tightening for a builder), write a concise, cited file in `brain/briefs/YYYY-MM-DD/<role>-brief.md` (indexed by `khudi hydrate`) instead of pinging chat noisily or mutating `WISDOM.md` unilaterally.
