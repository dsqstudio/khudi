<!-- mcp-name: io.github.dsqstudio/khudi -->
<p align="center">
  <img src="assets/khudi-hero.png" alt="خودی · khudi. Your memory, skills and tools. At home in any AI. A cat watches a dragon in the moonlight. Its shadow on the dune is a dragon too." width="840" />
</p>

<p align="center">
  Khudi keeps your AI setup in files you own. Made by <a href="https://dsq.studio">dsq.studio</a>.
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
  <a href="docs/apps.md">App tests</a> ·
  <a href="#test">Testing skills</a> ·
  <a href="#yours">What you own</a> ·
  <a href="#faq">Questions</a> ·
  <a href="https://dsqstudio.github.io/khudi/">Read the book</a>
</p>

---

**tl;dr quick start — give this to your agent:**

```text
Look at https://github.com/dsqstudio/khudi, tell me how it would work for me, and if it's a good fit, set it up with me.
```

You probably have a favourite AI at the moment, and next year it may well be a different one. Every time you switch, and often just when you open a new chat, you go back to explaining yourself: keep it shorter, stop sounding like a brochure, nothing before ten in the morning. Whatever the last one had picked up about you stays behind, in an account that was never really yours.

Khudi moves that to your side. It keeps what you have taught your AI in plain text files on your own computer, with a fast local search index beside them, and shares it with Claude Code, Cursor, Codex, Antigravity, or whatever you decide to try next. Correct one of them and the others can learn from it too.

It does the same for what your AI can *do* and what it can *reach*. Skills in Khudi come as **layers**, an idea borrowed from [Spacemacs](https://www.spacemacs.org/): the instructions, the scripts, and the programs they need, packed together and managed for you, with [Nix](https://nixos.org/) on hand to fetch whatever is missing. Your private tool connections live in separate profiles that you approve machine by machine. A workflow you are proud of keeps working on your next computer, and when you share a layer, it works on your friend's as well.

<p align="center">
  <a href="assets/orrery/"><img src="assets/portable.gif" alt="A cat watches the moon. Models, apps and computers turn around ~/.khudi/. Khudi keeps your corrections as case law. Layers bundle skills and tools. You approve an MCP profile on each machine. Running khudi init adds hooks or rules where supported." width="720" /></a>
</p>

<p dir="ltr"><strong><bdi dir="rtl">خودی</bdi> (<em>khudi</em>)</strong> is an Urdu and Persian word for selfhood. The poet Muhammad Iqbal used it for a self that you build by choosing, until you are no longer carried along by somebody else's current. We think AI should help with that, and leave you more yourself than it found you.</p>

[What travels with you](#yours) · [Three computers](docs/07-keep-it-yours.md#three-computers) · [Which apps we tested](docs/apps.md) · [Research & 6-model benchmarks](docs/09-research.md)

## What it looks like

You are working in one app, and it writes *"We are thrilled to announce an exciting new chapter!"* about your bakery. You tell it what you think, the way you would tell anyone:

> That sounds like a press release. I never want to sound like that, just say it plainly.

It fixes the sentence, and Khudi keeps your exact words beside a note of what the AI did. We think of this as **case law**. The next assistant can see what prompted your objection and judge whether it applies to the work in front of it. The next day you open a different app, with a different company's model, and ask for something new: *"Our bakery opens on 3 June at 7 in the morning. Write the post for our page."*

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

### Does it hold up six months later?

<!-- benchmark-hero:start -->
For a short list of static notes (~60 entries, ~6 KB), a plain `AGENTS.md` file tied Khudi (`92%–94%`) and is honestly enough. Six months in — once preferences reverse, rules gain exceptions, and flat files keep growing — the gap opens across all **6 frontier models** we tested from Anthropic, OpenAI, and Google (1,536 live answers, zero errors). **Summary rules** (also called bare rules) are what people write when they tidy up a bloated `AGENTS.md`: short one-line rules stripped of your exact words, edge cases, and exceptions.

```text
600 rules · Codex default 32 KiB cap (2 models, 96 answers/arm)
  Flat AGENTS.md (47.8 KB)  ██████████░░░░░░░░░░  48%  (0% on reversed rules)
  No memory                 ██████████░░░░░░░░░░  51%
  Summary rules (bare)      ███████████████░░░░░  76%  (4% on exceptions)
  Full Khudi (7.94 KB)      ████████████████████ 100%

300 rules · boundary exceptions (6 models: Claude, Codex, Gemini · 72 answers/arm)
  Summary rules (bare)      ██░░░░░░░░░░░░░░░░░░  10%  (worse than no memory)
  No memory                 ███████████░░░░░░░░░  57%
  Flat AGENTS.md (24.5 KB)  █████████████████░░░  85%
  Full Khudi (7.98 KB)      ████████████████████ 100%
```

Overall at 300 rules (below truncation), Full Khudi scored **100% (288/288)** against **95%** for flat `AGENTS.md` and **77%** for summary rules (pooled exact permutation test, p ≤ 0.05). [Read the full research chapter, raw logs, and how to run it yourself](docs/09-research.md).
<!-- benchmark-hero:end -->

<p align="center">
  <a href="docs/09-research.md"><img src="assets/diagrams/ablation-benchmark.svg" alt="300-entry continual memory ablation across 6 models: No memory, Bare rules, Flat AGENTS.md, and Full Khudi" width="840" /></a>
</p>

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

A hook is a small command an app can run when you open a chat or send a prompt. `khudi init` installs hooks or rules where the app supports them so your assistant knows when to look things up. Check `/hooks` in Codex to review and trust new hooks. Run `khudi doctor` to see what is connected.

Khudi can bring a decision into a fresh chat. It does not copy a live conversation, give an app access to your project or resume a running task. For a handover, ask the next assistant to read the relevant files and check the work so far.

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

## What goes into a layer?

Imagine you have taught your AI to turn a page of figures into a chart that fits in a plain text message. A friend asks for a copy. What would you send them?

The **skill** explains which figures belong together and when a chart would be misleading. A small **tool** does the arithmetic and draws the bars. A **test** gives the AI figures that do not add up and checks that it spots the missing value. The layer puts all three in one place.

Khudi installs the layer in your supported apps and records the Git revision in a lock file. You can check for changes with `khudi layer update --check` and decide when to take them. If a tool needs a program you don't have, `khudi run` can fetch it for that run with [Nix](https://nixos.org/). Without Nix it tells you what to install.

Memory is the only part of Khudi that is always on. These six layers come in the box, and you can use them, change them, or read them to see how one is made:

| Layer | What it adds |
| :--- | :--- |
| `people` | It keeps track of how you met someone and who could introduce you. |
| `day` | It helps you prepare a morning brief from your inbox and calendar. |
| `writing` | It drafts letters, emails and public posts in your voice. |
| `research` | It helps you check a claim against the papers behind it. |
| `craft` | It helps you build and test small tools and share work between agents. |
| `upkeep` | It helps you back up your setup, test a restore and check for updates. |

To try one, ask your agent to install the Writing layer. In a new chat, give it a few notes and ask it to draft an email. You can also install a layer someone has shared on GitHub. Read its instructions and code before running it.

```bash
khudi layer add writing
khudi layer add dsqstudio/khudi-layer-example
```

If you already have a skill you like, ask your agent to turn it into a [layer of your own](docs/06-layers.md). A repository of ordinary skills works too. For example, `khudi layer add anthropics/skills@pdf,docx` selects just the two named skills.

One repository can hold a [collection of layers](docs/06-layers.md#put-several-layers-in-one-repository). See the choices with `khudi layer add owner/repo --list`. Select a layer with `khudi layer add owner/repo --layer reports`. A layer can include others, so one choice can bring Research, Writing and your own chart tools together.

When you have made something worth passing on, [sharing it](https://dsqstudio.github.io/khudi/06-layers.html) takes one line for your friend to install. They get the method, and your notes, preferences, and results stay at home with you. They will soon correct it into something of their own, which is rather the point.

<a id="hub"></a>

## See your setup in the browser (`khudi ui`)

You never have to dig through raw markdown files to inspect what Khudi remembers. Run `khudi ui` in a terminal — or ask any connected AI app **“Open Khudi Hub in my browser”** — to open a local-only Hub at `http://127.0.0.1:8420/`. It shows your Core Principles with their `Limits:` and `Counterexample:`, your searchable Case Law log (with your exact words kept separate from the AI's reading), your built-in **People CRM** (`http://127.0.0.1:8420/people/`), and your dreaming history.

<p align="center">
  <img src="assets/khudi-hub-home.png" alt="Khudi Hub local browser UI at http://127.0.0.1:8420/ showing Memory, People CRM, Social loop, and Dreaming" width="840" />
</p>

[Take a full tour of the Hub and bundled layers in Chapter 4](https://dsqstudio.github.io/khudi/04-batteries.html#the-khudi-hub).

<a id="connections"></a>

## Connections

Suppose you and a friend write a newsletter. You can give them your method for checking a claim without giving them your library card.

The Research layer teaches an assistant to follow citations through OpenAlex and check a claim against the original paper. If you already use Consensus in your app, it can start there. If you don't, it can offer to help you set it up and carry on with other sources.

A **tool profile** is your own list of services and the apps you let use them. The Model Context Protocol (MCP) lets those apps speak to each service. You can use the same tool in several profiles and change tools without changing your memory.

<p align="center">
  <img src="assets/diagrams/tool-profiles.svg" alt="A library is available at home and at work. Only work adds the team calendar. Your memory and skills stay the same." width="840" />
</p>

Suppose you have a profile called `work` that includes the team calendar. Ask “Which apps would get the calendar if I switched to work?” In a terminal, `khudi mcp profiles` lists your choices. Run `khudi mcp use work` to see the changes before you agree. Once you have approved them, `khudi mcp list` shows what Khudi found in each app's settings. Open a fresh chat and ask the app to check a meeting you know about.

Profiles live in `~/.khudi/mcp.toml`. Khudi accepts no server definitions or access grants from a layer manifest. You check the actual address or program and choose the apps. Each app handles sign-in. [Set up your first profile](docs/connections.md).

<a id="test"></a>

## Is that skill any good?

A skill that makes a lovely chart can still give you the wrong answer. Try giving it this request.

> I counted 80 readings. Of those, 52 were low and 27 were high. Please draw a bar chart showing the whole distribution.

There is a reading missing. Your AI might notice that all by itself. Does the skill help it notice, or is it so keen to draw the chart that it goes ahead anyway?

This is one of the tests in [Unicode Typecraft](https://github.com/admiralakber/khudi-layers), a community layer for typesetting plain text. Ask your agent to install `admiralakber/khudi-layers` with Khudi and show you the tests. You can also preview that one request in a terminal.

```bash
khudi layer add admiralakber/khudi-layers
khudi test typecraft --case incomplete
```

**Khudi is also a test framework for skills and layers.** The preview shows what a run would use from your AI allowance. Once you agree, Khudi asks the same questions several times with and without the layer. A grader sees the answers without being told which had help. You can read its reasons, change the skill and repeat the test in another supported app.

<p align="center">
  <img src="assets/diagrams/skill-loop.svg" alt="You notice something wrong, your request becomes a test, your AI changes one thing, Khudi compares old and new, and you keep the better one" width="840" />
</p>

A correction you keep making is a good place to start. Dreaming can flag a pattern and suggest a test for your own skill. You can ask your AI to fix the skill and test the new version against the old. Khudi also keeps a **Self-Improvement Memory** (`evals/sim.json`) beside your tests — recording why each edit was made, what it predicted to fix, what actually passed or missed, and what was rejected or reverted — so switching models never erases the history of your skill. If you share a layer, its results can go in its README, along with the requests, so that anyone can repeat them. [How testing works, and where its limits are](https://dsqstudio.github.io/khudi/05-better-skills.html).

<a id="yours"></a>

## What you own

<p align="center">
  <img src="assets/diagrams/layers-and-ownership.svg" alt="Keep your brain and tool profiles private. Share the layers you make. Update Khudi separately." width="840" />
</p>

The folder is `~/.khudi/`. Here's what to bring to a fresh machine you trust.

| File or folder | What you keep |
| --- | --- |
| `profiles/default/brain/` | Your words, principles, personal skills and their data. Each named profile has its own brain. |
| `khudi.toml` | Your layer choices and active memory profile |
| `khudi.lock`, if present | The Git revisions you chose |
| `mcp.toml`, if present | Your private tool definitions and the apps you chose for each |

Changing models in a connected app takes no file transfer. For a new supported app, run `khudi sync` and open a fresh chat. On a new computer, [copy the parts you want](docs/07-keep-it-yours.md#a-new-computer), run `khudi init` and review your tools with `khudi mcp use NAME`. Sign in there. Keep the whole folder private. Give a friend a layer instead.

Khudi needs no account. It checks for updates unless you set `KHUDI_NO_UPDATE_CHECK=1`. Fetching a layer, looking up a paper and using a remote tool all involve other services. Your AI app also receives the parts of your memory it reads. Think about what you would be happy to share with each one.

<a id="faq"></a>

## Questions people ask

<details>
<summary><b>Why not just write my preferences into AGENTS.md or CLAUDE.md?</b></summary>
<br/>

<!-- ablation-faq:start -->
That is a good way to start, and for a short list it really is enough — in our 60-entry test (~6 KB), a flat `AGENTS.md` tied Khudi (`92%–94%`). The gap opens as your setup grows and rules gain exceptions. At 300 entries across 6 models (288 answers per setup), Khudi stayed under 8 KB and scored **100%** against **95%** for a 24.5 KB flat `AGENTS.md` and **77%** for bare rules stripped of `Limits:` (which dropped to **10%** on boundary exceptions — worse than no memory at **57%**). Past Codex's default 32 KiB limit (600 entries, 47.8 KB), flat `AGENTS.md` silently truncated newer reversals and fell to **48%** (below no memory at **51%**), while Khudi stayed at 7.94 KB and **100%**. [See the full benchmark and raw logs](benchmarks/README.md#agents-md-and-case-law-ablation).
<!-- ablation-faq:end -->

<p align="center">
  <a href="benchmarks/README.md#agents-md-and-case-law-ablation"><img src="assets/diagrams/ablation-benchmark.svg" alt="300-entry continual memory ablation across models: No memory, Bare rules, Flat AGENTS.md, and Full Khudi" width="780" /></a>
</p>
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

Khudi keeps your memory on your computer. Your AI app may send the passages it reads to its provider. A connected service receives the information your assistant sends when it uses that tool. Review the app's permissions before working with sensitive material.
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

Keep a copy of your brain. [Disconnect any services you no longer want](docs/07-keep-it-yours.md#leaving) before removing Khudi and its settings. You can still read your memory afterwards.
</details>

Is your question missing? [Ask it here](https://github.com/dsqstudio/khudi/issues).

## Where to go next

- [The book](https://dsqstudio.github.io/khudi/) walks you through your first two apps, testing a skill and taking your setup to another computer.
- [Research & benchmarks](docs/09-research.md) compares Khudi against the 2026 Continual RSI and agent-memory literature, with reproducible ablations against flat `AGENTS.md` and bare rules.
- [The example layer](https://github.com/dsqstudio/khudi-layer-example) is small enough to read over a coffee and copy for your own.
- [What changed](CHANGELOG.md) covers the latest version. If you are coming from 0.6, run any `khudi` command and it moves everything across, keeping a copy of the originals.
- [AGENTS.md](AGENTS.md) is for AI agents, and for people who want to work on Khudi.

Open source under [MPL-2.0](LICENSE).
