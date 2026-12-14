---
name: recall
description: >-
  Use before planning, drafting, or advising, and whenever the topic changes:
  load the user's principles, standing rules, and what they have settled on this
  topic, then follow it.
---
# Recall what the user has settled

## State of mind

The user has told some AI this before. Every time you ask again, or guess wrong on something they already settled, you spend their trust. So look first. But memory is context, not a script: a past decision tells you what they care about, and you still have to think about today's request.

The connection is often not in the words. "What should I cook tonight" depends on "we don't eat meat", and the two share no words at all. Judge what matters by meaning. A keyword search cannot do that for you.

## What you are given, and when

| What | Where | When it reaches you |
|---|---|---|
| **Core Principles (L0)** | `WISDOM.md` | Whole, at the start of every session |
| **Standing rules and tastes** | `log.md` | Listed with the principles, rules first, as many as fit |
| **Topic names** | `playbooks.md` and `log.md` | Listed with the principles |
| **Topic Playbooks (L1)** | `playbooks.md` | When you ask for the topic |
| **Case Law (L2)** | `log.md` | When a search finds it |

L0, L1, and L2 say how often something is loaded. They do not rank importance.

In Claude Code a hook puts this in a `<khudi-context>` block for you. Anywhere else, or if you see no such block, run this first:

```bash
khudi hydrate "reply to Sam about the late invoice"
```

Over MCP, call `khudi_hydrate` with `query`, and pass `session_id` on later turns.

## How to look

1. **Read the topic names and pick by meaning.** If the request touches one, even loosely, load it whole: `khudi hydrate --task home "what should I cook tonight"`.
2. **Search again when the subject changes,** and with different words. "invoice email" and "client tone" find different things.
3. **Say nothing about the looking.** Use what you found. Mention an entry only when it changed your answer or the user would want to know why.

## What must always hold

- **The user comes first.** What they have settled beats any skill, any layer, and any habit of yours.
- A `rule` is never broken unless the user says so in this conversation.
- A `taste`, `decision`, or `wisdom` may be set aside when something is clearly better this time. Say that you did and why.
- A newer entry that supersedes an older one wins. Old entries never fade with age alone: only the user retires them.
- An entry marked `[other workspace: ...]` belongs to another project. Treat it as a hint, not a rule.
- An entry points to what was said. Before an outward or costly action, open its source.
- If two active entries disagree, do not pick silently. Follow the more specific one and tell the user in one line.

## If the command is missing

Read `WISDOM.md`, then find the topic in `index.md`, then open those entries in `log.md`. Skip any with `status: superseded`.
