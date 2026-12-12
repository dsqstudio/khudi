# 03 · Dreaming (NREM Consolidation & REM Synthesis)

An unbounded `log.md` keeps everything safe, yet raw logs alone don't scale cleanly in context windows. Inspired by complementary learning systems in neuroscience (fast episodic capture + slow offline replay), Khudi uses **Dreaming** passes to distil raw calls into living judgement.

## Three Modes of Dreaming

### 1. NREM Consolidation (Weekly + Same-Day After Corrections)
1. **Index every orphan:** assign consistent tags and tasks in `index.md` so no active `log.md` entry is invisible to retrieval.
2. **Fold into L1 (`playbooks.md`):** once two or more entries agree (or you lock a rule), distil a crisp line into the matching task section, citing `(from: id1, id2)`. Keep each section ≤20 lines.
3. **Case-law conflict resolution:**
   - **Overruled:** mark the old entry `status: superseded` and cite `(overrules: old-id)` on the live playbook line.
   - **Distinguished:** keep both entries active and state when each applies (for example, DMs vs formal letters).
   - **Unresolved:** flag the tension in `dreams.md` and ask you **one** clear question.
4. **Draft L0 (`WISDOM.md`) updates:** propose merges or downward moves to `playbooks.md` so `WISDOM.md` stays at or below 15 principles without losing a single past decision.

### 2. REM Creative Synthesis (Lateral Connections)
After NREM leaves the store tidy, look sideways across lanes and months:
- **Zettelkasten `"see also"` clusters:** connect entries across completely different domains (say, smart shopping and software architecture) that share an underlying taste, with one sentence explaining *why*.
- **Friction hunting:** spot recurring complaints or manual steps across recent entries and propose a concrete local script (`make-the-tool`) or workflow simplification.
- **Proposals only:** REM writes ideas under `### Proposals` in `dreams.md` — it never silently rewrites your Layer 0 principles or Layer 1 skills behind your back.

### 3. Seed Dreaming (Liberating Past History)
When you run `khudi import` on a ChatGPT export, Claude export, or Markdown folder, Khudi generates `import-staging.md` with candidate verbatim signals and secrets scrubbed. A Seed Dreaming pass walks that staging file, turns genuine decisions and tastes into clean `log.md` entries via `khudi append`, and builds your starter `index.md` and `playbooks.md`.

## Research Lineage
Khudi's memory and Dreaming architecture synthesises eight well-tested ideas while skipping bloated ceremony:
- **Complementary Learning Systems** (McClelland, McNaughton & O'Reilly): fast episodic capture (`log.md`) paired with slow interleaved replay into general structure (`WISDOM.md` / `playbooks.md`).
- **Sleep Replay** (Diekelmann & Born): consolidation reorganises memory around behaviourally relevant corrections and rules rather than raw storage.
- **Zettelkasten**: atomic entries, stable IDs, cross-domain `"see also"` links that state *why*, and `index.md` structure notes.
- **Stare Decisis** (case law): stand by precedent, `distinguish` contexts, or `supersede` openly rather than erasing history.
- **Pattern Language** (Christopher Alexander): named, revisable problem-solution playbooks scoped to when they apply.
- **Generative Agents** (Park et al.): retrieved stream plus reflections that explicitly cite their source memories (with recency decay turned off by default so old locked rules never fade).
- **MemGPT**: small always-loaded L0 working context (`WISDOM.md`) plus external memory paged cleanly on demand via `khudi hydrate`.
- **Architecture Decision Records (ADRs)**: short, immutable records whose IDs are never reused and whose reversals point back cleanly.
