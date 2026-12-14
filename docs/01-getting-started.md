# 1 · Start

This takes about two minutes, and most of that is you talking.

## What you need

- An AI app that can read files and run commands on your computer, such as Claude Code, Cursor, Codex, or Antigravity. Chat websites cannot do this.
- Python 3.9 or newer. Macs and Linux computers usually have it. On Windows, use WSL.

## Install

**Let your AI do it.** Paste this in:

> **Look at https://github.com/dsqstudio/khudi, tell me how it would work for me, and if it is a good fit, set it up with me.**

**Or do it yourself:**

```bash
uv tool install khudi    # or: pip install khudi
khudi init
```

`khudi init` creates your memory, finds your AI apps, and connects them. It asks whether you want any optional layers. Press Enter for memory only: you can add the rest any time.

<details>
<summary>Other ways to install</summary>

- **Claude Code plugin:** `/plugin install khudi --marketplace dsqstudio/khudi`. Optional layers are separate plugins, such as `khudi-writing`. Run `khudi init` as well if you use more than one AI app.
- **Claude Desktop, or any app that speaks MCP but cannot run commands:** add this to its MCP settings.

  ```json
  { "mcpServers": { "khudi": { "command": "uvx", "args": ["khudi", "mcp"] } } }
  ```

- **From source:** `git clone https://github.com/dsqstudio/khudi && cd khudi && ./khudi init`
- **No questions asked:** `khudi init --with writing,research`, or `--all` for every layer in the box.

</details>

## Say hello

Open your AI app and say:

> **Set up Khudi with me.**

It asks three questions: how you like answers to sound, what AI tools keep getting wrong for you, and what they should never do without asking. Answer the way you would tell a friend. Your exact words are the point.

Then it offers a few things, and "no thanks" is fine each time:

- **Layers** that fit what you said. See [Batteries included](04-batteries.md).
- **Starting principles.** Eight that other people have found useful, such as *answer first* and *verify before speaking*. Take any you agree with. A new brain starts empty on purpose: these are somebody else's until you say otherwise. `khudi starters` shows them.
- **Learning from past chats.** If you say yes, it looks through old conversations on this computer for things you have corrected before, and shows you what it found before it keeps anything.
- **Moving in.** If you already have rules or skills in other apps, it can bring them together.

## Your first real correction

Now work as usual. Sooner or later it will get something wrong. Say so, in your own way:

> "this reads like a press release"

Your AI fixes it and, without any fuss, remembers. Tomorrow, or in another app, or with another model, it starts from there.

Some things worth saying:

| When | Say |
| :--- | :--- |
| It missed something that matters | *"Remember this."* |
| You want it only here | *"Just for this project."* |
| You changed your mind | *"I don't feel that way any more. Now I prefer..."* |
| You are curious | *"What do you know about how I like things done?"* |
| It leaned on an old rule too hard | *"Not this time."* |

## Have a look

```bash
khudi ui       # your memory, in your browser
khudi doctor   # is everything connected?
```

`khudi ui` shows your words on one side and the AI's reading on the other. If a reading is wrong, tell your AI. Being misread and then corrected is how it gets to know you.

Next: [what happens to the things you say](02-how-it-remembers.md).
