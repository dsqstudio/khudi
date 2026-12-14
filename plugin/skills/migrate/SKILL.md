---
name: migrate
description: >-
  Use when the user already has rules, prompts, skills, or scripts in Claude
  Code, Cursor, Codex, Antigravity, or dotfiles, and wants them in one place
  that works in every AI app.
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
| Claude Code | `~/.claude/CLAUDE.md`, `~/.claude/rules/`, `~/.claude/skills/` |
| Cursor | `~/.cursor/rules/`, `~/.cursor/skills/`, `.cursor/rules/` in projects |
| Codex | `~/.codex/AGENTS.md`, `~/.codex/skills/`, `~/.agents/skills/` |
| Antigravity, Gemini | `~/.gemini/GEMINI.md`, `~/.gemini/config/rules/`, `~/.gemini/antigravity/skills/` |
| Scripts | `~/bin/`, `~/.local/bin/`, whatever the user points to |

Skip anything starting with `khudi-`, and the block marked `khudi:start`: Khudi put those there.

## 2. Sort, and show the user

| What you found | Where it goes |
|---|---|
| A preference or a hard rule | `khudi remember`, with the original line as the quote and the file in `--source` |
| A skill only they need, with or without scripts | The whole folder, to `brain/skills/<name>/` |
| Their version of something a bundled layer already does | The same skill name in `brain/skills/`. Theirs wins |
| A workflow they want to share with others | A layer: `khudi-make-layer` |
| Duplicates, workarounds, dead rules | Nowhere. Say which, and why |

Show one table: item, where it goes, and why. Point out contradictions and ask which is true now. Get a yes before moving anything.

If nobody knows whether an old skill still earns its place, `khudi test <skill>` can find out (`khudi-improve`).

## 3. Move, then prove it

Move in small groups. After each, run `khudi sync` and `khudi doctor`. Doctor must show no warning about an AI app, because a warning there means their rules are not arriving. Then start a new session in two of their apps, try a real request, and check that the old behaviour is still there.

For a moment both copies of a skill exist, the old one and Khudi's. Finish one group, with step 4, before you start the next.

## 4. Retire the originals

Once the user is happy with a group, move its old files into one dated folder, such as `~/khudi-migrated-2026-05-12/`, so that no app loads both versions. Tell them where it is. Deleting it is their call.

## What to hand back

Four lines: how many rules now live in their memory, which skills moved, what was left out and why, and where the originals are.
