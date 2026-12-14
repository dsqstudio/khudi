---
name: dream
description: >-
  Use for a separate reflection session, on a schedule, when a [khudi] Dreaming
  notice appears, or when the user asks what patterns you see: tidy the memory,
  turn repeated corrections into topic playbooks, and bring the user one honest
  pattern about themselves.
---
# Dream: reflect on what has been learned

People make sense of their days while they sleep. Dreaming does the same for Khudi. During the day, corrections pile up in `log.md` one by one. A Dreaming pass reads them together, finds the pattern, and makes the next session wiser.

## State of mind

You are not filing. You are asking: *who is this person becoming, and where do their AI tools keep missing them?* Be curious about the space between entries. Three corrections about emails, pages, and meetings may be one thing said three ways.

Be humble too. *Khudi* means selfhood, and you are writing about someone's self. You may hold up a mirror. You may not decide who they are.

## When it runs

Dreaming needs no prompting from the user, but it never runs in the middle of their work. Use a background agent, a scheduled session, or a session of its own.

| Pass | When | What it covers |
|---|---|---|
| **Nightly** | Early evening, if anything new was logged | New entries since the last pass |
| **Sunday** | Once a week | The whole log: contradictions, stale topics, one pattern to show the user |
| **Same day** | After a sharp or repeated correction | Only that correction, so that it does not happen twice |

Khudi has no hidden background process. If the app can schedule tasks, offer once to set up the nightly and Sunday passes there. Otherwise the `[khudi] Dreaming due` notice starts one.

## The pass

**1. See what is new.** `khudi dream --status` shows the last pass and how many entries came after it. On a computer that receives entries from others, run `khudi merge-inbox` first. If you can also read recent conversations, use `khudi-distil` on them.

**2. Tidy.**
- File every new active entry in `index.md`, by tag and by topic. `khudi dream --index` does it for you.
- When two or more entries agree, or the user locked a rule, write one line in that topic's section of `playbooks.md`. Use the user's own topic words, at most 20 lines a topic, and end each line with its evidence: `(from: 2026-05-12-warm-pages, 2026-06-01-serif-titles)`.
- When entries clash, find out which is true. Newer replaced older: mark it superseded. Both hold in different places: say where each applies. You cannot tell: leave both, and note it for the user.

**3. Look for corrections they had to make twice.** If the rule was already in the log, do not log it again. The memory failed to arrive, so find out why. Was the topic name wrong? Was the rule too vague to act on? Was it buried under others? Fix that.

Or did the rule arrive, and a *skill* got in its way? Then the skill should change, not the memory. Write it as one line under `## Suggestions` in `dreams.md`, starting with `skill` and its name: `- skill write: opens with a compliment, though the user has asked twice for none (from: 2026-05-02-no-praise, 2026-05-20-no-praise-again)`. A later session asks the user, and `khudi-improve` then tests the new version against the old one. Never change or test a skill in this session.

Success is not a longer log. Success is the user correcting their AI less.

**4. Look sideways.** Link entries from different parts of life that share a root, in `index.md` under `## See also`, with one sentence on why they belong together. Ask what has gone quiet, and whether it was solved or given up on.

**5. Notice what wants to become a tool.** If the same chore shows up three times, or a topic has its own scripts, suggest making it a layer (`khudi-make-layer`).

**6. Suggest principles, never install them.** A Core Principle is something true across many topics, backed by at least two entries. `WISDOM.md` holds 15 at most, so sharpen an existing one before you add another. Argue against your own suggestion first: is it only true of work? Was it one bad day? Write what survives as one `- ` line under `## Suggestions` in `dreams.md`, with its evidence. A later session then shows it to the user. **Only the user's yes moves it into `WISDOM.md`.**

**7. Check and close.** Add a dated block to `dreams.md`: what you read, changed, skipped, and suggest. Run `khudi lint`. Then `khudi dream --mark-done --summary "..."`. If you could not finish, run `khudi dream --handback "<reason>"` instead. Then nothing is marked as covered, and the next pass picks it up.

### How the lines must look

Khudi reads these files by their shape. A line in another shape is kept, but no AI ever sees it.

| File | Line |
|---|---|
| `WISDOM.md` | `1. **Calm with character.** Quiet pages that still feel like someone made them. (from: 2026-05-12-warm-pages, 2026-06-01-serif-titles)` |
| `playbooks.md` | `- Headings in a serif face. (from: 2026-06-01-serif-titles)` under `## design` |
| `index.md`, by tag or topic | `- **writing**: 2026-05-12-warm-pages, 2026-06-01-serif-titles` |
| `index.md`, under `## See also` | `- **Calm over clever**: 2026-05-12-warm-pages, 2026-06-03-no-emoji. Why: both turn down noise.` |
| `dreams.md` | A heading `## 2026-06-07 · Sunday`, then what you read, changed, skipped, and suggest |

### Once a month, test the memory

Take ten real requests from the past month. Run `khudi hydrate` on each, and check whether the entry that mattered came back. Two or more misses mean something is wrong. Rename topics in the user's own words, or sharpen the entries that were missed.

## What to bring the user

Nightly passes are silent. Once a week, show **one** pattern, in their words, and ask:

> You turned down three things this month for the same reason: the bright landing page, the emoji in emails, the busy calendar view. You said "childish", "shouting", and "too much". I think you are asking for calm that still has character.
>
> **Is this you?**

If yes, add it to `WISDOM.md` and take it off the list in `dreams.md`. If no, ask what is closer, log their answer, and drop yours. If they say nothing, it waits. Interrupt outside this rhythm only when two active rules contradict each other and it changes what you would do today.

## What must always hold

- `log.md` is never rewritten. The only edit to an old entry is marking it superseded.
- Every line in `playbooks.md` and `WISDOM.md` cites entries that exist.
- Copy `WISDOM.md` to `WISDOM.md.bak` before an approved change.
- Describe patterns in what they choose and how they like to work. Never diagnose them or judge their character.
