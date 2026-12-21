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

Open the same project folder in two connected apps. If you only have one app, a fresh chat in that app will do. We will use the workshop from the introduction. You can make up a different example if you prefer.

Tell the first assistant what to remember.

> Please remember this decision for this project. If a guest opens an expired invitation, they should be able to request a new one on the same page.

Give it a moment to save the decision. In a fresh chat in the second app, ask a question that leaves the answer out.

> Please look in Khudi. What did we decide should happen when a guest opens an expired invitation?

You should recognise your own words. Ask the assistant to show you the saved entry. If it cannot find one, check that both apps have the same project open, run `khudi doctor` and [check what each app can read](apps.md).

Now try a different question.

> Can a guest actually get a replacement link today? Please check the code and tell me what you found.

For that question you need a real project and permission to read the files. Khudi has given the second assistant the decision you asked it to keep. It hasn't given it the other conversation or access to a single extra file.

You can try the same exercise with a skill. Run `khudi layer add writing`, open a fresh chat in each app and ask them both to draft the invitation from the same facts. They can follow the same method and still write quite different letters. If you want both to see your calendar too, [choose a tool profile](connections.md).

## Say hello

Ask **“Khudi help”** in a new chat for a short guide to your skills, with requests you can copy. In Codex, you can also select `$khudi`. Try “Remember I prefer short replies” or “What have I told you about deadlines?” The terminal guide is `khudi help`. For command options use `khudi --help`.

When you're ready to personalise it, say:

> **Set up Khudi with me.**

It asks how you like answers to sound, what AI tools keep getting wrong for you and what they should never do without asking. Answer the way you would tell a friend, because Khudi keeps your exact words and they are what it learns from.

Then it offers a few more things, and "no thanks" is a perfectly good answer to each of them:

- **Layers** that fit what you told it. They are described in [Batteries included](04-batteries.md).
- **Starting principles.** There are eight that other people have found useful, such as *answer first* and *verify before speaking*, and you can take any that you agree with. Your memory starts empty on purpose, since these belong to somebody else until you say otherwise. You can read them with `khudi starters`.
- **Learning from past chats.** If you say yes, it looks through old conversations on this computer for things you have corrected before, and shows you what it found before it keeps anything.
- **Moving in.** If you already have rules or skills in other apps, it can bring them together.

## Your first real correction

Now carry on working as you normally would. Sooner or later your AI will get something wrong, and when it does, tell it so in your own way:

> This reads like a press release. I know most of these people. Please write to them the way I would.

Your AI fixes it and quietly remembers what you said. Tomorrow, in another app, or with another model, it can start from there.

When a correction is a sharp one, it also looks back over the whole task to work out where it went wrong, because the sentence you noticed is often only the place where the mistake surfaced.

You can be quite specific about what carries over.

| When | What you might say |
| --- | --- |
| A rule belongs to one project. | “For this workshop, please use the name on the guest list when you write to someone.” |
| You want to make an exception. | “This one is going to the newspaper. Please give it a headline, just this once.” |
| You have changed your mind. | “We used to send a reminder the night before. From now on, send the draft to me two days ahead.” |
| You want to check the record. | “What have I told you about reminders? Please show me my original words.” |

## Have a look

```bash
khudi help     # your layers and how to call each skill
khudi ui       # your memory, in your browser
khudi doctor   # is everything connected?
```

`khudi ui` shows your words on one side and the AI's reading on the other. If it has misread you, tell your AI. Being misread and then corrected is how it gets to know you.

Next: [what happens to the things you say](02-how-it-remembers.md).
