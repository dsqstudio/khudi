# 1 · Start

If you have two AI apps, pick the one you like best. In a moment we will open the other one. [See what we tested in each app](apps.md).

## What you need

- An AI app that can read files and run commands on your computer, such as Claude Code, Cursor, Codex, or Antigravity. An ordinary chat website can't reach your files, so it won't work there.
- Python 3.9 or newer, which most Macs and Linux computers already have. On Windows, you can use WSL.

## Install

**Let your AI do it.** Paste this in:

> **Look at https://github.com/dsqstudio/khudi, tell me how it would work for me, and if it is a good fit, set it up with me.**

**Or do it yourself:**

```bash
uv tool install khudi    # or: pip install khudi
khudi init
```

`khudi init` creates your memory, finds your AI apps, and connects them. It also asks whether you want any optional layers. You can press Enter to start with memory only, and add the rest whenever you feel like it.

In supported apps it registers Khudi’s own memory server and the tool profile you have approved on this computer. If you brought a private `mcp.toml` from elsewhere, run `khudi mcp profiles` and review the one you want with `khudi mcp use NAME`. For skills alone, run `khudi init --no-hooks`. Add just the connections later with `khudi mcp sync`. [Connect your tools](connections.md) shows how.

If you use Codex, open `/hooks` to review new or changed Khudi hooks. Once trusted, they can bring up relevant cases before the AI answers. If you manage those files elsewhere, Khudi leaves them alone and Codex can still use its memory tools.

<details>
<summary>Other ways to install</summary>

- **Claude Code plugin:** `/plugin install khudi --marketplace dsqstudio/khudi`. Optional layers are separate plugins, such as `khudi-writing`. Run `khudi init` as well if you use more than one AI app.
- **Claude Desktop, or any app that speaks MCP but cannot run commands:** install Khudi first and add this to its MCP settings. If the app cannot find `khudi`, use the full path to the installed program.

  ```json
  { "mcpServers": { "khudi": { "command": "khudi", "args": ["mcp"] } } }
  ```

- **From source:** `git clone https://github.com/dsqstudio/khudi && cd khudi && ./khudi init`
- **No questions asked:** `khudi init --with writing,research`, or `--all` for every layer in the box.

</details>

## Try the other app

Choose a skill you have a use for. If you write, for instance, run `khudi layer add writing`. Ask your first assistant to turn a few notes into a letter. Now open a fresh chat in the second app and ask “Which writing skills do I have?” You should find the same skill there. You can [check what each app actually sees](apps.md).

If you also want the same library or calendar in both, [choose a tool profile](connections.md). You can do that now or leave it until you need it.

## Say hello

Ask **“Khudi help”** in a new chat for a short guide to your skills, with requests you can copy. In Codex, you can also select `$khudi`. Try “Remember I prefer short replies” or “What have I told you about deadlines?” The terminal guide is `khudi help`. For command options use `khudi --help`.

When you're ready to personalise it, say:

> **Set up Khudi with me.**

It asks three questions: how you like answers to sound, what AI tools keep getting wrong for you, and what they should never do without asking. Answer the way you would tell a friend, because Khudi keeps your exact words and they are what it learns from.

Then it offers a few more things, and "no thanks" is a perfectly good answer to each of them:

- **Layers** that fit what you told it. They are described in [Batteries included](04-batteries.md).
- **Starting principles.** There are eight that other people have found useful, such as *answer first* and *verify before speaking*, and you can take any that you agree with. Your memory starts empty on purpose, since these belong to somebody else until you say otherwise. You can read them with `khudi starters`.
- **Learning from past chats.** If you say yes, it looks through old conversations on this computer for things you have corrected before, and shows you what it found before it keeps anything.
- **Moving in.** If you already have rules or skills in other apps, it can bring them together.

## Your first real correction

Now carry on working as you normally would. Sooner or later your AI will get something wrong, and when it does, tell it so in your own way:

> "this reads like a press release"

Your AI fixes it and quietly remembers what you said. Tomorrow, in another app, or with another model, it can start from there.

When a correction is a sharp one, it also looks back over the whole task to work out where it went wrong, because the sentence you noticed is often only the place where the mistake surfaced.

These are useful things to say along the way:

| When | Say |
| :--- | :--- |
| It missed something that matters | *"Remember this."* |
| You want it only here | *"Just for this project."* |
| You changed your mind | *"I don't feel that way any more. Now I prefer..."* |
| You are curious | *"What do you know about how I like things done?"* |
| It leaned on an old rule too hard | *"Not this time."* |

## Have a look

```bash
khudi help     # your layers and how to call each skill
khudi ui       # your memory, in your browser
khudi doctor   # is everything connected?
```

`khudi ui` shows your words on one side and the AI's reading on the other. If it has misread you, tell your AI. Being misread and then corrected is how it gets to know you.

Next: [what happens to the things you say](02-how-it-remembers.md).
