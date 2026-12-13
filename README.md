<!-- mcp-name: io.github.dsqstudio/khudi -->
<p align="center">
  <img src="assets/khudi-hero.png" alt="khudi. Agnostic recursive self alignment harness." width="840" />
</p>

<p align="center">
  <strong>Agnostic recursive self-alignment harness.</strong><br/>
  It turns your AI workflow into a system you own that works with any tool or model and steadily aligns to you.<br/>
  Built by <a href="https://dsq.studio">dsq.studio</a> (<a href="https://github.com/dsqstudio">GitHub</a>).
</p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MPL--2.0-C2593F?style=flat-square" alt="MPL-2.0 License"></a>
  <a href="https://pypi.org/project/khudi/"><img src="https://img.shields.io/pypi/v/khudi?color=2b4162&style=flat-square" alt="PyPI version"></a>
  <a href="https://registry.modelcontextprotocol.io/v0/servers?search=khudi"><img src="https://img.shields.io/badge/MCP%20Registry-io.github.dsqstudio%2Fkhudi-C89B54?style=flat-square" alt="Official MCP Registry"></a>
  <img src="https://img.shields.io/badge/python-3.9%2B%20stdlib%20only-1b2638?style=flat-square" alt="Python 3 stdlib only">
  <img src="https://img.shields.io/badge/dependencies-zero-C89B54?style=flat-square" alt="Zero external dependencies">
  <a href="https://dsqstudio.github.io/khudi/"><img src="https://img.shields.io/badge/docs-khudi%20book-2b4162?style=flat-square" alt="Khudi Docs"></a>
</p>

<p align="center">
  <a href="https://glama.ai/mcp/servers/dsqstudio/khudi"><img src="https://glama.ai/mcp/servers/dsqstudio/khudi/badge" alt="Khudi MCP Server on Glama" height="60" /></a>
</p>

<p align="center">
  <a href="#quick-start">Quick Start</a> ·
  <a href="#how-khudi-gets-alignment">How It Aligns</a> ·
  <a href="#two-voice-example">Two-Voice Example</a> ·
  <a href="#whats-included">What's Included</a> ·
  <a href="https://dsqstudio.github.io/khudi/">Docs</a>
</p>

---

<a id="quick-start"></a>

## Quick Start

Paste this into any agentic tool on your machine:

> **Clone `https://github.com/dsqstudio/khudi`, inspect it carefully and see how it will work for me. If it works for my environment and will help, set it up for me.**

Or install in seconds with zero manual setup (`uv tool` puts `khudi` on your `$PATH`, `pip install khudi` works without `uv`, or clone directly):

```bash
# Option A · Global zero-clone install (keeps `khudi` binary on your $PATH)
uv tool install khudi && khudi init --focus both    # or --focus work / --focus personal
# Without uv: pip install khudi && khudi init --focus both

# Option B · Plugin Marketplaces & Agent Skills (skills.sh)
/plugin install khudi --marketplace dsqstudio/khudi   # Claude Code 2.1.275+ (1-step)
npx skills add dsqstudio/khudi                        # Open Agent Skills directory

# Option C · Clone locally (tracks git updates via `./khudi update`)
git clone https://github.com/dsqstudio/khudi.git && cd khudi
./khudi init --focus both
```

Even if you install purely as a plugin without using the prompt above, Khudi's first-run nudge (`[khudi] First-time setup`) automatically prompts your AI to walk you through 60-second onboarding on your first turn so you feel real alignment from Day 0.

Check health, review upstream improvements, or open your local Web Hub (Wisdoms + Codex) anytime:

```bash
./khudi doctor      # verify Python, SQLite FTS5, synced tools, lint, backups, and updates
./khudi update      # check if Khudi has updates for newer models (ask before applying)
./khudi ui          # open http://127.0.0.1:8420 (Wisdoms), /codex/, and /social/
```

> **Requirements &amp; restrictions:** Khudi needs an **agentic environment with local file and terminal access** (Claude Code, Cursor, Antigravity, Codex, T3 Code, Hermes, OpenClaw, Rakazo, Claude Desktop with MCP, or a persistent-VM assistant with Python 3.9+ and bash). Inside a cloud VM where `$HOME` resets across container rebuilds, set `export KHUDI_HOME=/workspace/.khudi`. Plain browser-only chat windows without local files or terminal access cannot run Khudi directly.

---

## What Khudi Is

**Khudi (خودی)** is an agnostic recursive self-alignment harness. It turns your AI workflow, regardless of which tool or model you use this month, into a private system you own that steadily aligns to you. Under the hood it stays radically simple: **a small local CLI and MCP tool, a local SQLite FTS5 search index (with an extensible store interface for future vector backends), and structured agent skills.**

In Urdu and Persian poetry, **خودی (*Khudi*)** is Allama Muhammad Iqbal's word for **sovereign selfhood**: knowing your own mind and refusing to drift on someone else's script. Remembering those older poetic cultures reminds us that technology does not have to flatten human judgement into generic templates.

Khudi is more than a prompt pack: **it does not try to be you, it makes you more you.** It pairs a local CLI and MCP memory engine, a SQLite search index, and a local Web UI with structured skills that guide how your agent behaves. Those skills instruct your agent to guard your attention (for example, triaging connected inboxes or summarising feeds *eyes-only* when you ask, without ever posting or replying in your name) and to propose small deterministic scripts or battle-hardened Unix tools (`sqlite3`, `rclone`, `rg`) for recurring personal tasks instead of burning tokens winging the same chore twice, while still integrating cleanly with SaaS tools whenever you genuinely need them.

---

<a id="how-khudi-gets-alignment"></a>

## How Khudi Gets Alignment

1. **Captures your *why* across chats:** teaches your agent to log real decisions, corrections, and tastes via `khudi append`, keeping your verbatim words separate from the agent's labelled read ([Two-Voice Wisdoms](docs/02-two-voice-wisdoms.md)).
2. **A Codex and Social Capital Loop:** ships a full local CLI (`khudi codex`) and SQLite graph of people, organisations, rooms, Dijkstra warm-intro paths, gap discovery, candidate-vs-confirmed stages, and fail-closed hashed DNC, paired with a 6-tab **Codex** explorer (`/codex/`) and **Social Loop** dashboard (`/social/`) ([Codex](packs/codex/SKILL.md)).
3. **Separate, self-reflective Dreaming passes:** runs outside live task flow over everything accumulated since the last check. NREM distils raw logs and corrections into cited rules and playbooks, while REM proposes connections across unrelated areas of your life, all driven without cron via pull-based due nudges inside `khudi hydrate` ([Dreaming](docs/03-dreaming.md)).
4. **Learns from where it goes wrong:** during Dreaming passes and after corrections, instructs your agent to audit repeat misses, workarounds, and structural shifts and turn them into cited rules ([Verify First](agent/verify-first/SKILL.md) · [Meta-Analysis](agent/dreaming/SKILL.md)).
5. **Automatic, workspace-aware hydration across multi-turn chats:** indexes your wisdoms (`scope:`), playbooks, skills, and custom scripts in SQLite FTS5, wires a deterministic `UserPromptSubmit` hook (`khudi hook`) in Claude Code plus always-on rules across Cursor, Antigravity, Codex, T3 Code, Hermes, OpenClaw, and Rakazo, blends sparse follow-up prompts cleanly, rotates non-rule wisdoms for variety while pinning local hard rules, badges cross-workspace entries to stop poisoning, and emits pull-based Dreaming, weekly backup, and cached update nudges without cron ([Smart Recall](agent/smart-recall/SKILL.md)).
6. **Keeps tasks and systems grounded:** includes skills for tracking `open-loops.md`, grounding briefings in your ±4 day horizon when calendar tools are connected, and turning repetitive chores into small local scripts in `brain/tools/` ([Calm Attention](packs/calm-attention/SKILL.md) · [Make the Tool](docs/04-make-the-tool.md)).
7. **Light enough to stay out of the way:** works alongside software engineering, everyday life admin, or research without locking you into a single app ([`khudi mcp`](khudilib/mcp.py)).
8. **Psychology-aware communication:** teaches your agent to combine **STE100 clarity with DEAR/AAA narrative and empathy**, drafting in a calm, human voice while leaving final send approval to you ([Clear Writing](agent/clear-writing/SKILL.md)).
9. **A local Web UI to inspect the whole system:** ships a zero-build, phone-first local hub (`khudi ui`) with the **Two-Voice Wisdoms** viewer (`/`), the 6-tab **Codex** explorer (`/codex/`), and the **Social Capital Loop** view (`/social/`) ([Hub UI](khudilib/ui/index.html)).
10. **Fully yours, easy to back up and move:** stores everything as plain Markdown and local SQLite in `~/.khudi/`, ready to back up with `rclone` or `tar` with zero vendor lock-in. Includes `./khudi update` so your agent can notify you and ask before pulling Layer 1 improvements as AI models evolve, works across local agentic tools today, and pairs naturally with [Rakazo](https://github.com/elie222/rakazo), [T3 Code](https://github.com/pingdotgg/t3code), and ACP ([Own Your Tech](packs/own-your-tech/SKILL.md)).

---

<a id="two-voice-example"></a>

## Two Voices, Never Blended

```markdown
### 2026-09-14-new-math-new-art · Question stale frames before polishing them
meta: taste · task: global, building-tools, research-intel · lanes: all · tags: craft, taste, curiosity, correction · people: — · status: active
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
    Safe -->|SQLite FTS5| Recall["5. Smart Hydration<br/>Top ~1.5 KB via khudi hydrate"]
    Recall -->|Better aligned turn| Chat
```

---

<a id="whats-included"></a>

## What's Included (And Fully Editable)

Running `./khudi init` projects skills and concise always-on rules into your installed AI harnesses (Claude Code, Cursor, Antigravity, Codex, T3 Code, Hermes, OpenClaw, and Rakazo), wires a `UserPromptSubmit` hook in Claude Code, and seeds your private `~/.khudi/profiles/<name>/brain/` with eight starter defaults and everyday packs. Khudi celebrates whenever you bend, edit, or replace any default to reach your own self-alignment.

```mermaid
flowchart TB
    subgraph Table["On the Table (packs/ · Editable Life &amp; Craft Packs)"]
        P0["onboarding · starter-wisdoms"]
        P1["calm-attention · consensus-research"]
        P2["codex (people, rooms, Dijkstra warm paths, Social Loop)"]
        P3["pack-authoring · smart-shopper · groceries · own-your-tech"]
    end

    subgraph Brain["Your Private Brain (~/.khudi/profiles/<name>/brain/)"]
        B1["WISDOM.md · playbooks.md · log.md · dreams.md"]
        B2["khudi.sqlite (recall) · codex.sqlite (relationships &amp; rooms)"]
        B3["khudi ui (Wisdoms + Codex Web Hub) · brain/tools/ (your scripts)"]
    end

    subgraph Hood["Under the Hood (agent/ · Alignment Disciplines)"]
        A1["two-voice-wisdoms · dreaming · smart-recall"]
        A2["verify-first · clear-writing · make-the-tool"]
        A3["bench-collaboration · hub-dataviz"]
    end

    Table --> Brain
    Hood --> Brain
```

| Under the Hood ([`agent/`](agent/)) | On the Table ([`packs/`](packs/)) |
| :--- | :--- |
| [`two-voice-wisdoms`](agent/two-voice-wisdoms/SKILL.md): L0/L1/L2 case law, `Limits:`, `Counterexample:`, `khudi append` | [`onboarding`](packs/onboarding/SKILL.md): 30-second setup, 3-question start, and history import |
| [`dreaming`](agent/dreaming/SKILL.md): executable NREM steering meta-analysis, REM proposals, Seed Dreaming | [`starter-wisdoms`](packs/starter-wisdoms/SKILL.md): 8 opinionated starter nudges seeded on init (fully editable) |
| [`smart-recall`](agent/smart-recall/SKILL.md): automatic `khudi hydrate` before planning or answering | [`calm-attention`](packs/calm-attention/SKILL.md): ±4 day horizon, inbox triage, eyes-only feeds |
| [`verify-first`](agent/verify-first/SKILL.md): open primary sources, date facts, verify people claims | [`consensus-research`](packs/consensus-research/SKILL.md): peer-reviewed Consensus (`consensus.app`) + scholarly synthesis |
| [`clear-writing`](agent/clear-writing/SKILL.md): STE100 + DEAR/AAA prose, [`process.md`](agent/clear-writing/process.md) CoT &amp; stop gate | [`codex`](packs/codex/SKILL.md): SQLite people, orgs, rooms, warm paths &amp; gaps ([`schema.sql`](packs/codex/schema.sql)) |
| [`make-the-tool`](agent/make-the-tool/SKILL.md): align-first requirements + tiny stdlib/Unix tools | [`smart-shopper`](packs/smart-shopper/SKILL.md): buy fewer, better things with a 48h pause |
| [`bench-collaboration`](agent/bench-collaboration/SKILL.md): multi-specialist routing and cross-critique | [`groceries-and-meals`](packs/groceries-and-meals/SKILL.md): aisle lists and high-protein vegan batch staples |
| [`hub-dataviz`](agent/hub-dataviz/SKILL.md): answer-first static views, privacy at the exporter | [`own-your-tech`](packs/own-your-tech/SKILL.md): `rclone` backups, profiles, Rakazo/T3 Code/ACP |
|  | [`pack-authoring`](packs/pack-authoring/SKILL.md): Layer 1/2/3 packaging, Syncthing sync, leak checks |

## Privacy, Storage &amp; Network Scope

* **Local storage only:** Your brain, SQLite FTS5 index, and Codex graph live exclusively under `~/.khudi/` (`KHUDI_HOME`). Zero analytics, zero telemetry, and zero credential harvesting (`~/.ssh`, `.env`, or tokens are never read).
* **Explicit outbound calls only:**
  * `uvx khudi mcp` resolves the zero-dependency `khudi` wheel from `pypi.org` on initial setup (run via `pip install khudi` or a local `git clone` for offline machines).
  * `./khudi update` checks `origin` via `git` (disable anytime with `KHUDI_NO_UPDATE_CHECK=1` or `--offline`).
  * `./khudi codex enrich` fetches public pages or Wayback CDX JSON only when you explicitly invoke it, respecting `robots.txt`.
  * `consensus-research` uses whichever web or Consensus tools you already connected in your harness.

<details>
<summary><strong>Full CLI &amp; MCP Command Reference</strong> (click to expand)</summary>

| Command | Purpose |
| :--- | :--- |
| `./khudi init [--profile name] [--dir path]` | Seeds `brain/` from [`stubs/`](stubs/), writes `khudi.toml`, indexes into SQLite FTS5, and syncs skills, always-on rules, and hooks into detected harnesses. |
| `./khudi sync [--all-harnesses] [--no-hooks]` | Refreshes skill links, always-on rules, and hooks across all 8 supported harnesses without touching `brain/`. |
| `./khudi update [--check \| --apply]` | Checks if Layer 1 has newer alignment improvements and lets the user accept/deny updating without touching `brain/`. |
| `./khudi append [--file entry.md] [--dry-run]` | Validates Two-Voice structure and atomically appends one entry to `log.md`. |
| `./khudi lint [--leak-check] [--rebase]` | Verifies entry schema, unique IDs, `supersedes:` links, L0/L1 caps, citations, SHA-256 append-only baseline, and leaks. |
| `./khudi hydrate "<query>" [--task slug] [--scope s]` | Queries SQLite FTS5 with workspace `scope:` awareness and multi-turn `--session` variety rotation (hard rules pinned), plus Dreaming, Backup, and Update nudges. |
| `./khudi hook [--limit 6] [--offline]` | `UserPromptSubmit` hook entrypoint: reads prompt/session/cwd JSON, expands short follow-ups, injects `<khudi-context>`, and rotates non-rule hits across turns. |
| `./khudi codex <subcommand>` | Manage `codex.sqlite`: `init`, `person-add`, `org-add`, `room-add`, `edge-add`, `touch`, `stage-set`, `stage-confirm`, `brief`, `intro` (Dijkstra), `gaps`, `enrich`, `import`, `merge-queue`, `merge`, `dnc-add`, `forget`. |
| `./khudi mcp` | Runs a stdio JSON-RPC 2.0 MCP server exposing `khudi_hydrate`, `khudi_append`, and `khudi_lint`. |
| `./khudi import [<path> \| --discover \| --auto]` | Discovers local harness transcripts (Antigravity, Claude Code, Codex, Cursor, etc.) or imports exports/Markdown into scrubbed `import-staging.md` for Day-0 Seed Dreaming. |
| `./khudi ui [--port 8420]` | Launches the read-only, phone-first Hub Launcher (`/`), Wisdoms (`/wisdoms/`), 6-tab Codex (`/codex/`), and Social Loop (`/social/`). |
| `./khudi doctor` | Checks Python 3, SQLite FTS5, harnesses, `brain/` health, `khudi lint`, backup freshness, and update status. |

</details>

---

Open-sourced under [MPL-2.0](LICENSE) by **dsq.studio** (<a href="https://dsq.studio">dsq.studio</a>), an independent research studio.
