# 03 · Dreaming (NREM Consolidation & REM Synthesis)

An unbounded `log.md` keeps your full history safe, yet raw logs alone do not fit cleanly inside a prompt window. Inspired by complementary learning systems in neuroscience (fast episodic capture paired with slow offline replay), Khudi uses **Dreaming** passes to distil raw calls into living judgement.

**Always a separate, self-reflective pass:** Dreaming never runs inline during the middle of live task work. It is a dedicated reflection pass over everything accumulated since the last check (new `log.md` entries, chat corrections, transcripts, and friction) so day-to-day execution stays fast and focused.

## How Cron-Free Dreaming Nudges Work
You do not need a background daemon or external cron scheduler to keep Dreaming alive. Whenever `khudi hook`, `khudi hydrate`, or MCP `khudi_hydrate` runs, Khudi compares active entries in `log.md` against the latest `## YYYY-MM-DD` pass in `dreams.md`. Once **7+ days** pass with unread entries or **5+ new entries** build up, it appends a concise footer nudge asking the agent to offer a separate Dreaming pass (alongside a 24-hour cached upstream `./khudi update` check).

## Three Modes of Dreaming

### 1. NREM Consolidation (Weekly + Same-Day After Corrections)
1. **Index every orphan:** assign consistent tags and tasks in `index.md` so no active `log.md` entry is invisible to search.
2. **Fold into L1 (`playbooks.md`):** once two or more entries agree (or you lock a rule), distil a crisp line into the matching task section, citing `(from: id1, id2)`. Keep each section at or below 20 lines.
3. **Resolve contradictions like case law:**
   - **Overruled:** mark the old entry `status: superseded` and cite `(overrules: old-id)` on the live playbook line.
   - **Distinguished:** keep both entries active and state clearly when each applies (for instance, casual DMs vs. formal operational emails).
   - **Unresolved:** surface the tension in `dreams.md` and ask you **one** direct question instead of guessing.
4. **Draft L0 (`WISDOM.md`) updates:** propose merges or downward moves to `playbooks.md` so `WISDOM.md` stays at or below 15 principles without losing a single historical decision.
5. **Meta-analyse steering signals:** review recent chats not to summarise topics, but to spot rhetorical *"why did this fail?"* generalisations, repeat-miss escalations, quiet praise worth protecting, and pendulum shifts.

### 2. REM Creative Synthesis (Lateral Connections)
After NREM leaves the store tidy, look sideways across unrelated lanes and months:
- **Zettelkasten `"see also"` clusters:** connect entries across completely different domains (for instance, smart purchasing and software architecture) that share an underlying principle, with one sentence explaining *why*.
- **Friction hunting:** spot recurring complaints or manual steps across recent entries and propose a concrete local script (`make-the-tool`) or workflow simplification.
- **Proposals only:** REM writes ideas under `### Proposals` in `dreams.md`. It never silently rewrites `WISDOM.md` or your skills behind your back.

### 3. Seed Dreaming (Liberating Past History)
When you run `./khudi import` on a ChatGPT export, Claude export, or Markdown folder, Khudi writes `import-staging.md` inside `brain/` with secrets and contact details scrubbed. A Seed Dreaming pass walks that file, turns real decisions, corrections, and tastes into clean `log.md` entries via `./khudi append`, and builds your starter `index.md` and `playbooks.md`.

## Research Lineage
Khudi's memory and Dreaming design brings together eight well-tested ideas without unnecessary ceremony:
- **Complementary Learning Systems** (McClelland, McNaughton & O'Reilly): fast episodic capture (`log.md`) paired with slow interleaved replay into general structure (`WISDOM.md` / `playbooks.md`).
- **Sleep Replay** (Diekelmann & Born): consolidation reorganises memory around behaviourally relevant corrections and rules rather than raw storage.
- **Zettelkasten**: atomic entries, stable IDs, cross-domain `"see also"` links that explain *why*, and `index.md` structure notes.
- **Stare Decisis** (case law): stand by precedent, `distinguish` contexts, or `supersede` openly rather than erasing history.
- **Pattern Language** (Christopher Alexander): named, revisable problem-solution playbooks scoped to when they apply.
- **Generative Agents** (Park et al.): retrieved stream plus reflections that explicitly cite source memories, with recency decay turned off by default so old locked rules never fade.
- **MemGPT**: compact always-loaded L0 context (`WISDOM.md`) plus external memory paged cleanly on demand via `khudi hydrate`.
- **Architecture Decision Records (ADRs)**: short, immutable records whose IDs are never reused and whose reversals point back cleanly.
