---
name: migrate
description: >-
  Use when the user already has rules, prompts, skills, MCP servers, hooks, or
  scripts in Claude Code, Cursor, Codex, Antigravity, Gemini, or dotfiles, and
  wants them in one place that works in every AI app: take stock, remove
  duplicates, convert, check for leaks, and prove that it works.
---
# Bring existing rules and skills into Khudi

People arrive with years of hard-won instructions scattered over several apps, each slightly different. Bringing them together is a chance to hear what they really want, not a file copy.

## State of mind

Every rule in an old file was written because something annoyed someone. Some still matter. Some were workarounds for a weaker model, and some contradict each other. Find the living ones. A small set the user recognises as theirs beats a faithful copy of everything.

## What must always hold

- Look first, change nothing. Originals stay where they are until the user has seen the new setup work.
- Never copy keys, tokens, or passwords. Note that they exist and where, and leave them.
- Ask before you read anything outside the folders below.

## 1. Look

| App | Where |
|---|---|
| Claude Code | `~/.claude/CLAUDE.md`, `~/.claude/rules/`, `~/.claude/skills/`, and the hooks and MCP servers in `~/.claude/settings.json` and `~/.claude.json` |
| Cursor | `~/.cursor/rules/`, `~/.cursor/skills/`, `.cursor/rules/` in projects |
| Codex | `~/.codex/AGENTS.md`, `~/.codex/rules/`, `~/.codex/skills/`, `~/.codex/config.toml`, `~/.agents/skills/` |
| Antigravity, Gemini | `~/.gemini/GEMINI.md`, `~/.gemini/config/rules/`, `~/.gemini/antigravity/skills/` and `~/.gemini/config/skills/` |
| Scripts | `~/bin/`, `~/.local/bin/`, a project's `scripts/`, whatever the user points to |

For each thing, note its name, what it is for, whether Khudi already does it, and whether it holds a secret or private details.

Skip anything starting with `khudi-`, and the block marked `khudi:start`: Khudi put those there.

## 2. Sort, and show the user

| What you found | Where it goes |
|---|---|
| A preference or a hard rule that the user wrote themself | `khudi remember`, with the original line as the quote and the file in `--source` |
| The same, but an AI may have worded it, or you cannot tell | The full form with `quote: house text` and the line as `**Memo text:**`. If they never said it, it is not a quote. Ask them to say it in their own words if it matters |
| An MCP server or a hook | It stays in the app that runs it. Put its name, what it is for, and how to use it in the skill that needs it. Keys stay in the app, the system's keychain, or a file only they can read (`chmod 600`), never in a skill or a layer |
| A skill only they need, with or without scripts | The whole folder, to `brain/skills/<name>/` |
| Their version of something a bundled layer already does | The same skill name in `brain/skills/`. Theirs wins |
| A workflow they want to share with others | A layer: `khudi-make-layer` |
| Something Khudi already does | Compare the two first. Keep only what is theirs and missing: a preference with `khudi remember`, a better step in their own version of the skill. Then retire the rest |
| Workarounds for an old model, dead rules | Nowhere. Say which, and why |

Show one table: item, where it goes, and why. Point out contradictions and ask which is true now. Get a yes before moving anything.

If nobody knows whether an old skill still earns its place, `khudi test <skill>` can find out (`khudi-improve`).

## 3. Convert

- **A rule file becomes a skill** only if it describes *how to do a job*. Give it a folder, `<name>/SKILL.md`, with `name` and a `description` that says when to use it, in words the user would say. One skill, one job. Split a file that does three.
- **Take out what belonged to one app,** such as Cursor's `alwaysApply: true` and `globs:`. Khudi puts the skill in every app. A rule that really must always apply is a preference: log it as a `rule`.
- **Replace fixed paths** to one home folder with `~`, an environment variable, or `khudi run <layer>`.
- **A prompt that always does the same steps becomes a small script,** with `--help`, a look before it changes anything (`--go`), clear exit codes, and a test (`khudi-make-tool`).
- **Check for leaks** before anything goes into a layer: `khudi layer check <folder>`. For a folder that is not a layer, `khudi lint --dir <folder> --leaks-only`.
- **Check the names.** A skill in `brain/skills/` with the name of one of Khudi's replaces it. Do that on purpose or not at all.

## 4. Move, then prove it

Move in small groups. After each, run `khudi sync` and `khudi doctor`. Doctor must show no warning about an AI app, because a warning there means their rules are not arriving. Run the tests of any script you moved. Then ask for something that was migrated, and see it come back: `khudi hydrate "<its subject>"`. Then start a new session in two of their apps, try a real request, and check that the old behaviour is still there.

For a moment both copies of a skill exist, the old one and Khudi's. Finish one group, with step 5, before you start the next.

## 5. Retire the originals

Once the user is happy with a group, move its old files into one dated folder, such as `~/khudi-migrated-2026-05-12/`, so that no app loads both versions. Run `khudi sync` once more afterwards. Tell them where it is. Deleting it is their call.

## What to hand back

Four lines: how many rules now live in their memory, which skills moved, what was left out and why, and where the originals are.
