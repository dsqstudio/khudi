# Why Khudi

<p align="center">
  <img src="assets/khudi-hero.png" alt="خودی · khudi. Your memory, skills and tools. At home in any AI. A cat watches a dragon in the moonlight. Its shadow on the dune is a dragon too." style="max-width: 100%; border-radius: 10px;" />
</p>

You are writing an email to the sixty people who have booked a place at your workshop. Everything is going rather well until you try to finish this sentence.

> If your invitation link has expired, you can…

You have no idea what they can do.

In another window an AI agent is busy building the booking system. You could interrupt it. You could also ask the assistant helping you with the email to look in the code. You have given both apps access to the same project.

The answer comes back. Anyone with an expired link has to ring the organiser.

You are the organiser.

*“Please remember this for the workshop. Anyone who opens an expired invitation should be able to ask for another one right there on the page.”*

You have just made a decision about the software in the middle of writing an email. It would be rather nice if you could go back to the first window, ask what you decided about expired invitations and carry on from there.

**That is one reason we made Khudi.** It is a small program on your computer. It keeps the words you asked it to remember, the skills you use and the settings for your tools. Each AI app you connect has a way to find them.

The distinction matters here. Your decision tells the agent what you want to happen. Only the code and a working test can tell you whether it happens yet. It would be a pity to tell sixty people they can have a new link on the strength of a good idea.

## A familiar place to work

Perhaps you like one app for programming and another for writing. Perhaps you have just reached your allowance with one model halfway through the morning. You needn't have decided to leave a company to want the freedom to do so.

We borrowed an idea from [Spacemacs](https://www.spacemacs.org/). There was something lovely about sitting down at a perfectly unfamiliar computer and, with a small file and a little patience, getting your own editor back. You chose the layers you wanted. You could give somebody else a particularly good one.

Khudi is our attempt to do that for AI.

<p align="center">
  <img src="assets/portable.gif" alt="A cat watches the moon. Models, apps and computers turn around ~/.khudi/. Khudi keeps your corrections as case law. Layers bundle skills and tools. You approve an MCP profile on each machine. Running khudi init adds hooks or rules where supported." width="720" />
</p>

## What comes with you

Say you and your sister put out a newsletter. She finds a study that rather neatly proves a point you have been making for years. This is just the sort of study you like to have a good look at.

You have a way of going about it. Find the original paper, see who paid for it, then go looking for the people who tried the same thing and got a different answer. You can give your sister that whole procedure as a **skill**, along with the little program you use to follow the references. Khudi calls the bundle a **layer**.

She has access to a splendid university library. You pay for your own. Each of you can connect the **tools** you use to the AI apps you trust. She can take your layer home without taking your library card.

And when the two of you sit down to write, she is quite fond of exclamation marks.

This is where **memory** comes in. *“Not like that. Like this.”* You say it once, in the middle of doing the work, and Khudi keeps your exact words. You and your sister can share a method for the rest of your lives and never sound a bit like one another.

## Would it work for your sister?

Your sister tries the skill in a different app. It finds eleven papers and misses the one that disagrees with the other ten. Did the instructions help at all?

You can make that question into a test. Give the assistant a small set of papers with a disagreement you already understand. Ask it to explain where the authors part company. Khudi can try the same request several times with and without your skill, then have the answers marked without telling the grader which is which.

The test can travel with the layer. When your sister changes models she can run it again. [Chapter five](05-better-skills.md) walks through a test you can try for yourself.

## The word

> *Raise your khudi so high that before every decree of fate, God himself asks you: tell me, what is it that you wish?*
>
> Muhammad Iqbal

**خودی (*khudi*)** is usually translated as "self" or "ego", and both words are too small for it. Iqbal wrote in Urdu and Persian a century ago, and for him khudi was the self that you build: a centre of gravity that comes from choosing, making, and standing for something, so that you are not carried along by someone else's current.

That matters now in a way he could not have known. The tools that write, decide, and answer for us are wonderful, and they also pull everyone gently towards the same average voice. An AI that doesn't know who you are will fill the gap with who most people are. Khudi is a small and friendly act of resistance to that. The more your AI does for you, the more it should do it in your way.

## A look inside the folder

Your words live in your own [memory](02-how-it-remembers.md). The layers you choose are listed in `khudi.toml`. Your private [tool profiles](connections.md) live in `mcp.toml`. You decide which apps get each service and sign in there. If you change your mind about the library, you can keep the footnotes.

<p align="center">
  <img src="assets/diagrams/portable-setup.svg" alt="Your memory carries your preferences, the Research layer carries your method and your private tool profile connects your library." width="840" />
</p>

Khudi keeps what you said apart from what the AI thinks you meant. It can notice a pattern and hold it up like a mirror, but only you can say “yes, that is me”. You can still read the files if you stop using Khudi. There is no account to close.

## Where to begin

[Set up your first app](01-getting-started.md), then take one small piece of real work into a second one. You will soon find out which parts of your setup matter to you.

If you came for the library, go straight to [connecting your tools](connections.md). If you came for the footnotes, [look inside a layer](06-layers.md). And if you are still having that conversation about exclamation marks, the [next chapter on memory](02-how-it-remembers.md) is for you.
