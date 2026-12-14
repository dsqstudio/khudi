# 02 · Your First Hour: Skills, Slash Commands & Prompts

Once Khudi is installed, most of its help arrives quietly in the background. When you start a conversation in Claude Code, Cursor, Antigravity, Codex, or another supported local AI app, always-on alignment rules and hooks (installed by `khudi init`), or the **15-tool** stdio MCP server (`khudi mcp` with MCP Resources and Prompts for shell-less clients), retrieve your active rules before the AI plans or answers.

Even so, there are moments when you want to steer the AI deliberately. You might want to check peer-reviewed studies on a health claim, log someone you met at an event, draft a careful letter, migrate existing custom skills, or ask your AI to open the Web Hub. This chapter shows you how to check what is active, how to trigger any skill manually, and what to say to feel Khudi's superpowers during your very first hour.

## How to Check What Is Enabled

Every built-in skill in Khudi is a single-job guide living in one of two **Shared** folders (internal agent disciplines under `agent/` and practical daily packs under `packs/`), or inside your **Private** override folder `brain/skills/`. Running `khudi doctor` prints one line telling you how many skills are active, whether any live in `brain/skills/`, and whether any are disabled:

```text
[ok] Skills: 24 active
```

If you ever want to pause any built-in skill, add its name to `disabled_skills` inside `~/.khudi/khudi.toml` and run `khudi sync`. If you want to customise a built-in skill or add a personal skill (such as cooking, fitness, or budgeting), save `SKILL.md` under `~/.khudi/profiles/<name>/brain/skills/<skill-name>/SKILL.md` and run `khudi sync`. **Private** `brain/skills/` overrides **Shared** skills and installed layers cleanly, and is never overwritten by `khudi update`.

## Three Ways to Invoke Any Skill

You never need to wrestle with rigid syntax. In day-to-day work, any of these three styles works:

1. **Ask in plain English (recommended):** mention what you want to do, such as *"Log this preference in Khudi"*, *"Check Consensus Research on X"*, or *"Draft this email with Clear Writing"*. Your AI automatically follows the matching `SKILL.md` guide.
2. **Use a slash command (plugin installs):** if you installed Khudi through a Claude Code or Antigravity plugin marketplace, skills are namespaced as **`/khudi:<skill>`** (for example, `/khudi:clear-writing` or `/khudi:codex`).
3. **Use a slash command (`khudi init` / `khudi sync`):** when Khudi projects skills into your local AI tool folders, each skill is named **`/khudi-<skill>`** (for example, `/khudi-clear-writing` or `/khudi-consensus-research`).

## First-Hour Prompt Cookbook (All 24 Single-Job Skills)

The tables below cover every built-in single-job skill across `agent/` (12) and `packs/` (12), its manual slash command (`init` style shown; swap `-` for `:` on plugin installs), and a concrete prompt you can copy straight into a chat.

### Getting Started, Migration & Defaults

| Skill | Folder | Command | What it does | Try saying this to your AI |
| :--- | :--- | :--- | :--- | :--- |
| `onboarding` | `packs/` | `/khudi-onboarding` | Guides setup, transcript import, 3 alignment questions, skill migration prompt, Web Hub launch, and weekly backups. | *"Walk me through Khudi onboarding and inspect what transcripts exist on my machine."* |
| `starter-wisdoms` | `packs/` | `/khudi-starter-wisdoms` | Presents 8 inspectable, editable starter habits seeded on init (verify first, draft before send, tools on repeat tasks). | *"Show me Khudi's starter wisdoms and help me override any that do not fit me."* |
| `migrate-my-skills` | `packs/` | `/khudi-migrate-my-skills` | Guides step-by-step migration of existing AI tool rules, prompts, MCP snippets, or scripts into a clean private Khudi layer. | *"Use `migrate-my-skills` to inspect my existing Cursor and Claude rules and pack them into a private Khudi layer."* |

### Memory & Autonomous Dreaming

| Skill | Folder | Command | What it does | Try saying this to your AI |
| :--- | :--- | :--- | :--- | :--- |
| `smart-recall` | `agent/` | `/khudi-smart-recall` | Queries `khudi hydrate` with query rotation across multi-turn chats and `scope:` isolation across workspaces. | *"Before answering, hydrate Khudi on everything we have decided about deployment."* |
| `two-voice-wisdoms` | `agent/` | `/khudi-two-voice-wisdoms` | Records decisions, tastes, and rules via `khudi append`, separating your quote from `**Read:**` across Case Law (L2), Topic Playbooks (L1), and Core Principles (L0). | *"Remember this as a Khudi rule: keep status replies under five labelled bullets with no markdown tables."* |
| `dreaming-autonomous` | `agent/` | `/khudi-dreaming-autonomous` | Runs structured nightly, Sunday full, and same-day Dreaming passes plus a separate Core Principles (L0) Approver/Contrarian pass (`khudi dream` tracks cutoffs; schedule via your tool's scheduler or cron). | *"Check `khudi dream --status` and run a separate Dreaming pass over everything logged since the last cutoff."* |
| `wisdom-distillation` | `agent/` | `/khudi-wisdom-distillation` | Filters for real user and workspace behaviour, tallies hand-coded counts, fixes formats (`-v2`), and tracks `**Became:**` outcomes. | *"Distil these imported transcripts with `wisdom-distillation`, skipping bot chatter and one-offs."* |
| `negative-space-and-retro` | `agent/` | `/khudi-negative-space-and-retro` | Contrarian audit for silent zero traps, stalled loops, rule widening before adding, and retiring dead tools. | *"Run a `negative-space-and-retro` audit on our open loops and check why zero alerts fired last week."* |

### Research, Judgement & Communication

| Skill | Folder | Command | What it does | Try saying this to your AI |
| :--- | :--- | :--- | :--- | :--- |
| `consensus-research` | `packs/` | `/khudi-consensus-research` | Checks peer-reviewed meta-analyses and RCTs via Consensus and scholarly indexes before answering empirical claims. | *"Use Consensus Research to check peer-reviewed studies on creatine and cognitive fatigue before summarising."* |
| `verify-first` | `agent/` | `/khudi-verify-first` | Traces end-to-end, runs real code and tests, checks positive controls, and verifies claims after the final edit. | *"Verify those three claims directly against the primary code and run the real test suite."* |
| `clear-writing` | `agent/` | `/khudi-clear-writing` | Shapes 3 voice lanes using STE100 clarity, DEAR/AAA narrative and empathy, recipient overlay routing, and clean prose. | *"Draft a calm reply asking Sam to push Thursday's meeting by an hour using Clear Writing."* |
| `outbox-and-gates` | `agent/` | `/khudi-outbox-and-gates` | Enforces draft-only material send gates, two task clocks (`Wait:`/`Follow-up:`), blind-reader hygiene, and HTML email formatting. | *"Check this reply against `outbox-and-gates` for blind-reader safety and stop as a draft."* |
| `bench-collaboration` | `agent/` | `/khudi-bench-collaboration` | Coordinates specialist subagents using thin contracts, resume-not-respawn, and strict Coordinator/Actor/Critic separation. | *"Use two specialists with `bench-collaboration` to inspect the parser and tests separately, then unify the verdict."* |

### Relationships, Briefings & Schedules

| Skill | Folder | Command | What it does | Try saying this to your AI |
| :--- | :--- | :--- | :--- | :--- |
| `codex` | `packs/` | `/khudi-codex` | Manages `codex.sqlite`: people, orgs, rooms, non-clobbering writes, 6-step dedupe, Dijkstra intros, `forget`, and `snapshot`. | *"Initialise my Codex, log that I met Maya Lin at Civic Meetup, and snapshot `codex.sqlite`."* |
| `social-capital-loop` | `packs/` | `/khudi-social-capital-loop` | Tracks the 5-stage loop (`Warmth`, `Proof`, `Bridge`, `Option`, `Win`), 5 source-quality tiers, freshness rules, and pre-room briefs. | *"Build a pre-room brief for Harbour Lab using `social-capital-loop` and mark unverified metrics as `—`."* |
| `inbox-triage` | `packs/` | `/khudi-inbox-triage` | Triages mail around 5 protected lanes, unread doctrine (`Protect != leave unread`), false-zero checks, and safe one-click header unsubscribes. | *"Triage this inbox with `inbox-triage`: room, person, body, bill, or mill?"* |
| `morning-brief` | `packs/` | `/khudi-morning-brief` | Produces the 5-line morning brief (`Need you / Opportunity / Relationship / Events / Parked`), quiet hours, and delta pulses. | *"Give me a 5-line `morning-brief` from today's events and open loops."* |
| `calendar-and-loops` | `packs/` | `/khudi-calendar-and-loops` | Applies calendar clash verdicts, the strict open-loops state machine (`TICKETS` through `QUALIFIED OUT`), and week-ahead hygiene. | *"Review next week with `calendar-and-loops` and check for clashes or stalled `WAIT` items."* |
| `hub-dataviz` | `agent/` | `/khudi-hub-dataviz` | Enforces computed answer discipline, fail-closed privacy (`—` for unknowns), contrast checks, and mobile/tablet/desktop viewports. | *"Audit my local Web Hub card with `hub-dataviz` at 390px, 820px, and 1280px."* |

### Tools, Layers & Sovereignty

| Skill | Folder | Command | What it does | Try saying this to your AI |
| :--- | :--- | :--- | :--- | :--- |
| `make-the-tool` | `agent/` | `/khudi-make-the-tool` | Meta-analyses your brain first, enforces dry-run default + `--go`, duplicate guards, read-back after write, and `0600` secrets. | *"We clean these Markdown exports every Monday. Check if a tiny dry-run script in `brain/tools/` fits."* |
| `cli-and-tool-testing` | `agent/` | `/khudi-cli-and-tool-testing` | Enforces strict exit codes (`0/1/2/3`), input validation before network calls, offline fixtures, and positive-control tests. | *"Add offline fixture unit tests and strict `0/1/2/3` exit codes to my tool using `cli-and-tool-testing`."* |
| `layer-authoring` | `packs/` | `/khudi-layer-authoring` | Packages compartmentalised layers (`skills/` + optional `tools/`, `stubs/`, `ui/`, `pack.toml`), `[requires]`, and leak checks. | *"Package my weekly review workflow as a clean Khudi layer and run a leak check on it."* |
| `own-your-tech` | `packs/` | `/khudi-own-your-tech` | Designs sovereign capability planes, shell safety (`&&`), battle-tested Unix tools, weekly backups, and tested-restore checks. | *"Help me configure isolated profiles and a weekly encrypted `rclone` backup with a restore test."* |
| `weekly-maintenance` | `packs/` | `/khudi-weekly-maintenance` | Runs the Sunday rhythm: backup + restore check, `khudi merge-inbox`, `khudi codex snapshot`, open-loops audit, `khudi update`, and `khudi sync`. | *"Walk me through my `weekly-maintenance` pass: backup check, `merge-inbox`, `codex snapshot`, updates, and sync."* |

To try a minimal compartmentalised layer (`skills/` + `tools/` + `tests/`) straight away, install the example template:

```bash
khudi layer add dsqstudio/khudi-layer-example
```

Spend ten minutes trying two or three of those prompts in real work. As soon as you start correcting your AI or locking preferences, you will want to know how Khudi stores your memory without letting the model rewrite your meaning. [Chapter 03 · Your First Week: Two-Voice Memory](03-two-voice-memory.md) walks through that exact moment.
