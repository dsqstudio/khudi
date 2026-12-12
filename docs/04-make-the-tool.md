# 04 · Make the Tool (Super KISS Craft)

Building a small, inspectable tool is an **optional pathway for AI alignment**. Rather than asking an AI to improvise the same workflow from scratch every turn, co-creating a tiny deterministic script lets you see, trust, and own *how* the work happens.

That does not mean every task should turn into software. One-off questions, creative thinking, delicate writing, and fluid judgement calls are much better handled directly without building a tool. Integrate with SaaS services whenever you genuinely need an external platform, and reach for a spreadsheet, battle-hardened Unix utility (`sqlite3`, `rclone`, `rg`, `jq`), or small local script only when repeatability genuinely improves accuracy, calm, or sovereignty.

## Built in Pure Python 3 Standard Library
Khudi's own implementation proves that serious personal tooling needs zero dependency bloat. The entire CLI, linter, atomic append helper, SQLite FTS5 hydrator, prompt hook, MCP server, relationship Codex, and 3-view Web Hub run on **Python 3 standard library alone**:

- **SQLite FTS5 (`khudilib/store.py`):** indexes `WISDOM.md`, `playbooks.md`, `log.md`, `skills/`, and `brain/tools/`, ranking active entries by BM25 + task/tag boost + `meta: rule` priority (recency decay off so locked rules never fade; date breaks ties only) while skipping `status: superseded` entries.
- **Prompt Hook & MCP (`khudi hook`, `khudi mcp`):** wires a `UserPromptSubmit` hook into Claude Code (`<khudi-context>`) and speaks stdio JSON-RPC 2.0 (`khudi_hydrate`, `khudi_append`, `khudi_lint`) to any MCP-capable harness, carrying cron-free Dreaming and Update nudges.
- **Local Codex CLI (`khudi codex`):** manages `brain/codex.sqlite` under `flock` WAL locking with mandatory `--source` provenance on every write, Dijkstra warm-intro pathfinding (`intro`), `gaps`, candidate-vs-confirmed stages, and fail-closed `forget` + hashed `dnc_hash`.
- **Three-View Local Hub (`khudi ui`):** zero-build, phone-first web UI serving the **Two-Voice Wisdoms** viewer (`/`), the **6-tab Codex** explorer (`/codex/`), and the **Social Capital Loop** dashboard (`/social/`) with vendored open-licensed fonts across Pixel, Mint, and Paper themes.

## Align Before Building (Everything Is Alignment)
When `agent/make-the-tool/SKILL.md` starts, the agent never jumps straight into writing scripts:
1. **Check the self first:** query `khudi hydrate`, read `WISDOM.md` and `playbooks.md`, and inspect `brain/tools/` so any script respects your taste, privacy boundaries, and existing tools.
2. **Weigh simpler paths:** ask whether deleting a step, using a spreadsheet or existing Unix CLI (`sqlite3`, `rclone`, `rg`, `jq`), or connecting an existing service solves the job better.
3. **Confirm before building:** propose one 80/20 design and ask only the 1 to 3 forks that genuinely change the build, logging any new preference via `khudi append`.

## Building Your Own Tools in `brain/tools/`
Whenever a personal workflow repeats two or three times:
1. **Tighten first:** see if removing a step eliminates the chore altogether.
2. **Keep it small and read-only where viewing:** put a focused stdlib script inside `brain/tools/`, open SQLite read-only (`?mode=ro`) for dashboards/exports, sort deterministically, strip private tokens at export time, and skip writes on no-op.
3. **Stay discoverable:** `khudi hydrate` automatically indexes code and docs inside `brain/tools/`, so future sessions remember what you built together.
