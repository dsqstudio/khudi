---
name: two-voice-wisdoms
description: >-
  Use whenever reading, appending, or maintaining WISDOM.md (L0 <=15),
  playbooks.md (L1 <=20/section), log.md (L2), or index.md: enforce the
  Two-Voice separation (user verbatim vs labelled agent read), exact meta/by/
  supersedes/status fields, workspace scope metadata, tag taxonomy, and atomic
  khudi append writes.
---
# Two-Voice Wisdoms (L0 / L1 / L2 & Index Contract)

Shared memory of how the user decides. Personal brain files live in the **Private** tier (`~/.khudi/profiles/<name>/brain/`) and never ship in shared skills or layers. Resolve paths via `khudi` (`KHUDI_HOME`, `KHUDI_DIR`, or `khudi.toml`); never hardcode a user's home path inside a skill.

## 1. File Architecture & Hard Caps

| Tier | File | Cap / Rule |
|---|---|---|
| **L0 (Global)** | `WISDOM.md` | **At most 15 principles.** Always loaded. Every item starts `N. ` and cites `(from: YYYY-MM-DD-slug)` plus `Limits:` and `Counterexample:`. Overflow moves down to `playbooks.md` and is never deleted. |
| **L1 (Task)** | `playbooks.md` | **At most 20 non-empty lines per `## <task-slug>` section.** Every `- ` bullet ends `(from: id1, id2)` (and `(overrules: old-id)` if naming a superseded ID). |
| **Map** | `index.md` | Tag vocabulary, tag families, `## By tag`, `## By task`, `## People`, `## Superseded`, and `## See also` clusters (every `- ` bullet cites real `log.md` IDs; every active `log.md` ID must appear in `index.md`). |
| **L2 (Canonical)** | `log.md` | **Unbounded, append-only.** Earlier lines are protected by a SHA-256 baseline (`khudi lint`); the **only** permitted edit to an existing line is flipping `status: active` -> `status: superseded`. |
| **Changelog** | `dreams.md` | One `## YYYY-MM-DD ...` block per Dreaming pass. |

## 2. Canonical `log.md` Entry Schema (Exact Fields)

Append one entry per call the **same turn** the user decides, corrects you, states a taste/wisdom, or locks a rule (*"always"*, *"never"*, *"from now on"*). Skip one-off errands and routine status.

```markdown
### YYYY-MM-DD-slug · Short headline
meta: <decision|taste|rule|wisdom> · task: <global|task-slugs> · scope: <global|repo/name> · lanes: <lane, all> · tags: <t1, t2> · people: <names|—> · status: <active|superseded>
by: <agent> · source: <chat turn / mail id / file:line> · supersedes: <id|id (clause only)|—>
via: inbox-<host> merged <YYYY-MM-DDTHH:MM>
> "Exact user quote, typos kept" — User
**Context:** Repo, project, or situation bounds so other workspaces do not adopt blindly (omit if truly global).
**Call:** What was decided, in 1–2 crisp lines.
**Why:** Reason the user gave (omit if none).
**Roads not taken:** Rejected options kept alive so trade-offs stay visible (omit if none).
**Watch for:** Edge cases, triggers, or failure modes (omit if none).
**Wisdom:** Generalisable principle if one emerged (omit if none).
**Became:** Enforcing skill, script, or pre-commit check (omit if none).
**Read:** *<Agent>'s read — interpretation, not the user's words.* Pattern observed across calls, never a personal judgement.
```

- **ID clashes:** append `-2`, `-3` on same-day slug collisions.
- **Quote line:** must match one of three exact forms: `> "…" — User` (verbatim, never tidied), `quote: house text` followed by `**Memo text:** …`, or `quote: none on file`.
- **`via:` line:** added only by the inbox-merge routine when folding `inbox-<host>.md` from a secondary machine.

## 3. Two Voices Never Blended

- **User's voice:** Quote, Context, Call, Why, Roads not taken, Watch for, Wisdom, and Became come strictly from what the user said, chose, or approved. Never invent or polish a user quote.
- **Agent's voice:** `**Read:**` is strictly labelled (`interpretation, not the user's words.`) and describes system patterns only, never personal character judgements. Omit any optional field with no real material.

## 4. Workspace Scope & Tag Taxonomy

- **`scope:` field:** set `scope: global` for habits that apply everywhere, or `scope: repo/<name>` (plus `**Context:**`) for repo-specific rules so FTS5 hydration boosts them locally and damps them in unrelated repos (`smart-recall`).
- **Tag taxonomy (`index.md`):** keep tags lowercase kebab-case (`actions`, `clarity`, `cli`, `consensus`, `consent`, `dataviz`, `dreaming`, `email`, `kiss`, `privacy`, `proof`, `recall`, `rules`, `safety`, `sources`, `testing`, `tooling`, `verify`, `voice`). Group related tags into named **Tag families** at the top of `index.md` so searching any member surfaces sibling tags.
- **Standard task slugs:** `global`, `drafting-comms`, `outreach-intros`, `reporting-briefs`, `research-intel`, `building-tools`, `money-purchases`, `events-rooms`, `home-health`.

## 5. Privacy Strip, Superseding & Single Write Path

- **Strip before writing:** remove money amounts/balances (unless the amount *is* the decision, marked `meta: … · money: <why>`), card/account digits, API secrets, addresses, and any do-not-contact (DNC) names.
- **Supersede, never rewrite:** write the new entry with `supersedes: <old-id>`, then flip only the old entry's `status: active` -> `status: superseded`. For partial overrides, use `supersedes: <old-id> (<X> clause only)` so `<old-id>` stays active.
- **Single write path:** always write via `khudi append` (which acquires `flock` and validates all fields), or `khudi append --inbox <host>` on secondary devices. Built-in agent memory holds only a one-line pointer + ID; `log.md` wins on any conflict.
- **Anti-spam:** avoid logging trivial routine chatter; never interrupt the user just to announce a log write.
