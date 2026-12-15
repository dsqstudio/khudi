---
name: distil
description: >-
  Use after khudi import, or when reading back over past conversations: find
  what the user corrected, loved, and settled, work out what sits under the
  words, and turn it into a few trustworthy log entries.
---
# Distil conversations into what matters

Past chats are mostly noise around a few moments where someone showed you who they are. This skill finds those moments. It is used on imported chats (`import-staging.md` in the brain folder) and by `khudi-dream` on recent ones.

## State of mind: the person, not the checklist

A strong model treated like a puppet that follows steps gives shallow, brittle rules. So start from a state of mind, hold a few hard limits, and leave clean results that a fresh agent can use.

A checklist reading keeps the surface rule ("never run X without asking") and loses why the person felt rubbed the wrong way, and which habit of yours did it. Try to imagine their *qualia*, what the moment was like from the inside. You cannot know it directly. Compare possible readings against what actually happened and what they chose later. Leave room for a future reader to disagree.

Look through four lenses before you log anything:

1. **Felt sense (qualia), what it felt like:** What did the user actually experience right before writing? *(e.g. "This front page feels like an engineer flexing jargon at me", "We moved so fast I no longer trust we checked the dependency graph", "I see the noun list, not how the pieces connect.")*
2. **Unspoken worldview and taste, what it protects:** What deeper aesthetic, clarity, or sovereignty standard made that friction visible? The simplest explanation may be a local constraint. Look for contrary evidence before generalising.
3. **Agentic failure flavour, what the AI did wrong:** Name the reflex, so the next one recognises it early:
   - *Literalism (compliance bias):* treating a diagnostic question (*"Why is X here?"*) as a blunt deletion order without tracing downstream consumers.
   - *Listing instead of explaining (taxonomic compression):* dumping every required noun/field to satisfy a checklist while omitting the connective mental model or flow diagram.
   - *Insider talk (context-window narcissism, the curse of knowledge):* writing insider acronyms for the current chat instead of a newcomer or a zero-context agent.
   - *Fixing parts, not the whole (siloed decomposition):* optimising individual sub-files cleanly while missing cross-file synthesis at the system boundary.
   - *Patching one spot (local-patch drift):* fixing the named symptom on one line while leaving the same pattern broken nearby.
   - *Echoing (conversational overfitting):* echoing the user's most recent wording or specific anecdote straight back into a permanent rule or doc, instead of grasping the deeper intent and writing timeless, general guidance.
4. **Living polarity, the balance:** Humans rarely live on one rigid pole; they balance calibrated tensions *(e.g. calm simplicity on the front door alongside rigorous depth inside each skill; autonomous background maintenance alongside never breaking shared dependencies silently)*. Express that balance + boundary inside `**Read:**`; never flatten a living standard into brittle dogma.

### The same moment, read twice

- **User quote:** *"Why do we have two separate draft folders here? And this milestone note lists six dates without showing which one blocks the launch."* (`Maya Lin`, `Harbour Lab`)
- **Shallow, avoid:** `Call: Keep only one draft folder and list the launch-blocking date in milestone notes.` *(Overfits to today's surface nouns; teaches nothing to a brand-new task or folder.)*
- **Deep, aim for this:**
  - `**Did:**` I made two folders and listed six dates without showing which one held up the launch.
  - `**Read:**` *Agent's read (interpretation, not the user's words).* They may want to see why the split matters and which date affects their decision. First check who uses each folder and trace the launch dependency. Nothing here authorises deletion.

## Read the whole task, not only the correction

A correction is where it surfaced. The cause is usually earlier, and often in something the user never mentioned, because they only saw the result. So for every sharp correction, every repeat, and every piece of work the user was unhappy with, go back to the beginning and read it through to the end. Judge the work from what is really there, the earlier version and the one that replaced it, never from your memory of it.

1. **What was really asked,** and what did it serve? Say it in one sentence, as the user would.
2. **What did you change that nobody asked for?** Compare before and after. What was removed, and what was it doing there? Detail that looks untidy has often been paid for with somebody's experience.
3. **Where did your own default take over?** Your usual voice, a liking for short and tidy, a checklist, the safe answer, a score you could raise. Defaults feel like good judgement from the inside. That is why they are hard to see.
4. **Which rule were you following?** A rule meant for one place (how to talk in chat) may have leaked into another (how to write for the public). A fair point from a reviewer may have been answered with far too big a change.
5. **When did the first sign come,** and why was it missed? Was a rule on file that covered it? Then the lesson is about reading it in time, not about a new rule.
6. **What would have shown it before the user did?** A look at the original, a comparison line by line, one question.
7. **What was good,** in the old version and in the new one? A correction is seldom "undo everything". Keep both lists, so that the next pass does not swing too far.

Then look across tasks. Distinguish a change in the user’s aims from a mistake in your understanding. If the memory arrived and the agent ignored it, identify the decision that should have changed. Describe the action and its limits when several independent cases support it.

**Keep the two voices apart here as well.** What the user said is the quote. This whole analysis is yours: it goes in `**Read:**`, `**Did:**`, `**Cause:**`, and `**Next time:**`, or in a brief when it is long. Own the miss in plain words, with no excuses and no drama. And finish with one change to what happens *before* the next piece of work, and where it now lives (`**Became:**`).

### Worked example

Jordan's community newsletter had grown over six years: warm, a little rambling, full of people's names. They asked for "a tidy-up, it's got long".

- **User quote:** *"where did everyone go? this could be any newsletter"*
- **Shallow, avoid:** `Call: Put names back in the newsletter.`
- **The whole task:**
  - *Asked:* make it easier to get through, without losing the people who read it.
  - *Changed without asking:* 31 names cut to 4, the birthday corner removed, every paragraph opened the same way.
  - *Default that took over:* shorter was treated as better, and the AI's own brisk voice replaced Jordan's. A reviewer had said "the opening is slow", and the whole letter was rewritten for it.
  - *First sign, missed:* Jordan asked for the old one "just to compare".
  - *Good, and kept:* the new contents list, and the dates in one place.
- **`Call:`** Keep the community recognisable when shortening the newsletter.
- **`Read:`** *Agent's read (interpretation, not the user's words).* Names and small stories may be what makes the letter feel like theirs. Check against earlier issues.
- **`Did`:** Asked for a tidy-up. Cut 31 names to 4, dropped the birthday corner, and opened every paragraph the same way.
- **`Cause`:** Took length for the problem, because length is what I notice first.
- **`Next time`:** Before cutting, show a list of what would go.
- **`Became:`** `brain/skills/newsletter/SKILL.md`, step 1: open the last three issues, and write down what makes them Jordan's.

## Look back over many conversations

When the user asks how they have been steering their AIs, or once a month in a Sunday pass, write a **meta-analysis** in `brain/briefs/YYYY-MM-DD/`:

- **Evidence:** how many of the user's own messages you read, from where, between which dates. What you could not open, and where you only sampled.
- **How they steer:** the strongest patterns, each with a count by hand, two or three exact quotes, and the IDs of the entries they became.
- **What they reward.** Praise is short and easy to miss, and it says what must not be lost.
- **How trouble sounds:** their signs of a *repeat* miss, such as "once again", "???", or one dry word.
- **The mistakes that keep coming back,** each with its **root** and its **fix**. Look for the cause behind several of them.
- **What changed since the last one:** calls that were overruled, calls that now apply only in some places, and questions still open.

## Read only the person

Before you look for patterns, set aside:
- Messages between agents, relays, and handoffs.
- Output from tools, scheduled jobs, and errors.
- Anything an app inserted itself, such as its own memory notes.

Read **only** the real human user's direct messages alongside the real workspace outcome (diff, mail, calendar, or file state).

## Read by hand, and count honestly

1. **Mark the moments as you read.** A keyword search misses most of them and finds many that mean nothing. If you give a number, it is one you counted by reading. A search count may stand beside it as a cross-check, and is labelled as one. Look for:
   - **Rhetorical `"why"` + generalise:** *"Why did this fail? Make that a rule everywhere."* -> turn one incident into a cross-task guardrail.
   - **Escalation markers:** repeated `"???"`, *"once again"*, terse impatience -> marks a **repeat miss** where an existing rule was ignored or under-enforced.
   - **Short praise:** *"Thank you. Better."*, *"Good data."* -> check what changed before taking praise as evidence. A brief acknowledgement alone settles little.
   - **Pendulum swings:** structural reversals over time (too noisy -> too quiet -> balanced); keep the newest call active and mark the overruled one `status: superseded`.
2. **Audit classic failure roots:** asserting without opening primary sources, schedule/horizon drift, silent standing work (watches stopping quietly), unread skills, and bot-shaped output leaking internal jargon.
3. **Quote verbatim:** put exact user words in `> "Exact quote, typos kept" — User`. If paraphrased across a relay or redacted heavily, use `quote: house text` + `**Memo text:** …` or `quote: none on file`; **never** fabricate a user quote.

## Write down what you skipped

**Write down where you stopped.** For each conversation, note the last message you read, so the next pass starts there. List what you could not open. Unread is not the same as empty. If you only sampled, say so.

So that nobody reads the same thing twice, list what you passed over, in four groups:
- **Skipped (too thin):** brief acks (`"ok"`, `"thanks"`), casual small talk, or vague taps with no generalisable rule.
- **Skipped (one-off):** single-errand logistics, ephemeral lookups, or one-time booking/date tweaks.
- **Skipped (already logged):** matches an active `log.md` ID; note the reinforcement without creating a duplicate entry.
- **Skipped (privacy / DNC):** do-not-contact entries or intimate/sensitive personal matters that do not yield a safe general rule.

## What must always hold

- **Strip before writing:** amounts of money (unless the amount is the decision), card and account numbers, keys and passwords, home addresses, emails, phone numbers, and anyone on the do-not-contact list. Then run `khudi lint --leak-check`.
- **Private subjects stay private.** For health, money, and relationships, keep only the working lesson, in neutral words.
- **Earlier entries are never edited.** To fix a badly formed one, leave it where it is. Add `<old-id>-v2` with the exact same quote and the same decision, written cleanly, and `supersedes: <old-id>`. The old block changes only `status: active` to `status: superseded`. If it has no readable heading to point at, use `supersedes: —` and note it in `dreams.md`. Then point `index.md` and `playbooks.md` at the new one.
- **When only one clause changed,** write `supersedes: <old-id> (<clause> clause only)`. The old entry stays active for the rest. Note in `index.md`, under `## Superseded`, which clause fell and that the rest stands.
- **Extract the method, not the person.** Anything that goes into a shared skill or layer is general. One person's specifics stay in their log.
- **Few and true beats many.** Ten entries they recognise are worth more than fifty they have to check.

## What to hand back

For imported chats, show the user the strongest findings before you log any:

> **You keep asking for the answer first.** Eleven times across six chats, for example: "just tell me". I would remember: *lead with the answer, detail only when asked.* Keep it?

Log what they confirm. For old chats, use the full form from `khudi-remember` with `khudi append`, and put the **original date** in the entry's ID (`2026-03-02-answer-first`). Otherwise an old taste looks newer than a later correction, and wins. Say where it came from in `source:`. Delete `import-staging.md` when they are happy: it is a copy of private conversations and has done its job.

**Tie lessons to what enforces them.** When a rule is now in a script, a skill, or a check, add `**Became:** <path>` to its entry. When you find that an agent *missed* a rule that was on file, or that one role needs to know something, write a short brief with the entry IDs in `brain/briefs/YYYY-MM-DD/<role>-brief.md`. Search finds it there, and nobody is pinged.

For a meaningful correction whose lesson is still unclear, keep the words, what happened and the source. Omit `--call` when using `khudi remember`, or write `**Call:** Case only.` in the full form.

In a nightly or Sunday Dreaming pass over recent conversations, log what is clear, and record in `dreams.md` what you read, what you skipped and why, and anything that needs the user's yes.
