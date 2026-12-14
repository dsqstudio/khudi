---
name: remember
description: >-
  Use the moment the user corrects you, states a lasting preference, settles a
  choice, or says "remember this", "from now on", "always", or "never": log
  their exact words, with your own reading kept apart.
---
# Remember what the user means

## State of mind

A correction is a gift. Someone stopped their own work to show you the distance between what you did and what they meant. Most AI tools keep the instruction and lose the meaning, then repeat the mistake in a new shape.

So listen for what sits under the words. "This looks like a bank app" is not about banks. It says the page lacks warmth and personality. Record what they said exactly, then say what you think it means, and never mix the two. Your reading may be wrong. Their words are the evidence that lets a later, wiser reading correct it.

## When to log

Log it in the same turn, quietly, when it would change how you act **next time**: a correction, a taste, a settled choice, a boundary, or delight at something you should keep doing.

Do not log one-off requests ("make this one blue"), facts you can look up, passing moods, or anything about another person that they would not want written down. If you are unsure whether it is lasting, ask in one short line.

**Log it as widely as they meant it.** "This is how I like things done" is not about the one email in front of you. **One idea, one entry:** if they said two things, log two, so that each can change on its own. And many messages are dictated. If a word makes no sense, work out what they meant before you save it. Never record a misheard word as a fact about them.

## How to log

```bash
khudi remember "this looks like a bank app" \
  --call "Give pages warmth: a serif face for headings, muted colour, room to breathe." \
  --kind taste --topic design \
  --read "Reacting to coldness and generic layout, not to one font."
```

| Part | What goes in it |
|---|---|
| quote | Their exact words, typos and all. Never tidied, never invented |
| `--call` | What to do from now on, in one sentence a stranger could follow |
| `--kind` | `rule`: never break it. `taste`: a preference. `decision`: a settled choice. `wisdom`: a belief that guides many choices |
| `--topic` | One plain word they would use, such as `writing`, `money`, or `home`. Reuse topics that exist |
| `--read` | Your interpretation: what it protects, and what you did that missed it. If you were following a skill, name it, so that Dreaming can see when a skill is the cause |
| `--scope` | `repo/<name>` when it belongs to one project. Leave out when it is true everywhere |
| `--supersedes` | The ID of the entry this replaces |

Over MCP, call `khudi_append` with the same parts. For an entry that needs more, such as the options that were rejected, write the full form below and pass it to `khudi append`.

## What must always hold

- **Two voices, never blended.** If you did not hear it, it is not a quote.
- **Nothing is rewritten.** When they change their mind, log the new call with `--supersedes <id>`. The old one stays, marked superseded, so the path of their thinking is kept.
- **A small change is not a reversal.** If only part of an entry changed, write the full form with `supersedes: <id> (tone only)`. The rest of the old entry stays active.
- **Strip secrets.** No passwords, card or account numbers, home addresses, or amounts of money, unless the amount is the decision. In that case add `--money "why it matters"`. Khudi refuses the passwords, card numbers, and amounts it recognises. It cannot recognise every address or secret, so this is your job first.
- **Never edit `WISDOM.md` from here.** Principles come later, from patterns, and only with the user's yes.
- If the app you run in has its own memory, keep a pointer there at most. The log is the one true copy.

## The full form

```markdown
### 2026-05-12-warm-pages · Give pages warmth
meta: taste · task: design · scope: global · lanes: all · tags: design, warmth · people: — · status: active
by: agent · source: chat · supersedes: —
> "this looks like a bank app" — User
**Context:** Where it applies, if not everywhere.
**Call:** Give pages warmth: a serif face for headings, muted colour, room to breathe.
**Why:** The reason they gave, if they gave one.
**Roads not taken:** Options they turned down, so nobody offers them again.
**Watch for:** When this is likely to go wrong.
**Read:** *Agent's read — interpretation, not the user's words.* Reacting to coldness, not to one font.
```

Leave out any line you have nothing real for. The quote line can also be `quote: none on file` when the choice was clear but the words were not kept. On a second computer, add `--inbox <computer-name>`, and later run `khudi merge-inbox` on the main one.

## Afterwards

Carry on with the work, now doing it their way. Do not announce the log entry unless they asked you to remember something. Then say in one line what you will do from now on, so they can fix it if you misheard.
