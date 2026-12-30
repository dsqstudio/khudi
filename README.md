<!-- mcp-name: io.github.dsqstudio/khudi -->
<p align="center">
  <img src="assets/khudi-hero.png" alt="خودی · khudi. Your memory, skills and tools. At home in any AI. A cat watches a dragon in the moonlight. Its shadow on the dune is a dragon too." width="840" />
</p>

<p align="center">
  Made by <a href="https://dsq.studio">dsq.studio</a>. Free and open source.
</p>

<p align="center">
  <a href="https://pypi.org/project/khudi/"><img src="https://img.shields.io/pypi/v/khudi?color=2b4162&style=flat-square" alt="PyPI version"></a>
  <a href="https://registry.modelcontextprotocol.io/v0/servers?search=khudi"><img src="https://img.shields.io/badge/MCP%20Registry-io.github.dsqstudio%2Fkhudi-C89B54?style=flat-square" alt="Official MCP Registry"></a>
  <a href="https://glama.ai/mcp/servers/dsqstudio/khudi"><img src="https://glama.ai/mcp/servers/dsqstudio/khudi/badges/score.svg" alt="Khudi's score on Glama"></a>
  <img src="https://img.shields.io/badge/python-3.9%2B%20zero%20deps-1b2638?style=flat-square" alt="Python 3.9+ zero dependencies">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MPL--2.0-C2593F?style=flat-square" alt="MPL-2.0 License"></a>
</p>

<p align="center">
  <a href="#start">Install</a> ·
  <a href="#features">What you get</a> ·
  <a href="#proof">Benchmarks</a> ·
  <a href="#how-it-learns">How it learns</a> ·
  <a href="#layers">Skills</a> ·
  <a href="#connections">Tools</a> ·
  <a href="#faq">Questions</a> ·
  <a href="https://dsqstudio.github.io/khudi/">Read the book</a>
</p>

---

# Switch AI. Keep everything.

Khudi keeps your AI memory, skills and tools in files you own. Save a preference in Claude Code and look it up in Codex. Keep a decision in your API repository and use it while working on your mobile app. You choose what stays personal and what the team can share.

**Ask your agent to help you get started**

```text
Look at https://github.com/dsqstudio/khudi, tell me how it would work for me,
and if it's a good fit, set it up with me.
```

<p align="center">
  <a href="https://dsqstudio.github.io/khudi/#the-film"><img src="docs/assets/film/khudi-loop.webp" alt="A cat sits on a moonlit dune. Its shadow opens into a dragon, and a dragon of golden light rises past the moon. Switch AI. Keep everything." width="840" /></a>
</p>

<p align="center"><a href="https://dsqstudio.github.io/khudi/#the-film"><b>▶ Watch the film</b></a> (67 seconds, sound on)</p>

<a id="start"></a>

## Install it in one line

```bash
uv tool install khudi && khudi init
```

Khudi uses Python 3.9 or newer. It needs no Khudi account or API key. You can also use `pip install khudi` followed by `khudi init`. [See all installation options](https://dsqstudio.github.io/khudi/01-getting-started.html).

Open a fresh chat and say *“Set up Khudi with me.”* Run `khudi doctor` to check your connections. If you already use Khudi through uv, run `uv tool upgrade khudi && khudi sync` and restart your AI app.

### Choose how you work

| Where | What to try |
| :--- | :--- |
| Claude Code, Codex, Cursor or Antigravity | Save a preference in one app and ask for it in another. In Codex, review hooks with `/hooks`. |
| DeepSeek Harness | Open the app once, then run `khudi sync`. [Connect memory and skills](https://dsqstudio.github.io/khudi/08-under-the-hood.html#deepseek-harness). |
| T3 Code | Run `khudi mcp t3` to check what your agents already have. [Preview access](https://dsqstudio.github.io/khudi/connections.html#t3-code) before sharing a profile. |
| Several Git repositories | [Review project decisions together](docs/repo-mode.md#review-a-workspace). Each checkout keeps its own cases. |

<a id="features"></a>

## What you get

| | What it does | Try it |
| :--- | :--- | :--- |
| **One memory across apps** | Keep corrections in your own words. Connected apps can look them up when you need them. | *"Remember I prefer short replies."* |
| **Rules that stay current** | Change your mind and the old rule is retired. Exceptions stay attached to the rule they belong to. | *"What have I told you about deadlines?"* |
| **Trace a principle** | List its personal sources, then open a case to read your words and the decision. | `khudi hydrate --ref wisdom:3` · `khudi hydrate --ref <case-id>` |
| **Project memory** | Record a decision in Git and choose the checkouts that can use it. | `khudi repo init` · `khudi project status` |
| **Skills in every app** | Add a skill once, from us, from GitHub or your own, and all your apps can use it. | `khudi layer add anthropics/skills@pdf,docx` |
| **Six layers in the box** | People, inbox and calendar, writing, research, tool building and backups. | `khudi layer list --all` |
| **Your MCP servers, organised** | Group your tools into profiles, and decide which apps get them on each computer. | `khudi mcp list` |
| **A Hub you can look through** | Shows everything Khudi remembers in your browser, on your computer only. | `khudi ui` |
| **Tests for your skills** | Runs a skill against no skill, blind, and tells you if it helps. | `khudi test writing` |
| **An AI that reflects** | Looks back over your corrections, finds the pattern, and asks before anything becomes a principle. | *"What patterns have you noticed?"* |

<a id="hub"></a>

<p align="center">
  <img src="assets/khudi-hub-memory.png" alt="Khudi Hub in a browser at 127.0.0.1:8420, showing core principles with their limits and counterexamples, each linked to the words it came from" width="840" />
</p>

Run `khudi ui`, or ask your AI to **"open Khudi Hub in my browser"**. Every principle shows where it stops applying and links to the words it came from. [Take the full tour](https://dsqstudio.github.io/khudi/04-batteries.html#the-khudi-hub).

<a id="proof"></a>

## Does it work better? Yes, and you can check

<p align="center">
  <a href="docs/09-research.md"><img src="assets/diagrams/memory-benchmark.svg" alt="How often each kind of memory got the answer right across six models: no memory, short summary rules, one rules file, and Khudi" width="840" /></a>
</p>

<!-- benchmark-hero:start -->
We gave 6 models from Anthropic, OpenAI and Google everyday work to do with no memory, with short summary rules, with one long rules file and with Khudi. That made 1,536 answers. With 300 rules, **Khudi got every one right on every model (288 out of 288)**. A long rules file got 95%, and short summary rules got 77%.

It matters most where rules files break. Codex reads the first [32 KiB](https://developers.openai.com/codex/guides/agents-md) by default, so once a file outgrows that, your newest rules are the first to go. That file scored below having no memory at all. Tidying it into one-line rules throws away the exceptions, and on those the short rules did worst of all.

```text
A file past the 32 KiB limit · 600 rules · 2 GPT models · 96 answers each
  One rules file (47.8 KB)  ██████████░░░░░░░░░░  48%  (0% on rules that had changed)
  No memory                 ██████████░░░░░░░░░░  51%
  Short summary rules       ███████████████░░░░░  76%
  Khudi (7.94 KB)           ████████████████████ 100%

Rules with an exception · 300 rules · 6 models · 72 answers each
  Short summary rules       ██░░░░░░░░░░░░░░░░░░  10%
  No memory                 ███████████░░░░░░░░░  57%
  One rules file (24.5 KB)  █████████████████░░░  85%
  Khudi (7.98 KB)           ████████████████████ 100%
```

A short list is different. With about 60 notes a plain rules file tied with Khudi (92% to 94%), so if that is all you have, you may not need us yet. We wrote the test ourselves, and you can [read how it works, see the answers and run it on your own AI](docs/09-research.md).
<!-- benchmark-hero:end -->

<!-- benchmark:start -->
The simplest test is a brand new chat, with three models in two different AI apps. With Khudi, 99% of the answers respected what the AI had been told before. Without it, 32% did. [How we measured it, and what it leaves out](benchmarks/README.md)
<!-- benchmark:end -->

<a id="how-it-learns"></a>

## How it learns

<p align="center">
  <img src="assets/diagrams/self-alignment-loop.svg" alt="You push back, your exact words are kept, Dreaming finds the pattern, and it becomes a playbook or a principle for your next chat" width="840" />
</p>

Most AI memory writes a summary of you, then summarises the summary. Each pass loses a little, and in the end you are arguing with somebody else's description of you.

Khudi works like **case law**. It keeps what you said, word for word, beside what the AI did to prompt it. The AI's own reading of what you meant goes underneath, marked as a reading, so a wrong guess can always be traced and put right. An entry can also carry the reason, the limits and a counterexample. When two rules meet in a situation neither was written for, the AI can see what each was protecting.

Then comes **Dreaming**. In a fresh session, your AI reads those cases together and looks for what connects them. If you had to say something twice, Dreaming checks what went wrong and what a better answer would look like. Project lessons stay with their cases. Only you can approve a principle.

You can ask *“Why did you do that? Stop applying that lesson.”* Khudi can show you the exact playbook line and withdraw it after you confirm. Your original words stay in the log. To preview it yourself, run `khudi dream --withdraw writing` with the topic you want.

### The memory arrives before you ask

A lot of AI memory waits to be searched, and a search only finds notes that share your words. Khudi starts every chat with your principles, your standing rules and the names of your topics, in about 8 KB. Your AI knows where to look from the first message, and local search covers everything else. There is no model to download.

The book has more on [how it remembers](https://dsqstudio.github.io/khudi/02-how-it-remembers.html) and on [Dreaming](https://dsqstudio.github.io/khudi/03-dreaming.html).

<a id="layers"></a>

## Skills that travel

A **layer** packs a skill together with the scripts, tests and programs it needs, so it works on your next computer and on your friend's. Khudi installs it in every connected app and locks the exact version. If a tool needs a program you don't have, `khudi run` can borrow it for that run with [Nix](https://nixos.org/). Without Nix, it tells you what to install.

Six come in the box: `people`, `day`, `writing`, `research`, `craft` and `upkeep`. [See what each one does](docs/04-batteries.md). Memory is the only part that is always on.

```bash
khudi layer add writing                          # one from the box
khudi layer add anthropics/skills@pdf,docx       # two skills from any GitHub repository
khudi layer update --check                       # see what changed before you take it
```

You can [turn a workflow of your own into a layer](docs/06-layers.md) and share it in one line. Your notes and preferences stay at home. Read the instructions and code of anyone else's layer before you run it.

<a id="connections"></a>

## Your tools, under your control

A **tool profile** is your own list of MCP servers and the apps allowed to use them. Keep one for work and one for home, and switch without touching your memory or your skills.

```bash
khudi mcp list          # which app has which server
khudi mcp use work      # shows the changes, then asks
```

Profiles live in `~/.khudi/mcp.toml`. A layer can never add a server or grant itself access. You check the address, choose the apps and sign in there yourself. [Set up your first profile](docs/connections.md).

<a id="test"></a>

## Find out if a skill is any good

Most skills are shared on trust. Khudi can test them. It asks the same questions with the skill and without it, several times each, and a grader marks the answers without knowing which is which.

```bash
khudi test writing         # shows what the test would cost you
khudi test writing --go    # runs it on your own AI
```

When you keep making the same correction, turn it into a test and let your AI fix the skill. Khudi compares the old version with the new one and records why each change was made, what it was meant to fix and what was rejected. That history (`evals/sim.json`) stays with the skill when you change model. [How testing works, and where its limits are](https://dsqstudio.github.io/khudi/05-better-skills.html).

<a id="yours"></a>

## What you own

<p align="center">
  <a href="assets/orrery/"><img src="assets/portable.gif" alt="A cat watches the moon. Models, apps and computers turn around one folder, ~/.khudi/, which never moves." width="720" /></a>
</p>

Everything is in `~/.khudi/`. Copy it to a new computer, run `khudi init`, and you are home.

| File or folder | What you keep |
| --- | --- |
| `profiles/default/brain/` | Your words, principles, personal skills and their data. Each named profile has its own brain. |
| `khudi.toml` | Your layer choices and active memory profile |
| `khudi.lock`, if present | The exact version of each layer |
| `mcp.toml`, if present | Your private tool definitions and the apps you chose for each |

Keep the folder private, and [review your tools](docs/07-keep-it-yours.md#a-new-computer) on each new machine. Khudi can check for updates. Automatic installation is opt-in. Set `KHUDI_NO_UPDATE_CHECK=1` to skip automatic checks. Your AI app still sends its provider whatever it reads, including the parts of your memory it uses, so think about what you would be happy to share.

### Getting updates

Installed with `uv tool install khudi`? On Linux with user systemd or on macOS, Khudi offers once to install stable releases daily and sync your apps. Say yes or run `khudi update --auto on`. Silence leaves it off. [Check or stop automatic updates](docs/07-keep-it-yours.md#updates).

Run `khudi update --check` to check now. For a uv tool install, use `uv tool upgrade khudi && khudi sync`. For pip, run `python -m pip install --upgrade khudi && khudi sync` in the original environment. A standard uv tool install or Git checkout can also use `khudi update --apply`. Restart your AI app, then check `khudi --version` and `khudi doctor`. If a plugin pins Khudi, update that plugin too.

Khudi brings your decisions into a fresh chat. It does not copy a live conversation or resume a running task.

<p dir="ltr"><strong><bdi dir="rtl">خودی</bdi> (<em>khudi</em>)</strong> is an Urdu and Persian word for selfhood. The poet Muhammad Iqbal used it for a self that you build by choosing, until you are no longer carried along by somebody else's current. We think AI should help with that, and leave you more yourself than it found you.</p>

<a id="faq"></a>

## Questions people ask

<details>
<summary><b>Why not just write my preferences into AGENTS.md or CLAUDE.md?</b></summary>
<br/>

<!-- ablation-faq:start -->
Start there if your list is short. With about 60 notes, a plain file tied with Khudi in our test. Files get worse as they grow, because old rules sit beside the ones that replaced them. With 300 rules the file got 95% and Khudi got 100%. Past the 32 KiB that Codex reads by default it got 48%, against 51% for no memory at all and 100% for Khudi. You can raise that limit, though the old and new rules will still be arguing with each other. [See the full benchmark](benchmarks/README.md#agents-md-and-case-law-ablation).
<!-- ablation-faq:end -->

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
<summary><b>Can my AI use the same rule in several Git repositories?</b></summary>
<br/>

Yes. If your API sends prices in cents, both your shop and mobile app need to know that `1250` means $12.50 AUD. Keep the rule in `api/.khudi/cases/` and name `shop` and `mobile` as recipients.

From the folder containing those three trusted repositories, preview both links together.

```sh
khudi project review api shop mobile
```

Read the rule and check the exact paths. Confirm if you agree. You can still link a single checkout with `khudi project link ../api` from inside `shop`. [Try the complete example](docs/repo-mode.md#record-a-case).
</details>

<details>
<summary><b>What can a repository change?</b></summary>
<br/>

A project link lets an AI look up specific decisions. It cannot change your principles, install tools or share your personal profile. The decision stays in the source repository, where anyone with Git access can read it. Review the text carefully before sharing it.

Khudi pins the files you approve. Changed decisions need fresh approval. Run `khudi project unlink` in a receiving checkout to disconnect it. [Read about file trust and privacy](docs/repo-mode.md#is-repository-case-law-safe-from-prompt-injection).
</details>

<details>
<summary><b>How do I get rid of it?</b></summary>
<br/>

Keep a copy of your brain. [Disconnect any services you no longer want](docs/07-keep-it-yours.md#leaving) before removing Khudi and its settings. You can still read your memory afterwards.
</details>

Is your question missing? [Ask it here](https://github.com/dsqstudio/khudi/issues).

## Where to go next

- [The book](https://dsqstudio.github.io/khudi/) takes you from your first two apps to your own layer.
- [Research and benchmarks](docs/09-research.md) has the results, the method and the 2026 papers we compared ourselves with.
- [Which apps we tested](docs/apps.md) says what we checked in each one, and what we haven't.
- [The example layer](https://github.com/dsqstudio/khudi-layer-example) is small enough to read over a coffee and copy for your own.
- [What changed](CHANGELOG.md) covers the latest version.
- [AGENTS.md](AGENTS.md) is for AI agents, and for people who want to work on Khudi.

Open source under [MPL-2.0](LICENSE).
