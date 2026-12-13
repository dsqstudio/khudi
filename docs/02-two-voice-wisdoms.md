# 02 · Two-Voice Wisdoms (L0 / L1 / L2)

Human memory gets distorted when an AI flattens your words into its own paraphrase. Over a few weeks, small paraphrases drift into confident guesses about what you "always prefer".

Khudi prevents that drift by separating **your voice** from **the agent's read** across three tiers of plain Markdown files.

## The Three Tiers

| Layer | File | Cap | When loaded | Purpose |
|---|---|---|---|---|
| **L0** | `WISDOM.md` | ≤15 principles | Always, before planning | Cross-cutting principles with `From:`, `Limits:`, and `Counterexample:` |
| **L1** | `playbooks.md` | ≤20 lines per task | Before acting in that task | Task-specific guidance (`drafting-comms`, `building-tools`, `money-purchases`, etc.) |
| **L2** | `log.md` | Unbounded | Retrieved on demand via `khudi hydrate` | Append-only canonical record of every decision, taste, correction, and hard rule (`meta: rule`) |

Alongside them sit `index.md` (tag, task, and cross-lane cluster map) and `dreams.md` (consolidation and synthesis history). Every line in `WISDOM.md`, `playbooks.md`, and `index.md` **must cite at least one real ID** from `log.md`. If a claim has no ID, it does not belong there.

## Anatomy of a Two-Voice Entry

```markdown
### 2026-09-14-new-math-new-art · Question stale frames before polishing them
meta: taste · task: global, building-tools, research-intel · scope: global · lanes: all · tags: craft, taste, curiosity, correction · people: — · status: active
by: builder-agent · source: chat turn 19 · supersedes: —

> "We need new math, like we need new art, like we need new gods" — User
**Context:** Originated while building a reusable starter architecture across local projects.
**Call:** Step back and question cramped assumptions before spending a week polishing a derivative wrapper.
**Why:** Worked miss: two sessions were spent tuning a complex template when one fresh structure solved the real pain in an hour.
**Roads not taken:** Adding configuration knobs on top of a rigid starter kit just because that is what existing tools do.
**Watch for:** Novelty for its own sake when a boring, battle-tested Unix or stdlib tool already fits the job.
**Wisdom:** Originality at the premise, radical simplicity in execution.
**Limits:** Applies when existing tools feel tired; never invent custom plumbing where standard SQLite or plain Markdown already wins.
**Counterexample:** Standard SQLite FTS5 for `khudi hydrate` instead of rolling a bespoke retrieval engine from scratch.
**Read:** *Builder-agent's read, interpretation, not the user's words.* Tension to watch: user has high appetite for fresh first-principles designs, yet rejects unnecessary complexity the moment a simpler 80/20 exists.
```

Notice the hard boundary:
- **Quote, Call, Why, Roads not taken, Watch for, Wisdom** belong to **you**, recorded faithfully from what you said or decided.
- **Read** is explicitly labelled as **the agent's interpretation**, never disguised as your words and never treated as ground truth over your quotes or active `meta: rule` entries.

## Append-Only Integrity & Supersession

- **Workspace scope (`scope:` + `**Context:**`):** entries carry `scope: global` for habits that apply everywhere, or `scope: repo/<name>` with a short `**Context:**` line when a call came from a specific repo so rules never poison other projects while still allowing cross-pollination when relevant.
- **Single write path:** `khudi append` validates every required field and appends atomically with exclusive file locking (`flock`) so concurrent sessions never corrupt `log.md`.
- **Never delete or rewrite old calls:** when your thinking evolves, append a new entry with `supersedes: <old-id>`, and flip *only* the old entry's `status: active` line to `status: superseded`.
- **Automated guardrails (`khudi lint`):** verifies entry format, unique IDs, `supersedes:` integrity, citation validity, L0 (`≤15`) and L1 (`≤20` per section) caps, dollar-amount stripping in `log.md`, sync-conflict copies, and a host-local SHA-256 baseline ensuring earlier lines stay immutable.
