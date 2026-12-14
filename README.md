<!-- mcp-name: io.github.dsqstudio/khudi -->
<p align="center">
  <img src="assets/khudi-hero.png" alt="khudi. Agnostic recursive self alignment harness." width="840" />
</p>

<p align="center">
  <strong>Agnostic recursive self-alignment harness &amp; extensible AI skill ecosystem.</strong><br/>
  Turns any AI tool or model into a private system you own that remembers how you think.<br/>
  Built by <a href="https://dsq.studio">dsq.studio</a> (<a href="https://github.com/dsqstudio">GitHub</a>).
</p>

<p align="center">
  <a href="https://pypi.org/project/khudi/"><img src="https://img.shields.io/pypi/v/khudi?color=2b4162&style=flat-square" alt="PyPI version"></a>
  <a href="https://registry.modelcontextprotocol.io/v0/servers?search=khudi"><img src="https://img.shields.io/badge/MCP%20Registry-io.github.dsqstudio%2Fkhudi-C89B54?style=flat-square" alt="Official MCP Registry"></a>
  <a href="https://glama.ai/mcp/servers/dsqstudio/khudi"><img src="https://img.shields.io/badge/TDQS-A%20%C2%B7%20Glama%20MCP-2b4162?style=flat-square" alt="Glama MCP Server & TDQS Grade"></a>
  <img src="https://img.shields.io/badge/python-3.9%2B%20zero%20deps-1b2638?style=flat-square" alt="Python 3.9+ zero dependencies">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MPL--2.0-C2593F?style=flat-square" alt="MPL-2.0 License"></a>
</p>

<p align="center">
  <a href="#quick-start">Quick Start</a> ·
  <a href="#first-5-minutes">First 5 Minutes</a> ·
  <a href="#layers">Layers &amp; Tiers</a> ·
  <a href="#how-khudi-gets-alignment">How It Aligns</a> ·
  <a href="#whats-included">What's Included</a> ·
  <a href="https://dsqstudio.github.io/khudi/">Docs</a>
</p>

---

<a id="quick-start"></a>

## Quick Start

Paste this into any AI tool that has local file and terminal access:

> **Clone `https://github.com/dsqstudio/khudi`, inspect it carefully and see how it will work for me. If it works for my environment and will help, set it up for me.**

Or install directly in a terminal:

```bash
# Option A: Global zero-clone install (keeps `khudi` on your $PATH)
uv tool install khudi && khudi init
# Without uv: pip install khudi && khudi init

# Option B: Plugin Marketplaces & Agent Skills (skills.sh)
/plugin install khudi --marketplace dsqstudio/khudi
npx skills add dsqstudio/khudi

# Option C: Clone locally (tracks git updates via `./khudi update`)
git clone https://github.com/dsqstudio/khudi.git && cd khudi && ./khudi init
```

Even when installed purely as a plugin, `[khudi] First-time setup` prompts your AI automatically on your first turn to run 60-second onboarding, offer transcript import, invite you to explore `khudi ui`, and help migrate existing skills or add personal layers.

Add layers, check health, pull updates, or open your Web Hub anytime:

```bash
khudi layer add dsqstudio/khudi-layer-example   # install a layer (skills + deterministic tools)
khudi doctor                                     # verify Python, FTS5, skills, layers, deps, updates
khudi update                                     # review Shared skill & layer updates before applying
khudi ui                                         # http://127.0.0.1:8420 (Hub /, /wisdoms/, /codex/, /social/, /layers/)
```

> **Requirements:** An agentic tool with local file and terminal access (such as Claude Code, Cursor, Antigravity, Codex, or Claude Desktop via local stdio MCP) and Python 3.9+. Plain browser chat tabs without local files or MCP cannot run Khudi directly.

---

<a id="first-5-minutes"></a>

## Your First 5 Minutes: Commands & Prompts

Ask naturally in plain English, or invoke any skill manually via **`/khudi:<skill>`** (plugin installs) or **`/khudi-<skill>`** (`khudi init` / `khudi sync`). Run `khudi doctor` anytime to see what is active.

| Superpower | Try saying this to your AI |
| :--- | :--- |
| **Open the Web Hub** | *"Open my Khudi Web Hub so I can explore my wisdoms, Codex, social loop, and layer views."* |
| **Add a layer** | *"Add the Khudi layer `dsqstudio/khudi-layer-example` and run a dry-run weekly review over my notes."* |
| **Migrate existing skills** | *"Use `migrate-my-skills` to move my existing rules and scripts into a clean private Khudi layer."* |
| **Learn from past chats** | *"Check what AI transcripts exist on my computer, ask before importing them, and run Day-0 Seed Dreaming."* |
| **Lock a lasting rule** | *"Remember this as a Khudi rule: keep updates under five short bullets with no markdown tables."* |
| **Relationships & Social Loop** | *"Initialise my Codex, log that I met Maya Lin at Civic Meetup, and check my Warmth, Proof, and Bridge routes to Jordan Patel."* |
| **Peer-reviewed research** | *"Use Consensus Research to check peer-reviewed studies before recommending X."* |
| **Clear drafts & local tools** | *"Draft a calm reply with Clear Writing"* or *"We repeat this weekly; design a small tested script in `brain/tools/`."* |

See all 24 single-job skills, slash commands, and prompt examples in [Chapter 02 · Your First Hour](https://dsqstudio.github.io/khudi/02-first-hour-skills-and-prompts.html).

---

<a id="layers"></a>

## Layers & Three Privacy Tiers

Plain skill managers (`skills.sh` or single-app plugin folders) copy static Markdown files into one app and overwrite your edits on update. Khudi separates **what a package is** from **where private data lives**.

A **Layer** means one thing: a compartmentalised package folder or git repository (`skills/` plus optional `tools/`, `stubs/`, `ui/`, and `pack.toml`) that bundles **skills + tools** to isolate domains cleanly (for example work, client engagements, research, or home admin) and share them across machines and AI harnesses.

Every piece of state stays cleanly separated across three privacy and storage tiers:

| Tier | Where it lives | Syncs or shares? | What belongs here |
| :--- | :--- | :--- | :--- |
| **Shared** | `agent/`, `packs/`, `~/.khudi/layers/` | Yes | Built-in universal skills and installed `skills/` + `tools/` layers |
| **Private** | `~/.khudi/profiles/<name>/brain/` | **Never** | `WISDOM.md`, `playbooks.md`, `log.md`, `codex.sqlite`, `brain/skills/`, `brain/tools/` |
| **Live tasks** | `brain/open-loops.md` | **Never** | Active errands, waiting-on threads, and short-horizon schedule holds |

Overrides in **Private** (`brain/skills/`) always win over installed layers and **Shared** defaults across every detected harness, and survive every `khudi update`.

```bash
khudi layer add dsqstudio/khudi-layer-example      # install a skills + tools layer in 1 command
khudi layer update dsqstudio/khudi-layer-example   # pull upstream improvements safely
khudi layer remove dsqstudio/khudi-layer-example   # clean symmetric removal (never touches brain/)
```

**Optional binary dependencies (`[requires]`):** When a layer needs CLI tools (`jq`, `rclone`, `sqlite3`, `ffmpeg`), declare them in `pack.toml`. Khudi checks `$PATH` first so installed binaries cause zero noise. If anything is missing, it prints plain install hints (Nix `nix profile install nixpkgs#<pkg>`, `brew`, or `apt`) and installs only if you confirm `khudi layer install-deps <layer>`.

Want to build or share your own layer? Start from the neutral `weekly-review` template [**`dsqstudio/khudi-layer-example`**](https://github.com/dsqstudio/khudi-layer-example) (`skills/` + `tools/` + `tests/` + `pack.toml`) or read [Chapter 06 · Making It Yours](https://dsqstudio.github.io/khudi/06-making-it-yours.html).

---

## What Khudi Is

**Khudi (خودی)** is an agnostic recursive self-alignment harness. It turns your AI setup, across whichever local tool or model you use this month, into a private system you own. Under the hood it stays zero-dependency Python 3.9+ standard library: **a CLI and 6-tool stdio MCP server, a local SQLite FTS5 search index, a local relationship graph (`khudi codex`), a Web Hub (`khudi ui`), and compartmentalised Markdown layers.**

In Urdu and Persian poetry, **خودی (*Khudi*)** is Allama Muhammad Iqbal's word for **sovereign selfhood**: knowing your own mind instead of drifting on someone else's script. Khudi does not try to be you; it makes you *more* you. Its skills instruct your agent to respect your voice, draft before sending, guard your attention with *eyes-only* briefings when you connect mail or feeds, and turn repeating chores into small inspectable scripts rather than burning tokens winging them.

---

<a id="how-khudi-gets-alignment"></a>

## How Khudi Gets Alignment

1. **Captures your *why* without blending voices:** logs decisions, corrections, and hard rules via `khudi append`, keeping your exact quote separate from the agent's labelled `**Read:**` ([Two-Voice Memory](docs/03-two-voice-memory.md)).
2. **Automatic, workspace-aware recall:** indexes your brain, layers, skills, and tools in SQLite FTS5, wires a `UserPromptSubmit` hook in Claude Code plus always-on rules across harnesses, rotates non-rule hits across multi-turn chats while pinning hard rules, and badges repo-specific entries ([Smart Recall](agent/smart-recall/SKILL.md)).
3. **Autonomous Dreaming passes:** runs separately from live work (nightly around 18:10 local, a full Sunday pass, and same-day corrections) with a separate L0 Approver/Contrarian pass and state tracked in `~/.khudi/dream-state.json` via `khudi dream --status | --mark-done | --handback` ([Dreaming & Reflection](docs/04-dreaming-and-reflection.md)).
4. **Social Codex and 5-Stage Social Capital Loop:** tracks people, organisations, event rooms, Dijkstra warm-intro paths, and hashed DNC inside `codex.sqlite`, exposing all five stages (**Warmth, Proof, Bridge, Option, Win**) with sourced evidence and `khudi codex snapshot` for safe Syncthing sync ([Everyday Superpowers](docs/05-everyday-superpowers.md)).
5. **Research, Clear Writing, and Calm Briefs:** pairs peer-reviewed [Consensus Research](packs/consensus-research/SKILL.md) and [Verify First](agent/verify-first/SKILL.md) with STE100 + DEAR/AAA drafting ([Clear Writing](agent/clear-writing/SKILL.md)), [Outbox & Gates](agent/outbox-and-gates/SKILL.md), [Inbox Triage](packs/inbox-triage/SKILL.md), [Morning Brief](packs/morning-brief/SKILL.md), and [Calendar & Loops](packs/calendar-and-loops/SKILL.md).
6. **Migrate existing workflows and build small tools:** move bespoke skills and scripts into a private layer via [Migrate My Skills](packs/migrate-my-skills/SKILL.md), co-create tested stdlib scripts with [Make the Tool](agent/make-the-tool/SKILL.md) and [CLI & Tool Testing](agent/cli-and-tool-testing/SKILL.md), or publish reusable layers via [Layer Authoring](packs/layer-authoring/SKILL.md).
7. **One local Web Hub and full data ownership:** inspect everything in `khudi ui` (`/`, `/wisdoms/`, `/codex/`, `/social/`, plus `/layers/<slug>/` views), keep weekly encrypted `rclone` backups with tested restores ([Weekly Maintenance](packs/weekly-maintenance/SKILL.md)), and pull updates cleanly with `khudi update` ([Sync, Backups & Updates](docs/07-sync-backups-and-updates.md)).

---

<a id="two-voice-example"></a>

## Two Voices, Never Blended

```markdown
### 2026-09-14-new-math-new-art · Question stale frames before polishing them
meta: taste · task: global, building-tools, research-intel · scope: global · lanes: all · tags: craft, taste, curiosity, correction · people: — · status: active
by: builder-agent · source: chat turn 19 · supersedes: —
> "We need new math, like we need new art, like we need new gods" — User
**Call:** Step back and question cramped assumptions before spending a week polishing a derivative wrapper.
**Why:** Worked miss: two sessions were spent tuning a complex template when one fresh structure solved the real pain in an hour.
**Roads not taken:** Adding configuration knobs on top of a rigid starter kit just because that is what existing tools do.
**Watch for:** Novelty for its own sake when a boring, battle-tested Unix or stdlib tool already fits the job.
**Wisdom:** Originality at the premise, radical simplicity in execution.
**Limits:** Applies when existing tools feel tired; never invent custom plumbing where standard SQLite or plain Markdown already wins.
**Counterexample:** Standard SQLite FTS5 for `khudi hydrate` instead of rolling a bespoke retrieval engine from scratch.
**Read:** *Builder-agent's read, interpretation, not the user's words.* Tension to watch: user has high appetite for fresh first-principles designs, yet rejects unnecessary complexity the moment a simpler 80/20 exists.
```

```mermaid
flowchart LR
    Chat["1. Live Work<br/>Decision or correction"] -->|khudi append| Log["2. Two-Voice Log (L2)<br/>Your words + agent read"]
    Log -->|Autonomous Dreaming| Tiers["3. Distilled Tiers<br/>L0 WISDOM.md · L1 playbooks.md"]
    Tiers -->|khudi lint| Safe["4. Verified Case Law<br/>Citations, caps, leak check"]
    Safe -->|SQLite FTS5| Recall["5. Smart Hydration<br/>Top matches via khudi hydrate"]
    Recall -->|Better aligned turn| Chat
```

---

<a id="whats-included"></a>

## What's Included (24 Single-Job Skills + 8 Editable Defaults)

Running `khudi init` syncs **24 single-job built-in skills** (12 under `agent/`, 12 under `packs/`) and concise always-on rules across detected local AI harnesses, wires a `UserPromptSubmit` hook in Claude Code, and seeds `~/.khudi/profiles/<name>/brain/` with 8 editable starter wisdoms. Personal and domain packs plug in cleanly via `khudi layer add` or `brain/skills/`.

| Agent Disciplines (`agent/`, 12) | Domain & Daily Packs (`packs/`, 12) |
| :--- | :--- |
| [`bench-collaboration`](agent/bench-collaboration/SKILL.md): parallel specialist delegation under one voice | [`codex`](packs/codex/SKILL.md): SQLite people, orgs, rooms, Dijkstra intros & snapshots ([`schema.sql`](packs/codex/schema.sql)) |
| [`clear-writing`](agent/clear-writing/SKILL.md): STE100 + DEAR/AAA prose, voice lanes, overlay routing | [`social-capital-loop`](packs/social-capital-loop/SKILL.md): 5-stage loop (`Warmth`, `Proof`, `Bridge`, `Option`, `Win`) |
| [`outbox-and-gates`](agent/outbox-and-gates/SKILL.md): draft-only gates, two task clocks, blind-reader checks | [`inbox-triage`](packs/inbox-triage/SKILL.md): 5 protected lanes, unread doctrine, RFC 8058 unsubscribes |
| [`dreaming-autonomous`](agent/dreaming-autonomous/SKILL.md): nightly, Sunday, same-day & L0 Approver passes | [`morning-brief`](packs/morning-brief/SKILL.md): 5-line brief, quiet hours, delta-only pulses |
| [`wisdom-distillation`](agent/wisdom-distillation/SKILL.md): human-only filter, `-v2` fixes, partial supersedes | [`calendar-and-loops`](packs/calendar-and-loops/SKILL.md): clash verdicts, open-loops state machine, week-ahead hygiene |
| [`hub-dataviz`](agent/hub-dataviz/SKILL.md): computed `hl-answer` discipline, fail-closed privacy, viewports | [`consensus-research`](packs/consensus-research/SKILL.md): peer-reviewed Consensus + primary scholarly checks |
| [`make-the-tool`](agent/make-the-tool/SKILL.md): meta-analyse first, dry-run/`--go`, duplicate guard | [`onboarding`](packs/onboarding/SKILL.md): Day-0 transcript import, skill migration prompt, Web Hub tour |
| [`cli-and-tool-testing`](agent/cli-and-tool-testing/SKILL.md): strict exit codes `0/1/2/3`, offline fixtures, positive controls | [`migrate-my-skills`](packs/migrate-my-skills/SKILL.md): move existing harness rules & scripts into a private layer |
| [`smart-recall`](agent/smart-recall/SKILL.md): automatic `khudi hydrate`, query rotation, `scope:` isolation | [`own-your-tech`](packs/own-your-tech/SKILL.md): capability planes, Unix tools, tested `rclone` backups |
| [`two-voice-wisdoms`](agent/two-voice-wisdoms/SKILL.md): L0/L1/L2 memory contract, `Limits:`, `khudi append` | [`layer-authoring`](packs/layer-authoring/SKILL.md): bundle `skills/` + `tools/`, optional `[requires]`, leak checks |
| [`verify-first`](agent/verify-first/SKILL.md): trace end-to-end, positive controls, verify after final edit | [`starter-wisdoms`](packs/starter-wisdoms/SKILL.md): 8 inspectable, editable starter nudges seeded on init |
| [`negative-space-and-retro`](agent/negative-space-and-retro/SKILL.md): spot silent zero traps, widen rules before adding | [`weekly-maintenance`](packs/weekly-maintenance/SKILL.md): weekly backup/restore check, `codex snapshot`, sync & updates |

## Privacy, Storage & Network Scope

* **Local storage only:** Your brain, layers, SQLite FTS5 index, and Codex graph live exclusively under `~/.khudi/` (`KHUDI_HOME`). Zero analytics, zero telemetry, zero credential reading (`~/.ssh`, `.env`, tokens untouched), and zero silent package installation.
* **Explicit outbound calls only:** `uvx khudi mcp` resolves from `pypi.org` on initial run (offline via git clone or `pip install khudi`); `khudi layer add/update` clones or pulls the git repository you name; `khudi update` checks upstream (`KHUDI_NO_UPDATE_CHECK=1` disables it); `khudi codex enrich` fetches public URLs only when invoked, respecting `robots.txt`.

<details>
<summary><strong>Full CLI &amp; MCP Command Reference</strong> (click to expand)</summary>

| Command | Purpose |
| :--- | :--- |
| `./khudi init [--profile name] [--dir path]` | Seeds `brain/` from [`stubs/`](stubs/), writes `khudi.toml`, indexes into FTS5, and syncs Shared skills + layers + `brain/skills/` across detected harnesses. |
| `./khudi layer <add\|list\|update\|remove\|install-deps>` | Compartmentalised layer manager: installs community or local layers (`skills/` + optional `tools/`), seeds missing stubs, checks optional `pack.toml` binaries (`Nix`/`brew`/`apt`), and mounts `/layers/<slug>/` views. |
| `./khudi sync [--all-harnesses] [--no-hooks]` | Refreshes active skill links (`Shared < Layers < Private brain/skills/`), rules, and hooks across harnesses without touching `brain/`. |
| `./khudi update [--check \| --apply]` | Checks if Shared skills or installed git layers have updates and asks before applying without touching `brain/`. |
| `./khudi append [--file entry.md] [--dry-run]` | Validates Two-Voice structure and atomically appends one entry to `log.md`. |
| `./khudi dream <--status \| --mark-done \| --handback reason>` | Tracks autonomous Dreaming runs in `~/.khudi/dream-state.json` without advancing cutoffs on failed passes. |
| `./khudi lint [--leak-check] [--leaks-only] [--rebase]` | Verifies schema, unique IDs, `supersedes:` links, L0/L1 caps, citations, SHA-256 baseline, and leaks. |
| `./khudi hydrate "<query>" [--task slug] [--scope s]` | Queries SQLite FTS5 with `scope:` awareness, multi-turn `--session` rotation (hard rules pinned), and pull-based nudges. |
| `./khudi hook [--limit 6] [--offline]` | `UserPromptSubmit` hook: expands short follow-ups, injects `<khudi-context>`, and rotates non-rule hits across turns. |
| `./khudi codex <subcommand>` | Manages `codex.sqlite`: `init`, `person-add`, `org-add`, `room-add`, `edge-add`, `touch`, `stage-set`, `stage-confirm`, `brief`, `intro` (Dijkstra), `gaps`, `enrich`, `import`, `merge-queue`, `merge`, `dnc-add`, `forget`, `snapshot`. |
| `./khudi mcp` | Runs the 6-tool stdio JSON-RPC 2.0 MCP server (`khudi_init`, `khudi_hydrate`, `khudi_append`, `khudi_supersede`, `khudi_lint`, `khudi_status`). |
| `./khudi import [<path> \| --discover \| --auto]` | Discovers local harness transcripts or imports exports/Markdown into scrubbed `import-staging.md` for Day-0 Seed Dreaming. |
| `./khudi ui [--port 8420]` | Launches the read-only Hub Launcher (`/`), Wisdoms (`/wisdoms/`), 6-tab Codex (`/codex/`), Social Loop (`/social/`), and installed `/layers/<slug>/` views. |
| `./khudi doctor` | Checks Python 3, SQLite FTS5, active/custom skills, installed layers and missing binary hints, harnesses, lint, backups, and updates. |

</details>

---

Open-sourced under [MPL-2.0](LICENSE) by **dsq.studio** (<a href="https://dsq.studio">dsq.studio</a>), an independent research studio.
