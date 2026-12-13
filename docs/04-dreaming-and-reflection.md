# 04 · End of Week 1: Dreaming & Self-Correction

By Friday of your first week, you have corrected your AI four or five times, made a couple of design decisions, and logged a handful of preferences in `log.md`. Leaving those entries scattered forever in a raw log works up to a point, yet the real leap in quality happens when your AI steps back and reflects on the pattern across them.

In Khudi, that reflection pass is called **Dreaming**, and it follows one strict rule: **Dreaming always runs separately from live task work.** When you are trying to ship code or send an important reply, your AI should stay fast and focused on the task in front of it rather than reorganising its own memory mid-turn.

## How Cron-Free Nudges Tell You When Dreaming Is Due

You do not need background daemons or `crontab` jobs to keep reflection running on schedule. Every time `khudi hook`, `khudi hydrate`, or MCP `khudi_hydrate` runs, Khudi compares the active entries in `log.md` against the most recent `## YYYY-MM-DD` heading in `dreams.md`.

Once **7 or more days** pass with unread entries, or **5 or more new entries** accumulate since the last pass, Khudi quietly adds a footer nudge:

```text
[khudi] Dreaming due (6 new entries since last pass)
```

Your always-on rule tells your AI to pause, mention that a Dreaming pass is ready, and run it cleanly as a dedicated reflection turn (`agent/dreaming/SKILL.md`) whenever you say yes.

## Inside a Dreaming Pass

Each reflection pass moves through two calm phases, documented in `dreams.md` so you can audit every change.

### 1. NREM Consolidation (Turning Raw Notes Into Judgement)

NREM reads everything that arrived since the previous pass (new `log.md` entries, friction points, and recent session corrections) and cleans up the structure:

1. **Index every orphan:** tags and cross-links every unindexed active entry inside `index.md` so search never misses it.
2. **Fold repeated patterns into `playbooks.md` (L1):** once two or more entries point the same way, or you explicitly lock a `meta: rule`, Dreaming writes a concise playbook line citing `(from: id1, id2)` while keeping each task section at or below 20 lines.
3. **Resolve contradictions like case law:** when two decisions appear to clash, your AI chooses one of three honest paths instead of quietly picking a favourite:
   * **Overruled:** marks the old entry `status: superseded` and records `(overrules: old-id)` on the updated playbook line.
   * **Distinguished:** keeps both active and clarifies the boundary (for instance, casual team Slack notes versus external client letters).
   * **Unresolved:** flags the open tension in `dreams.md` and asks you **one** direct question so you decide.
4. **Propose updates to `WISDOM.md` (L0):** drafts tight merges when two principles overlap so `WISDOM.md` stays at or below 15 cross-cutting principles.
5. **Meta-analyse steering signals:** looks between the lines of recent corrections to catch *"why does this keep failing?"* generalisations, repeat-miss escalations, quiet praise worth preserving, and sudden swings where a rule swung too far.

### 2. REM Creative Synthesis (Looking Sideways)

Once NREM leaves your rules tidy, REM asks a more interesting question: *what connects across different parts of your life?*

* **Zettelkasten `"see also"` links:** pairs entries from unrelated lanes (for example, how a 48-hour cooling rule in personal purchasing mirrors avoiding premature dependencies in code) with one clear sentence explaining why.
* **Friction hunting:** notices chores you complained about twice in different chats and suggests one concrete `make-the-tool` script or simplification.
* **Proposals only:** REM writes ideas under `### Proposals` in `dreams.md`. It never silently rewrites `WISDOM.md` or edits your skills behind your back.

### 3. Seed Dreaming (On Day 0)

When you run `khudi import` on existing ChatGPT, Claude, or local harness transcripts, **Seed Dreaming** runs that same careful lens over `import-staging.md`. It filters out one-off chit-chat and turns genuine recurring standards into cited `log.md` entries so Week 1 feels like Month 2 from the start.

## Where These Ideas Come From

Although Dreaming stays light enough to run on plain Markdown files, its design draws on eight proven ideas across cognitive science, software architecture, and law:

* **Complementary Learning Systems** (McClelland, McNaughton & O'Reilly): pairing fast episodic capture (`log.md`) with slower interleaved consolidation into general judgement (`playbooks.md` and `WISDOM.md`).
* **Sleep Replay** (Diekelmann & Born): reorganising memory around meaningful corrections rather than hoarding raw transcripts.
* **Zettelkasten:** stable entry IDs, explicit `"see also"` explanations, and `index.md` cluster notes.
* **Stare Decisis (Case Law):** respecting precedent, distinguishing contexts when both apply, and superseding overruled rules openly without erasing history.
* **Pattern Language** (Christopher Alexander): crisp, revisable problem-solution playbooks scoped to real contexts.
* **Generative Agents** (Park et al.): reflections that cite concrete memory IDs, with recency decay disabled on hard rules so your locked standards never quietly fade over time.
* **MemGPT:** keeping always-loaded core wisdom compact while paging deep memory on demand through `khudi hydrate`.
* **Architecture Decision Records (ADRs):** immutable, numbered decisions whose reversals point explicitly back to what changed.

With memory and reflection working smoothly underneath, you are ready to put Khudi's everyday packs to work across relationships, research, writing, and calm attention in [Chapter 05 · Everyday Superpowers](05-everyday-superpowers.md).
