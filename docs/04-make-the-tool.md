# 04 · Make the Tool (Super KISS Craft)

Integrate with SaaS products whenever you genuinely need an external service. For everyday personal systems — budgets, contact notes, checklists, reports — where a spreadsheet, SQLite file, or battle-hardened Unix tool (`sqlite3`, `rclone`, `rg`, `jq`) works cleanly, Khudi helps you build small deterministic tools instead of burning AI tokens winging the same chore twice.

With Khudi, your AI already knows your taste for simplicity — and `make-the-tool` turns recurring friction into small, durable tools you own outright.

## How V0 Built Itself (Zero External Dependencies)
Khudi's own core proves the point. The entire CLI, linter, atomic append helper, SQLite FTS5 hydrator, MCP server, and live Two-Voice Hub UI run on **Python 3 standard library alone**:

- **SQLite FTS5 (`khudilib/store.py`):** indexes `WISDOM.md`, `playbooks.md`, `log.md`, `skills/`, and `brain/tools/`, ranking active entries by BM25 + rule/correction priority + task/tag boost (recency decay off so old locked rules never fade) while automatically skipping `status: superseded` entries, returning ~1.5 KB of exact, cited context.
- **MCP Server (`khudi mcp`):** speaks stdio JSON-RPC 2.0 directly to Rakazo, Claude Code, Cursor, Codex, or Antigravity (`khudi_hydrate`, `khudi_append`, `khudi_lint`).
- **Two-Voice Hub & Codex UI (`khudi ui`):** a zero-build, phone-first static interface served locally over HTTP, offering both the **Two-Voice Wisdoms** viewer (`/`) — visually separating *Your words* and *House text* from the *Agent's read* across Pixel, Mint, and Paper themes — and the read-only **Codex** explorer (`/codex/`).

## Align Before Building (Everything Is Alignment)
When `make-the-tool` begins, the agent never jumps straight into writing code:
1. **Meta-analyse the self first:** query `khudi hydrate`, review `WISDOM.md` / `playbooks.md`, and check existing scripts in `brain/tools/` so it respects your taste, privacy walls, and existing tools.
2. **Weigh simpler paths:** check whether deleting a step, using a spreadsheet or Unix tool (`sqlite3`, `rclone`, `rg`, `jq`), or wiring an existing SaaS beats building something new.
3. **Gather requirements from you:** propose a crisp 80/20 shape and ask only the 1–3 forks that genuinely change the build, logging any new locked preferences via `khudi append`.

## Building Your Own Small Tools in `brain/tools/`
Whenever you catch yourself repeating a manual chore two or three times:
1. **Tighten first:** see if deleting or merging a step removes the friction.
2. **Build small:** put a focused stdlib script in `brain/tools/` (for instance, a CSV budget script, a weekly reading digest exporter, or an `open-loops.md` check).
3. **Keep views read-only:** open SQLite with `?mode=ro`, sort outputs deterministically, strip private tokens at export time, and skip writes on no-op.
4. **Stay indexed:** `khudi hydrate` automatically indexes scripts and docs inside `brain/tools/`, so your agent remembers the tools you built together.
