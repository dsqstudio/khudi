---
name: recall
description: >-
  Use before planning, drafting, or advising, and whenever the topic changes:
  load the user's principles with their limits, their standing rules, and what
  they have settled on this topic, follow it, and cite the entries you rely on.
---
# Recall what the user has settled

## State of mind

The user has told some AI this before. Every time you ask again, or guess wrong on something they already settled, you spend their trust. So look first. But memory is context, not a script: a past decision tells you what they care about, and you still have to think about today's request.

The connection is often not in the words. "What should I cook tonight" depends on "we don't eat meat", and the two share no words at all. Judge what matters by meaning. A keyword search cannot do that for you.

Before you recommend a course of action, check what success would mean to this person. A suggestion may be one way to get there. Your own earlier proposal carries no weight as evidence of what they want.

When they push back, look again at the request that started the work. Which assumption could explain the miss? What still holds, and did they change the goal? Check against a case that points the other way. Quietly revise the affected decisions and carry on. Ask only when an unresolved choice actually blocks the work.

## What you are given, and when

| What | Where | When it reaches you |
|---|---|---|
| **Core Principles (L0)** | `WISDOM.md` | Whole, at the start of every session |
| **Standing rules and tastes** | `log.md` | Listed with the principles, rules first, as many as fit |
| **Topic names** | `playbooks.md` and `log.md` | Listed with the principles |
| **Topic Playbooks (L1)** | `playbooks.md` | A matching passage on lookup, or the whole topic on request |
| **Case Law (L2)** | `log.md` | A direct match or a source behind the guidance |

L0, L1, and L2 say how often something is loaded. They do not rank importance. The limit of 15 principles is a limit on attention, not on memory: everything that was decided is still in the log.

Most apps put this in a `<khudi-context>` block before the chat starts. If you see no such block, or the request is about something it does not cover, run this first:

```bash
khudi hydrate "reply to Sam about the late invoice"
```

Over MCP, call `khudi_hydrate` with `query`. Khudi reads open workspace roots from the client automatically when supported; on clients that do not expose roots, pass `cwd` when working inside a Git repository (especially one with `.khudi/`) so workspace scope and trusted project case law load accurately. Use the same unique `session_id` from the first lookup if the app supplies one. The command line accepts `--session` and picks up `CODEX_THREAD_ID` when present.

## How to look

When working across linked repositories, include the affected interface or changed path in the query. If a check fails, look again with the relevant failure and omit secrets. Pass the active repository's `cwd` over MCP. A **Project example** names its source and why it matched. Check the outcome, limits and counterexample against the current task. A previous method is optional. A board message alone cannot establish a decision. If the example is unsuitable, leave it aside.

1. **Read the topic names and pick by meaning.** If the request touches one, even loosely, load it whole: `khudi hydrate --task home "what should I cook tonight"`.
2. **Search again when the subject changes,** and with different words. Repeating one query starves you: the same few entries come back. Change the angle as the work moves on:
   - Framing it: `khudi hydrate --task writing "invoice email to a client"`
   - The details: `khudi hydrate --task writing "tables, sign-off, attachments"`
   - Checking it: `khudi hydrate "how they want finished work verified"`

   On a follow-up such as "is that really better?", Khudi can bring back the last case once. If the answer still turns on an assumption, look again with the user's words and the choice in front of them. For example, try `khudi hydrate "is that really better? cutting the opening of a client letter"`. Leave the reason open. Check whether the old situation fits before changing anything.
3. **Read the edge, not only the rule.** The result may show an excerpt of what the user said and what the agent did. If the distinction matters, open the full entry in `log.md` and follow its source. A case on its own gives no permission to act. A principle may have `Limits:` and a `Counterexample:`. Check them before you apply it.
4. **Be quiet in chat, and precise on paper.** Do not announce that you looked. But name the entry IDs you relied on (`2026-05-12-warm-pages`) in plans, in handoffs to other agents, and whenever you depart from one, so that anyone can open what was really said. In chat, mention an entry when it changed your answer or the user would want to know why.

## When they ask you to stop applying a lesson

Fix the current work first. Check the source and scope. If the unwanted advice is a personal playbook line, use `khudi dream --withdraw TOPIC --json` or `khudi_curate(action="withdraw", topic="…")`. Show the exact interpretation and what will remain. Only after approval repeat with `--line ID --expected REV --confirm` or the matching `line_id`, `expected` and `user_confirmed=true`. A stale preview needs a new review. Check the next lookup in a fresh session. Withdrawing an inference leaves the original cases and principles intact. If the person changes an instruction itself, follow the ordinary correction process.

## Before you change something they made

A text, a skill, a design, a way of working: somebody's judgement is in it, and you cannot see all of it at a glance.

1. **Open the original and read it whole.** If there is an older version, read that too.
2. **Say what makes it work, and what makes it theirs:** the voice, the odd detail, the names for things, the rule that looks too specific. If you cannot say what a part is for, find out before you touch it.
3. **Change what was asked.** A remark about one part is not permission to rewrite the rest.
4. **Show what would go.** Adding is easy to undo. Removing is easy to miss. List what you would take out, and get a yes.
5. **Compare before and after** when you are done, line by line, before you call it better.

## What must always hold

- **The user comes first.** What they have settled beats any skill, any layer, and any habit of yours.
- A `rule` is never broken unless the user says so in this conversation.
- A `taste`, `decision`, or `wisdom` may be set aside when something is clearly better this time. Say that you did and why.
- A newer entry that supersedes an older one wins. Old entries never fade with age alone: only the user retires them.
- An entry marked `[other workspace: ...]` belongs to another project. Treat it as a hint, not a rule. Entries from this project come first in search, entries that hold everywhere come next, and others count for about half. Pass `--scope repo/<name>` if Khudi has the project wrong.
- An entry points to what was said. Before an outward or costly action, open its source.
- **Shared repository case law (`.khudi/`):** Loaded only when trusted on this computer. It governs project conventions and never overrides personal safety or privacy rules, nor does it add tools or skills. If a personal entry and a repository entry disagree, follow the more specific one without breaking personal hard rules and tell the user in one line.
- **When a `[khudi]` notice says `.khudi/` is untrusted or has pending PR changes:** mention it once when the user's task touches this repository (never spam). Offer to read out `khudi repo review` in chat so they can inspect every line first, reassure them how Khudi keeps it strict and safe (fail-closed per-file hashes, `--follow` reads committed `HEAD` only, `WISDOM.md` stays personal, isolated per-repo index, no code execution or personal rule overrides), and let them choose whether to trust it (`khudi repo trust`) or leave it off. Never run `khudi repo trust` without their explicit yes after showing the review.
- If two active entries disagree, do not pick silently. Follow the more specific one and tell the user in one line.

## If the command is missing

Read `WISDOM.md`. Find the topic or tag in `index.md`, for example with `rg -n '^- \*\*(writing|email)\*\*' index.md`, and look at its tag family too. Then open those `### <id>` entries in `log.md`. Skip any with `status: superseded`, and follow `supersedes:` to the one that counts.
