---
name: smart-recall
description: >-
  Use before planning, drafting, or making a recommendation: load L0 wisdom,
  pull the relevant L1 playbook section, run khudi hydrate (or khudi_hydrate
  via MCP) to retrieve active L2 entries of any age, follow supersedes pointers,
  and cite the IDs you rely on.
---
# Smart Recall

The cap of 15 principles in `WISDOM.md` is a context-budget limit, not a memory limit. Everything important lives forever in `log.md`, `playbooks.md`, `skills/`, and `brain/tools/`, and is paged in on demand.

## Before acting (3 steps)
1. **Read `WISDOM.md` (L0):** global principles always in context. Check `Limits:` and `Counterexample:` before applying one blindly.
2. **Check `playbooks.md` (L1):** read the section matching your task type (e.g. `drafting-comms`, `building-tools`, `money-purchases`, `research-intel`, `events-rooms`, `home-health`).
3. **Hydrate context (`khudi hydrate` / MCP `khudi_hydrate` / `khudi hook`):**
   ```bash
   khudi hydrate "<your question or topic>" --task <task-slug> --scope repo/<name> --limit 8
   ```
   - `SQLiteFTSStore` scores matches using FTS5 BM25 relevance + workspace `scope:` boost + task/tag boost + importance (`rule` and `wisdom` outrank `taste`; recency decay is off by default so old locked rules never fade and date breaks ties only), while **automatically skipping `status: superseded` entries**.
   - **Cross-workspace awareness:** entries anchored to a *different* specific `scope:` are damped and clearly badged `[other workspace: <scope> — verify applicability before applying]` so useful lessons can still cross-pollinate safely without overriding local rules.
   - **Multi-turn query & variety:** on short follow-ups (`"yes"`, `"fix that"`), `khudi hook` / session-aware `khudi hydrate` blends in the last 1–2 substantive turn queries and applies novelty damping to recently shown non-rule entries (while keeping active local hard `meta: rule` entries pinned).
   - Returns compact (~1.5 KB) context with exact IDs and citations.

## Fallback & manual trace
- If `khudi` CLI/MCP isn't available in the current session, fall back to `rg`:
  1. `rg -n '^- \*\*(tag1|tag2)\*\*' index.md`
  2. `rg -n -A9 '^### (id1|id2)' log.md`
- Always check `status:` on any entry you read directly; follow `supersedes:` to the live decision.

## Citation & departure rule
- **Cite** the `YYYY-MM-DD-slug` IDs you lean on in reasoning or handoffs.
- **Say why** when you depart from a `wisdom`, `decision`, or `taste` entry (precedent, not dogma).
- **Never depart** from an active `meta: rule` entry without the user's explicit instruction in the current turn.
- **Nexus verify:** a log entry is a pointer; open its `source:` before acting on high-stakes or outward calls.
