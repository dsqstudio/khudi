# 6 · Make and share a layer

You have spent a month teaching your assistant to plan the week's dinners. By now it knows that the rice on Monday is there to make fried rice on Tuesday. It adds the quantities up before it writes the shopping list. A friend asks whether they can have a copy.

You send over the instructions. Their assistant gets as far as “run the shopping list script” and asks where to find it.

A **layer** gives the method, the programs it needs and the tests you use to check it a home together. You can start there the first time you build a skill with your agent. Here is one way to ask.

> Please build our meal planner as a Khudi layer. Give it a tool that adds up ingredients for the shopping list. Include a test for two meals that use the same rice. Keep my family's tastes in my own memory so I can give the planner to a friend.

## What is in one

```text
meal-plan/
├── layer.toml                  name, description, programs it needs
├── README.md                   for people
├── skills/meal-plan/SKILL.md   for the AI: why, limits, how, what to hand back
├── skills/meal-plan/evals/     real requests, to test whether it helps
├── tools/meal_plan.py          the part that must be exact
└── tests/test_meal_plan.py     proof that the tool works
```

The idea is borrowed with love from [Spacemacs](https://www.spacemacs.org/), a community that worked out years ago that people do not want a hundred settings. They want to type one name and have everything for that kind of work.

There are two different questions worth asking about the rice. Does the program add 200 grams and 300 grams correctly? A small software test can settle that. Did the assistant notice that Tuesday uses the rice you already cooked on Monday? For that you want to give it a week's meals and look at the shopping list it produces.

Keep both tests in the layer. Your friend can [try the same requests](05-better-skills.md) with another model. If their assistant buys the rice twice, you now have a useful example to work on together.

## What you share, and what stays yours

Any piece of work mixes three things together, and Khudi keeps them apart.

| | For meal planning | Where it lives | Your friend gets it? |
|---|---|---|---|
| **The method** | How to plan a week, and the script that adds up the shopping | The layer | Yes |
| **Your taste** | "We don’t eat mushrooms. I need to cook quickly on weekdays." | Your log | No |
| **Your results** | This week's plan, and every list so far | A private folder in your brain | No |

The three meet only while your AI is working. Your friend types one line and gets a planner that works, with none of your dinners in it. Then they correct it in their own words, and before long it is the same method with their taste. When you improve the method, they can preview the new revision with `khudi layer update --check`. They decide when to update. Their own tastes and shopping lists stay where they are.

`khudi layer data meal-plan` shows your private folder. It is backed up with your brain, and it stays when you remove the layer.

## Make one

Ask your AI:

> Please turn the meal planner we built into a Khudi layer I can share. Show me the files my friend will get and check that you have left out our private notes.

Or start by hand:

```bash
khudi layer new meal-plan       # a small layer that already works
khudi layer check ./meal-plan   # what is left to do
khudi layer add ./meal-plan     # use it yourself, from this folder
khudi run meal-plan notes.md    # run its tool
```

If you already have a skill, `khudi layer new meal-plan --from my-skill` puts it in a layer, ready for a tool.

`new` gives you a working tool with passing tests, and a `TODO` wherever a decision is yours. `check` reads it like a careful stranger: leftover TODOs, private details, paths that exist only on your computer, skills without a clear description, failing tests. Then it lists every file other people would get.

## Write for someone who was not there

The code is rarely the hardest part. It is much harder to remember that the reader knows nothing about you, your project, or what "the usual way" means.

A good skill says four things:

1. **Why it exists**, and the mistake an AI usually makes here.
2. **What must always hold**, with real numbers.
3. **How to run it**, exactly.
4. **What a good result looks like**, with one short example.

Try not to turn it into a twenty-step checklist, because a capable AI will follow the words and miss the point. Give it the reason, and it can handle things you never thought of. Don't be shy with detail, though. Your real numbers, the names you use for things, the mistakes you have seen, and one good example are what make a skill worth sharing.


## Programs, with a little help from Nix

If a tool needs another program, name it:

```toml
[requires.bins]
rg = "ripgrep"
ffmpeg = "ffmpeg"
```

Left is the command, right is its name in [nixpkgs](https://search.nixos.org/packages), the largest collection of ready-to-run software there is.

When someone runs `khudi run meal-plan` and has those programs, nothing special happens. If one is missing and they have [Nix](https://nixos.org/download), Khudi fetches it for that run only. The package need not stay on their PATH. Without Nix, Khudi tells them what to install. Review a layer before you run it. Its programs have your permissions. Nix supplies dependencies for that invocation. The Git revision in `khudi.lock` does not pin nixpkgs or confine a running program.

## What about a service?

Imagine the meal planner can look up the contents of a food in a library. One friend already uses the library. Another works offline. A third has a subscription through a university. All three can use your layer.

Write the same advice you would give a friend. “If you have access to the library, start there. Otherwise try the public catalogue.” Name the service in the skill, explain when it helps and give a useful fallback.

The bundled Research layer does this with Consensus. It can invite the reader to set up a connection, then carry on with other sources. Khudi rejects an `[mcp]` section in a layer manifest. Leave addresses, server commands, accounts and app choices out of the layer. [The reader keeps those choices in a private tool profile](connections.md).

## Show that it helps

If you have [tested your skill](05-better-skills.md), you can show people what you found.

```bash
khudi test ./meal-plan                 # what it would ask. Spends nothing
khudi test ./meal-plan --go --record   # runs it, and shows the result in the README
```

The README then says how the AI did without your layer and with it, request by request, and how it was tested: which AI, which version of the layer, on what day. Anyone can run the same requests with their own AI, because the requests are in the layer. `khudi layer check` notices if the numbers in the README were changed by hand, or if the layer has changed since the test.

If you run the same version more than once, Khudi adds the runs together, so that nobody publishes a lucky one by accident. "No clear difference" is worth publishing as well: it tells a reader that their AI may already do this well, and it makes your next result easier to believe.

For every new version, in this order: change `version` in `layer.toml`, test and record, `khudi layer check`, then push.

## Share it

Khudi can spot a password, a phone number, or the name of someone in your contacts. It cannot spot every story. Read the files once before you make them public.

`khudi layer check` runs the layer’s Python tests without keyboard input and fails the check if they take longer than 60 seconds. To inspect a layer without running its tests, add `--no-tests`.

```bash
khudi layer check ./meal-plan    # read the list of files at the end
cd meal-plan && git init && git add . && git commit -m "meal-plan 0.1.0"
gh repo create meal-plan --public --source=. --push
gh repo edit --add-topic khudi-layer
```

Your friend types one line:

```bash
khudi layer add your-name/meal-plan
```

The `khudi-layer` topic is how people find it with `khudi layer find`. A private repository works just as well for a family or a team.

## Put several layers in one repository

Give each layer a folder under `layers/` with its own `layer.toml`. Use short folder names such as `charts` or `reports`. To see the choices and turn on one, run

```bash
khudi layer add your-name/notebook --list
khudi layer add your-name/notebook --layer reports
khudi layer list
```

A layer can include other layers. Here is the whole of `layers/reports/layer.toml` for a recipe with no skills of its own.

```toml
[layer]
name = "reports"
version = "1.0.0"
description = "Research, write and illustrate a report."
includes = ["research", "writing", ":charts"]
```

A bare name means a bundled layer. A leading colon means a sibling in this collection. Use `khudi layer add ./notebook --layer reports` to try it locally. Includes can nest. Khudi refuses cycles and never follows a manifest to another repository. Add independent sources yourself. A recipe makes skills available. It does not call them or change your preferences.

Your setup records your choices, for example `your-name/notebook:reports`. The lock records the included layers and one commit for the entire source. Removing Reports keeps Writing if you also chose Writing independently. If another layer still needs Reports, the list says why. Removing the last member puts the checkout in your backups. Your private files remain available through `khudi layer data` after reinstalling from the same source.

An update checks all active members before switching the checkout. If the includes change, review the source, remove the selected layers from that collection and add your choices again. For local development, rerun the add command after changing includes. Existing single-layer repositories and `owner/repo@skill` keep their usual meaning.

## Use other people's, safely

```bash
khudi layer find cooking
khudi layer update --check     # preview your installed Git layers
khudi layer update             # ask before updating
```

You are not limited to layers made for Khudi. Any collection of [Agent Skills](https://agentskills.io) works, including repositories made for [`npx skills add`](https://github.com/vercel-labs/skills):

```bash
khudi layer add ai-openshell/openshell --list     # what is in it. Adds nothing
khudi layer add ai-openshell/openshell            # all of it
khudi layer add anthropics/skills@pdf,docx        # only these two
khudi layer add https://github.com/anthropics/skills/tree/main/skills/pdf    # a link from your browser
```

In general, what comes after `add` can be any of these:

| You type | You get |
|---|---|
| `<name>` | One of the layers in the box |
| `<owner>/<repo>` | Everything in a GitHub repository |
| `<owner>/<repo>@<skill>,<skill>` | Only the skills you name. `--skill <skill>` means the same |
| `<owner>/<repo>/skills/<skill>` | That one skill, by its folder |
| `https://…`, `git@…`, `ssh://…` | A repository anywhere else, or a link to a skill on GitHub |
| `./folder` or `~/folder` | A folder on your computer, used where it is |

You can also paste a whole `npx skills add …` line after it. Khudi checks what you typed before it fetches anything, and then checks what arrived before it turns anything on: the skills you named must be in there, no link may lead out of the folder, nothing may pose as Khudi's own skill or as your memory, and no skill may take the name of one you already have. If any of that is wrong, nothing is added, and it tells you why. It does not judge whether a skill is *good* or honest. That part is yours, and `khudi test` helps with it.

| | `npx skills` | Khudi |
|---|:---:|:---:|
| Installs any Git repository of skills | ✓ | ✓ |
| Into one project only, and from websites and npm packages | ✓ | |
| Reaches dozens of AI apps | ✓ | The main ones |
| What you settled beats what the author assumed | | ✓ |
| Keeps your own version beside the original, uses yours, and can compare the two | | ✓ |
| Fetches the software a skill's programs need | | ✓ |
| Tests a skill, with and without it, on your own AI | | ✓ |
| What a skill makes for you stays private, in your backup | | ✓ |

The two get along: `khudi test` also works on skills that `npx skills` installed.

Your choice is one line in `khudi.toml`, and you can change it there. If a skill brings programs in its own `scripts/` folder, `khudi run` can start them. And the other way round, `npx skills add your-name/meal-plan` installs the skills from your layer. It copies only the skill folder, so programs that people should get that way belong in `skills/<name>/scripts/`, not in `tools/`.

A layer can steer your AI and run programs on your computer. **Read it first.** Review included layers too. Use `khudi layer check PATH --no-tests` when inspecting an unfamiliar checkout. The ordinary check runs tests supplied by the author. Here is what Khudi can check for you.

- **Nothing of yours is replaced.** A layer's skills sit beside Khudi's and yours, under their author's names. If two community layers install the same skill folder, the second needs your `--override`. Updates check the whole selection before switching commits, including layers from the same repository.
- **Your own version always wins.** Save it in `brain/skills/<name>/`.
- **Khudi checks the files before it copies them.** A layer with links that lead elsewhere, or files that pretend to be your memory, is refused.
- **Its pages are fenced off.** A layer can add a page to `khudi ui`. That page can read its own files (by relative address), and not your memory, your contacts, or another layer.
- **Nothing is thrown away.** Remove a layer, and its files move to `~/.khudi/backups/layers/`, in case you had changed something.
- **Git revisions.** `khudi.lock` records the commit installed from Git. Review changes to instructions, tests and tools before you update. A local folder follows your edits immediately.
- **Two people can use one name.** The second `meal-plan` becomes `their-name-meal-plan`.

## The list you take with you

```toml
# ~/.khudi/khudi.toml
[khudi]
active_profile = "default"
layers = ["writing", "research", "your-friend/meal-plan", "~/layers/garden"]
```

Edit the list by hand or with `khudi layer add`. Run `khudi sync` to apply it to the apps here. Add a comment, and it stays.

Look at those four layers. Writing and Research came with Khudi. Your friend's meal planner lives in Git, so take `khudi.lock` to get the same revision on a fresh machine. The garden is a folder you made yourself. Unless you bring `~/layers/garden` too, nobody on the new computer will know when to plant the peas.

You can give a friend the garden layer. Keep your [private settings and memory](07-keep-it-yours.md) to yourself.

Next: [keeping it safe](07-keep-it-yours.md).
