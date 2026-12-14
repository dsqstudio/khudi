---
name: smart-recall
description: >-
  Use before planning, drafting, or advising: pair automatic hook hydration
  with targeted khudi hydrate / MCP queries, vary query facets across multi-turn
  chats so short follow-ups do not starve recall, scope queries with workspace
  scope: tags, trace supersedes pointers, and cite active IDs relied upon.
---
# Smart Recall (Hydration, Query Variety & Workspace Scoping)

The 15-principle cap on `WISDOM.md` (L0) is a context-budget ceiling, not a storage limit. Everything decided lives forever in `log.md` (L2), `playbooks.md` (L1), `skills/`, and `tools/`, paged in dynamically on demand.

## 1. Automatic + Manual Hydration Discipline

1. **Read L0 (`WISDOM.md`) & matching L1 (`playbooks.md`):** check global principles (including `Limits:` and `Counterexample:`) and the `## <task>` playbook section for your current work.
2. **Automatic turn hydration (`khudi hook`):** on each prompt, `khudi hook` automatically syncs the brain into SQLite FTS5, searches active entries, and injects compact context (`<khudi-context>`) plus any Dreaming/Backup/Update nudges.
3. **Manual deep hydration (`khudi hydrate` / MCP `khudi_hydrate`):** whenever you start planning, switch topics mid-chat, draft external copy, or build a tool, run an explicit targeted query:
   ```bash
   khudi hydrate "<topic or question>" --task <task-slug> --scope repo/<name> --limit 8
   ```
4. **Offline `rg` fallback:** if CLI/MCP tools are unavailable, inspect `index.md` (`rg -n '^- \*\*(tag1|tag2)\*\*' index.md`), pull the matching `### <id>` blocks from `log.md`, and verify `status:` + `supersedes:`.

## 2. Multi-Turn Query Variety (Prevent Recall Starvation)

- **Why short follow-ups starve recall:** turns like `"yes"`, `"fix that"`, or `"run tests"` carry almost no topic keywords. `khudi hook` automatically blends the last 1–2 substantive turn queries and tracks `seen_ids` / `recent_ids` to damp recently displayed non-rule entries (while keeping active local `meta: rule` entries pinned).
- **Manual query variety:** when calling `khudi hydrate` across a multi-turn investigation, **vary your query facets** instead of repeating the identical string:
  - Turn 1 (framing): `"draft external invoice email"` `--task drafting-comms`
  - Turn 2 (gates & edge cases): `"html wrapper task clocks 401 fallback"` `--task drafting-comms`
  - Turn 3 (verification): `"read-back verify positive control"` `--task building-tools`

## 3. Workspace Context Scoping (`scope:` / `--scope`)

Rules from one codebase or project must never silently hijack unrelated chats, while genuine universal habits should still transfer cleanly:
- **Tagging (`two-voice-wisdoms`):** mark cross-cutting habits `scope: global`, and mark repo- or project-bound calls `scope: repo/<name>` (with a `**Context:**` line).
- **Scoped retrieval:** pass `--scope repo/<name>` (or let `khudi hook` auto-detect it from your current git repo/cwd).
- **How scoring handles scope (`SQLiteFTSStore`):**
  - Matching `scope` gets a strong local boost (`+2.2`).
  - `scope: global` gets a clean baseline boost (`+0.5`).
  - Entries anchored to a **different** specific `scope:` are damped (`0.55x`) and badged `[other workspace: <scope> — verify applicability before applying]` so useful cross-pollination can happen safely without overriding local workspace rules.

## 4. No Recency Decay, Citation & Departure Rules

- **Recency decay is off by default:** old locked rules never fade with time. Staleness is handled strictly by `status: active` vs `status: superseded`, with date used only as a tiebreaker.
- **Cite active IDs:** reference the `YYYY-MM-DD-slug` IDs you rely on in reasoning, plans, and handoffs.
- **Precedent vs law:** you may depart from a `wisdom`, `decision`, or `taste` entry if a genuinely better option exists, as long as you state clearly *why*. Never depart from an active `meta: rule` without the user's explicit instruction in the current turn.
- **Primary-source check:** a recalled log entry is a pointer; open its `source:` before acting on high-stakes or outward calls (`verify-first`).
