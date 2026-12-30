# 8 · Share case law in a repository

Your personal Khudi folder holds how *you* like to work across every project. When you work with colleagues on the same codebase, a second kind of knowledge shows up: decisions, exceptions and hard-won lessons that belong to **the repository**, not to one person.

One teammate's AI writes `OFFSET` pagination against a 40-million-row events table and times out production. They correct it. The next day another teammate opens the same repository and asks their AI for a new feed query. Unless that precedent lives in the repository, the next AI makes the exact same mistake.

**Per-repo mode** puts shared project case law inside a `.khudi/` folder in Git, reviewed in pull requests like code, while keeping your personal memory, voice and principles strictly private on your own computer.

## Personal mode vs per-repo mode vs layers

Any team project mixes three distinct things. Khudi keeps them apart on purpose.

| | Personal mode (`~/.khudi/`) | Per-repo mode (`<repo>/.khudi/`) | Layers (`khudi layer add ...`) |
| :--- | :--- | :--- | :--- |
| **What it holds** | Your own preferences, rules, tastes and principles across life and work | Settled decisions, exceptions and lessons for **one repository** | Reusable skills, scripts and tests for a craft or workflow |
| **Who owns it** | You alone, on your computer | The repository's maintainers, reviewed via pull requests | The layer's author, pinned in your `khudi.lock` |
| **Where it applies** | Everywhere (or privately scoped to one project via `scope: repo/<name>`) | **Only inside this repository**, following the active Git branch | Everywhere you turn the layer on |
| **File layout** | One append-only `log.md`, plus `playbooks.md` and `WISDOM.md` | One file per case in `cases/YYYY-MM-DD-slug.md`, plus optional `playbooks.md` (zero merge conflicts on parallel branches) | `layer.toml`, `skills/`, `tools/`, `tests/` |
| **Voice & quotes** | Your raw, exact words (`> "..." — User`), kept private | **`quote: house text`** by default, or an intentionally reviewed team/PR quote — never raw `— User` chat prompts | Written for a stranger; zero personal notes |
| **Core principles (`WISDOM.md`)** | Yes (up to 15, approved only by you) | **Never loaded from a repo** — a repository cannot claim your personal identity | Never |
| **Trust model** | Already yours on disk | **Fail-closed with per-file hashes** on your machine; unreviewed PR edits are quarantined | You inspect and add explicitly; Git commit pinned |
| **Search index** | Your personal `khudi.sqlite` | **Isolated per-repo SQLite** in host-local state (`~/.local/state/khudi/`) — never committed, never bleeds into other repos | Indexed with your local skills |
| **How it evolves** | `khudi remember` mid-chat, then `khudi dream` | Explicit `khudi repo share <id>` or `khudi remember --repo`, reviewed in Git PRs and checked by `khudi lint --repo` | Versioned releases checked with `khudi layer update --check` |
| **When rules clash** | Newer entry supersedes older; your `rule` always holds | Governs project work; **never overrides personal safety or privacy rules**; clashes are flagged in one line | Your settled memory always beats a skill |

If your project only has a short list of rules (under about sixty notes), a plain `AGENTS.md` file works just as well. Per-repo mode pays off when a repository outgrows a flat rules file — when old decisions need to be retired cleanly, exceptions need to travel with their rules, and agents need search instead of a single bloated document.

```mermaid
flowchart TB
    subgraph Personal["Personal Brain (~/.khudi/)"]
        PFiles["WISDOM.md · playbooks.md · log.md"]
        PDB["Personal FTS5 index"]
        PFiles --> PDB
    end

    subgraph Repo["Git Repository (<repo>/.khudi/)"]
        RCases["cases/YYYY-MM-DD-slug.md"]
        RPlay["playbooks.md (optional)"]
    end

    subgraph Host["Host-Local State (~/.local/state/khudi/)"]
        Trust["trusted-repos.json (per-file hashes)"]
        RDB["repos/<repo-id>-<wt-hash>.sqlite (isolated)"]
    end

    RCases -->|"Fail-closed review"| Trust
    RPlay -->|"Fail-closed review"| Trust
    Trust -->|"Approved files only"| RDB
    PDB -->|"Personal budget"| Merge["khudi hook · khudi hydrate · khudi mcp"]
    RDB -->|"Repo budget (this repo only)"| Merge
    Merge -->|"Separately labelled blocks"| AI["Claude Code · Codex · Cursor · Antigravity"]
    PFiles -.->|"khudi repo share (strips personal voice)"| RCases
```

## What goes in `.khudi/`

```text
your-repo/
└── .khudi/
    ├── repo.toml                                  schema version (schema = 1)
    ├── README.md                                  short guide for teammates
    ├── cases/
    │   └── 2026-12-27-use-keyset-pagination.md    one Markdown file per case
    └── playbooks.md                               optional topic summaries (<= 20 lines/topic)
```

Each file in `cases/` uses Khudi's standard two-voice format: the settled record and its edges at the top, and the AI's tentative reading underneath.

```markdown
### 2026-12-27-use-keyset-pagination · Use keyset pagination on events
meta: rule · task: api · scope: repo/harbour · lanes: all · tags: api, postgres, correction · people: — · status: active
by: team · source: PR #412 (events feed timeout) · supersedes: —
quote: house text
**Call:** Use keyset (cursor) pagination on the events table; never OFFSET.
**Context:** The events table holds ~40M rows; OFFSET queries timed out in production.
**Limits:** Small admin tables under 1,000 rows may still use offset.
**Counterexample:** None recorded yet.
**Read:** *Agent's read — interpretation, not the team's words.* Protecting production query latency at scale.
**Did:** Paginating the events feed with OFFSET/LIMIT timed out at 40M rows.
**Cause:** Reached for the default SQL pattern without checking table scale.
**Next time:** Check table row-count scale before writing pagination queries.
```

Because each case lives in its own file, two teammates on separate branches can record different lessons in the same afternoon with zero Git merge conflicts. Git itself is the audit log of who changed what and which pull request reviewed it.

## Start using it on a repository

### Use it purely through chat

You do not need to memorise commands. Just ask your AI in plain English:

- *"Set up shared case law in this repository."*
- *"Review this repo's shared case law and tell me what's in it."*
- *"Share that pagination rule with this repo for a PR."*
- *"Retire the old pagination rule and replace it with the cursor helper."*

Your AI will only suggest sharing into `.khudi/` when it just caught a genuine project misalignment that teammates' AIs would repeat too — never out of the blue. Whenever it brings it up, it previews the exact sanitized entry first and confirms how Khudi keeps things strict and safe (your raw prompt stays private, nothing is committed without a PR, and teammates never load anything until they review and trust it). "No thanks" is always a complete answer.

### 1. Create the folder

```bash
khudi repo init
```

This creates `.khudi/repo.toml`, `.khudi/cases/` and a short `.khudi/README.md`. Existing files are never overwritten.

### 2. Share a lesson safely (personal first, then share)

Day to day, keep working as usual: your AI logs corrections to **your personal brain** by default, so private thoughts never slip into Git by accident.

When a lesson belongs to the whole team, list candidates for this repository or share one by ID:

```bash
khudi repo share --list
khudi repo share 2026-12-27-use-keyset-pagination --source "PR #412" --dry-run
khudi repo share 2026-12-27-use-keyset-pagination --source "PR #412"
```

Sharing keeps the decision, context, limits, counterexamples and incident notes while **stripping personal voice automatically**:

- Raw `> "..." — User` quotes are replaced with `quote: house text`.
- Private `source: chat ...` lines are replaced with the shared `--source` you give (or a dated team decision placeholder).
- Personal `people:`, `app:` and `model:` metadata are removed.
- The strict leak guard blocks secrets, API keys, card numbers, emails, phone numbers, local home paths and anyone on your do-not-contact list.

If a short, intentional quote *does* belong in the repository (for example a line agreed in a pull request or design doc), opt in explicitly with `--keep-quote --author "API Team (PR #412)"`.

### 3. Or record a team decision directly

```bash
khudi remember "Events table holds 40M rows" \
  --call "Use keyset pagination on events; never OFFSET." \
  --kind rule --topic api --source "PR #412" \
  --limits "Admin tables under 1,000 rows may still use offset." \
  --repo
```

Without `--author`, `--repo` always writes `quote: house text`, so a private chat prompt cannot sneak in as `— User`.

### 4. Retire an old decision cleanly

When the team changes direction, never silently delete or contradict an old case. Supersede it in one command (creating a clean two-file pull request diff):

```bash
khudi repo supersede 2026-12-27-use-keyset-pagination \
  --call "Use the shared cursor helper in db/paginate.py for all feed tables." \
  --kind rule --topic api --source "PR #518"
```

This flips `status: active` to `status: superseded` in the old file and writes the replacement citing `supersedes: 2026-12-27-use-keyset-pagination`.

### 5. Check it in pull requests and CI

```bash
khudi lint --repo
```

`khudi lint --repo` needs no `~/.khudi/` folder on the runner, so it drops straight into GitHub Actions or pre-commit. It verifies:

- every file in `.khudi/cases/` matches its entry ID, valid UTF-8, and two-voice shape;
- no raw `— User` quotes, private chat/session sources, personal `via:`/`app:`/`model:` lines, or hidden control/ANSI/Bidi characters slipped in;
- no secrets, API tokens, card numbers, personal emails, phone numbers, or local home paths are present — **including inside inline backticks and fenced code blocks**;
- every `supersedes:` link and `playbooks.md` citation points to a real case, playbook sections contain only cited bullets with unique topic headings and stay within the 20-line limit;
- uncited active standing cases stay within the opening context budget (folding related cases into `playbooks.md` clears the warning cleanly).

## How teammates pick it up

When a teammate clones a repository with `.khudi/`, Khudi **does not** load it automatically. Instead, Khudi shows one short notice:

```text
[khudi] This repo has shared case law (.khudi/, 4 case(s)), not loaded until the user approves it. Tell the user once and offer `khudi repo review`; never run `khudi repo trust` without their explicit yes.
```

They inspect the cases, then trust them on their own computer:

```bash
khudi repo review      # read every unapproved or changed file in .khudi/
khudi repo trust       # approve their exact file hashes on this computer
khudi repo status      # see trust mode, approved/pending counts and local index
khudi repo untrust     # revoke trust and delete the local search index
```

Trust lets Khudi use approved cases in this clone. How they reach a chat depends on the app.

- **Claude Code and Codex (with hooks):** Khudi reads the working directory from the hook and injects approved project case law alongside your personal memory, keeping the combined opening block (8 KB) and lookup excerpts (1,536 bytes shared across personal and repo) safely below Claude Code's 10,000-character inline ceiling.
- **Command line (`khudi hydrate` and `khudi doctor`):** Detects the enclosing repository from your current directory, `--cwd`, or `KHUDI_REPO`.
- **MCP clients:** An agent can call `khudi_hydrate` to look up cases. When the client supplies workspace roots, Khudi tracks changes and confines `cwd` and `repo_path` to those roots. To choose among open repositories, pass a directory inside the intended one as `cwd`. On clients without roots, pass `cwd` or start the server with `khudi mcp --cwd .` inside the repository.
- **[T3 Code](connections.md#t3-code):** Sharing Khudi with a T3 project lets agents in that project read and change the connected personal profile. Each lookup uses cases from at most one repository, even if the project contains several. The [T3 test](apps.md#t3-code) checked explicit lookups. There is no T3-wide prompt hook.

Review and trust each independent clone separately. Linked worktrees share a trust record through their verified Git common directory. Each worktree has its own local search index.

After you confirm, an agent can draft or supersede an unstaged case with `khudi_append` or `khudi_supersede`. It must supply `user_confirmed=true` and a `repo_path` inside a repository where you have already initialised `.khudi/`. Only you can grant trust by running `khudi repo trust` in a terminal.

## Why personal voice stays private

People speak to their personal AI like a scratchpad: half-formed thoughts, dictation typos, frustration or personal context. That candour is what makes `~/.khudi/log.md` work. If colleagues worry that an offhand prompt might land in `git blame` forever, they stop speaking candidly — or stop sharing lessons altogether.

Keeping `— User` prompts strictly local and using `quote: house text` (plus concrete `Context`, `Did`, `Call`, `Limits` and `Counterexample` fields) in `.khudi/cases/` gives teams the full benefit of case-law recall without exposing anyone's private chat voice.

## Is repository case law safe from prompt injection?

Let's be completely honest: **even "just case law" is still text that an AI reads.** If an untrusted contributor slips a deceptive rule into a repository (for example, telling an AI to run a script or skip a safety check), blindly injecting it into your assistant's context is a real prompt-injection vector.

Khudi puts four guards around per-repo mode so it is safer than auto-loading an unreviewed `AGENTS.md`:

1. **Fail-closed per-file hashing (and committed-`HEAD` `--follow`).** Cloning an unfamiliar repository loads **zero** bytes from `.khudi/`. Even after you trust a repository, checking out an external pull request that adds or edits one file in `.khudi/` keeps your previously approved cases live and **quarantines only the new or changed file** until you run `khudi repo review` (which visibly escapes any hidden ANSI/control/Bidi characters) and `khudi repo trust`.
   - For small private internal teams where you trust your colleagues' merged commits, you can opt into `khudi repo trust --follow`. In `--follow` mode Khudi loads **committed `HEAD` blobs only** (ignoring uncommitted working-tree edits and symlinks), so neither an AI edit nor an MCP call can self-activate an unreviewed rule.
2. **Clear privilege separation.** Repository case law is rendered in its own labelled section (`Shared project case law`) **after** your personal Core Principles, never blended into your personal rules. It governs project conventions, **never overrides personal safety or privacy rules**, never suppresses `scope: global` personal entries by ID collision, and `.khudi/WISDOM.md` is never loaded.
3. **No code execution or connections.** Per-repo mode reads Markdown precedent only. Nothing in `.khudi/` can run scripts, install skills, modify hooks or register MCP servers, and MCP `cwd`/`repo_path` calls are confined strictly to open workspace roots.
4. **Strict cross-repo isolation.** Each working tree is indexed in its own host-local SQLite file (`~/.local/state/khudi/<id>/repos/`). Confidential case law from Repo A can never surface while you are working in Repo B, and Do-Not-Contact redaction runs before snippet clipping on both personal and repository recall.

## Built to grow safely

`.khudi/repo.toml` carries `schema = 1` so the directory layout can grow cleanly without breaking repositories created today:

| Capability | Status today | Why |
| :--- | :--- | :--- |
| **Case Law (`cases/*.md`)** | Supported | Pure reviewed text, one file per case, per-file hash trust |
| **Topic Playbooks (`playbooks.md`)** | Supported (optional) | Same 20-line topic cap and citation checks as personal playbooks |
| **Project principles** | Reserved for later | Needs a distinct label and small cap so it never competes with personal `WISDOM.md` |
| **Recommended layers (`repo.toml`)** | Reserved for later | Must stay advisory only — colleagues still inspect and install layers explicitly |
| **Repo-local skills and tools** | Not loaded (`khudi lint --repo` warns) | Executing code from a repository is a higher trust class than reading precedent and will require its own explicit approval gate |

For reusable team skills and scripts today, package them as a [Khudi layer](06-layers.md) and pin the revision with `khudi layer add`.

Next: [keeping it yours](07-keep-it-yours.md).
