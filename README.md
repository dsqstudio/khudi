<!-- mcp-name: io.github.dsqstudio/khudi -->
<p align="center">
  <img src="assets/khudi-hero.png" alt="khudi. Agnostic recursive self alignment harness." width="840" />
</p>

<p align="center">
  <strong>Agnostic recursive self-alignment harness.</strong><br/>
  Turns any AI tool or model into a private system you own that remembers how you think.<br/>
  Built by <a href="https://dsq.studio">dsq.studio</a> (<a href="https://github.com/dsqstudio">GitHub</a>).
</p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MPL--2.0-C2593F?style=flat-square" alt="MPL-2.0 License"></a>
  <a href="https://pypi.org/project/khudi/"><img src="https://img.shields.io/pypi/v/khudi?color=2b4162&style=flat-square" alt="PyPI version"></a>
  <a href="https://registry.modelcontextprotocol.io/v0/servers?search=khudi"><img src="https://img.shields.io/badge/MCP%20Registry-io.github.dsqstudio%2Fkhudi-C89B54?style=flat-square" alt="Official MCP Registry"></a>
  <a href="https://glama.ai/mcp/servers/dsqstudio/khudi"><img src="https://img.shields.io/badge/Glama-MCP%20Server-2b4162?style=flat-square" alt="Khudi MCP Server on Glama"></a>
  <img src="https://img.shields.io/badge/python-3.9%2B%20stdlib%20only-1b2638?style=flat-square" alt="Python 3 stdlib only">
  <img src="https://img.shields.io/badge/dependencies-zero-C89B54?style=flat-square" alt="Zero external dependencies">
  <a href="https://dsqstudio.github.io/khudi/"><img src="https://img.shields.io/badge/docs-khudi%20book-2b4162?style=flat-square" alt="Khudi Docs"></a>
</p>

<p align="center">
  <a href="#quick-start">Quick Start</a> ·
  <a href="#first-5-minutes">First 5 Minutes</a> ·
  <a href="#extensible-by-design">Extensible Layers</a> ·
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

Even when installed purely as a plugin, `[khudi] First-time setup` prompts your AI automatically on your first turn to run 60-second onboarding, offer transcript import, and ask if you want any personal domain skills added in `brain/skills/`.

Check health, review upstream updates, or launch your local Web Hub anytime:

```bash
khudi doctor      # verify Python, SQLite FTS5, active skills, lint, backups, and updates
khudi update      # check if Khudi has updates for newer models (asks before applying)
khudi ui          # open http://127.0.0.1:8420 (Hub /, /wisdoms/, /codex/, /social/)
```

> **Requirements:** An agentic tool with local file and terminal access (Claude Code, Cursor, Antigravity, Codex, T3 Code, Hermes, OpenClaw, Rakazo, or Claude Desktop with MCP) and Python 3.9+. Plain browser chat windows cannot run Khudi directly. On ephemeral cloud VMs, set `export KHUDI_HOME=/workspace/.khudi`.

---

<a id="first-5-minutes"></a>

## Your First 5 Minutes: Commands & Prompts

Ask naturally in plain English, or invoke any skill manually via **`/khudi:<skill>`** (plugin installs) or **`/khudi-<skill>`** (`khudi init` / `khudi sync`). Run `khudi doctor` anytime to see what is active.

| Superpower | Try saying this to your AI |
| :--- | :--- |
| **Open the Web Hub** | *"Open my Khudi Web Hub so I can explore my wisdoms, Codex, and social loop."* |
| **Learn from past chats** | *"Check what AI transcripts exist on my computer, ask before importing them, and run Day-0 Seed Dreaming."* |
| **Lock a lasting rule** | *"Remember this as a Khudi rule: keep updates under five short bullets with no markdown tables."* |
| **Relationships & intros** | *"Initialise my Codex, log that I met Maya at Civic Meetup, and find my warmest intro path to Jordan."* |
| **Peer-reviewed research** | *"Use Consensus Research to check peer-reviewed studies before recommending X."* |
| **Clear drafts & local tools** | *"Draft a calm reply with Clear Writing"* or *"We repeat this weekly; design a small tested script in `brain/tools/`."* |

See all 15 built-in skills, slash commands, and prompt examples in [Chapter 02 · Your First Hour](https://dsqstudio.github.io/khudi/02-first-hour-skills-and-prompts.html).

---

<a id="extensible-by-design"></a>

## Extensible by Design (Spacemacs-Inspired Layers)

Khudi borrows **Spacemacs's modular layer architecture** so you can customise every built-in rule or skill, add your own domain skills (cooking, fitness, finance, research), and share packs without ever fighting `khudi update`.

| Layer | Where it lives | What it holds | Update safety |
| :--- | :--- | :--- | :--- |
| **Layer 1 · Core & Packs** | [`agent/`](agent/) and [`packs/`](packs/) | 15 universal built-in skills, blank `stubs/`, and `codex/schema.sql` | Updated safely via `khudi update` |
| **Layer 2 · Your Private Brain** | `~/.khudi/profiles/<name>/brain/` | Your `WISDOM.md`, `playbooks.md`, `log.md`, Codex graph, `tools/`, and custom `brain/skills/` | **Overrides Layer 1**; never overwritten by updates |
| **Layer 3 · Open Loops** | `brain/open-loops.md` | Live tasks, waiting-on threads, and schedule holds | Yours alone; never shared |

Read more: [Making It Yours & Custom Skills (`brain/skills/`)](https://dsqstudio.github.io/khudi/06-making-it-yours.html) · [Authoring & Sharing Packs](https://dsqstudio.github.io/khudi/06-making-it-yours.html#package--share-custom-packs-pack-authoring)

---

## What Khudi Is

**Khudi (خودی)** is an agnostic recursive self-alignment harness. It turns your AI setup, across whichever app or model you use this month, into a private local system you own. Under the hood it stays radically simple: **a small Python standard-library CLI and MCP server, a local SQLite FTS5 search index (with an extensible interface for future vector backends), a local relationship graph (`khudi codex`), and structured Markdown skills.**

In Urdu and Persian poetry, **خودی (*Khudi*)** is Allama Muhammad Iqbal's word for **sovereign selfhood**: knowing your own mind instead of drifting on someone else's script. Khudi does not try to be you; it makes you *more* you. Its skills instruct your agent to respect your voice, draft before sending, guard your attention with *eyes-only* briefings when you connect mail or feeds, and turn repeating chores into small inspectable scripts rather than burning tokens winging them.

---

<a id="how-khudi-gets-alignment"></a>

## How Khudi Gets Alignment

1. **Captures your *why* without blending voices:** logs decisions, corrections, and hard rules via `khudi append`, keeping your exact quote separate from the agent's labelled `**Read:**` ([Two-Voice Memory](docs/03-two-voice-memory.md)).
2. **Automatic, workspace-aware recall:** indexes your brain in SQLite FTS5, wires a `UserPromptSubmit` hook in Claude Code plus always-on rules across 8 harnesses, rotates non-rule hits across multi-turn chats while pinning hard rules, and badges repo-specific entries so projects never poison one another ([Smart Recall](agent/smart-recall/SKILL.md)).
3. **Separate, self-reflective Dreaming passes:** runs outside live tasks over everything accumulated since the last check. NREM distils logs and corrections into cited playbooks; REM spots lateral ideas and friction ([Dreaming & Reflection](docs/04-dreaming-and-reflection.md)).
4. **Social Codex and Social Loop:** tracks people, organisations, event rooms, Dijkstra warm-intro paths, follow-up gaps, candidate-vs-confirmed stages, and hashed DNC inside `codex.sqlite` ([Everyday Superpowers](docs/05-everyday-superpowers.md)).
5. **Research, Clear Writing, and Calm Attention:** pairs peer-reviewed [Consensus Research](packs/consensus-research/SKILL.md) and [Verify First](agent/verify-first/SKILL.md) with STE100 + DEAR/AAA drafting ([Clear Writing](agent/clear-writing/SKILL.md)) and human-first inbox/horizon briefings ([Calm Attention](packs/calm-attention/SKILL.md)).
6. **Build tools and custom skills when they earn their keep:** co-create small stdlib scripts in `brain/tools/` or layer your own personal skills in `brain/skills/` with automatic leak checks ([Making It Yours](docs/06-making-it-yours.md)).
7. **One local Web Hub and full data ownership:** inspect everything in `khudi ui` (`/` Hub Launcher, `/wisdoms/`, `/codex/`, `/social/`), back up plain Markdown + SQLite with `rclone`, and pull upstream updates cleanly with `khudi update` ([Sync, Backups & Updates](docs/07-sync-backups-and-updates.md)).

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
    Log -->|NREM + REM Dreaming| Tiers["3. Distilled Tiers<br/>L0 WISDOM.md · L1 playbooks.md"]
    Tiers -->|khudi lint| Safe["4. Verified Case Law<br/>Citations, caps, leak check"]
    Safe -->|SQLite FTS5| Recall["5. Smart Hydration<br/>Top matches via khudi hydrate"]
    Recall -->|Better aligned turn| Chat
```

---

<a id="whats-included"></a>

## What's Included (15 Universal Skills + 8 Editable Defaults)

Running `khudi init` syncs **15 universal built-in skills** and concise always-on rules to **Claude Code, Cursor, Antigravity, Codex, T3 Code, Hermes, OpenClaw, and Rakazo**, wires a `UserPromptSubmit` hook in Claude Code, and seeds `~/.khudi/profiles/<name>/brain/` with 8 editable starter wisdoms. Every built-in skill and starter nudge is a starting point you can adapt in `brain/skills/` or supersede in `log.md`, and onboarding offers to generate any extra personal skills (such as cooking, fitness, or budgeting) directly inside `brain/skills/`.

| Under the Hood ([`agent/`](agent/)) | On the Table ([`packs/`](packs/)) |
| :--- | :--- |
| [`two-voice-wisdoms`](agent/two-voice-wisdoms/SKILL.md): L0/L1/L2 logs, `Limits:`, `khudi append` | [`onboarding`](packs/onboarding/SKILL.md): quick setup, optional personal skills, Day-0 history import |
| [`dreaming`](agent/dreaming/SKILL.md): separate NREM steering audit, REM, Seed Dreaming | [`starter-wisdoms`](packs/starter-wisdoms/SKILL.md): 8 editable starter nudges seeded on init |
| [`smart-recall`](agent/smart-recall/SKILL.md): automatic `khudi hydrate` before acting | [`calm-attention`](packs/calm-attention/SKILL.md): ±4 day horizon, inbox triage, eyes-only feeds |
| [`verify-first`](agent/verify-first/SKILL.md): open primary sources, date facts, verify people | [`consensus-research`](packs/consensus-research/SKILL.md): peer-reviewed Consensus + scholarly checks |
| [`clear-writing`](agent/clear-writing/SKILL.md): STE100 + DEAR/AAA prose + [`process.md`](agent/clear-writing/process.md) | [`codex`](packs/codex/SKILL.md): SQLite people, orgs, rooms, warm paths & gaps ([`schema.sql`](packs/codex/schema.sql)) |
| [`make-the-tool`](agent/make-the-tool/SKILL.md): align first, then tiny stdlib/Unix tools | [`own-your-tech`](packs/own-your-tech/SKILL.md): `rclone` backups, profiles, [Rakazo](https://github.com/elie222/rakazo), [T3 Code](https://github.com/pingdotgg/t3code), ACP |
| [`bench-collaboration`](agent/bench-collaboration/SKILL.md): coordinate specialist subagents under one clear voice | [`pack-authoring`](packs/pack-authoring/SKILL.md): Layer 1/2/3 packs, Syncthing sync, leak checks |
| [`hub-dataviz`](agent/hub-dataviz/SKILL.md): answer-first local views, privacy at export |  |

## Privacy, Storage & Network Scope

* **Local storage only:** Your brain, SQLite FTS5 index, and Codex graph live exclusively under `~/.khudi/` (`KHUDI_HOME`). Zero analytics, zero telemetry, and zero credential reading (`~/.ssh`, `.env`, and tokens are untouched).
* **Explicit outbound calls only:** `uvx khudi mcp` resolves the wheel from `pypi.org` on initial run (use `pip install khudi` or a git clone offline); `khudi update` checks upstream (`KHUDI_NO_UPDATE_CHECK=1` disables it); `khudi codex enrich` fetches public URLs only when invoked, respecting `robots.txt`.

<details>
<summary><strong>Full CLI &amp; MCP Command Reference</strong> (click to expand)</summary>

| Command | Purpose |
| :--- | :--- |
| `./khudi init [--profile name] [--dir path]` | Seeds `brain/` from [`stubs/`](stubs/), writes `khudi.toml`, indexes into SQLite FTS5, and syncs Layer 1 + `brain/skills/` overrides across detected harnesses. |
| `./khudi sync [--all-harnesses] [--no-hooks]` | Refreshes active skill links (with `brain/skills/` winning over Layer 1), rules, and hooks across all 8 harnesses without touching `brain/`. |
| `./khudi update [--check \| --apply]` | Checks if Layer 1 has newer alignment improvements and asks before updating without touching `brain/`. |
| `./khudi append [--file entry.md] [--dry-run]` | Validates Two-Voice structure and atomically appends one entry to `log.md`. |
| `./khudi lint [--leak-check] [--rebase]` | Verifies schema, unique IDs, `supersedes:` links, L0/L1 caps, citations, SHA-256 baseline, and leaks. |
| `./khudi hydrate "<query>" [--task slug] [--scope s]` | Queries SQLite FTS5 with `scope:` awareness, multi-turn `--session` variety rotation (hard rules pinned), and pull-based nudges. |
| `./khudi hook [--limit 6] [--offline]` | `UserPromptSubmit` hook: expands short follow-ups, injects `<khudi-context>`, and rotates non-rule hits across turns. |
| `./khudi codex <subcommand>` | Manages `codex.sqlite`: `init`, `person-add`, `org-add`, `room-add`, `edge-add`, `touch`, `stage-set`, `stage-confirm`, `brief`, `intro` (Dijkstra), `gaps`, `enrich`, `import`, `merge-queue`, `merge`, `dnc-add`, `forget`. |
| `./khudi mcp` | Runs a stdio JSON-RPC 2.0 MCP server exposing `khudi_hydrate`, `khudi_append`, and `khudi_lint`. |
| `./khudi import [<path> \| --discover \| --auto]` | Discovers local harness transcripts or imports exports/Markdown into scrubbed `import-staging.md` for Day-0 Seed Dreaming. |
| `./khudi ui [--port 8420]` | Launches the read-only, phone-first Hub Launcher (`/`), Wisdoms (`/wisdoms/`), 6-tab Codex (`/codex/`), and Social Loop (`/social/`). |
| `./khudi doctor` | Checks Python 3, SQLite FTS5, active/custom skill count, harnesses, `brain/` health, `khudi lint`, backup freshness, and update status. |

</details>

---

Open-sourced under [MPL-2.0](LICENSE) by **dsq.studio** (<a href="https://dsq.studio">dsq.studio</a>), an independent research studio.
