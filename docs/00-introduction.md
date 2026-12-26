# Switch AI. Keep everything.

<p align="center">
  <img src="assets/khudi-hero.png" alt="خودی · khudi. Your memory, skills and tools. At home in any AI. A cat watches a dragon in the moonlight. Its shadow on the dune is a dragon too." style="max-width: 100%; border-radius: 10px;" />
</p>

You probably have a favourite AI at the moment, and next year it may well be a different one. Everything the last one learnt about you stays behind, in an account that was never really yours. The better your setup gets, the harder it is to leave.

**Khudi ends that.** It keeps your memory, your skills and your tools in one folder on your own computer, and connects that folder to Claude Code, Codex, Cursor and Antigravity. You change model, app or machine, and your setup is already there.

<a id="the-film"></a>

<video controls playsinline preload="none" poster="assets/film/khudi-cover.jpg" style="width: 100%; border-radius: 10px;" aria-label="The Khudi film. A cat on a moonlit dune casts the shadow of a dragon. 67 seconds, with music.">
  <source src="assets/film/khudi.mp4" type="video/mp4" />
  <a href="assets/film/khudi.mp4">Watch the Khudi film</a>
</video>

## Have it running in a minute

Paste this into your AI:

> **Look at https://github.com/dsqstudio/khudi, tell me how it would work for me, and if it's a good fit, set it up with me.**

Or do it yourself:

```bash
uv tool install khudi && khudi init
```

There is no account to make, no API key to paste and nothing else to download. [Chapter one](01-getting-started.md) takes it from there.

## What you can do with it

| You want to | Khudi gives you | Read |
| :--- | :--- | :--- |
| Stop repeating yourself | One memory, in your exact words, that reaches every new chat | [How it remembers](02-how-it-remembers.md) |
| Have an AI that gets better at being yours | Dreaming, which finds the pattern in your corrections and asks before it becomes a principle | [Dreaming](03-dreaming.md) |
| See what it knows | A Hub in your browser, and six ready-made layers for people, mail, writing, research, tools and backups | [Batteries included](04-batteries.md) |
| Use the same tools everywhere | Profiles for your MCP servers, approved by you on each computer | [Connect your tools](connections.md) |
| Know if a skill is any good | A blind test, with the skill and without it, on your own AI | [Make a skill better](05-better-skills.md) |
| Pass on something you made | Layers that carry the skill, its scripts and its tests, and leave your private notes at home | [Make and share a layer](06-layers.md) |
| Share project precedent with your team | Per-repo `.khudi/` case law in Git, reviewed in PRs, fail-closed and private-voice-safe | [Share case law in a repository](repo-mode.md) |
| Leave, whenever you like | Plain text files you can read without us | [Keep it yours](07-keep-it-yours.md) |

The idea comes from [Spacemacs](https://www.spacemacs.org/). You chose the layers you wanted, sat down at an unfamiliar computer, and had your own editor back in minutes. Khudi is that for AI.

## Why the memory is better

A rules file such as `AGENTS.md` works well while it is short. Then it grows. The old rule sits beside the one that replaced it, the exceptions drift away from the rules they belong to, and some apps stop reading before the end. If you tidy it into one-line rules, the exceptions are the first thing to go.

Khudi keeps what you said, word for word, and treats it like **case law**. A new decision retires the old one. A rule carries its limits with it. Each chat starts with the 8 KB that matters most, and the rest is one local search away.

<p align="center">
  <img src="assets/diagrams/memory-benchmark.svg" alt="How often each kind of memory got the answer right across six models: no memory, short summary rules, one rules file, and Khudi" style="max-width: 100%; border-radius: 8px;" />
</p>

We tested it on six models from three companies, and [published the method, the results and the places where a plain file does just as well](09-research.md).

## The word

> *Raise your khudi so high that before every decree of fate, God himself asks you: tell me, what is it that you wish?*
>
> Muhammad Iqbal

**خودی (*khudi*)** is usually translated as "self" or "ego", and both words are too small for it. Iqbal wrote in Urdu and Persian a century ago, and for him khudi was the self that you build: a centre of gravity that comes from choosing, making, and standing for something, so that you are not carried along by someone else's current.

That matters now in a way he could not have known. The tools that write, decide, and answer for us are wonderful, and they also pull everyone gently towards the same average voice. An AI that doesn't know who you are will fill the gap with who most people are. Khudi is a small and friendly act of resistance to that. The more your AI does for you, the more it should do it in your way.

## Where to begin

[Set up your first app](01-getting-started.md), then open a second one and ask it for something. That is the moment it makes sense.
