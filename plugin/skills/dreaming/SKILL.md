---
name: dreaming
description: >-
  Use on a weekly cadence, the same day after any user correction or locked rule,
  or after importing history (Seed Dreaming) to run NREM consolidation (tags,
  index, playbooks, case-law tensions, L0 drafts, steering meta-analysis) and
  REM creative synthesis (cross-lane clusters and tool/workflow proposals) in
  dreams.md.
---
# Dreaming (NREM Consolidation + REM Synthesis)

Raw logs capture every moment; Dreaming turns raw episodes into structured, retrievable judgement without losing detail. Run weekly (for example Sunday evening local time), the same day after any correction or rule lock, and after `khudi import` (**Seed Dreaming**).

**Separate, self-reflective pass:** never run Dreaming inline in the middle of live task work. Dreaming is a dedicated reflection pass over everything since the last check (new `log.md` entries, transcripts, corrections, and friction) so live execution stays crisp and uncluttered.

## Phase 1 — NREM Consolidation (organise, verify, meta-analyse)
Input: new `log.md` entries since the last pass, plus a full scan for clashes or drift.

1. **Normalise tags & fix orphans:** ensure every active `log.md` entry appears in `index.md` under consistent tag and task vocabulary (keep a clean tag vocabulary and tag families at the top of `index.md`).
2. **Fold into L1 (`playbooks.md`):** promote a pattern into its `## <task>` section once **2 or more entries** agree, or once the user states it as a **rule**. Keep each section **≤20 lines**; overflow stays in `log.md` for `khudi hydrate`. Every bullet ends `(from: id, id)`.
3. **Resolve contradictions (case-law style, never delete):**
   - **Overruled:** newer entry sets `supersedes: <old-id>`, old entry has `status: superseded`. Playbook lines cite the live entry and mark `(overrules: <old-id>)`.
   - **Distinguished:** both entries stay active when each applies to a different context (e.g. DMs vs formal letters); state the split explicitly `(from: id1, id2; distinguishes: …)`.
   - **Unresolved:** surface the tension in `dreams.md` and ask the user **one** clear question rather than guessing.
4. **Draft L0 (`WISDOM.md`) updates:** propose promotions, merges, or downward moves to `playbooks.md` to stay within the **15-principle cap**. Every principle needs `From:`, `Limits:`, and `Counterexample:`. Never promote to L0 silently without user sign-off.
5. **Check memory drift:** flag any built-in agent memory line that contradicts a newer `log.md` entry.

## How to Meta-Analyse Conversations (The Extraction Method)
When mining transcripts or imported chat history (`Seed Dreaming` or weekly review), do not merely summarise topics — extract **how the user steers**:

1. **Filter to direct user messages:** strip agent-to-agent relays, noisy tool output, and automated logs so you read the human's actual voice cleanly.
2. **Hunt for four steering signals:**
   - **Rhetorical "why" + generalisation:** (*"Why did this fail? Make that a rule everywhere."*) — turn the single incident into a durable cross-task rule.
   - **Escalation markers:** repeated `"???"`, *"Once again"*, frustration — these almost always mark a **repeat miss** where a rule needs to be named or tightened.
   - **Short praise signals:** (*"Thank you. Better."*, *"Good data"*) — confirm what landed so you protect it from future over-correction.
   - **Pendulum swings:** track structural shifts over time (e.g. too noisy -> quiet -> too silent -> balanced), keeping the latest turn active and marking the overruled rule `status: superseded`.
3. **Audit the three classic agent failure roots:**
   - **Asserting without opening:** trusting a summary or stale memory instead of reading the live file, mail, or web link.
   - **Schedule/diary drift:** missing phone/mail pivots or treating tentative placeholders as settled reality.
   - **Output shaped for the agent, not the human:** leaking internal IDs, jargon, hedged sycophancy, or burying the action below backstory.

## Phase 2 — REM Creative Synthesis (connect and propose)
After NREM leaves the store clean, look sideways across lanes and weeks:

1. **Cross-lane Zettelkasten clusters:** write `"see also"` clusters in `index.md` linking entries from different lanes that share a deep principle even when no keywords match, with one sentence explaining *why* they belong together.
2. **Spot recurring friction:** look for complaints, manual chores, or repeated tool workarounds across 3+ entries and propose a concrete local script (`make-the-tool`) or workflow tightening (merge/prune before adding).
3. **Propose — never mutate silently:** record REM insights and tool/L0 proposals under a `### Proposals` subheading in `dreams.md`. Proposals await the user's yes before altering Layer 0 or Layer 1 doctrine.

## Phase 3 — Seed Dreaming (after `khudi import`)
When liberating past conversations from `import-staging.md`:
- Apply the meta-analysis extraction method above: keep only genuine **decisions, corrections, stated tastes, and rules** — skip small talk and one-off lookups.
- Preserve the user's exact words in `> "…" — User`; if a preference is inferred from context without a crisp quote, mark `quote: none on file` and confirm naturally later (never as a batch quiz).
- Append verified entries with `khudi append`, then run NREM to build `index.md` and `playbooks.md`.

## Executable Dreaming Prompt (Run Verbatim on Every Pass)
When running a weekly Dreaming pass, a post-correction tidy, or Seed Dreaming on imported chats, execute this exact sequence from top to bottom:

```text
1. READ STATE: Load WISDOM.md, playbooks.md, index.md, the newest log.md entries (or import-staging.md), and the last 2 blocks of dreams.md.
2. FILTER TO HUMAN VOICE: Ignore noisy tool logs and inter-agent chatter; read the human's actual words verbatim.
3. CODE STEERING SIGNALS:
   - Rhetorical "why / did you not..." + generalise asks -> turn into a durable rule across tasks.
   - Escalation markers ("???", "once again") -> mark a repeat miss that needs a harder guardrail.
   - Short praise ("better", "clean") -> lock in what worked so future passes do not over-correct away from it.
   - Pendulum shifts -> keep the latest call active and mark the overruled entry status: superseded.
4. AUDIT THREE FAILURE ROOTS: Flag any instance where an agent (a) asserted without opening the live source, (b) drifted from the calendar/horizon, or (c) wrote in bot jargon instead of human clarity.
5. APPEND IN TWO VOICES: Log genuine new calls/tastes/rules via `khudi append` (exact user quote + Call/Why/Roads not taken/Watch for/Wisdom + clearly labelled `**Read:** *<Agent>'s read — interpretation, not the user's words.*`).
6. RESOLVE & COMPRESS (NREM): Tag every orphan in index.md, fold >=2-entry patterns or explicit rules into playbooks.md (<=20 lines/section, citing IDs), propose L0 promotions/moves in dreams.md (<=15 principles, each with From/Limits/Counterexample).
7. CONNECT LATERALLY (REM): Add Zettelkasten "see also" clusters in index.md with a 1-line "why" across unrelated lanes, and write concrete tool/workflow ideas under `### Proposals` in dreams.md.
8. VERIFY: Run `khudi lint` until exit 0 and `khudi hydrate "sanity check"`.
```

## Output & Verification
1. Write one dated `## YYYY-MM-DD …` block in `dreams.md` listing: added entries, `index.md` updates, `playbooks.md` changes, overruled/distinguished cases, unresolved tensions, and REM proposals.
2. Run `khudi lint` and confirm exit `0` (clean).
3. Refresh retrieval with `khudi hydrate "sanity check"` so the FTS5 index reflects the updated files.
4. **Vector upgrade trigger:** stdlib FTS5 is fast and dependency-free for hundreds of entries. Run a monthly 10-task recall spot-check; once `log.md` exceeds ~500 entries **or** ≥2 out of 10 relevant entries are missed by FTS5, implement or enable a vector backend behind the `BrainStore` interface in `khudilib/store.py`.
