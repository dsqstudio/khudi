# 08 · Philosophy & Architecture Under the Hood

Once you have lived with Khudi for a week or two, the mechanics click into place. This final chapter brings together the philosophy behind the name and the technical design that keeps Khudi small, inspectable, and completely independent of any single vendor.

## Philosophy: خودی (*Khudi*)

> *Elevate thy Khudi so high that before every decree, God Himself asks thee: "What is thy wish?"*
>
> Allama Muhammad Iqbal

The Urdu and Persian word **خودی (*Khudi*)** is often flattened into "ego" or "self" in hurried translation. In Allama Iqbal's poetry and philosophy, it carries a far deeper meaning: **sovereign selfhood**, an inner centre of gravity built through conscious choice, craft, and responsibility rather than drifting on someone else's script.

English often stitches words together with hyphens (*self-realisation*, *digital sovereignty*, *agency*) to gesture at what Urdu, Persian, Arabic, Sanskrit, Japanese, and older poetic traditions carry in a single word. Remembering those cultural roots keeps us honest when building software for human thought: technology is never culturally neutral, and the words we choose shape what we accept from our tools.

Most commercial AI assistants quietly ask you to trade away your voice for convenience. They offer to auto-post on social networks, auto-reply to friends, and smooth your thinking into generic house prose while algorithmic feeds keep claiming your hands and eyes.

Khudi draws four deliberate boundaries instead:

1. **Your voice stays yours:** DMs stay human, external emails stay drafts until you approve the exact text, and connected social feeds are summarised *eyes-only* so nothing posts or replies in your name.
2. **Your judgement compounds:** recording your verbatim quotes separately from the agent's `**Read:**` prevents slow paraphrase drift across months and model swaps.
3. **Your tools belong to you:** everything lives in plain Markdown and local SQLite inside `~/.khudi/`, backed up and carried freely between machines.
4. **Precedent, not dogma:** rules record `Limits:` and `Counterexample:` so sharp judgement always wins over rigid automation.

## Architecture Under the Hood

Khudi proves that serious personal alignment tooling needs zero runtime dependency bloat. The CLI, layer manager, linter, atomic append and supersession helpers, FTS5 search engine, hook, 6-tool MCP server, relationship Codex, and Hub Web UI all run on the **Python 3.9+ standard library** alone (`sqlite3` with FTS5 built in).

```mermaid
flowchart TB
    Harnesses["8 AI Harnesses<br/>Claude Code · Cursor · Antigravity · Codex<br/>T3 Code · Hermes · OpenClaw · Rakazo"]
    HookMCP["Hook & MCP Layer<br/>khudi hook (UserPromptSubmit) · khudi mcp (stdio JSON-RPC)"]
    Brain["~/.khudi/profiles/&lt;name&gt;/brain/<br/>WISDOM.md · playbooks.md · log.md · dreams.md · tools/"]
    DB["Local SQLite Engines<br/>khudi.sqlite (FTS5 recall) · codex.sqlite (graph + DNC)"]
    Hub["Read-Only Web Hub (khudi ui · 127.0.0.1:8420)<br/>/ (Hub) · /wisdoms/ · /codex/ · /social/"]

    Harnesses <--> HookMCP
    HookMCP <--> DB
    HookMCP <--> Brain
    DB --> Brain
    Brain --> Hub
    DB --> Hub
```

### Core Subsystems

* **SQLite FTS5 Search & Hydration (`khudilib/store.py`):** indexes `WISDOM.md`, `playbooks.md`, `log.md`, active skills, and `brain/tools/` behind a clean `MemoryStore` interface (so future `sqlite-vec` or semantic backends plug in cleanly). Active entries rank by BM25 plus task/tag boosts and `meta: rule` priority (recency decay off so locked rules never quietly vanish; date breaks ties only), while `status: superseded` entries are excluded automatically.
* **Workspace Scope & Multi-Turn Rotation (`khudi hydrate`, `khudi hook`):** detects your current project (`scope:`), expands short follow-up prompts (`"yes"`, `"fix that"`) using recent session context, pins relevant hard rules, rotates non-rule wisdoms across turns for freshness, badges cross-workspace hints, and injects cron-free Dreaming, Backup, and Update footers.
* **Stdio MCP Server (`khudi mcp` & `Dockerfile`):** speaks JSON-RPC 2.0 over stdio and exposes six TDQS-structured `khudi_<verb>` lifecycle tools (`khudi_init`, `khudi_hydrate`, `khudi_append`, `khudi_supersede`, `khudi_lint`, `khudi_status`). For remote or hosted connectors such as Glama with persistent `/data` storage, build cleanly from the repository's `Dockerfile`.
* **Concurrent Integrity (`flock` & SHA-256 baseline):** `khudi append` and `khudi_supersede` acquire an exclusive file lock (`flock`) before modifying `log.md`, `codex.sqlite` operates in WAL mode under `flock`, and `khudi lint` verifies citations, caps, unique IDs, `supersedes:` links, normalising `status:` transitions cleanly against the immutable SHA-256 baseline.
* **Nocturnal Local Hub (`khudi ui`):** a zero-build, phone-first local web server serving `/` (Hub Launcher), `/wisdoms/` (Two-Voice side-by-side viewer, playbooks, dreams, lint health), `/codex/` (6-tab explorer), `/social/` (Social Capital Loop), and `/layers/<slug>/` for any installed layer providing `ui/index.html`, defaulting to Nocturnal with optional Pixel, Mint, and Paper skins and never exposing raw contact emails in JSON exports.

### CLI & MCP Reference

| Command | Purpose |
| :--- | :--- |
| `khudi init [--profile name] [--dir path]` | Seeds `brain/` from `stubs/`, writes `khudi.toml`, builds `khudi.sqlite`, and syncs Layer 1, installed layers, and `brain/skills/` to detected harnesses. |
| `khudi layer <add\|list\|update\|remove\|install-deps>` | Symmetric Spacemacs + Nix layer manager: installs `owner/repo`, URL, or local layers, seeds stubs, checks `pack.toml` binaries (`Nix`/`brew`/`apt`), and mounts Hub `/layers/<slug>/` pages. |
| `khudi sync [--all-harnesses] [--no-hooks]` | Refreshes active skill folders (`Layer 1 < Layers < brain/skills/`), rules, and hooks across all 8 harnesses without touching `brain/`. |
| `khudi update [--check \| --apply]` | Checks upstream Layer 1 and installed git layer changes and prompts for approval before applying (never modifies `brain/`). |
| `khudi append [--file entry.md] [--inbox host] [--dry-run]` | Validates Two-Voice structure and atomically appends one entry to `log.md` (or an offline `--inbox` staging file). |
| `khudi lint [--leak-check] [--rebase]` | Validates Two-Voice syntax, unique IDs, citations, L0/L1 caps, immutable SHA-256 baseline, and privacy leaks. |
| `khudi hydrate "<query>" [--task slug] [--scope s] [--session id]` | Queries FTS5 with workspace `scope:` handling, multi-turn rotation, and pull-based footer nudges. |
| `khudi hook [--limit 6] [--offline]` | Claude Code `UserPromptSubmit` hook injecting `<khudi-context>`. |
| `khudi codex <subcommand>` | Manages `codex.sqlite`: `init`, `person-add`, `org-add`, `room-add`, `edge-add`, `touch`, `stage-set`, `stage-confirm`, `brief`, `intro`, `gaps`, `enrich`, `import`, `merge-queue`, `merge`, `dnc-add`, `dnc-check`, `forget`. |
| `khudi mcp` | Launches the 6-tool stdio JSON-RPC 2.0 MCP server (`khudi_init`, `khudi_hydrate`, `khudi_append`, `khudi_supersede`, `khudi_lint`, `khudi_status`). |
| `khudi import [<path> \| --discover \| --auto]` | Discovers local AI transcripts or parses exports/Markdown into scrubbed `import-staging.md` for Day-0 Seed Dreaming. |
| `khudi ui [--port 8420]` | Launches the read-only local Web Hub (`/`, `/wisdoms/`, `/codex/`, `/social/`, `/layers/<slug>/`). |
| `khudi doctor` | Reports Python, SQLite FTS5, active/custom skill count, installed layers and Nix/system binary hints, harnesses, `brain/` health, lint, backups, and update status. |
