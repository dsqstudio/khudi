# Why Khudi

<p align="center">
  <img src="assets/khudi-hero.png" alt="خودی · khudi. Your memory, skills and tools. At home in any AI. A cat watches a dragon in the moonlight. Its shadow on the dune is a dragon too." style="max-width: 100%; border-radius: 10px;" />
</p>

*I wonder what the other one would make of this.*

It ought to be a small question. You have a paragraph you are rather fond of and a suspicion that it might be wrong. You would like a second opinion.

So you try another model. Or you open the app a friend has been going on about. It has a great deal to say about the paragraph. It hasn't the faintest idea which library you use, how you check a paper or why you and the last assistant spent the better part of Tuesday discussing the proper use of an exclamation mark.

You wanted a second opinion. You've acquired a second job.

We borrowed an idea from [Spacemacs](https://www.spacemacs.org/). There was something lovely about sitting down at a perfectly unfamiliar computer and, with a small file and a little patience, getting your own editor back. You chose the layers you wanted. You could give someone else a particularly good one.

**Khudi is our attempt to do that for AI.** Your setup lives in files you own. You needn't have decided to leave a company to want the freedom to do so.

You might have one app changing the way invitations work while you sit down with another to write the invitation. Halfway through the email you realise you have no idea what happens if the link has expired.

An app with access to the project can look that up in the code. What it won't find there is the decision you've just made over the email. “If the link has expired, let people ask for another one there and then.” Ask Khudi to remember that for the project. Back in the first app, you can ask what you settled on and get on with building it. The rest of the conversation can stay where it was.

<p align="center">
  <img src="assets/portable.gif" alt="A cat watches the moon. Models, apps and computers turn around ~/.khudi/. Khudi keeps your corrections as case law. Layers bundle skills and tools. You approve an MCP profile on each machine. Running khudi init adds hooks or rules where supported." width="720" />
</p>

## What comes with you

Say you and your sister put out a newsletter. She finds a study that rather neatly proves a point you have been making for years. This is just the sort of study you like to have a good look at.

You have a way of going about it. Find the original paper, see who paid for it, then go looking for the people who tried the same thing and got a different answer. You can give your sister that whole procedure as a **skill**, along with the little program you use to follow the references. Khudi calls the bundle a **layer**.

She has access to a splendid university library. You pay for your own. Each of you can connect the **tools** you use to the AI apps you trust. She can take your layer home without taking your library card.

And when the two of you sit down to write, she is quite fond of exclamation marks.

This is where **memory** comes in. *“Not like that. Like this.”* You say it once, in the middle of doing the work, and Khudi keeps your exact words. You and your sister can share a method for the rest of your lives and never sound a bit like one another.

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
