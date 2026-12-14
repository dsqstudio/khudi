# 03 · Your First Week: Two-Voice Memory

Imagine it is Tuesday afternoon in your first week with Khudi. You ask an AI coding assistant to draft an update email. It produces three long paragraphs packed with bulleted tables, filler adjectives, and corporate sign-offs.

You push back: *"Never write emails like that for me. Keep replies brief, plain, and warm, and drop the tables completely."*

In an ordinary AI chat, one of two things happens. Either the model forgets that correction as soon as you open a new thread, or it saves a vague auto-summary inside a proprietary settings panel: *"User prefers short emails."* Three weeks later, that compressed paraphrase mutates into clipped, rude drafts because the system forgot *why* you wanted brevity and *where* warmth still mattered.

Khudi stops that quiet drift with one simple architectural choice: **your words and the AI's interpretation are stored side by side and never blended together.**

## Two Voices on One Page

When your AI logs a correction, decision, or preference using `khudi append`, the entry inside `log.md` looks like this:

```markdown
### 2026-09-14-new-math-new-art · Question stale frames before polishing them
meta: taste · task: global, building-tools, research-intel · scope: global · lanes: all · tags: craft, taste, curiosity, correction · people: — · status: active
by: builder-agent · source: chat turn 19 · supersedes: —

> "We need new math, like we need new art, like we need new gods" — User
**Context:** Originated while building a reusable starter architecture across local projects.
**Call:** Step back and question cramped assumptions before spending a week polishing a derivative wrapper.
**Why:** Worked miss: two sessions were spent tuning a complex template when one fresh structure solved the real pain in an hour.
**Roads not taken:** Adding configuration knobs on top of a rigid starter kit just because that is what existing tools do.
**Watch for:** Novelty for its own sake when a boring, battle-tested Unix or stdlib tool already fits the job.
**Wisdom:** Originality at the premise, radical simplicity in execution.
**Limits:** Applies when existing tools feel tired; never invent custom plumbing where standard SQLite or plain Markdown already wins.
**Counterexample:** Standard SQLite FTS5 for `khudi hydrate` instead of rolling a bespoke retrieval engine from scratch.
**Read:** *Builder-agent's read, interpretation, not the user's words.* Tension to watch: user has high appetite for fresh first-principles designs, yet rejects unnecessary complexity the moment a simpler 80/20 exists.
```

Look closely at the boundary inside that entry:

* **Your voice (`>`, `Call`, `Why`, `Roads not taken`, `Watch for`, `Wisdom`):** records what you actually said, what you chose, and what you explicitly rejected.
* **The agent's voice (`Read:`):** is explicitly italicised and tagged as an interpretation. If a future model misreads the nuance, your verbatim quote and reasoning sit right above it to correct the record.
* **Guardrails (`Limits:` and `Counterexample:`):** stop a useful preference from hardening into mindless dogma by stating where the rule ends and naming a real exception.

## Three Memory Files Explained (And What `L0 / L1 / L2` Really Means)

If every memory file were stuffed straight into every prompt, your AI would drown in noise by Month 2. Instead, Khudi organises your **Private** brain inside `~/.khudi/profiles/<name>/brain/` across three plain Markdown files named by **how often each file enters the AI's prompt** (`L0`, `L1`, `L2`), **not by importance or recency**.

* **Case Law (`log.md`, `L2`) is actually the bedrock of alignment:** it holds every verbatim decision, boundary, context, and `Agent's read`, and every line in the other two files must point back to it. It carries the `L2` label solely because the AI retrieves relevant cards from it **on demand** via `khudi hydrate` instead of loading all history into every prompt.
* **Topic Playbooks (`playbooks.md`, `L1`) are not your Skill library:** **Skills & Layers** (`SKILL.md`) hold *shareable craft* (how to write clearly, run research, or query Codex) with zero personal history inside. **Topic Playbooks (`playbooks.md`, `L1`)** hold *your personal settled rulings per topic* (such as quiet hours, outreach limits, or local purchase habits), distilled from multiple Case-Law entries and loaded when you work in that topic.
* **Core Principles (`WISDOM.md`, `L0`)** distils up to 15 universal standards across all topics and stays loaded on every prompt.

<p align="center">
  <img src="assets/diagrams/self-alignment-loop.svg" alt="How Khudi self-aligns across Case Law (L2), Topic Playbooks (L1), and Core Principles (L0)" style="max-width: 100%; border-radius: 8px;" />
</p>

<details>
<summary>Editable Mermaid source</summary>

```mermaid
flowchart LR
    CL["Case Law (log.md · L2)<br/>SOURCE OF TRUTH · Append-only<br/>Your words + Agent's read<br/>Retrieved on demand via khudi hydrate"]
    PB["Topic Playbooks (playbooks.md · L1)<br/>PERSONAL RULINGS BY TOPIC<br/>Folds repeated rulings & overrides<br/>Loaded when working in that topic"]
    CP["Core Principles (WISDOM.md · L0)<br/>ALWAYS IN PROMPT · Max 15<br/>Universal standards across all work<br/>Every line cites Case Law"]
    SK["Skills & Layers (SKILL.md)<br/>UNIVERSAL CRAFT · Shareable<br/>How-to workflows for any tool<br/>Zero personal history inside"]

    CL -->|"Dreaming folds<br/>repeated patterns"| PB
    CL -->|"Promoted when<br/>truly universal"| CP
    SK -.->|"Shared craft vs.<br/>private settled rulings"| PB
```

</details>

| File | Human Name (Prompt Tag) | Prompt Cadence | Size Limit | Role |
| :--- | :--- | :--- | :--- | :--- |
| `log.md` | **Case Law (L2)** | On demand (`khudi hydrate`) | Unbounded | Append-only bedrock: your verbatim quotes, context, corrections, and `Agent's read`. |
| `playbooks.md` | **Topic Playbooks (L1)** | Loaded by topic | Up to 20 lines per topic | Your personal settled rulings for a topic (`drafting-comms`, `building-tools`, `money-purchases`). |
| `WISDOM.md` | **Core Principles (L0)** | Always loaded | Up to 15 principles | Cross-cutting north star loaded whole at the start of every session, with `From:`, `Limits:`, and `Counterexample:`. |

Every line in **Core Principles (`WISDOM.md`, L0)**, **Topic Playbooks (`playbooks.md`, L1)**, and `index.md` **must cite at least one Case-Law ID** from `log.md`, such as `(from: 2026-09-14-new-math-new-art)`. Nothing floats ungrounded, and `khudi lint` verifies those caps and citations automatically.

## Keeping Rules in the Right Project (`scope:`)

Not every rule you make in one codebase belongs everywhere else. If you tell an AI to use a specific test runner inside `acme-api`, you do not want that instruction firing when you open a personal research folder next morning.

Every entry carries two safeguards:

* **`scope: global`** marks tastes and principles that travel with you everywhere (such as British English or draft-before-send).
* **`scope: repo/<name>`** marks decisions born inside a specific project, paired with a short **`**Context:**`** line explaining what you were building.

When `khudi hydrate` retrieves results across workspaces, matching-repo entries stay clean and natural, while entries borrowed from *another* repository are visibly badged (for example `[from other workspace: repo/acme-api]`) so your agent can draw inspiration without blindly forcing yesterday's project rules onto today's work.

## Changing Your Mind Without Erasing History

People grow, and a good rule this autumn might become too rigid next spring. In Khudi, you never silently delete or rewrite an entry inside `log.md`. Instead:

1. `khudi append` writes every new entry atomically under exclusive file locking (`flock`) so parallel chats never corrupt the file.
2. When you overrule an earlier preference, your AI appends a fresh entry with `supersedes: <old-id>` and flips *only* the old entry's `status: active` line to `status: superseded` (or marks a partial supersession such as `supersedes: <old-id> (X clause only)` while keeping the rest active).
3. SQLite FTS5 indexing automatically drops superseded entries from active recall while preserving the full paper trail on disk, and `khudi lint` verifies a SHA-256 baseline so earlier entries stay intact.

To see your own Two-Voice entries rendered side by side, run `khudi ui` and open `http://127.0.0.1:8420/wisdoms/`. You will see your words in one column, the agent's read next to them, and the current lint health in one place.

By the end of your first week, `log.md` will hold half a dozen small calls and corrections. Turning those scattered notes into concise, reliable habits is the job of Dreaming, covered next in [Chapter 04 · End of Week 1: Dreaming & Self-Correction](04-dreaming-and-reflection.md).
