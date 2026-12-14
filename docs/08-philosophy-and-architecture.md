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

### State of Mind Over Puppet Scripts

Rigid, over-scripted checklists suffocate capable models: they obey the surface words while missing the intent the moment a situation bends slightly. Khudi authors skills around **State of Mind -> Hard Invariants -> Consumable Output Contract**: teach the agent the human qualia, philosophy, and failure reflexes to watch for, pin only true safety invariants and schemas strictly, and specify clean output artefacts so any zero-context AI tool can step in seamlessly.

## Architecture Under the Hood

Khudi proves that serious personal alignment tooling needs zero runtime dependency bloat. The CLI, Spacemacs-inspired layer manager, linter, atomic append and supersession helpers, FTS5 search engine, hook, **15-tool** stdio MCP server (plus MCP Resources and Prompts), relationship Codex, Dreaming state tracker, and Hub Web UI all run on the **Python 3.9+ standard library** alone (`sqlite3` with FTS5 built in). The root `Dockerfile` exists solely so the Glama MCP directory can inspect and grade `khudi mcp` cleanly (TDQS); desktop users install via `uv`, `pip`, or plugin marketplaces without containers.

```mermaid
flowchart TB
    Harnesses["Local AI Harnesses<br/>Claude Code · Cursor · Antigravity · Codex · Compatible Harnesses"]
    HookMCP["Hook & Stdio MCP<br/>khudi hook (SessionStart · UserPromptSubmit) · khudi mcp (stdio JSON-RPC)"]
    Brain["Private Brain (~/.khudi/profiles/&lt;name&gt;/brain/)<br/>WISDOM.md · playbooks.md · log.md · dreams.md · open-loops.md · skills/ · tools/"]
    DB["Local SQLite Engines<br/>khudi.sqlite (FTS5 recall) · codex.sqlite (graph + DNC + snapshots)"]
    Hub["Read-Only Web Hub (khudi ui · 127.0.0.1:8420)<br/>/ (Hub) · /wisdoms/ · /codex/ · /social/ · /layers/"]

    Harnesses <--> HookMCP
    HookMCP <--> DB
    HookMCP <--> Brain
    DB --> Brain
    Brain --> Hub
    DB --> Hub
```

### Core Subsystems

* **SQLite FTS5 Search & Hydration (`khudilib/store.py`):** indexes `WISDOM.md`, `playbooks.md`, `log.md`, `index.md` clusters, active `open-loops.md`, `week-ahead.md`, `briefs/`, scrubbed `codex.sqlite` cards, active skills, installed layer tools, and `brain/tools/` behind a clean `BrainStore` interface. Active entries rank by BM25 plus task/tag boosts and `meta: rule` priority (recency decay off so locked rules never quietly vanish; date breaks ties only), while `status: superseded` entries are excluded automatically.
* **Workspace Scope & Multi-Turn Rotation (`khudi hydrate`, `khudi hook`):** detects your current project (`scope:`), expands short follow-up prompts (`"yes"`, `"fix that"`) using recent session context, pins relevant hard rules, rotates non-rule wisdoms across turns for freshness, badges cross-workspace hints, and injects Dreaming, Backup, and Update footers.
* **Dreaming State Tracker (`khudi dream`, `khudilib/nudges.py`):** manages `~/.khudi/profiles/<name>/dream-state.json` (with read fallback to legacy `~/.khudi/dream-state.json`), tracking `last_attempt`, `last_success`, `cutoffs`, and `handed_back` per profile, emitting pull-based nudges during hydrated chats when evenings go uncovered, and ensuring failed or handed-back runs never advance cutoffs. Optional automated nightly (`~18:10` local) or Sunday scheduling uses your tool's own scheduler or system `cron`.
* **Stdio MCP Server (`khudi mcp`):** speaks JSON-RPC 2.0 over stdio and exposes a **15-tool** TDQS-structured MCP surface (plus MCP Resources and Prompts) so shell-less MCP clients can read and write Memory, Open Loops, Dreaming state, Codex, Doctor, and Layers without needing bash.
* **Concurrent Integrity (`flock` & SHA-256 baseline):** `khudi append` and `khudi_supersede` acquire an exclusive file lock (`flock`) before modifying `log.md`, `codex.sqlite` operates in WAL mode under `flock`, and `khudi lint` verifies citations, caps, unique IDs, `supersedes:` links, normalising `status:` transitions cleanly against the immutable SHA-256 baseline.
* **Nocturnal Local Hub (`khudi ui`):** a zero-build, phone-first local web server serving `/` (Hub Launcher, Live Tasks card, and installed non-UI layer strip), `/wisdoms/` (Two-Voice side-by-side viewer, live tasks at `#open-loops`, playbooks, dreams, lint health), `/codex/` (3-pane Master-Detail workspace across Contacts, Organisations, Rooms, Intros, Pipeline, and Hygiene), `/social/` (5-stage Social Capital Loop), and `/layers/<slug>/` for any installed layer providing `ui/index.html`, styled in **Desert Sand** and **Sea Night** modes with fail-closed privacy (never raw email exports, and unverified metrics never inflated to `0`).

### CLI & MCP Reference

| Command | Purpose |
| :--- | :--- |
| `khudi init [--profile name] [--dir path]` | Seeds `brain/` from `stubs/`, writes `khudi.toml`, builds `khudi.sqlite`, and syncs Shared skills, installed layers, and Private `brain/skills/` to detected AI tools. |
| `khudi layer <add\|list\|update\|remove\|install-deps>` | Compartmentalised layer manager: installs `owner/repo`, URL, or local layers (`skills/` + optional `tools/`), seeds stubs, checks optional `pack.toml` binaries (`Nix`/`brew`/`apt`), and mounts `/layers/<slug>/` pages. |
| `khudi sync [--all-harnesses] [--no-hooks]` | Refreshes active skill folders (`Shared < Layers < Private brain/skills/`), rules, and hooks across detected AI tools without touching `brain/`. |
| `khudi update [--check \| --apply]` | Checks upstream Shared and installed git layer changes and prompts for approval before applying (never modifies `brain/`). |
| `khudi append [--file entry.md] [--inbox host] [--dry-run]` | Validates Two-Voice structure and atomically appends one entry to `log.md` (or an offline `--inbox` staging file). |
| `khudi merge-inbox [--check]` | Safely folds per-device `inbox-<host>.md` append files into `log.md` under exclusive file locking (`--check` previews without writing). |
| `khudi dream <--status \| --mark-done \| --handback reason>` | Inspects and records per-profile Dreaming state in `~/.khudi/profiles/<name>/dream-state.json` without advancing cutoffs on failure. |
| `khudi lint [--leak-check] [--leaks-only] [--rebase]` | Validates Two-Voice syntax, unique IDs, citations, Core Principles (L0) / Topic Playbooks (L1) caps, immutable SHA-256 baseline, and privacy leaks. |
| `khudi hydrate "<query>" [--task slug] [--scope s] [--session id]` | Prints Core Principles and standing rules, the full playbook for `--task`, then FTS5 matches. `--no-core` prints matches only. |
| `khudi hook [--limit 6] [--offline]` | Claude Code hook. `SessionStart` sends Core Principles, standing rules, and topic names; `UserPromptSubmit` adds only matching memory the session has not seen. |
| `khudi codex <subcommand>` | Manages `codex.sqlite`: `init`, `person-add`, `org-add`, `room-add`, `edge-add`, `touch`, `proof-add`, `proof-verify`, `stage-set`, `stage-confirm`, `brief`, `intro`, `gaps`, `enrich`, `import`, `merge-queue`, `merge`, `dnc-add`, `dnc-check`, `forget`, `snapshot`. |
| `khudi mcp` | Launches the **15-tool** stdio JSON-RPC 2.0 MCP server (plus MCP Resources and Prompts) covering Memory, Open Loops, Dreaming, Codex, Doctor, and Layers without bash. |
| `khudi import [<path> \| --discover \| --auto]` | Discovers local AI transcripts or parses exports/Markdown into scrubbed `import-staging.md` for Day-0 Seed Dreaming. |
| `khudi ui [--port 8420]` | Launches the read-only local Web Hub (`/`, `/wisdoms/`, `/codex/`, `/social/`, `/layers/<slug>/`). |
| `khudi doctor` | Reports Python, SQLite FTS5, active/custom skill count, installed layers and binary hints, AI tools, `brain/` health, lint, backups, and update status. |
