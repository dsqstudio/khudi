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

So listen for what sits under the words. "This looks like a bank app" might be about the grey grid. It might equally be about asking visitors to sign in before they can see anything. Record what they said exactly, then say what you think it means, and never mix the two. Your reading may be wrong. Their words are the evidence that lets a later, wiser reading correct it.

## When to log

Log it in the same turn, quietly, when it would change how you act **next time**: a correction, a taste, a settled choice, a boundary, or delight at something you should keep doing.

Do not log one-off requests ("make this one blue"), facts you can look up, passing moods, or anything about another person that they would not want written down. If the correction matters but the lesson is unclear, save their words, `--did` and `--source` alone. Khudi keeps the case out of standing guidance. Leave a passing remark alone.

**Log it as widely as they meant it.** "This is how I like things done" is not about the one email in front of you. **One idea, one entry:** if they said two things, log two, so that each can change on its own. And many messages are dictated. If a word makes no sense, the quote still keeps it exactly as it came, and your `--read` says what you think they meant. Ask if it matters. Never record a misheard word as a fact about them.

## How to log

```bash
khudi remember "this looks like a bank app" \
  --topic design --source "chat 2026-05-12, landing page" \
  --did "Asked for a landing page. I put a sign-in form above a grey grid."
```

| Part | What goes in it |
|---|---|
| quote | Their exact words, typos and all. Never tidied, never invented |
| `--call` | What they settled, in one sentence a stranger could follow. Omit it with `--did` when no future action is clear |
| `--kind` | `rule`: never break it. `taste`: a preference. `decision`: a settled choice. `wisdom`: a belief that guides many choices |
| `--topic` | One plain word they would use, such as `writing`, `money`, or `home`. Reuse topics that exist |
| `--read` | Your tentative interpretation of what they were protecting, how they achieved it and where that reading may fail |
| `--did` | After a correction: what they asked for, and what you handed over. Plain facts that a stranger could check |
| `--cause` | Why you did it that way: the habit, the wrong guess, the rule you applied in the wrong place, or the skill you were following. Name the skill, so that Dreaming can see when a skill is the cause. Use the same few words for the same habit, so that it shows up when entries are read side by side |
| `--next` | Use only with a settled call. Say what you will do *before* the next such task. It is a step, such as "open the last three issues first", and never a promise to be more careful |
| `--source` | Where it was said, exactly enough to open again: the chat and its date, a mail ID, or `notes/plan.md:12`. `khudi-recall` tells the next AI to open the source before anything costly, so "chat" alone helps nobody |
| `--scope` | `repo/<name>` when it belongs to one project. Leave out when it is true everywhere |
| `--app` / `--model` | Optional provenance of the app and model where this happened, so Dreaming can tell timeless tastes from single-model quirks |
| `--supersedes` | The ID of the entry this replaces |

Over MCP, call `khudi_append` with the same parts. For an entry that needs more, such as the options that were rejected, write the full form below and pass it to `khudi append`.

## When the correction is a sharp one

Before you reply, briefly revisit the task. What were they trying to achieve before you proposed a solution? Did they change their aim or expose a mistake in your understanding? Reconsider the other decisions that depended on that assumption. Fix the affected work quietly and keep what still fits.

Log the episode once. Keep the original request, what you actually delivered and any visible result in `--did`. Give a precise `--source` so a later reader can reopen it. Leave out private details that have no bearing on the decision. Put a possible explanation in `--read`, never in their quote or the call. If you cannot tell, the evidence alone is enough. `khudi-distil` has more under "Read the whole task".

The whole episode belongs together. Their words alone tell the next AI that something went wrong. What you did, why, and what comes first next time let it recognise the same moment while it can still choose differently.

Similar advice may come from two different events. Keep both when the circumstances add evidence. If the same episode was already recorded, avoid a duplicate. Check whether the lesson arrived and you still misread the task.

## What must always hold

- **Two voices, never blended.** If you did not hear it, it is not a quote.
- **Nothing is rewritten.** When they change their mind, log the new call with `--supersedes <id>`. The old one stays, marked superseded, so the path of their thinking is kept.
- **A small change is not a reversal.** If only part of an entry changed, write the full form with `supersedes: <id> (tone only)`. The rest of the old entry stays active.
- **Describe patterns, never the person's character.** `Read` says what they tend to choose and what it protects. It is not a judgement of them.
- **Strip secrets.** No passwords, card or account numbers, home addresses, names from the do-not-contact list, or amounts of money, unless the amount is the decision. In that case add `--money "why it matters"`. Khudi refuses the passwords, card numbers, and amounts it recognises. It cannot recognise every address or secret, so this is your job first.
- **Never edit `WISDOM.md` from here.** Principles come later, from patterns, and only with the user's yes.
- **Keep personal voice private.** Always log to the user's personal brain by default. Only write to a repository's `.khudi/` folder when they explicitly ask (`khudi repo share <id>`, `khudi remember "..." --repo`, `khudi repo supersede <id>`, or MCP `khudi_append` / `khudi_supersede` with `repo_path` and `user_confirmed=true`), and never commit raw `— User` chat prompts or `source: chat` lines into Git.
- If the app you run in has its own memory, keep a pointer there at most. The log is the one true copy.

## When to offer team sharing (earned disclosure)

If the user asks to share across repositories, keep one reviewed house-text case at the source. Include the outcome, reason, evidence, limits and a counterexample when known. Use `--surface` for the interface and repeat `--share-with` only for recipients they name. Over MCP use `surface` and `share_with` with `repo_path`. Existing cases remain local by default. Show the exact source, recipient names and case before writing. Anyone with source repository access can read it. Preview `khudi project link PATH` from each receiving checkout. Leave trust and confirmation to the user. Check `khudi project status` and test a relevant and an unrelated lookup after approval.

Never pitch `.khudi/` unprompted during routine tasks. Bring it up **only** right after you catch a genuine project-specific mistake or misalignment that teammates' AIs would repeat too (and you have already logged it privately to the user's personal brain).

When that moment happens, offer once in two calm sentences:
1. Say specifically what misalignment just happened and how a shared case in `.khudi/cases/` would keep teammates aligned on it.
2. Reassure plainly how Khudi keeps it strict and safe: their raw prompt and chat source stay private (`quote: house text`), `WISDOM.md` stays personal, you will show the exact sanitized preview before writing, nothing is committed without a pull request, `khudi lint --repo` checks for secrets and leaks, and teammates only load it after reviewing and trusting it.

If they say no, drop it cleanly and carry on. If they say yes, guide the whole flow in chat:
1. **Initialise if needed:** if this Git repo has no `.khudi/` folder yet, run `khudi repo init` (or ask them to run it in a terminal if you have no shell).
2. **Preview first — never skip preview:**
   - Sharing a personal entry: run `khudi repo share --list` to find its ID, then `khudi repo share <id> --source "PR #42" --dry-run` (strips raw `— User` quotes and chat sources automatically).
   - Recording a new shared project decision directly: run `khudi remember "<short summary>" --call "<settled rule>" --source "PR #42" --memo "<clean context>" --repo --dry-run` (or over MCP, call `khudi_append` with `repo_path`, `user_confirmed=false`, `call`, `memo`, and a shared `source` — never a raw user prompt).
3. **Write or supersede only after their yes:** run `khudi repo share <id> --source "PR #42"`, `khudi repo supersede <old-id> --call "..." --source "PR #43"`, or MCP `khudi_append` / `khudi_supersede` with `repo_path` and `user_confirmed=true`.
4. **Verify and leave trust to them:** run `khudi lint --repo` (or MCP `khudi_lint` with `repo_path`) to prove zero leaks. Tell them the new file is unstaged for a normal PR and stays quarantined on their computer until they review (`khudi repo review`) and trust (`khudi repo trust`) it. Never run `khudi repo trust` without their explicit yes after review.

## The full form

```markdown
### 2026-05-12-warm-pages · Give pages warmth
meta: taste · task: design · scope: global · lanes: all · tags: design, warmth · people: — · status: active
by: agent · source: chat 2026-05-12, landing page · supersedes: —
> "For our pages I want a warmer feel. Give the headings a serif face, keep the colours muted and leave room to breathe." — User
**Context:** Where it applies, if not everywhere.
**Call:** Give pages warmth: a serif face for headings, muted colour, room to breathe.
**Why:** The reason they gave, if they gave one.
**Roads not taken:** Options they turned down, so nobody offers them again.
**Watch for:** When this is likely to go wrong.
**Wisdom:** The general truth under it, if one showed itself.
**Limits:** Where it stops applying.
**Counterexample:** A real case where the opposite was right.
**Became:** The skill, script, or check that now enforces it.
**Read:** *Agent's read — interpretation, not the user's words.* Reacting to coldness, not to one font.
**Did:** Asked for a landing page. Made a grey grid in the default sans serif.
**Cause:** Reached for the safe default, and never opened their other pages.
**Next time:** Before designing a page, open two they like and name what makes them warm.
```

Everything above **Read** is the user's voice: what they said, chose, or approved. **Read** and the three lines after it are yours. Leave out any line you have nothing real for. The first lines must look exactly like this, because Khudi reads them by their shape.

The quote line has three forms:

| Form | When |
|---|---|
| `> "their exact words, typos kept" — User` | You heard or read them say it |
| `quote: house text`, then `**Memo text:** ...` | The wording comes from a document, a rules file, or a relay, so it may not be theirs |
| `quote: none on file` | The choice was clear, but the words were not kept |

If the same day already has an entry with that name, add `-2`. On a second computer, add `--inbox <computer-name>`, and later run `khudi merge-inbox` on the main one.

## Afterwards

Carry on with the work, now doing it their way. Do not announce the log entry unless they asked you to remember something. Then say in one line what you will do from now on, so they can fix it if you misheard.

`lanes` is for people who run several agents: name the ones it is for, such as `mail` or `books`, or leave `all`. A line such as `via: inbox-laptop merged 2026-05-12T18:10` is added by `khudi merge-inbox` and shows which computer an entry came from. Never write it yourself.

## Where everything lives

| File | What it holds | Limit and form |
|---|---|---|
| `log.md`, Case Law (L2) | Every entry, in two voices. The source of truth | No limit. Only ever added to. The one edit allowed is `status: active` to `status: superseded`, and `khudi lint` notices any other |
| `playbooks.md`, Topic Playbooks (L1) | What the entries add up to, by topic | 20 lines a topic. Each line ends `(from: id, id)` |
| `WISDOM.md`, Core Principles (L0) | What holds everywhere | 15. Each cites its entries, and carries `Limits:` and a `Counterexample:`. Changed only with the user's yes |
| `index.md` | The map: tags, tag families, topics, people, what was superseded, and links across lanes | Every active entry appears in it |
| `dreams.md` | What each Dreaming pass read, changed, and proposes | One dated block for each pass |

**Choosing topics and tags.** A topic is where the user would look for it: `writing`, `home`, `money`, `outreach`, `events`, `research`, `building-tools`, or `global` when it holds everywhere. Tags say what it is *about*, in lowercase words joined with dashes: `clarity`, `consent`, `email`, `privacy`, `testing`, `tooling`, `verify`, `voice`. Reuse what is there before you invent one, because a tag used once helps nobody.

**Corrections always go in.** They count for more than tastes, and they are never "too small". Everything else has to earn its place: more than about 20 entries a week is a sign that chatter is getting in.

**If the user asks you to erase something, erase it.** That is the one exception to "only ever added to". Show them the exact entry, remove it and every line that cites it after they say yes, and then run `khudi lint --rebase` so that the change is not reported as damage. Remind them that backups may still hold a copy.

**Do not interrupt for this.** Log it and carry on. And do not log chatter: an entry should change what an AI does next time.
