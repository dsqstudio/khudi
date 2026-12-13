---
name: two-voice-wisdoms
description: >-
  Use before planning or acting in any lane, and whenever the user decides,
  corrects, locks a rule, or states a taste: read global wisdom plus your task
  playbook, retrieve past context of any age, and log new calls in two voices
  (user verbatim + labelled agent read) via khudi append.
---
# Two-Voice Wisdoms

Shared memory of how the user decides. The user's brain folder lives in Layer 2 (personal, never ships). Never hardcode a user's personal path inside a skill; resolve it via `khudi` (`~/.khudi/khudi.toml` or `KHUDI_DIR`).

## Layers
- `WISDOM.md` (**L0**): global wisdom, at most 15 principles, always loaded before planning. The cap is a context-budget limit; nothing is ever deleted to meet it. Overflow moves down to `playbooks.md`.
- `playbooks.md` (**L1**): task-specific wisdom, one `## <task>` section of 20 lines or fewer per task type.
- `index.md`: tag, task, and cross-lane cluster map to IDs.
- `log.md` (**L2**): canonical, append-only, unbounded log of individual calls.
- `dreams.md`: consolidation and creative synthesis changelog.

Every L0, L1, and `index.md` line must cite at least one ID that exists in `log.md`.

## Precedent, not dogma
Principles in `WISDOM.md` are precedent, not blind law. Every L0 principle carries:
- **From:** the `log.md` IDs that support it (at least two entries, or one entry plus the user saying "yes, that's a rule").
- **Limits:** where the principle stops applying.
- **Counterexample:** a real case where breaking it was right (or "none recorded yet" — writing counterexamples keeps wisdom honest instead of dogmatic).

When you lean on a principle, cite its IDs. When a genuinely better option breaks a principle, bring that option and say why. Hard rules (`meta: rule`) live in their enforcing memo as well as `log.md` and are never broken without the user's explicit word.

## Write (same turn, the agent that heard it)
Capture an entry whenever the user makes an explicit **decision**, **corrects** you (corrections are the highest-value entries), states a **taste** or general **wisdom**, or **locks** a rule ("always", "never", "from now on"). Skip one-off errands and routine task status. One call per entry.

```markdown
### YYYY-MM-DD-slug · Headline            (on an id clash, add -2, -3)
meta: <decision|taste|rule|wisdom> · task: <global|task-types> · scope: <global|repo/name> · lanes: <lane, all> · tags: <t1, t2> · people: <names|—> · status: active
by: <agent> · source: <chat turn / mail id / file:line> · supersedes: <id|—>
via: inbox-<host> merged <time>          (added on merge from a secondary host only)
> "Exact user quote, typos kept" — User  (or: quote: house text + **Memo text:** … / quote: none on file)
**Context:** What repo, project, or situation this arose in so another workspace does not adopt it blindly (omit if truly global).
**Call:** What was decided, in 1–2 clear lines.
**Why:** The reason the user gave (omit if none).
**Roads not taken:** Losing options kept alive so context isn't flattened (omit if none).
**Watch for:** Edge cases or triggers (omit if none).
**Wisdom:** Generalisable principle if one emerged (omit if none).
**Read:** *<Agent>'s read — interpretation, not the user's words.* Pattern observed across calls, never a personal judgement.
```

### Two-Voice discipline
- **User's voice:** Quote, Call, Why, Roads not taken, Watch for, and Wisdom come strictly from what the user said or chose. Never invent or tidy up a user quote.
- **Workspace scope (`scope:` + `**Context:**`):** Set `scope: global` for habits that apply everywhere, or `scope: repo/<name>` (plus a short `**Context:**` line) when a call came from a specific repo or workspace so it never poisons other projects — while still allowing thoughtful cross-pollination when relevant.
- **Agent's voice:** `**Read:**` is always labelled as interpretation (`*<Agent>'s read — interpretation, not the user's words.*`). Leave out any optional field you have no material for.
- **Strip before writing:** dollar amounts and balances (unless the amount *is* the decision, marked `meta: … · money: <why>`), card or account digits, API secrets, and any do-not-contact names.
- **Supersede, never edit:** newer user words win. Append a new entry with `supersedes: <old-id>`, then change *only* the old entry's `status: active` line to `status: superseded`. Never delete or rewrite history (except an explicit deletion request from the user).
- **Single write path:** always append with `khudi append` (which locks and validates the entry safely). Secondary hosts without direct sync write access append to `inbox-<host>.md` via `khudi append --inbox <host>`.
- **Built-in memory vs the log:** built-in agent memory holds only a one-line pointer plus the entry ID; `log.md` wins on any conflict.
- **No spam:** avoid logging more than ~5 routine entries a week per agent unless a real seed/correction wave is underway, and never notify the user just to announce a log write.
