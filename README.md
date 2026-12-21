<!-- mcp-name: io.github.dsqstudio/khudi -->
<p align="center">
  <img src="assets/khudi-hero.png" alt="خودی · khudi. Agnostic recursive self alignment harness. A cat watches a dragon in the moonlight. Its shadow on the dune is a dragon too." width="840" />
</p>

<p align="center">
  <strong>Make any AI yours, and take it with you when you move on.</strong><br/>
  One setup for your AI apps. Keep your memory, skills and MCP connections when you switch.<br/>
  Works with the AI apps you already use. Made by <a href="https://dsq.studio">dsq.studio</a>.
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
  <a href="#layers">Layers</a> ·
  <a href="#connections">Connections</a> ·
  <a href="#test">Testing skills</a> ·
  <a href="#yours">What you own</a> ·
  <a href="#faq">Questions</a> ·
  <a href="https://dsqstudio.github.io/khudi/">Read the book</a>
</p>

---

You may have a favourite AI today. Next year you might choose a different one. How much work will it take to move?

Khudi borrows an idea from [Spacemacs](https://www.spacemacs.org/). Describe your setup once, in files you own, and build it again wherever you work.

| What travels | Where it lives | An example |
| --- | --- | --- |
| Memory | Your words in local Markdown files | “Keep announcements short.” |
| Skills | Layers you choose in `khudi.toml` | Write the announcement in your voice. |
| Connections | MCP servers in the same file | Look up the date in your calendar. |

Open a different AI app, run `khudi sync` and start a new chat. Khudi puts each part where the app expects it. You keep control of which apps get which servers. Sign-in and tool permissions belong to each app.

**خودی (*khudi*)** is an Urdu and Persian word for selfhood. The poet Muhammad Iqbal used it for a self that you build by choosing, until you are no longer carried along by somebody else's current. We think AI should help with that, and leave you more yourself than it found you.

## What it looks like

You are working in one app, and it writes *"We are thrilled to announce an exciting new chapter!"* about your bakery. You tell it what you think, the way you would tell anyone:

> That sounds like a press release. I never want to sound like that, just say it plainly.

It fixes the sentence, and Khudi keeps what you said. The next day you open a different app, with a different company's model, and ask for something new: *"Our bakery opens on 3 June at 7 in the morning. Write the post for our page."*

| Without Khudi | With Khudi |
| :--- | :--- |
| **We open on 3 June!** Our bakery opens its doors on **3 June at 7 in the morning**. Come by, say hello and be among the first through the door. We can't wait to meet you. See you on the 3rd! | Our bakery opens on 3 June at 7 in the morning. Come and see us. |

Those are real answers. The correction was made in Codex, and the post was written by Claude.

<p align="center">
  <a href="benchmarks/README.md"><img src="assets/diagrams/memory-benchmark.svg" alt="In a new chat, how often the AI does things the user's way: without Khudi, and with Khudi" width="840" /></a>
</p>

<!-- benchmark:start -->
We told Khudi thirty things about an invented user, then asked for twelve everyday things in new chats, with three models in two different AI apps. With Khudi, 99% of the answers respected what that person had already settled. An AI that was never told can only guess, and it guessed right 32% of the time. [How we measured it, and what it leaves out](benchmarks/README.md)
<!-- benchmark:end -->

<a id="start"></a>

## Start

The easiest way is to let your AI do it. Paste this into any AI app that can read files and run commands:

> **Look at https://github.com/dsqstudio/khudi, tell me how it would work for me, and if it's a good fit, set it up with me.**

If you would rather do it by hand, you need Python 3.9 or newer:

```bash
uv tool install khudi    # or: pip install khudi
khudi init
```

Ask **“Khudi help”** in a new chat. You'll see your active layers and examples you can try in plain English. In Codex, select `$khudi` to request the guide directly. Run `khudi help` in a terminal for the same profile's skills.

Ask “Which apps have my MCP servers?” to check your settings. [See how connections work](#connections).

For onboarding, say *"Set up Khudi with me"* in your AI app. It asks three short questions, and offers to learn from your past chats if you would like a head start. If your app installs plugins, or only speaks MCP, there are [other ways in](https://dsqstudio.github.io/khudi/01-getting-started.html).

After that you just carry on as normal. Correct your AI when it gets something wrong, say "remember this" when something matters, and run `khudi ui` whenever you are curious about what it has understood.

<a id="how-it-learns"></a>

## How it learns

<p align="center">
  <img src="assets/diagrams/self-alignment-loop.svg" alt="You push back, your exact words are kept, Dreaming finds the pattern, and it becomes a playbook or a principle for your next chat" width="840" />
</p>

Say you look at a page your AI made and tell it, "this looks like a bank app". Did you mean the grey boxes, or the way it made you sign in before you could see anything? Your AI can reconsider the page there and then. Khudi keeps your words and what the AI did. If the reason is unclear, it can leave the question open. Any guess belongs beside your words, clearly marked as a guess. Keeping the two apart matters more than it sounds. Summaries drift a little every time they are rewritten, and your own words are what lets you set the record straight.

In apps that can start a fresh session, your AI can read those cases together and look for what connects them. We call this Dreaming. The bank app, the emoji in your emails, and the crowded calendar might all turn out to be one preference for calm. It quietly adjusts how it handles similar work as it learns where the pattern holds and where it breaks. You can ask what it learnt and which examples led it there. Only you can approve a new principle.

That loop is what we mean by self-alignment. The AI keeps adjusting to you, and along the way you often find words for things you had only felt. The book has more on [how it remembers](https://dsqstudio.github.io/khudi/02-how-it-remembers.html) and on [Dreaming](https://dsqstudio.github.io/khudi/03-dreaming.html).

### A memory that arrives before you ask

A lot of AI memory works by searching. You ask what to cook tonight, the search looks for notes about cooking, and it misses the one that says "we don't eat meat in this house", because the two don't share a single word.

Your AI gets your principles, your standing rules and as many of your tastes as fit, together with the names of your topics. That gives it somewhere to look even when the words are different.

Say you're making a poster for an exhibition. A note about giving people credit can bring back the time you asked, "Where did the neighbours go?" The AI had taken their names off the photographs in a newsletter. Now it can see what happened and decide whether the same care belongs on the poster. The search runs on your computer, with no model to download.

<a id="layers"></a>

## Layers: the package manager your skills were missing

Programmers have had good package managers for decades. AI skills are still mostly passed around as loose files: you copy one into each app, an update overwrites what you changed, and nobody knows whether it works. Layers bring skills the things that code has long had. One name installs a whole way of working, and a lock file remembers exactly which version you have. Your changes survive updates, missing programs are fetched for you, and there is a test that anyone can repeat.

A skill on its own is a page of instructions. It might tell your AI to convert a video or add up a budget, and then leave it to work out which program to use, whether you have it, and how to do the sums. That is usually where a shared skill falls over on somebody else's computer.

A layer carries the whole workflow, an idea that [Spacemacs](https://www.spacemacs.org/) proved years ago with text editors. The exact work happens in small tested scripts, and the layer lists the programs they need. If you have [Nix](https://nixos.org/), `khudi run` can borrow a missing program from its enormous library for that one run, without installing anything. You don't need NixOS, or to know anything about Nix, and without it Khudi simply tells you what to install.

Memory is the only part of Khudi that is always on. These six layers come in the box, and you can use them, change them, or read them to see how one is made:

| Layer | What it adds |
| :--- | :--- |
| `people` | Who you know, how you met, and who could introduce you |
| `day` | Your inbox, your calendar, and one short brief in the morning |
| `writing` | Posts, emails and letters in your voice, kept as drafts |
| `research` | Checks claims against peer-reviewed studies |
| `craft` | Builds and tests small tools, and shares work between agents |
| `upkeep` | Weekly backups, tested restores, and updates |

```bash
# khudi layer add <name>                             a layer from the box
# khudi layer add <owner>/<repo>                     a GitHub repository, with everything in it
# khudi layer add <owner>/<repo>@<skill>,<skill>     only the skills you want from it
# khudi layer new <name>                             one of your own

khudi layer add writing
khudi layer add dsqstudio/khudi-layer-example
khudi layer add anthropics/skills@pdf,docx
khudi layer new meal-plan
```

Whatever you would give to `npx skills add` works here too, and so does a link copied from your browser.

If you already collect skills from [skills.sh](https://skills.sh), bring them along. You gain a few things on the way: your own preferences take priority over whatever the author assumed, your edited version stays yours when the original is updated, and you can find out whether the skill is any good.

One repository can hold a [collection of layers](docs/06-layers.md#put-several-layers-in-one-repository). See the choices with `khudi layer add owner/repo --list`. Select a layer with `khudi layer add owner/repo --layer reports`. A layer can include others, so one choice can bring Research, Writing and your own chart tools together.

When you have made something worth passing on, [sharing it](https://dsqstudio.github.io/khudi/06-layers.html) takes one line for your friend to install. They get the method, and your notes, preferences, and results stay at home with you. They will soon correct it into something of their own, which is rather the point.

<a id="connections"></a>

## Connections

A skill teaches the AI how to do something. An MCP server gives it tools to use. For example, the Research layer starts with Consensus when available, follows citations in OpenAlex, then checks each claim against the papers.

If your app already provides Consensus, use it. Otherwise ask your AI to connect it in the apps you choose. A single entry in `~/.khudi/khudi.toml` can cover both.

```toml
[mcp.consensus]
url = "https://mcp.consensus.app/mcp"
apps = ["claude", "cursor"]
```

Run `khudi sync` and sign in when the app asks. On a new computer, bring your settings and run `khudi init`. Khudi adds missing servers in Claude Code, Cursor, Codex, Antigravity and Hermes. It preserves existing entries, including disabled ones. [See app support, limits and verification](docs/connections.md).

<a id="test"></a>

## Is that skill any good?

It is surprisingly hard to tell. Skills that sound impressive often change nothing, and some make a good model worse by handing it twenty rules it didn't need. The first time we tested one of our own properly, that is exactly what we found.

You don't need to know how testing works to do it. Ask your AI:

> **Test whether my meeting-notes skill really helps, and make it better.**

It writes a few realistic requests, and Khudi runs each one several times with the skill and several times without. A second AI compares the answers without being told which is which, and you hear whether the skill is clearly better, clearly worse, or makes no clear difference. From there your AI can change one thing and try again. You see what a test involves before it uses any of your AI allowance.

<p align="center">
  <img src="assets/diagrams/skill-loop.svg" alt="You notice something wrong, your request becomes a test, your AI changes one thing, Khudi compares old and new, and you keep the better one" width="840" />
</p>

This joins up with the memory. When you have corrected the same thing twice and a skill seems to be the cause, Dreaming keeps a note. You can ask your AI to fix the skill and test the new version against the old. If you share a layer, its results can go in its README, along with the requests, so that anyone can repeat them. [How testing works, and where its limits are](https://dsqstudio.github.io/khudi/05-better-skills.html).

<a id="yours"></a>

## What you own

<p align="center">
  <img src="assets/diagrams/layers-and-ownership.svg" alt="Your brain is yours to back up, layers are yours to share, and the core updates without touching either" width="840" />
</p>

Everything lives in `~/.khudi/`, as text files and SQLite databases that you can open without Khudi. Your **brain** holds your principles, your log, your contacts, and your own skills, and updates never touch it. Your **setup** is one short file, `khudi.toml`, that names the layers you use. Copy the folder to a new computer, run `khudi sync`, and you are back where you left off.

There is no account and no tracking. Khudi goes online to check for updates (`KHUDI_NO_UPDATE_CHECK=1` turns that off), and to fetch a layer, a program, or a page about a contact when you ask for one. Your AI app still sends your conversations to its own maker, including whatever memory it reads, so choose that one with care too.

<a id="faq"></a>

## Questions people ask

<details>
<summary><b>Why not just write my preferences into AGENTS.md or CLAUDE.md?</b></summary>
<br/>

That is a good way to start, and for a short list it may be all you need. We haven't measured one against the other. Khudi uses the same kind of file to reach your apps, and it takes over the parts that get tiresome: it notices a correction and writes it down for you, keeps your exact words beside the rule, brings the same memory to every app, and folds a growing list into something short enough to be read.
</details>

<details>
<summary><b>My AI app already has a memory. What is different?</b></summary>
<br/>

You can keep using it. Khudi's memory is in files that you can open, correct, back up, and take with you to another app. It also keeps what you said apart from what the AI made of it, so a misunderstanding can be traced and put right.
</details>

<details>
<summary><b>Do I have to be a programmer?</b></summary>
<br/>

No. Your AI can install it for you, and after that you only talk. You do need an AI app that can read files and run commands on your computer, such as Claude Code, Cursor, Codex, or Antigravity. A chat website can't reach your files, though Khudi can learn from a ChatGPT or Claude export if you have one.
</details>

<details>
<summary><b>Does anything leave my computer?</b></summary>
<br/>

Khudi sends nothing about you anywhere. Your AI app does send what it reads to its own maker, and that includes the memory it was given, just as it does with everything else in a chat.
</details>

<details>
<summary><b>Will it use up my AI allowance?</b></summary>
<br/>

A little. Your memory is read at the start of each chat, and Khudi keeps that part to about 8 KB, which is a page or two of text. Looking things up and Dreaming use some as well. Testing a skill uses the most, so Khudi always shows you how many answers it needs before it starts.
</details>

<details>
<summary><b>What if it learns something wrong?</b></summary>
<br/>

Tell your AI, in your own words, and the new entry replaces the old one. Nothing becomes a principle until you say yes, and you can ask for anything to be erased.
</details>

<details>
<summary><b>Does it work on Windows? Do I need Nix?</b></summary>
<br/>

It runs on Linux and macOS, and on Windows through WSL. You don't need Nix. If you have it, Khudi uses it to borrow missing programs, and if you don't, it tells you what to install.
</details>

<details>
<summary><b>How do I get rid of it?</b></summary>
<br/>

Delete `~/.khudi/` and uninstall the program. The book lists [the few lines to remove from your apps](https://dsqstudio.github.io/khudi/07-keep-it-yours.html#leaving). Your memory is plain text, so you can keep it, with or without Khudi.
</details>

Is your question missing? [Ask it here](https://github.com/dsqstudio/khudi/issues).

## Where to go next

- [The book](https://dsqstudio.github.io/khudi/) has nine short chapters, from your first day to how it all works.
- [The example layer](https://github.com/dsqstudio/khudi-layer-example) is small enough to read over a coffee and copy for your own.
- [What changed](CHANGELOG.md) covers the latest version. If you are coming from 0.6, run any `khudi` command and it moves everything across, keeping a copy of the originals.
- [AGENTS.md](AGENTS.md) is for AI agents, and for people who want to work on Khudi.

Open source under [MPL-2.0](LICENSE).
