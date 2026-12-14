<!-- mcp-name: io.github.dsqstudio/khudi -->
<p align="center">
  <img src="assets/khudi-hero.png" alt="khudi. Self-aligning, self-improving AI memory and portable skills." width="840" />
</p>

<p align="center">
  <strong>Self-aligning, self-improving AI memory &amp; portable skills, owned completely by you and easy to share with friends.</strong><br/>
  Works across whichever AI app or model you use this month, kept locally in plain files.<br/>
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
  <a href="#layers">Layers &amp; Ownership</a> ·
  <a href="#how-it-works">How It Self-Aligns</a> ·
  <a href="#whats-included">What's Included</a> ·
  <a href="https://dsqstudio.github.io/khudi/">Docs</a>
</p>

---

## Why Khudi Exists

Ordinary AI tools force you into an endless *"not like that, do it this way"* steering loop. Even memory plugins that remember a handful of facts still forget *how* you like work done, missing the subtle taste, boundaries, and intent behind your corrections. Worse, whatever fragile setup you coax out of one app stays trapped inside that single vendor when a better model arrives.

**Khudi** goes deeper than basic recall. It reads between the lines of every misalignment, studies how your judgement actually works, and aligns your AI automatically as you go so you spend less time correcting and more time creating:

1. **Less steering, real alignment:** Every time you pause, push back, or praise an outcome, Khudi captures your exact words separately from the agent's interpretation (`**Read:**`) and runs quiet **Autonomous Dreaming** reflections to understand your *nuance, taste, and agent failure reflexes*, not shallow keyword rules.
2. **Portable skills, owned completely by you:** Your memory and habits travel effortlessly across Claude Code, Cursor, Antigravity, Codex, and compatible desktop tools, solving cross-app memory cleanly without vendor lock-in.
3. **Easy to share with friends (`skills + tools` Layers):** Spacemacs-inspired folders package plain-English skills alongside tiny, tested scripts for each area of life or work. As a workflow matures, Khudi helps graduate it into a zero-context layer that a friend or brand-new AI can install in one command without inheriting your private brain.
4. **Plain local files + calm Web Hub:** Everything sits inside `~/.khudi/` as readable Markdown and local SQLite, browsable locally in **Desert Sand** or **Sea Night** mode via `khudi ui`.

---

<a id="quick-start"></a>

## Quick Start

Paste this sentence into any AI tool that can read local files and run commands:

> **Clone `https://github.com/dsqstudio/khudi`, inspect it carefully and see how it will work for me. If it works for my environment and will help, set it up for me.**

Or run the terminal setup yourself:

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

Even from a plugin install, `[khudi] First-time setup` nudges your AI automatically on the first turn to run 60-second onboarding, offer to import past AI chat transcripts, show you `khudi ui`, and guide migrating existing skills or adding layers.

```bash
khudi layer add dsqstudio/khudi-layer-example   # install a portable skills + tools layer
khudi doctor                                     # check health, skills, layers & updates
khudi update                                     # review Shared skill & layer updates before applying
khudi ui                                         # open the local Web Hub at http://127.0.0.1:8420
```

> **Requirements:** An AI desktop or terminal app with local file and command access (such as Claude Code, Cursor, Antigravity, Codex, or Claude Desktop via stdio MCP) paired with Python 3.9+. Browser-only chat tabs cannot reach local files or run Khudi.

---

<a id="first-5-minutes"></a>

## Your First 5 Minutes: Just Ask Naturally

You can invoke any skill manually via **`/khudi:<skill>`** (plugin installs) or **`/khudi-<skill>`** (`khudi init` / `khudi sync`), or simply speak in plain English:

| What you want to do | Try saying this to your AI |
| :--- | :--- |
| **Open the Web Hub** | *"Open my Khudi Web Hub so I can see my wisdoms, contacts, social loop, and layers."* |
| **Try a portable Layer** | *"Install `dsqstudio/khudi-layer-example` and run a dry-run weekly review over my notes."* |
| **Move existing skills** | *"Use `migrate-my-skills` to pack my existing custom rules and scripts into a private Khudi layer."* |
| **Import past chats** | *"Find what AI transcripts live on this computer, ask before importing them, and run Day-0 Seed Dreaming."* |
| **Lock a personal standard** | *"Remember this as a Khudi rule: lead with the answer in two short sentences before details."* |
| **Keep up with people** | *"Initialise my Codex, log that I met Maya Lin at Civic Meetup, and check my warm routes to Jordan Patel."* |
| **Check real science** | *"Use Consensus Research to check peer-reviewed human studies before recommending X."* |
| **Turn chores into tools** | *"We repeat this every Friday; inspect what we have and build a small dry-run script in `brain/tools/`."* |

Browse all 24 skills and starter prompts in [Chapter 02 · Your First Hour](https://dsqstudio.github.io/khudi/02-first-hour-skills-and-prompts.html).

---

<a id="layers"></a>

## Spacemacs-Inspired Layers & What You Back Up

Most skill installers drop static Markdown files into one app folder and overwrite your tweaks on the next update. Khudi keeps what belongs to the package cleanly separated from what belongs to you.

A **Layer** is simply a self-contained folder or git repo (`skills/` plus optional `tools/`, `stubs/`, `ui/`, and `pack.toml`) that bundles **instructions + reliable small scripts** for one domain (client work, home admin, research, finance) so you can enable, move, or share it without touching your private memory.

```text
Core Khudi (Shared — safely updated via `khudi update`)
└── agent/ + packs/           24 built-in single-job skills (never edit directly)

~/.khudi/
├── khudi.toml                your config & disabled skills            [BACK UP]
├── layers/<slug>/            installed community or team layers       [RE-INSTALLABLE / `khudi layer update`]
│   ├── pack.toml             layer metadata + optional CLI binary list
│   └── skills/ + tools/      compartmentalised workflows + scripts
│
└── profiles/<name>/brain/    100% YOURS (updates never touch this)    [BACK UP + SYNCTHING]
    ├── WISDOM.md             your <=15 core principles
    ├── playbooks.md          your task playbooks (<=20 lines per task)
    ├── log.md + index.md     verbatim user quotes + agent reads + links
    ├── open-loops.md         Live tasks: errands, waits, schedule holds
    ├── codex.sqlite          contacts, rooms, routes (+ snapshots/codex-latest.sqlite for sync)
    ├── skills/               your private overrides (always beat Core & Layers)
    └── tools/                small scripts built for your repeating tasks

~/my-layers/<domain>/         YOUR portable zero-context layers        [GIT / SHAREABLE]
├── pack.toml
├── skills/<name>/SKILL.md    self-contained skill (zero prior context required)
└── tools/ + tests/           tested scripts, safe to hand to any teammate or fresh AI
```

Every piece of data sits in one of three clear privacy tiers:

| Privacy Tier | Where it lives | Syncs or shares? | What goes here |
| :--- | :--- | :--- | :--- |
| **Shared** | `agent/`, `packs/`, `~/.khudi/layers/` | **Yes** | Built-in skills and installed `skills/` + `tools/` layers |
| **Private** | `~/.khudi/profiles/<name>/brain/` | **Never** | Your `WISDOM.md`, `playbooks.md`, `log.md`, `codex.sqlite`, `brain/skills/`, `brain/tools/` |
| **Live tasks** | `brain/open-loops.md`, `week-ahead.md` | **Never** | Active to-dos, waits, and short-horizon schedule holds |

Manage layers symmetrically in three commands (never touching `brain/`), and declare optional CLI tools cleanly via `[requires]` (Nix, `brew`, or `apt` hints shown only when a tool is missing from `$PATH`):

```bash
khudi layer add dsqstudio/khudi-layer-example      # install from GitHub or a local folder
khudi layer update dsqstudio/khudi-layer-example   # pull updates safely
khudi layer remove dsqstudio/khudi-layer-example   # clean symmetric removal
```

Want a clean template to fork? See [**`dsqstudio/khudi-layer-example`**](https://github.com/dsqstudio/khudi-layer-example) (`weekly-review`: skill + CLI tool + unit tests) and [Chapter 06 · Making It Yours](https://dsqstudio.github.io/khudi/06-making-it-yours.html).

---

<a id="how-it-works"></a>

## How Khudi Self-Aligns & Self-Improves

In Urdu and Persian poetry, **خودی (*Khudi*)** is Allama Muhammad Iqbal's word for **sovereign selfhood**: knowing your own mind instead of drifting on someone else's script. Khudi does not pretend to *be* you; it clears noise and preserves your standards so you stay free to create, choose, and think:

1. **Two Voices, never blended:** Logs your exact words separately from the agent's labelled interpretation (`**Read:**`) so slow paraphrase drift never corrupts your standards ([Two-Voice Memory](docs/03-two-voice-memory.md)).
2. **Intent-aware Autonomous Dreaming:** Runs reflection passes separately from live tasks (nightly around 18:10, Sunday full sweep, and same-day corrections) to catch both recurring friction and the underlying human taste and agent reflex behind misses ([Dreaming & Reflection](docs/04-dreaming-and-reflection.md)).
3. **Graduates repeating habits into portable Layers:** When a workflow settles into `2+` scripts or `3+` playbooks, Khudi helps promote it into a clean zero-context layer that any new agent can load cold without losing quality.
4. **Honest Codex, Research & Calm Attention:** Tracks real relationships (`Warmth`, `Proof`, `Bridge`, `Option`, `Win`) with unknowns marked `—` rather than inflated `0`s, checks primary scholarly sources, keeps external messages as drafts until you approve, and protects quiet hours ([Everyday Superpowers](docs/05-everyday-superpowers.md)).

### Two Voices in Practice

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

---

<a id="whats-included"></a>

## What's Included (24 Single-Job Skills + 8 Starter Defaults)

Each skill stays focused on one job, sets the right **state of mind and invariants** for capable models, and outputs clean formats any fresh agent can consume immediately:

| Agent Disciplines (`agent/`, 12) | Domain & Daily Packs (`packs/`, 12) |
| :--- | :--- |
| [`bench-collaboration`](agent/bench-collaboration/SKILL.md): parallel delegation under one editorial voice | [`codex`](packs/codex/SKILL.md): local people, orgs, rooms, Dijkstra intros & snapshots ([`schema.sql`](packs/codex/schema.sql)) |
| [`clear-writing`](agent/clear-writing/SKILL.md): STE100 + DEAR/AAA empathy, voice lanes, overlays | [`social-capital-loop`](packs/social-capital-loop/SKILL.md): 5-stage loop (`Warmth`, `Proof`, `Bridge`, `Option`, `Win`) |
| [`outbox-and-gates`](agent/outbox-and-gates/SKILL.md): draft-only send gates, task clocks, blind-reader checks | [`inbox-triage`](packs/inbox-triage/SKILL.md): 5 protected lanes, unread doctrine, RFC 8058 unsubscribes |
| [`dreaming-autonomous`](agent/dreaming-autonomous/SKILL.md): autonomous nightly/Sunday/correction & L0 passes | [`morning-brief`](packs/morning-brief/SKILL.md): 5-line morning brief, quiet hours, delta-only pulses |
| [`wisdom-distillation`](agent/wisdom-distillation/SKILL.md): qualia & reflex analysis, `-v2` fixes, partial supersedes | [`calendar-and-loops`](packs/calendar-and-loops/SKILL.md): clash verdicts, open-loops state machine, horizon checks |
| [`hub-dataviz`](agent/hub-dataviz/SKILL.md): computed answer integrity, fail-closed privacy, viewports | [`consensus-research`](packs/consensus-research/SKILL.md): peer-reviewed Consensus + primary scholarly checks |
| [`make-the-tool`](agent/make-the-tool/SKILL.md): gather requirements first, dry-run/`--go`, duplicate guard | [`onboarding`](packs/onboarding/SKILL.md): Day-0 transcript import, skill migration prompt, Web Hub tour |
| [`cli-and-tool-testing`](agent/cli-and-tool-testing/SKILL.md): strict exit codes `0/1/2/3`, offline fixtures, controls | [`migrate-my-skills`](packs/migrate-my-skills/SKILL.md): move existing rules & scripts cleanly into a private layer |
| [`smart-recall`](agent/smart-recall/SKILL.md): automatic `khudi hydrate`, query rotation, `scope:` isolation | [`own-your-tech`](packs/own-your-tech/SKILL.md): capability planes, Unix tools, tested `rclone` backups |
| [`two-voice-wisdoms`](agent/two-voice-wisdoms/SKILL.md): L0/L1/L2 memory contract, `Limits:`, `khudi append` | [`layer-authoring`](packs/layer-authoring/SKILL.md): build `skills/` + `tools/` packages, optional `[requires]`, leak checks |
| [`verify-first`](agent/verify-first/SKILL.md): trace end-to-end, positive controls, verify after edits | [`starter-wisdoms`](packs/starter-wisdoms/SKILL.md): 8 inspectable, editable starter defaults seeded on init |
| [`negative-space-and-retro`](agent/negative-space-and-retro/SKILL.md): spot silent zero failures, widen before adding | [`weekly-maintenance`](packs/weekly-maintenance/SKILL.md): weekly backup/restore check, `codex snapshot`, sync & updates |

---

<details>
<summary><strong>Under the Hood: Architecture, Privacy Scope & Full CLI / MCP Reference</strong> (click to expand)</summary>

```mermaid
flowchart LR
    Chat["1. Live Work<br/>Decision or correction"] -->|khudi append| Log["2. Two-Voice Log (L2)<br/>Your words + agent read"]
    Log -->|Autonomous Dreaming| Tiers["3. Distilled Tiers<br/>L0 WISDOM.md · L1 playbooks.md"]
    Tiers -->|khudi lint| Safe["4. Verified Case Law<br/>Citations, caps, leak check"]
    Safe -->|SQLite FTS5| Recall["5. Smart Hydration<br/>Top matches via khudi hydrate"]
    Recall -->|Better aligned turn| Chat
```

* **Zero runtime dependencies:** Pure Python 3.9+ stdlib (`sqlite3` with FTS5, `flock` atomic writes, `khudi mcp` stdio JSON-RPC server, and `khudi ui` local HTTP server).
* **Privacy & network boundary:** Everything stays under `~/.khudi/` (`KHUDI_HOME`). Zero analytics, telemetry, or credential scanning (`~/.ssh`, `.env`, tokens untouched). Outbound calls happen only on PyPI `uvx` install, explicit `khudi layer add/update`, optional `khudi update` checks (`--offline` disables), or explicit `khudi codex enrich` fetches.
* **Docker container note:** The root [`Dockerfile`](Dockerfile) exists strictly so the Glama MCP directory can build and grade `khudi mcp` in isolation (TDQS); local desktop users install via `uv`, `pip`, or plugin marketplaces.

| Command | Purpose |
| :--- | :--- |
| `./khudi init [--profile name] [--dir path]` | Seeds `brain/` from [`stubs/`](stubs/), writes `khudi.toml`, indexes into FTS5, and syncs skills/layers across detected harnesses. |
| `./khudi layer <add\|list\|update\|remove\|install-deps>` | Manages compartmentalised `skills/` + `tools/` layers, seeds missing stubs cleanly, and mounts `/layers/<slug>/` Hub pages. |
| `./khudi sync [--all-harnesses] [--no-hooks]` | Refreshes active skill links (`Shared < Layers < Private brain/skills/`), rules, and hooks across harnesses without touching `brain/`. |
| `./khudi update [--check \| --apply]` | Checks upstream Shared and layer updates and asks before applying without touching `brain/`. |
| `./khudi append [--file entry.md] [--dry-run]` | Validates Two-Voice structure and atomically appends one entry to `log.md`. |
| `./khudi dream <--status \| --mark-done \| --handback reason>` | Tracks autonomous Dreaming runs in `~/.khudi/dream-state.json` without advancing cutoffs on failure. |
| `./khudi lint [--leak-check] [--leaks-only] [--rebase]` | Verifies schema, unique IDs, `supersedes:` links, L0/L1 caps, citations, SHA-256 baseline, and leaks. |
| `./khudi hydrate "<query>" [--task slug] [--scope s]` | Queries SQLite FTS5 with `scope:` awareness, multi-turn `--session` rotation, and Dreaming/Backup/Update nudges. |
| `./khudi hook [--limit 6] [--offline]` | `UserPromptSubmit` hook: expands short follow-ups, injects `<khudi-context>`, and rotates non-rule hits across turns. |
| `./khudi codex <subcommand>` | Manages `codex.sqlite`: `init`, `person-add`, `org-add`, `room-add`, `edge-add`, `touch`, `stage-set`, `stage-confirm`, `brief`, `intro` (Dijkstra), `gaps`, `enrich`, `import`, `merge-queue`, `merge`, `dnc-add`, `forget`, `snapshot`. |
| `./khudi mcp` | Runs the 6-tool stdio JSON-RPC 2.0 MCP server (`khudi_init`, `khudi_hydrate`, `khudi_append`, `khudi_supersede`, `khudi_lint`, `khudi_status`). |
| `./khudi import [<path> \| --discover \| --auto]` | Discovers local transcripts or imports exports into scrubbed `import-staging.md` for Day-0 Seed Dreaming. |
| `./khudi ui [--port 8420]` | Launches the read-only Hub (`/`, `/wisdoms/`, `/codex/`, `/social/`, and `/layers/<slug>/`). |
| `./khudi doctor` | Verifies Python 3, SQLite FTS5, active/custom skills, layers, binary checks, harnesses, lint, backups, and updates. |

</details>

---

Open-sourced under [MPL-2.0](LICENSE) by **dsq.studio** (<a href="https://dsq.studio">dsq.studio</a>), an independent research studio.
