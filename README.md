<!-- mcp-name: io.github.dsqstudio/khudi -->
<p align="center">
  <img src="assets/khudi-hero.png" alt="khudi. A cat on a moonlit dune, casting the shadow of a dragon." width="840" />
</p>

<p align="center">
  <strong>Your AI learns how you like things done, in your own words, and takes it to every AI app you use.</strong><br/>
  Plain files on your computer. Yours to keep, change, and share.<br/>
  Made by <a href="https://dsq.studio">dsq.studio</a>.
</p>

<p align="center">
  <a href="https://pypi.org/project/khudi/"><img src="https://img.shields.io/pypi/v/khudi?color=2b4162&style=flat-square" alt="PyPI version"></a>
  <a href="https://registry.modelcontextprotocol.io/v0/servers?search=khudi"><img src="https://img.shields.io/badge/MCP%20Registry-io.github.dsqstudio%2Fkhudi-C89B54?style=flat-square" alt="Official MCP Registry"></a>
  <a href="https://glama.ai/mcp/servers/dsqstudio/khudi"><img src="https://glama.ai/mcp/servers/dsqstudio/khudi/badges/score.svg" alt="Khudi's score on Glama"></a>
  <img src="https://img.shields.io/badge/python-3.9%2B%20zero%20deps-1b2638?style=flat-square" alt="Python 3.9+ zero dependencies">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MPL--2.0-C2593F?style=flat-square" alt="MPL-2.0 License"></a>
</p>

<p align="center">
  <a href="#start">Start</a> ·
  <a href="#how-it-learns">How it learns</a> ·
  <a href="#better">Better skills</a> ·
  <a href="#layers">Layers</a> ·
  <a href="#yours">What is yours</a> ·
  <a href="https://dsqstudio.github.io/khudi/">Read the book</a>
</p>

| | |
| :--- | :--- |
| 🧠 **It remembers your way** | Your exact words, brought into every new chat, in every AI app |
| 🧪 **It proves what helps** | *"Test whether my meeting-notes skill really helps, and make it better."* Say that about any skill you have |
| 📦 **Your skills work here** | Skill repositories made for `npx skills add` work as they are, follow your taste, and can be tested |
| 🔒 **It is yours** | Text files on your computer. No account, no tracking, no server |

<p align="center">
  <a href="benchmarks/README.md"><img src="assets/diagrams/memory-benchmark.svg" alt="In a new chat, how often the AI does things the user's way: without Khudi, and with Khudi" width="840" /></a>
</p>

<!-- benchmark:start -->
**3.2 times as often, the AI does it your way.** In new Claude Code chats, 98% of answers followed what the user had settled before, against 31% without Khudi. Same AI, same requests. [See every request, and run it yourself](benchmarks/README.md)
<!-- benchmark:end -->

---

*"Not like that. Like this."*

You have said it a hundred times. The AI gets better for an hour, and tomorrow you say it again. Memory features help with facts: your name, your project, your dog. They still miss the *way* you like things. The taste. The line you would never cross. What you meant, under what you said. And when a better AI comes along, you start again from nothing.

Khudi keeps that. When you correct your AI, it writes down **your exact words** and, kept apart, **what it thinks you meant**. It looks for the pattern, and the next conversation starts from there, in Claude Code, Cursor, Codex, Antigravity, or whatever you use next.

**خودی (*khudi*)** is an Urdu and Persian word for selfhood. For the poet Muhammad Iqbal it meant knowing your own mind so well that you stop drifting on someone else's. That is the aim: not an AI that becomes you, but one that leaves you more yourself.

<a id="start"></a>

## Start

Paste this into your AI app:

> **Look at https://github.com/dsqstudio/khudi, tell me how it would work for me, and if it is a good fit, set it up with me.**

Or do it yourself:

```bash
uv tool install khudi    # or: pip install khudi
khudi init
```

Then open your AI app and say **"Set up Khudi with me"**. It asks three short questions. You need Python 3.9 or newer, and an AI app that can read files and run commands. Claude Code users can also run `/plugin install khudi --marketplace dsqstudio/khudi`.

After that, just talk. Correct it when it is wrong. If it misses something that matters, say "remember this". To see what it knows, run `khudi ui`.

<a id="how-it-learns"></a>

## How it learns

<p align="center">
  <img src="assets/diagrams/self-alignment-loop.svg" alt="You push back, your exact words are kept, Dreaming finds the pattern, and it becomes a playbook or a principle for your next chat" width="840" />
</p>

1. **You push back.** "This looks like a bank app."
2. **Your words are kept** in your log, with the AI's reading beside them and never mixed in. If it misread you, your words are still there to set it right.
3. **Dreaming finds the pattern.** In a separate session, your AI reads your corrections together and asks what connects them.
4. **Once a week it shows you one** and asks: *is this you?* Only your yes makes it a principle.
5. **Every new session starts with it.** Your principles and standing rules are there before you type a word.

[How it remembers](https://dsqstudio.github.io/khudi/02-how-it-remembers.html) · [Dreaming](https://dsqstudio.github.io/khudi/03-dreaming.html)

<a id="better"></a>

## Does that skill really help?

You have skills you like. Some make your AI better. Some do nothing. Some make it *worse*, and nobody notices, because nobody compared.

You do not need to know how to test a skill. Say this, about any skill you have:

> **Test whether my meeting-notes skill really helps, and make it better.**

<p align="center">
  <img src="assets/diagrams/skill-loop.svg" alt="You notice something wrong, your request becomes a test, your AI changes one thing, Khudi compares old and new, and you keep the better one" width="840" />
</p>

Your AI writes two or three real requests. Khudi asks each one several times, with the skill and without it, and another AI marks the answers without knowing which is which. Then you get a plain answer: *clearly better*, *clearly worse*, or *no clear difference*. Your AI reads what went wrong, changes one thing, and tests again.

We tried it on our own example. A skill we were proud of made the AI **clearly worse**: 57 checks passed with it, and all 66 without. Reading the answers showed why, and two small edits fixed it.

**It is also how Khudi looks after itself.** If you correct the same thing twice although it was remembered, Dreaming asks whether a skill got in the way, and your AI offers to change it and test it against the old one. Nothing runs on your AI account until you say yes.

```bash
khudi test meeting-notes         # shows what it would ask, and spends nothing
khudi test meeting-notes --go    # runs it
```

People who build AI call these *evals*. [How it works, and what it cannot tell you](https://dsqstudio.github.io/khudi/05-better-skills.html)

<a id="layers"></a>

## Layers: batteries included, and your own

Memory is the only part that is always on. Everything else is a **layer**: a skill packed together with the tools it needs to really do the work. The idea comes from [Spacemacs](https://www.spacemacs.org/), where one name turns on everything for one kind of work.

Six come in the box. Use them, change them, or read them to see how it is done.

| Layer | What it adds |
| :--- | :--- |
| `people` | Who you know, how you met, and who can introduce you |
| `day` | Inbox, calendar, and one short brief in the morning |
| `writing` | Emails and letters in your voice, kept as drafts until you say send |
| `research` | Checks claims against peer-reviewed studies before repeating them |
| `craft` | Builds and tests small tools, and shares work between agents |
| `upkeep` | Weekly backups, tested restores, and updates |

```bash
khudi layer add writing                       # turn one on
khudi layer add dsqstudio/khudi-layer-example # or anyone's, from GitHub
khudi layer new meal-plan                     # or start your own
```

**Bring the skills you already use.** Git repositories made for `npx skills add` work as layers, as they are. Your own taste then beats whatever the skill's author assumed, your own version survives every update, and you can test whether it helps at all. [More on this](https://dsqstudio.github.io/khudi/06-layers.html#use-other-peoples-safely)

```bash
khudi layer add anthropics/skills --list      # look inside first
khudi layer add anthropics/skills@pdf,docx    # take only what you want
```

**Put a program where an AI guesses.** Counting, dates, and sums belong in a small script. A layer carries it, with tests of its own and a list of the software it needs. If some is missing and you have [Nix](https://nixos.org/), `khudi run` fetches it for that run and leaves nothing behind.

**Share the method, keep the rest.** Say you worked out a good way to plan meals:

| | For example | Who has it |
| :--- | :--- | :--- |
| **The method** | How to plan a week, and the script that adds up the shopping | In the layer. Your friend types `khudi layer add you/meal-plan` |
| **Your taste** | "No mushrooms. Nothing slow on a weekday." | Only you, in your log |
| **Your results** | This week's plan, and every list so far | Only you, in a private folder |

Your friend corrects it in their own words, and soon it is theirs.

**Show that it works.** `khudi test ./meal-plan --go --record` puts the result in the layer's README, and anyone can repeat it with their own AI. [See one](https://github.com/dsqstudio/khudi-layer-example#does-it-help)

A layer can never replace one of Khudi's skills, or yours. [Make and share a layer](https://dsqstudio.github.io/khudi/06-layers.html)

<a id="yours"></a>

## What is yours

<p align="center">
  <img src="assets/diagrams/layers-and-ownership.svg" alt="Your brain is yours to back up, layers are yours to share, and the core updates without touching either" width="840" />
</p>

Everything lives in `~/.khudi/`, as text files and SQLite you can open without Khudi.

| | Where | |
| :--- | :--- | :--- |
| **Your brain** | `profiles/<name>/brain/` | Principles, log, contacts, your own skills. Back it up. Never shared, never touched by an update |
| **Your setup** | `khudi.toml`, `khudi.lock` | The layers you chose, and their exact versions |

Those two rebuild your whole Khudi on a new computer: copy them over and run `khudi sync`.

Khudi goes online only to check for updates (turn that off with `KHUDI_NO_UPDATE_CHECK=1`), to fetch a layer or program you asked for, or to look up a page for a contact when you ask. The AI app you use still sends your conversations, including the memory it reads, to its own maker.

## More

- [The book](https://dsqstudio.github.io/khudi/): nine short chapters, from first day to under the hood
- [What changed](CHANGELOG.md) · [For AI agents](AGENTS.md) · [Example layer](https://github.com/dsqstudio/khudi-layer-example)
- Upgrading from 0.6? Run any `khudi` command. It moves everything over, keeps a copy of the originals, and tells you what it did.

Open source under [MPL-2.0](LICENSE).
