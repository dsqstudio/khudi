# 02 · Your First Hour: Skills, Slash Commands & Prompts

Once Khudi is installed, most of its help arrives quietly in the background. When you start a conversation in Claude Code, Cursor, Antigravity, Codex, T3 Code, Hermes, OpenClaw, or Rakazo, always-on alignment rules (and Claude Code's `UserPromptSubmit` hook) retrieve your active rules before the AI plans or answers.

Even so, there are moments when you want to steer the AI deliberately. You might want to check peer-reviewed studies on a health claim, log someone you met at an event, draft a careful letter, or ask your AI to open the Web Hub. This chapter shows you how to check what is active, how to trigger any skill manually, and what to say to feel Khudi's superpowers during your very first hour.

## How to Check What Is Enabled

Every skill in Khudi lives in one of two shared folders (internal alignment disciplines under `agent/` and practical packs under `packs/`), or inside your private override folder `brain/skills/`. Running `khudi doctor` prints one line telling you how many skills are active, whether any live in `brain/skills/`, and whether any are disabled:

```text
[ok] Skills: 15 active
```

If you ever want to pause any built-in skill, add its name to `disabled_skills` inside `~/.khudi/khudi.toml` and run `khudi sync`. If you want to customise a built-in skill or add a personal skill (such as cooking, fitness, or budgeting), save `SKILL.md` under `~/.khudi/profiles/<name>/brain/skills/<skill-name>/SKILL.md` and run `khudi sync`. Layer 2 `brain/skills/` overrides Layer 1 cleanly and is never overwritten by `khudi update`.

## Three Ways to Invoke Any Skill

You never need to wrestle with rigid syntax. In day-to-day work, any of these three styles works:

1. **Ask in plain English (recommended):** mention what you want to do, such as *"Log this preference in Khudi"*, *"Check Consensus Research on X"*, or *"Draft this email with Clear Writing"*. Your AI automatically follows the matching `SKILL.md` guide.
2. **Use a slash command (plugin installs):** if you installed Khudi through a Claude Code or Antigravity plugin marketplace, skills are namespaced as **`/khudi:<skill>`** (for example, `/khudi:clear-writing` or `/khudi:codex`).
3. **Use a slash command (`khudi init` / `khudi sync`):** when Khudi projects skills into your local harness folders, each skill is named **`/khudi-<skill>`** (for example, `/khudi-clear-writing` or `/khudi-consensus-research`).

## First-Hour Prompt Cookbook (All 15 Universal Skills)

The tables below cover every built-in skill in Khudi, what it does, its manual slash command (`init` style shown; swap `-` for `:` on plugin installs), and a concrete prompt you can copy straight into a chat.

### Getting Started & Everyday Defaults

| Skill | Command | What it does | Try saying this to your AI |
| :--- | :--- | :--- | :--- |
| `onboarding` | `/khudi-onboarding` | Guides you through setup, transcript import, 3 alignment questions, optional personal skills, and starter nudges. | *"Walk me through Khudi onboarding and inspect what transcripts exist on my machine."* |
| `starter-wisdoms` | `/khudi-starter-wisdoms` | Explains the 8 editable starter habits seeded on init (verify first, draft before send, build tools on repeat tasks). | *"Show me Khudi's starter wisdoms and help me override any that do not fit me."* |

### Memory & Self-Reflection

| Skill | Command | What it does | Try saying this to your AI |
| :--- | :--- | :--- | :--- |
| `smart-recall` | `/khudi-smart-recall` | Queries `khudi hydrate` across active wisdoms, playbooks, and custom tools before planning or answering. | *"Before answering, hydrate Khudi on everything we have ever decided about deployment."* |
| `two-voice-wisdoms` | `/khudi-two-voice-wisdoms` | Records decisions, tastes, and hard rules in Two-Voice format via `khudi append`, separating your quote from the AI's read. | *"Remember this as a Khudi rule: keep status replies under five labelled bullets with no markdown tables."* |
| `dreaming` | `/khudi-dreaming` | Runs a separate NREM consolidation, steering meta-analysis, REM synthesis, or Day-0 Seed Dreaming pass. | *"Run a separate Dreaming pass over everything logged since our last check and draft playbook updates in dreams.md."* |

### Research, Judgement & Communication

| Skill | Command | What it does | Try saying this to your AI |
| :--- | :--- | :--- | :--- |
| `consensus-research` | `/khudi-consensus-research` | Checks peer-reviewed meta-analyses and RCTs via Consensus (`consensus.app`) before answering empirical claims. | *"Use Consensus Research to check peer-reviewed studies on creatine and cognitive fatigue before summarising."* |
| `verify-first` | `/khudi-verify-first` | Opens primary sources, dates live facts, and verifies people or summary claims before trusting them. | *"Verify those three benchmark claims directly against the primary docs and date each source."* |
| `clear-writing` | `/khudi-clear-writing` | Blends STE100 plain clarity with DEAR/AAA empathy and structure, keeping final send approval strictly yours. | *"Draft a reply asking Sam to push Thursday's meeting by an hour using Clear Writing, and stop for approval before sending."* |
| `bench-collaboration` | `/khudi-bench-collaboration` | Coordinates multiple specialist subagents when a job splits cleanly, returning one clear answer to you. | *"Use two specialists with `bench-collaboration` to inspect the backend race and UI layout separately, then bring me one unified verdict."* |

### Relationships & Calm Attention

| Skill | Command | What it does | Try saying this to your AI |
| :--- | :--- | :--- | :--- |
| `codex` | `/khudi-codex` | Tracks people, organisations, rooms, Dijkstra warm-intro paths, follow-up gaps, and hashed DNC in `codex.sqlite`. | *"Initialise my Codex, log that I met Maya at Civic Meetup with source chat, and find my warmest intro path to Jordan."* |
| `calm-attention` | `/khudi-calm-attention` | Shapes briefings as crisp labelled bullets, guards inboxes and feeds as *eyes-only*, and grounds plans in a ±4 day horizon. | *"Give me a Morning Pulse from my open loops and ±4 day calendar, deltas only, no markdown tables."* |
| `hub-dataviz` | `/khudi-hub-dataviz` | Guides answer-first, mobile-friendly local views and static exporters that strip private details. | *"Open my Khudi Web Hub so I can inspect `/wisdoms/`, `/codex/`, and `/social/`, or check its health summary."* |

### Custom Skills & Sovereignty

| Skill | Command | What it does | Try saying this to your AI |
| :--- | :--- | :--- | :--- |
| `make-the-tool` | `/khudi-make-the-tool` | Meta-analyses your brain and asks 1 to 3 clarifying questions before building tiny stdlib/Unix tools in `brain/tools/`. | *"We export and clean these CSVs every Monday. Check if a tiny script in `brain/tools/` makes sense first."* |
| `pack-authoring` | `/khudi-pack-authoring` | Packages reusable Layer 1 skill packs and blank stubs cleanly with leak checks and Syncthing support. | *"Package my research workflow into a shareable Layer 1 Khudi pack and run a strict leak check on it."* |
| `own-your-tech` | `/khudi-own-your-tech` | Helps configure isolated profiles, weekly encrypted `rclone` backups, and portable local-first tools. | *"Help me separate a work Khudi profile from my personal brain and set up a weekly encrypted `rclone` backup."* |

To add your own domain skills (cooking, fitness, budgeting, study routines, or bespoke team processes), ask your AI to write them into `~/.khudi/profiles/<name>/brain/skills/<skill-name>/SKILL.md` and run `khudi sync`, or install an example community layer right away with `khudi layer add dsqstudio/khudi-layer-example` (or say *"Add the Khudi layer `dsqstudio/khudi-layer-example` and open its Hub UI card"*).

Spend ten minutes trying two or three of those prompts in real work. As soon as you start correcting your AI or locking preferences, you will want to know how Khudi stores your memory without letting the model rewrite your meaning. [Chapter 03 · Your First Week: Two-Voice Memory](03-two-voice-memory.md) walks through that exact moment.
