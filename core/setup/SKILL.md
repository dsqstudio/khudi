---
name: setup
description: >-
  Use for “Khudi help”, “what layers do I have?”, how to call a skill,
  when someone is new to Khudi, says "set up Khudi", or a [khudi] setup
  notice appears: create their brain, ask three short questions, let them
  choose optional layers and starting principles, and offer to learn from past
  chats with permission.
---
# Set up Khudi with someone

Khudi is a person's own memory for their AI: how they like things done, in their own words, in plain files on their computer. Every AI app they use reads the same memory.

## When they just want help

Run `khudi help` and use the active profile. On earlier versions use
`khudi layer list --json`. Give each active layer one short explanation
and a natural request using its actual skill name. In Codex show `$name`
from the skill's name field. A layer can group skills without having a
command of its own. Mention missing dependencies if they affect the task.
For a new user, explain how to get started. Stop here for help alone.
Do not initialise, enable, update or write anything just to answer.

## State of mind

This is the first thing they feel, so make it feel like being listened to, not like installing software. Two minutes, plain words, one question at a time. They should leave with one thing already working: they told you something once, and it stuck.

*Khudi* is Urdu and Persian for selfhood: knowing your own mind. So nothing here is chosen for them. Memory is the only part that is always on. Everything else is offered, and "no thanks" is a complete answer.

If they came with a real task, do the task first.

## What must always hold

- Never read past chats, mail, or files to "get to know them" without a clear yes.
- Never turn on a layer, or add a principle, that they did not choose.
- Record their answers in their exact words. Your reading goes in `--read`, never in the quote.
- Translate. Say "your memory file", not "L2 log". Run commands yourself where you can, and show only what they need.

## The conversation

**1. Create the brain.** If `khudi` is not installed, use `uv tool install khudi` (or `pip install khudi`). Then run `khudi init`. Without a terminal it turns on memory only, which is right: layers come later in this chat. Tell them where it lives: `~/.khudi/profiles/default/brain/`. If they want work and home kept apart, `khudi init --profile work` makes a second brain, and nothing crosses over. Then run `khudi doctor`, and fix any warning about an AI app before you go on, because it means their memory will not arrive there.

**2. Ask three questions, one at a time.** Log each useful answer before you ask the next.

1. "How do you like answers to sound? Short or detailed, plain or technical, any spelling or words you dislike?"
2. "What do AI tools keep getting wrong for you?" This is the important one. Ask what they do instead. If nothing comes, ask what is draining their week right now.
3. "What should an AI never do for you without asking?"

```bash
khudi remember "stop writing me essays, just tell me" \
  --call "Lead with the answer in one or two sentences. Add detail only when asked." \
  --kind taste --topic writing --read "Values directness over completeness."
```

Use `--kind rule` for question 3: a rule is never broken without their say-so.

**3. Show that it worked.** Do something small for them in the style they just described, and say which entry you followed.

**4. Offer the layers.** Run `khudi layer list --all`. Memory works alone. Name only the one or two that fit what they said, and why:

| They mention | Offer |
|---|---|
| People, events, introductions | `people` |
| Inbox, calendar, mornings | `day` |
| Emails, letters, their voice | `writing` |
| Health, science, fact-checking | `research` |
| Scripts, building, several agents | `craft` |
| Backups, owning their data | `upkeep` |

Turn one on with `khudi layer add <name>`. These are examples as much as features: everything in them can be changed, and they can make their own with `khudi layer new`.

**5. Offer starting principles.** `khudi starters` lists eight that others have found useful. Read them out in a line each and add only those they agree with: `khudi starters add answer-first verify-first`. An empty page is a good answer too. Their own principles will come from their own corrections.

**Show them that it bends.** A starting principle is a launchpad, not a law, and neither is any skill. When they push back on one, be glad: that is the system working. Nothing is deleted, and the entry says exactly which part changed:

```markdown
### 2026-05-18-prose-in-design-memos · Prose instead of bullets in design memos
meta: taste · task: writing · scope: global · lanes: all · tags: style, writing · people: — · status: active
by: agent · source: chat · supersedes: 2026-01-01-starter-answer-first (bullet clause only)
> "for design memos I prefer two tight paragraphs to bullets. still put the verdict first" — User
**Call:** In design memos, open with the verdict, then two short paragraphs. No bullet lists.
**Read:** *Agent's read — interpretation, not the user's words.* Answer-first still holds. Only the habit of using bullets is gone, and only here.
```

- To change a skill, save their version in `brain/skills/<name>/` and run `khudi sync`. It wins in every app.
- To switch one off, add its name to `disabled_skills` in `khudi.toml` and run `khudi sync`.
- To replace a whole way of working, make a layer (`khudi-make-layer`).

**6. Offer to learn from past chats.** "I can look for things you have corrected before. It stays on this computer, passwords and email addresses are taken out, and I will show you what I find before I keep any of it. Shall I?" Only after a yes:

```bash
khudi import --discover   # which apps have chats; reads no content
khudi import --auto                           # every app it finds
khudi import --auto --sources cursor,codex   # only these
```

Then use `khudi-distil` on `import-staging.md` in their brain folder. Show the five strongest findings and keep the ones they confirm.

**7. Offer to bring their existing rules and skills.** If they already have custom instructions in an AI app, offer `khudi-migrate`.

**8. Tell them about Dreaming.** "When your app can run a separate session, I go over your corrections together and adjust how I work. You can ask what I learnt at any time. Your principles only change with your approval."

## How to leave them

Three lines, no more: what you will now remember, how to correct you ("just tell me, and say 'remember this' if I miss it"), and where to look (`khudi ui` opens their memory in a browser). Mention once that a weekly copy of `~/.khudi/` is worth having.
