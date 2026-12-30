# 10 · Under the hood

For people who like to know how things work, and for AI agents reading this to find out.

Khudi is one Python package that uses only the standard library. It needs no hosted service of its own. An app can start a local Khudi process to talk to your memory over MCP. Your files are the truth, and everything else can be rebuilt from them.

```mermaid
flowchart TB
    You["You, talking to any AI app"] --> Apps["Claude Code · Cursor · Codex · Antigravity · others"]
    Apps -->|"session start: principles, rules, topics"| Core["khudi hook · khudi hydrate · khudi mcp"]
    Apps -->|"a correction"| Rem["khudi remember"]
    Rem --> Brain["Your brain<br/>log.md · playbooks.md · WISDOM.md"]
    Brain --> Core
    Dream["Dreaming, a separate session"] <--> Brain
    Toml["khudi.toml + khudi.lock"] --> Sync["khudi sync"]
    Tools["mcp.toml + local approval"] --> Sync
    Sync -->|"skills, rule, hooks and approved MCP entries"| Apps
    Brain --> UI["khudi ui"]
```

## How each app is connected

`khudi sync` finds your AI apps and installs the skills you chose. Each app gets its own instructions for accessing memory.

Khudi installs session and prompt hooks for Claude Code and for Codex when its hooks file is writable and private. Review new or changed hooks in Codex with `/hooks` before relying on them. Khudi leaves managed links, inline hook definitions and explicitly disabled hooks alone. Codex can still look up cases with `khudi_hydrate` or `khudi hydrate`.

Antigravity gets `trigger: always_on` in its modular rule. For Claude Code, sync preserves shell guards and removes a redundant default hook when a supported guard already covers it. Custom matchers stay in place. `khudi doctor` checks the configuration and launchers. To test delivery, start a fresh chat and ask the AI to repeat a distinctive, harmless standing rule without using tools. Leave the answer out of the question.

For Codex and other apps without a hook, except T3 Code, it puts your principles, standing rules and topic names in the app's rule file and renews them each time something is settled. If that file is a link, or sits in a git repository that doesn't ignore it, the memory is left out so that it can't be published by accident, and the AI looks it up instead. Some dotfile tools, such as yadm, keep their repository where Khudi can't see it. If you use one, don't add these rule files to it. Only the profile in use is written there, and `khudi doctor` tells you which way each app works.

Some apps run commands in a sandbox that can read your home folder and not write to it. Looking things up still works there, because Khudi builds its index in memory. To save a correction, the AI uses Khudi's MCP server, which runs outside the sandbox and can do only what its few tools allow. The [MCP adapters](connections.md) register it during `khudi init` and `khudi sync`. Run `khudi mcp list` to check your settings. If a save is ever blocked, the AI is told that nothing was saved, and what to do.

| App | Skills | Rule |
| :--- | :--- | :--- |
| Claude Code | `~/.claude/skills/` | `~/.claude/rules/khudi.md`, plus `SessionStart` and `UserPromptSubmit` hooks |
| Cursor | `~/.cursor/skills/` | `~/.cursor/rules/khudi.mdc` |
| Codex | `~/.codex/skills/` | a marked block in `~/.codex/AGENTS.md` when writable, plus `khudi mcp` and, where supported, offline hooks in `~/.codex/hooks.json` |
| DeepSeek Harness | `~/.dsh/skills/` | a marked block in `~/.dsh/AGENTS.md` when writable. [MCP is optional](connections.md#deepseek-harness) |
| Antigravity | `~/.gemini/antigravity/skills/` and `~/.gemini/config/skills/` | `~/.gemini/config/rules/khudi.md` |
| T3 Code | `~/.t3/skills/` | `~/.t3/rules/khudi.md` contains connection instructions only. [Preview sharing](connections.md#t3-code) |
| Hermes, OpenClaw, Rakazo | their `skills/` folder | their `rules/` folder |

It replaces only what it put there itself. If you already have a skill with the same name, yours stays.

### T3 Code

Khudi uses `T3CODE_HOME` when set. Otherwise it looks for `~/.t3`, `~/.t3code` and `~/.config/t3code` in order. Use an absolute home without links. Sync removes the copy of personal guidance from a recognised, previously installed T3 rule. If you edited the old rule or manage it elsewhere, review it yourself. `khudi doctor` can warn you if personal context remains.

T3 can pass MCP tools to agents with different settings. A rule file on disk cannot establish which agents read it. Khudi has no T3-wide session or prompt hook. Provider hooks still work independently where supported and enabled.

### DeepSeek Harness

Open DeepSeek Harness once to create its home, then run `khudi sync` and start a fresh chat. If you set `DSH_HOME`, use the same absolute path in both terminals. Khudi skips relative paths and links to another home or skills folder. It leaves shared `~/.agents` files and DeepSeek's plugin settings alone.

DeepSeek reads [personal instructions](https://github.com/deepseek-ai/deepseek-harness/blob/master/packages/context/agent-instructions/README.md) on the first request. A profile can turn them off. If your combined instructions exceed its size limit, DeepSeek may omit a file. Ask it for a harmless standing rule without using tools to check delivery. To load a [skill](https://github.com/deepseek-ai/deepseek-harness/blob/master/packages/skill/skill-filesystem/README.md), ask for the name inside `SKILL.md`, such as `recall`.

### Any AI app

Nothing in Khudi depends on one company's model. An app that isn't in the table can read your memory with `khudi hydrate` or over MCP (`khudi mcp`). To let `khudi test` and the benchmarks use it as well, say how it answers one request, in `khudi.toml`:

```toml
[apps.myapp]
name = "My App"
command = "myapp run --model {model} {prompt}"   # without {prompt}, the request goes in on stdin
sign_in = ["~/.config/myapp/auth.json"]          # what it needs to know who you are, and nothing else
keep = ["MYAPP_API_KEY"]                         # or the environment variable it signs in with

[test]
app = "myapp"                                     # use this one unless you say otherwise
```

Everything that differs between apps is in two small tables, `khudilib/harnesses.py` for memory and skills, and `khudilib/apps.py` for tests. Adding one is a welcome first contribution.

## What the AI is given

The opening block carries Core Principles, topic names and up to about 8 KB of standing guidance. Rules come first, then tastes, wisdoms and decisions. Within a group, newer entries come first. When space runs short, entries already covered by a principle or playbook step back. The hook sends this block again when the app signals a fresh session after compaction. When working inside a trusted repository that has `.khudi/` case law, Khudi splits that same 8 KB ceiling cleanly (up to 5.4 KB for personal memory and 2.5 KB reserved for shared project case law) under separate labels, and shares the 1,536-byte excerpt lookup budget across both stores so hook output stays safely below Claude Code's 10,000-character inline limit. Shared entry IDs deduplicate only personal entries scoped to that same repository (never `scope: global` personal rules).

Use `khudi hydrate --ref wisdom:3` to list principle 3’s available personal sources in citation order. Repeat with a listed ID, for example `khudi hydrate --ref 2026-05-12-bylines`, to read the evidence and any settled guidance without the earlier AI’s interpretation. This offline lookup uses the current workspace and global entries. It skips superseded and overruled cases. A missing ID never triggers a search.

`khudi hydrate --task <topic>` opens a whole topic. The ordinary lookup has a separate 1,536-byte budget for excerpts. When a playbook line or principle leads the results, Khudi can follow a source back to a case in this project or a global one. A case can also lead back to the guidance that cites it. Skills appear in text lookups when asked for by name or as skills. The hook leaves skills to the app.

Khudi keeps a decision together with its exceptions. If the full instruction cannot fit beside the case, it can point back to the log. Earlier AI notes about causes and next steps can take the remaining space. If room remains, Khudi can show one earlier AI interpretation beside a quoted case from this project or your global memory. If the reading spans several lines, exceeds 240 characters or has a competing interpretation, Khudi points back to the log. The first pass of `khudi dream --cases` omits them.

A [project lookup](repo-mode.md#check-a-lookup) uses the remaining space after personal and local results. An explicit request can name several interfaces. Hooks add at most one linked case. Khudi reads the approved revision in the source checkout and keeps each decision with its qualifications.

The hook uses the chat ID from the app. For MCP, supply the same unique `session_id` from the first lookup. The CLI uses `--session` or, for text output, `CODEX_THREAD_ID` when available. Without an ID, a follow-up cannot borrow another chat's context. A correction with no clear subject can recall the last matching case once. Khudi checks that it is still active. An acknowledgement such as "yes" needs no reminder.

The local session cache expires after 45 minutes of inactivity. It is separate for each memory folder and workspace. Ordinary lookups and hooks keep result IDs without saving prompt text. Only raw search with both `--json` and `--session` can keep up to four short queries. If the cache is read-only, the lookup still works.

### How search ranks

Your Markdown files are the truth. `khudi.sqlite` is an index beside them that Khudi keeps in step and can rebuild at any time. It uses SQLite's FTS5 engine with stemming, so that "cooking" finds "cook", and scores each match in this order:

1. **BM25,** weighted by where the words were found: the title counts most.
2. **Tags and topics** that match your words, and a boost for the topic you asked about.
3. **What kind of entry it is.** A rule or a correction outranks a taste.
4. **Where it belongs.** An entry from this project gains, and one from another project counts for about half and is marked.
5. **What was shown already.** In a long chat, entries you have just seen step back so that others can surface. Rules never do.

Age is only a tiebreaker. An old rule counts as much as a new one until you retire it.

For text recall, Khudi favours matches across several words and screens out weak matches. A single shared word in a long request can be a coincidence. A distinctive word found in one local case can still bring it back. Short or common words may be missed. The hook stays quiet when nothing fits. Use `khudi hydrate --json` to inspect the wider search results, which can include recent entries when nothing matched. That list differs from the excerpts the AI receives.

Search uses words and references. The AI supplies the judgement about meaning. It can add the subject and the decision at stake to an ambiguous query, or open a topic by name. Neither requires a separate model.

## Which skill wins

Your own version, in `brain/skills/`, always wins. Khudi's skills and yours are installed as `khudi-<name>`, and a community skill under its author's name, so a layer cannot take the place of one of Khudi's. Two community layers with the same skill name need your `--override`, and then the later one wins.

An app can use the name inside `SKILL.md` as its shortcut. For example, Codex offers `$remember` for the installed folder `khudi-remember`. Even from a source checkout, Khudi copies skills into Codex so the repository’s plugin name does not change their shortcuts. Run `khudi sync` after editing the source. Run `khudi help` for the source of each layer. When two active skills declare the same name, the guide flags the ambiguity. Name the layer in your request. Skills installed separately in your app are outside this check. If you publish a layer, give each skill a distinctive name and match its folder to it.

## Keeping the log honest

Entries are added under a file lock, so two sessions cannot collide. `khudi lint` remembers a fingerprint of every earlier line and warns if one changes. The one allowed edit marks an entry as superseded. It also checks that every line in the other files points to an entry that exists.

## Commands

| | |
| :--- | :--- |
| `khudi init` | Create your brain and choose layers. `--with a,b`, `--all`, `--starters`, `--profile` |
| `khudi remember "words" --call "..."` | Log a correction or preference. Optional `--did`, `--cause`, `--app`, `--model`, `--supersedes`, or `--repo` for shared repository case law |
| `khudi project` | [Choose a source](repo-mode.md#share-a-case-across-repositories) with `link PATH` inside one checkout or `review SOURCE RECIPIENT...` from their parent. Inspect with `status` and disconnect with `unlink` |
| `khudi project review` | [Review a workspace](repo-mode.md#review-a-workspace) by path or `--file links.json`. Use `--trust` for initial file approval only or `--remove` to withdraw workspace links. A preview changes nothing. Confirm with `--confirm TOKEN` |
| `khudi repo` | Per-repo `.khudi/` case law: `init`, `status`, `review`, `trust` (`--follow`), `untrust`, `share` (`--list`), `supersede` |
| `khudi test <skill>` | Test whether a skill helps (`--go`, `--split evolve\|held_out`, `--history`, `--problem`/`--what`/`--predict`, `--matrix`) |
| `khudi hydrate "question"` | What an AI sees before it answers. `--task <topic>` for one topic, `--cwd <dir>` for repository scope and `.khudi/` |
| `khudi starters` | Eight suggested principles, and `add` for the ones you agree with |
| `khudi ui` | Your memory in the browser, read-only, on this computer |
| `khudi layer` | `add` (`owner/repo@skill` for one skill), `remove`, `list`, `update`, `find`, `new`, `check`, `data`, `install-deps` |
| `khudi run <layer>` | Run a layer's tool. It can save in `$KHUDI_LAYER_DATA`, its private folder in your brain |
| `khudi people` | Contacts, events, and introductions (the `people` layer) |
| `khudi import` | Learn from past chats. `--discover` looks, `--auto` reads |
| `khudi dream` | Check the last pass. Use `--cases` for a first reading and `--index` to file new entries |
| `khudi sync` | Refresh skills, memory integration and approved servers |
| `khudi mcp profiles` | Show the tool profiles in your private `mcp.toml` |
| `khudi mcp use NAME` | Review a profile and switch after approval |
| `khudi mcp list` | Inspect settings without calling servers |
| `khudi mcp sync` | Apply only the approved connection settings |
| `khudi update` | Check for a new version |
| `khudi doctor`, `khudi lint` | Is it connected, and is it consistent (`khudi lint --repo` checks a repository's `.khudi/` standalone in CI) |
| `khudi append`, `khudi merge-inbox` | Full entries from a file, and entries from a second computer |
| `khudi hook`, `khudi mcp` | Used by AI apps |

Add `--help` to any of them.

## MCP

Khudi does two jobs here. As a configuration tool it writes your chosen registrations to the [native settings](connections.md) of each app. The app talks directly to the server. As a server itself, Khudi offers a few ways to work with your local memory. It never forwards requests to the other servers.

Khudi keeps the following host-local records in `~/.local/state/khudi/<id>/` (or under `$XDG_STATE_HOME`). The ID depends on the host name and the resolved Khudi home. Keep this state local. Moving the folder or renaming the machine can require a fresh review. Existing registrations in app settings remain until removed.

- `mcp-active.json` and `mcp-installed.json` — approved tool profiles and housekeeping digests.
- `trusted-repos.json` and `repos/<repo-id>-<wt-hash>.sqlite` — per-repository `.khudi/` approval hashes (keyed by the repository's verified Git common directory with bidirectional worktree ownership checks, while each working tree keeps its own isolated FTS5 index so parallel worktree sessions never collide). In `--follow` mode Khudi loads committed `HEAD` blobs only, ignoring uncommitted working-tree files and symlinks. Nothing is ever written to SQLite inside a Git working tree, and one repository's index never merges into your personal `khudi.sqlite`.

Project links live in `trusted-repos.json` on this machine. Confirming a link stores a random ID in a private file in each checkout’s Git administrative directory. This file stays outside version control and contains no cases. Unlinking removes the approval. The ID alone grants no access. A lookup checks the approved revisions at the source without copying their text into another index.

When calling Khudi over MCP, clients that advertise `capabilities.roots` automatically supply open workspace folders via `roots/list` (and refresh them on `notifications/roots/list_changed`), and Khudi confines `cwd` and `repo_path` arguments strictly within those active roots. Repository lookups pause while the client refreshes that list. If no folder is active, a default directory cannot restore access. Writing or superseding a shared repo case via MCP (`khudi_append` / `khudi_supersede` with `repo_path`) requires an already-initialised `.khudi/` folder and explicit `user_confirmed=true`. Trusting a repository (`khudi repo trust`) is deliberately terminal-only and is never exposed as an MCP tool.

Each server in `mcp.toml` has an app list and can belong to several profiles. The machine keeps the selected name and a digest of its resolved server definitions in `mcp-active.json`. When these change, sync leaves the app registrations as they were until you review the profile again. A switch records your choice before writing app settings, so you can retry an incomplete switch with `khudi mcp sync`.

The adapter records a digest of each third-party entry it created, keyed by settings path and server name in `mcp-installed.json`. This lets it remove an unchanged entry when you narrow the app list. A matching entry it found on arrival stays yours. The digest is a housekeeping record. It cannot vouch for the provider or for the executable on disk.

`khudi mcp` serves the same things over the Model Context Protocol, for apps that cannot run commands. It offers 10 tools for memory and skills, one more with the `day` layer, and four with `people`. The local memory tools work offline. Other services you connect have their own network access.

The repository’s Dockerfile runs `khudi mcp` from source as an unprivileged user. Glama can inspect the server without installing anything from PyPI. To check the same image locally, run `docker build -t khudi .` and `python3 scripts/check_mcp_image.py khudi`. This uses an empty, disposable memory with networking turned off.

A hosted container stores its files on the host under `/data`. For memory on your own computer, run Khudi locally.

## Privacy

Your setup lives in `~/.khudi/` by default. `KHUDI_HOME` moves it. You can also keep a brain elsewhere. Khudi writes local state and the skills, rules and connections each app needs outside that folder. `khudi ui` listens only on your own computer and turns away websites that try to reach it. The log refuses the keys, passwords, and card or account numbers it recognises. It can't recognise all of them, so it is best not to tell it secrets. Your contacts file is protected by your computer's own permissions, not encrypted, so encrypt the disk.

What your AI reads, its maker receives, just like anything else you type into that app. Khudi can't change that. What it can do is make sure that the original stays with you.

## Taking part

The code is at [github.com/dsqstudio/khudi](https://github.com/dsqstudio/khudi), under MPL-2.0. Good first contributions: a layer of your own, an app we do not connect yet, or a correction of ours that missed what you meant.

Next: [research and benchmarks](09-research.md).
