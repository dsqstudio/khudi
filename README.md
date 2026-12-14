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

1. **Less steering, real alignment:** Every time you pause, push back, or praise an outcome, Khudi captures your exact words separately from the agent's interpretation (`**Read:**`) and tracks **Dreaming** reflection passes (`khudi dream --status` + pull-based nudges) to understand your *nuance, taste, and agent failure reflexes*, not shallow keyword rules.
2. **Portable skills, owned completely by you:** Your memory and habits travel effortlessly across Claude Code, Cursor, Antigravity, Codex, and compatible desktop tools, solving cross-app memory cleanly without vendor lock-in.
3. **Portable Khudi Layers (`skills + tools + nixpkgs`, easy to share):** Inspired by **Spacemacs layers**, modular folders package single-job skills alongside tested deterministic scripts and optional `nixpkgs` / CLI binaries (`pack.toml`). You share a working slice of your real tooling in one command (`khudi layer add <you>/<repo>`), never just dry Markdown prompts, while Dreaming proposes graduating mature habits cleanly via `khudi-layer-authoring`.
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
npx skills add dsqstudio/khudi          # installs Markdown skills only (no CLI or MCP server)

# Option C: Clone locally (tracks git updates via `./khudi update`)
git clone https://github.com/dsqstudio/khudi.git && cd khudi && ./khudi init
```

* **Install parity:** terminal hooks and always-on rules require `khudi init`. Pure plugin installs surface `[khudi] First-time setup` onboarding automatically on your first MCP `khudi_hydrate` call. `npx skills add` installs the 24 skill files only, without the CLI or **15-tool** MCP server.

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

## Portable Khudi Layers & What You Back Up

Most skill installers copy static Markdown files into one app folder and overwrite your edits on the next update. **Portable Khudi Layers** (inspired by **Spacemacs layers**) bundle **skills + deterministic scripts + optional `nixpkgs` / CLI binaries (`pack.toml`) + tests** into one self-contained domain unit (client work, home admin, research, finance) so you share real working tooling cleanly without touching your private brain.

<p align="center">
  <img src="assets/diagrams/layers-and-ownership.svg" alt="Portable Khudi Layers: what you share with friends, what updates cleanly, and what you back up" width="840" />
</p>

### What You Back Up vs What You Share

| What lives here | Path | Action | Notes |
| :--- | :--- | :--- | :--- |
| **Your Brain & Live Tasks** | `~/.khudi/profiles/<name>/brain/` + `khudi.toml` | **Back up + Syncthing** | 100% private (`log.md`, `WISDOM.md`, `playbooks.md`, `codex.sqlite`, `open-loops.md`, `brain/skills/`, `brain/tools/`). Updates never touch it. |
| **Installed Layers & Core** | `~/.khudi/layers/` + `agent/` + `packs/` | **Re-installable** | Updates cleanly via `khudi update` and `khudi layer update` without overwriting private files. |
| **Portable Layers You Craft** | `~/my-layers/<domain>/` | **Self-publish & share** | Zero private backstory inside: scan with `khudi lint --dir . --leaks-only`, push to GitHub, and friends run `khudi layer add <you>/<repo>`. |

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
    ├── WISDOM.md             Core Principles (L0: always in prompt, <=15 rules)
    ├── playbooks.md          Topic Playbooks (L1: loaded by topic, settled private rulings)
    ├── log.md + index.md     Case Law (L2: source of truth, verbatim quotes + reads)
    ├── open-loops.md         Live tasks: errands, waits, schedule holds
    ├── codex.sqlite          contacts, rooms, routes (+ snapshots/codex-latest.sqlite for sync)
    ├── skills/               your private overrides (always beat Core & Layers)
    └── tools/                small scripts built for your repeating tasks

~/my-layers/<domain>/         YOUR portable zero-context layers        [GIT / SHAREABLE]
├── pack.toml
├── skills/<name>/SKILL.md    self-contained skill (zero prior context required)
└── tools/ + tests/           tested scripts, safe to hand to any teammate or fresh AI
```

See [Chapter 06 · Making It Yours](https://dsqstudio.github.io/khudi/06-making-it-yours.html) for the full **Shared / Private / Live tasks** privacy breakdown, custom overrides, and optional binary checks (`[requires]`). Manage layers symmetrically in three commands (never touching `brain/`):

```bash
khudi layer add dsqstudio/khudi-layer-example      # install from GitHub or a local folder
khudi layer update dsqstudio/khudi-layer-example   # pull updates safely
khudi layer remove dsqstudio/khudi-layer-example   # clean symmetric removal
```

Want to craft and self-publish your own layer? Fork [**`dsqstudio/khudi-layer-example`**](https://github.com/dsqstudio/khudi-layer-example) (`weekly-review`: skill + CLI tool + optional `nixpkgs` / `bins` + tests), check for accidental leaks with `khudi lint --dir . --leaks-only`, push to GitHub, and share one command. Full walkthrough in [Chapter 06 · Making It Yours](https://dsqstudio.github.io/khudi/06-making-it-yours.html).

---

<a id="how-it-works"></a>

## How Khudi Self-Aligns & Self-Improves

In Urdu and Persian poetry, **خودی (*Khudi*)** is Allama Muhammad Iqbal's word for **sovereign selfhood**: knowing your own mind instead of drifting on someone else's script. Khudi does not pretend to *be* you; it clears noise and preserves your standards so you stay free to create, choose, and think:

<p align="center">
  <img src="assets/diagrams/self-alignment-loop.svg" alt="How Khudi self-aligns across Case Law (L2), Topic Playbooks (L1), and Core Principles (L0)" width="840" />
</p>

1. **Two Voices, never blended, across three prompt-cadence files:** Your alignment bedrock is **Case Law** (`log.md`, `L2`, retrieved on demand via `khudi hydrate`), where your verbatim words stay strictly separate from the agent's labelled `**Read:**`. Dreaming distils repeated calls into **Topic Playbooks** (`playbooks.md`, `L1`, loaded by topic for your personal settled rulings, distinct from shareable Skills) and **Core Principles** (`WISDOM.md`, `L0`, always loaded in every prompt, `<=15` rules). Here `L0 / L1 / L2` means **prompt frequency, not importance** (full guide and diagram in [Chapter 03 · Two-Voice Memory](https://dsqstudio.github.io/khudi/03-two-voice-memory.html)).
2. **Honest, tracked Dreaming:** Tracks per-profile cutoffs and uncovered evenings (`khudi dream --status`) and emits pull-based nudges during hydrated chats so reflection runs separately from live work; automated `~18:10` / Sunday scheduling uses your tool's own scheduler or cron ([Chapter 04 · Dreaming & Reflection](https://dsqstudio.github.io/khudi/04-dreaming-and-reflection.html)).
3. **Proposes graduating repeating habits into portable Layers:** When a workflow settles into `2+` scripts or `3+` playbooks, Dreaming proposes promoting it into a clean zero-context layer via `khudi-layer-authoring` (a guided workflow, not a background auto-compiler).
4. **Honest Codex, Research & Calm Attention:** Tracks real relationships (`Warmth`, `Proof`, `Bridge`, `Option`, `Win`) with unverified metrics left explicitly unknown rather than inflated to `0`, checks primary scholarly sources, keeps external messages as drafts until you approve, and protects quiet hours ([Chapter 05 · Everyday Superpowers](https://dsqstudio.github.io/khudi/05-everyday-superpowers.html)).

---

<a id="whats-included"></a>

## What's Included (24 Single-Job Skills + 8 Starter Defaults)

Each skill stays focused on one job, sets the right **state of mind and invariants** for capable models, and outputs clean formats any fresh agent can consume immediately:

| Agent Disciplines (`agent/`, 12) | Domain & Daily Packs (`packs/`, 12) |
| :--- | :--- |
| [`bench-collaboration`](agent/bench-collaboration/SKILL.md): parallel delegation under one editorial voice | [`codex`](packs/codex/SKILL.md): local people, orgs, rooms, Dijkstra intros & snapshots ([`schema.sql`](packs/codex/schema.sql)) |
| [`clear-writing`](agent/clear-writing/SKILL.md): STE100 + DEAR/AAA empathy, voice lanes, overlays | [`social-capital-loop`](packs/social-capital-loop/SKILL.md): 5-stage loop (`Warmth`, `Proof`, `Bridge`, `Option`, `Win`) |
| [`outbox-and-gates`](agent/outbox-and-gates/SKILL.md): draft-only send gates, task clocks, blind-reader checks | [`inbox-triage`](packs/inbox-triage/SKILL.md): 5 protected lanes, unread doctrine, safe header unsubscribes |
| [`dreaming-autonomous`](agent/dreaming-autonomous/SKILL.md): nightly/Sunday/correction Dreaming & separate Core Principles (L0) review | [`morning-brief`](packs/morning-brief/SKILL.md): 5-line morning brief, quiet hours, delta-only pulses |
| [`wisdom-distillation`](agent/wisdom-distillation/SKILL.md): qualia & reflex analysis, `-v2` fixes, partial supersedes | [`calendar-and-loops`](packs/calendar-and-loops/SKILL.md): clash verdicts, open-loops state machine, horizon checks |
| [`hub-dataviz`](agent/hub-dataviz/SKILL.md): computed answer integrity, fail-closed privacy, viewports | [`consensus-research`](packs/consensus-research/SKILL.md): peer-reviewed Consensus + primary scholarly checks |
| [`make-the-tool`](agent/make-the-tool/SKILL.md): gather requirements first, dry-run/`--go`, duplicate guard | [`onboarding`](packs/onboarding/SKILL.md): Day-0 transcript import, skill migration prompt, Web Hub tour |
| [`cli-and-tool-testing`](agent/cli-and-tool-testing/SKILL.md): strict exit codes `0/1/2/3`, offline fixtures, controls | [`migrate-my-skills`](packs/migrate-my-skills/SKILL.md): move existing rules & scripts cleanly into a private layer |
| [`smart-recall`](agent/smart-recall/SKILL.md): automatic `khudi hydrate`, query rotation, `scope:` isolation | [`own-your-tech`](packs/own-your-tech/SKILL.md): capability planes, Unix tools, tested `rclone` backups |
| [`two-voice-wisdoms`](agent/two-voice-wisdoms/SKILL.md): Core Principles (L0), Topic Playbooks (L1) & Case Law (L2) contract, `khudi append` | [`layer-authoring`](packs/layer-authoring/SKILL.md): build `skills/` + `tools/` packages, optional `[requires]`, leak checks |
| [`verify-first`](agent/verify-first/SKILL.md): trace end-to-end, positive controls, verify after edits | [`starter-wisdoms`](packs/starter-wisdoms/SKILL.md): 8 inspectable, editable starter defaults seeded on init |
| [`negative-space-and-retro`](agent/negative-space-and-retro/SKILL.md): spot silent zero failures, widen before adding | [`weekly-maintenance`](packs/weekly-maintenance/SKILL.md): weekly backup/restore check, `merge-inbox`, `codex snapshot`, sync & updates |

---

<details>
<summary><strong>Under the Hood: Architecture, Privacy Scope &amp; CLI / 15-Tool MCP Summary</strong> (click to expand)</summary>

```mermaid
flowchart LR
    Chat["1. Live Work<br/>Decision or correction"] -->|khudi append| Log["2. Case Law (L2 · log.md)<br/>Source of truth: your words + agent read"]
    Log -->|Dreaming pass| Tiers["3. Distilled Files<br/>Topic Playbooks (L1) · Core Principles (L0)"]
    Tiers -->|khudi lint| Safe["4. Verified Rules<br/>Citations, caps, leak check"]
    Safe -->|SQLite FTS5| Recall["5. Smart Hydration<br/>Top matches via khudi hydrate"]
    Recall -->|Better aligned turn| Chat
```

* **Zero runtime dependencies:** Pure Python 3.9+ stdlib (`sqlite3` with FTS5, `flock` atomic writes, **15-tool** `khudi mcp` stdio JSON-RPC server with MCP Resources and Prompts for shell-less clients, and `khudi ui` local HTTP server).
* **Privacy & network boundary:** Everything stays under `~/.khudi/` (`KHUDI_HOME`). Zero analytics, telemetry, or credential scanning (`~/.ssh`, `.env`, tokens untouched). Outbound calls happen only on PyPI `uvx` install, explicit `khudi layer add/update`, optional `khudi update` checks (`--offline` disables), or explicit `khudi codex enrich` fetches.
* **Docker container note:** The root [`Dockerfile`](Dockerfile) exists strictly so the Glama MCP directory can build and grade `khudi mcp` in isolation; local desktop users install via `uv`, `pip`, or plugin marketplaces.
* **Full CLI & 15-Tool MCP Reference:** Core commands include `khudi init`, `layer`, `sync`, `update`, `append`, `merge-inbox`, `dream`, `lint`, `hydrate`, `hook`, `codex` (including `proof-add`, `proof-verify`, `dnc-check`, `snapshot`), `mcp` (15 tools + Resources & Prompts covering Memory, Open Loops, Dreaming, Codex, Doctor, and Layers), `import`, `ui`, and `doctor`. See the complete command table in [Chapter 08 · Philosophy & Architecture](https://dsqstudio.github.io/khudi/08-philosophy-and-architecture.html).

</details>

---

Open-sourced under [MPL-2.0](LICENSE) by **dsq.studio** (<a href="https://dsq.studio">dsq.studio</a>), an independent research studio.
