# 04 · End of Week 1: Dreaming & Self-Correction

By Friday of your first week, you have corrected your AI four or five times, made a couple of design decisions, and logged a handful of preferences in `log.md`. Leaving those entries scattered forever in a raw log works up to a point, yet the real leap in quality happens when your AI steps back and reflects on the pattern across them.

In Khudi, that reflection pass is called **Autonomous Dreaming**, and it follows one strict rule: **Dreaming always runs separately from live task work.** When you are trying to ship code or send an important reply, your AI should stay fast and focused on the task in front of it rather than reorganising its own memory mid-turn.

## Autonomous Cadence & State Tracking (`khudi dream`)

Dreaming runs autonomously without waiting for manual prompting:

* **Nightly pass (~18:10 local):** processes new `log.md` entries, session corrections, and fresh friction signals accumulated since the last cutoff.
* **Sunday full pass:** runs a broader consolidation across L1 `playbooks.md`, `index.md`, and cross-lane patterns, plus a weekly FYI summary to you.
* **Same-day correction passes:** when a sharp correction lands during live work, a separate reflection turn folds it in before it repeats.

Khudi tracks every pass in `~/.khudi/dream-state.json` (`last_attempt`, `last_success`, `cutoffs`, `handed_back`) via the `khudi dream` subcommand:

```bash
khudi dream --status                  # inspect last attempt, last success, cutoffs, and uncovered evenings
khudi dream --mark-done               # advance cutoffs only after a verified, clean pass
khudi dream --handback "<reason>"     # hand back cleanly (for example if a cron runner lacks transcript access)
```

One strict safety invariant governs `khudi dream`: **failed or handed-back runs never advance cutoffs.** If an automated runner lacks access to transcripts, it hands back cleanly (`N evenings uncovered`) rather than pretending the night was processed.

Between scheduled runs, `khudi hook` and `khudi hydrate` also monitor `dreams.md` and `log.md` and inject a footer signal when 7 or more days or 5 or more new entries accumulate, triggering a separate Dreaming pass (`agent/dreaming-autonomous/SKILL.md`).

## Inside an Autonomous Dreaming Pass

Each reflection pass moves through calm, auditable phases documented in `dreams.md`, backed by `agent/wisdom-distillation/SKILL.md` and `agent/negative-space-and-retro/SKILL.md`.

### 1. Human-Only Qualia Distillation & NREM Consolidation

The distillation pass filters strictly for real user and workspace behaviour (skipping bot chatter, one-offs, and thin notes), tracks hand-coded counts with verbatim examples, and applies **Four-Lens Qualia & Malalignment Meta-Analysis** (`agent/wisdom-distillation/SKILL.md`):

* Rather than logging brittle surface commands ("checkbox meta-analysis"), Dreaming reads for the human's **felt sense (qualia)**, **unspoken taste**, exact **agentic failure reflex** (such as literal compliance bias, taxonomic list-dumping without a mental model, or inside-baseball jargon), and **living polarity** before recording `**Read:**` and `**Became:**` outcome markers.
* Then it consolidates the log calmly:

1. **Index every orphan:** tags and cross-links every unindexed active entry inside `index.md` so search never misses it.
2. **Fold repeated patterns into `playbooks.md` (L1):** once two or more entries point the same way, or you explicitly lock a `meta: rule`, Dreaming writes a concise playbook line citing `(from: id1, id2)` while keeping each task section at or below 20 lines.
3. **Resolve contradictions like case law:** when two decisions appear to clash, the pass chooses one of three honest paths:
   * **Overruled:** marks the old entry `status: superseded` (or `supersedes: <id> (X clause only)` for a partial update) and records `(overrules: old-id)` on the updated playbook line.
   * **Distinguished:** keeps both active and clarifies the boundary (for instance, casual team chat notes versus external client letters).
   * **Unresolved:** flags the open tension in `dreams.md` and pings you **only** when a single unresolved contradiction genuinely needs your decision.
4. **Separate L0 Approver / Contrarian pass:** rather than letting the same turn quietly rewrite `WISDOM.md`, a separate L0 Approver/Contrarian pass reviews proposed L0 edits (`widen > add`, keeping `WISDOM.md` at or below 15 principles, backing up before any edit, and running a negative-space check for blind spots or over-corrections).

### 2. REM Synthesis & Negative-Space Auditing

Once NREM leaves your rules tidy, REM and `negative-space-and-retro` look sideways across lanes:

* **Zettelkasten `"see also"` links:** pairs entries from unrelated lanes (for example, how a 48-hour cooling rule in personal purchasing mirrors avoiding premature dependencies in code) with one clear sentence explaining *why*.
* **Layer Graduation & silent-zero checks:** audits what went quiet or stalled (`"0 items = verify emitter and probe"`), catches chores repeated twice across chats, widens existing rules before adding new ones, and graduates mature domain clusters (`3+` related rules/entries, `2+` scripts in `brain/tools/`, or an L1 playbook approaching 20 lines) into self-contained, zero-context portable **Layers** (`skills/` + `tools/` + `tests/`).

### 3. Seed Dreaming (On Day 0)

When you run `khudi import` on existing transcripts, **Seed Dreaming** applies `wisdom-distillation` over `import-staging.md`. It drops bot chatter and one-off chit-chat and turns genuine recurring standards into cited `log.md` entries so Week 1 feels like Month 2 from the start.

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

With memory and autonomous reflection working smoothly underneath, you are ready to put Khudi's everyday packs to work across relationships, research, writing, inbox triage, and calm briefings in [Chapter 05 · Everyday Superpowers](05-everyday-superpowers.md).
