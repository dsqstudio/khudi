# 3 · Dreaming

By Friday your log has a handful of entries in it. You called a landing page "childish", an email "shouting", and a calendar view "too much". They look like three corrections about three different things, and they may well be one thing that you said in three ways.

People make sense of their days while they sleep. We live through the day first, and work out what it meant at night. Khudi has the same rhythm. While you work, your AI only listens and takes notes, and later, in a session of its own, it reads those notes together. We call that **Dreaming**.

## What happens

Dreaming starts by putting things in order. It files the new entries, and when you have said the same thing twice, it writes it into the playbook for that topic. If two entries contradict each other, it treats them the way a court would. Perhaps you changed your mind, and the newer one overrules the older. Perhaps both are right in their own place, one for work and the other for home. If it can't tell, it leaves both standing and asks you.

Then it looks sideways, for things in different corners of your life that share a root, and it asks what has gone quiet, in case something was dropped without anybody noticing.

It reads for the person behind the instruction. *What did that moment feel like? What were they protecting? Which habit of the AI's missed it?* An AI that only collects rules can follow them, and an AI that understands why you flinched can also act well in a situation that no rule mentions.

## Learning from its own mistakes

The most useful entries are the corrections you had to make twice. Sometimes the memory never reached your AI, and Dreaming finds out why and repairs it. Sometimes a *skill* got in the way, and then your AI asks whether to [change the skill and compare it with the old one](05-better-skills.md).

It also goes back over the whole task. The sentence you corrected is usually where the trouble surfaced, and the cause came earlier: the AI took out something it didn't understand, or let its own habits take over from yours, or answered a small remark with a very large change. So it asks what you really wanted, what it changed that you never asked for, and what would have shown it the mistake before you had to. Those lessons are kept as the AI's own reading, apart from your words.

Everything it did is written in `dreams.md`, in plain words, so that you can check.

## Is this you?

Once a week it brings you one pattern:

> You turned down three things this month for the same reason: the bright landing page, the emoji in emails, the busy calendar. You said "childish", "shouting", and "too much". I think you are asking for calm that still has character.
>
> **Is this you?**

If you say yes, it becomes a Core Principle, with the evidence attached and a note on where it stops applying. If you say "not quite", tell it what is closer, because that answer is often the most useful thing you will say all week. If you say nothing, it simply waits.

Before you ever see a suggestion, a second AI has tried to argue against it, so that one bad day doesn't turn into a principle. And however good it sounds, your AI can only suggest. A self that somebody else writes for you would be the opposite of khudi.

## Does it settle, or does it only pile up?

A memory that only grows becomes a second inbox, so this is worth asking. The log does grow, because it is the evidence. What your AI reads at the start of a chat does not: it stays around 8 KB or less, however long you have used Khudi. When Dreaming folds an entry into a playbook or a principle, that entry gives up its place to something newer, and when two entries say the same thing, only one stays active.

`khudi dream --status` shows how it is going. It counts new entries month by month, lists the pairs that are about the same thing, and puts the causes of your corrections side by side. The number to hope for is fewer corrections. If it isn't falling, Dreaming is asked to say so, and to look at why the lessons are not arriving.

We also check this with an invented person called Robin. They correct a guest list, a recipe, and a gift, and never say that the same habit is behind all three: the AI filled a gap with a guess. A pass should notice that, retire a rule that Robin has replaced, leave two rules alone that only look like a contradiction, and change no principle without a yes. On a second evening, with nothing new to read, it should add nothing. [The test and its results](https://github.com/dsqstudio/khudi/tree/main/benchmarks#does-dreaming-understand-and-does-it-settle) are in the repository.

## When it runs

Khudi has no hidden program running in the background. Dreaming is an ordinary session of your AI, and there are three ways it starts:

- **On a schedule,** if your app has one. You can say: *"Schedule Khudi's Dreaming every evening, and the full pass on Sundays."* This is the best way, because you never have to think about it.
- **By itself, when it is due.** After a handful of new entries, or a week, your AI sees a note once a chat has gone on for a while, and it starts when it has finished what you asked. It never interrupts a quick question.
- **When you ask,** for example with *"What patterns have you noticed about me?"*

If a pass can't finish, it says so, and the next one covers the same ground.

## Where the idea comes from

Very little of this is new, and that is a good reason to trust it. Dreaming borrows from eight older ideas:

- **Two kinds of memory.** Brains appear to pair a fast memory for events with a slow one for meaning ([McClelland, McNaughton, and O'Reilly, 1995](https://doi.org/10.1037/0033-295X.102.3.419)). Your log is the fast one, and your playbooks and principles are the slow one.
- **Sleep.** The brain replays the day and seems to favour what will matter later ([Diekelmann and Born, 2010](https://doi.org/10.1038/nrn2762)). Khudi looks at corrections first for the same reason.
- **Case law.** Courts build principles out of single cases, can always show which ones, and overrule an old decision openly without pretending that it never happened.
- **Zettelkasten.** Note-takers give each idea its own address, and when they link two of them, they write down *why*.
- **Pattern languages.** The architect Christopher Alexander wrote down solutions with the problems they solve, and expected them to be revised.
- **Decision records.** Software teams keep numbered decisions, and a reversal points back to the one it changes.
- **Agents that reflect.** Researchers found that AI characters behave more believably when they stop to reflect, and cite the memories behind each conclusion ([Park and others, 2023](https://arxiv.org/abs/2304.03442)).
- **Memory in tiers.** Another group kept a small part of an AI's memory always in view and fetched the rest when needed ([Packer and others, 2023](https://arxiv.org/abs/2310.08560)), which is how the three files work.

Next: [what else is in the box](04-batteries.md).
