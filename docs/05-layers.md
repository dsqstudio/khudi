# 5 · Make and share a layer

You have worked out a good way to do something. Planning the week's meals. Preparing a client report. Grading lab notes. It took a month of corrections, and now your AI does it beautifully.

A friend asks: *can I have that?*

You could send them the instructions. Their AI would read them and then fail, because the instructions mention a script they do not have, which needs a program they never installed, in a folder that exists only on your computer.

A **layer** is how you send the whole thing.

## What is in one

```text
meal-plan/
├── layer.toml                  name, description, programs it needs
├── README.md                   for people
├── skills/meal-plan/SKILL.md   for the AI: why, limits, how, what to hand back
├── skills/meal-plan/evals/     real requests, to see whether the skill helps
├── tools/meal_plan.py          the part that must be exact
└── tests/test_meal_plan.py     proof that the tool works
```

The idea is borrowed with love from [Spacemacs](https://www.spacemacs.org/), a community that worked out years ago that people do not want a hundred settings. They want to type one name and have everything for that kind of work.

## What you share, and what stays yours

Three things are mixed together in any piece of work. Khudi keeps them apart.

| | For meal planning | Where it lives | Your friend gets it? |
|---|---|---|---|
| **The method** | How to plan a week, and the script that adds up the shopping | The layer | Yes |
| **Your taste** | "No mushrooms. Nothing slow on a weekday." | Your log | No |
| **Your results** | This week's plan, and every list so far | A private folder in your brain | No |

They meet only while your AI is working. So your friend types one line and gets a planner that works, with none of your dinners in it. They correct it in their own words, and within a week it is theirs: the same method, another taste. When you improve the method, they run `khudi layer update`, and nothing of theirs changes.

`khudi layer data meal-plan` shows your private folder. It is backed up with your brain, and it stays when you remove the layer.

## Make one

Ask your AI:

> **Turn how we plan meals into a layer I can share.**

Or start by hand:

```bash
khudi layer new meal-plan       # a small layer that already works
khudi layer check ./meal-plan   # what is left to do
khudi layer add ./meal-plan     # use it yourself, from this folder
khudi run meal-plan notes.md    # run its tool
```

`new` gives you a working tool with passing tests, and a `TODO` wherever a decision is yours. `check` reads it like a careful stranger: leftover TODOs, private details, paths that exist only on your computer, skills without a clear description, failing tests. Then it lists every file other people would get.

## Write for someone who was not there

The hardest part is not the code. It is remembering that the reader knows nothing: not you, not your project, not what "the usual way" means.

A good skill says four things:

1. **Why it exists**, and the mistake an AI usually makes here.
2. **What must always hold**, with real numbers.
3. **How to run it**, exactly.
4. **What a good result looks like**, with one short example.

Resist the twenty-step checklist. A capable AI with a reason will handle things you never thought of. With a checklist, it follows the words and misses the point.


## Programs, with a little help from Nix

If a tool needs another program, name it:

```toml
[requires.bins]
rg = "ripgrep"
ffmpeg = "ffmpeg"
```

Left is the command, right is its name in [nixpkgs](https://search.nixos.org/packages), the largest collection of ready-to-run software there is.

When someone runs `khudi run meal-plan` and has those programs, nothing special happens. If one is missing and they have [Nix](https://nixos.org/download), Khudi fetches it for that run only. Nothing is installed, and nothing else on their computer changes. Without Nix, Khudi tells them what to install. It never installs anything without asking.

## Does it really help?

Most shared skills come with a promise. Yours can come with proof.

Write down two or three real requests, and what is true of a good answer. Khudi gives each one to your AI several times, with your layer and without it, in an empty folder. A second AI marks every answer without being told which is which.

```bash
khudi layer eval ./meal-plan            # shows what it would ask, and spends nothing
khudi layer eval ./meal-plan --go       # runs it, on your own AI account
khudi layer eval ./meal-plan --record   # adds the scores to the README
```

The comparison is fair by design. It asks only what anyone would want from the answer. Your layer's own rules, such as "at most seven at a time", are counted apart, because the AI without your layer was never told them.

Then read the answers. They tell you more than the score. If your layer makes no difference on a case, the case is too easy, or the AI never needed you. If it makes things worse, it is better that you find out than your friend.

Each recorded result says which AI and version it was, how often it ran, and which version of the layer it tested. `khudi layer check` notices when the README no longer matches what was recorded. Older results stay in `evals/results.jsonl`, so anyone can see how the layer got better.

**Anyone can repeat it.** The requests and files are in the layer. Your friend types `khudi layer eval your-name/meal-plan --go` and sees how it does with their AI.

**And anyone can fine-tune it.** Copy a skill into `brain/skills/` and change what you like. `--mine` then compares three ways: without the layer, with it, and with yours. Your version, your own requests, and your results stay with you.

A few honest limits. Three runs show a clear difference, not a small one. The grader is an AI and can be wrong, so every mark comes with its evidence. Claude Code runs without your own rules and skills. Codex and Cursor cannot leave them out yet, and the README says so next to their results.

The requests follow the open [Agent Skills](https://agentskills.io/skill-creation/evaluating-skills) layout, so they are not tied to Khudi.

## Share it

Khudi can spot a password, a phone number, or the name of someone in your contacts. It cannot spot every story. Read the files once before you make them public.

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

## Use other people's, safely

```bash
khudi layer find cooking
khudi layer update
```

A layer steers your AI and runs programs on your computer, so **read it first**, or ask your AI to. Khudi helps:

- **Nothing of yours is replaced.** A layer's skills sit beside Khudi's and yours, under their author's names. If two layers use the same name, the second is refused until you say `--override`, and an update that starts doing it is undone.
- **Your own version always wins.** Save it in `brain/skills/<name>/`.
- **It stays in its folder.** A layer with links that lead elsewhere, or files that pretend to be your memory, is refused.
- **Its pages are fenced off.** A layer can add a page to `khudi ui`. That page can read its own files (by relative address), and not your memory, your contacts, or another layer.
- **Nothing is thrown away.** Remove a layer, and its files move to `~/.khudi/backups/layers/`, in case you had changed something.
- **Exact versions.** `khudi.lock` records the commit you have. Nothing changes until you update.
- **Two people can use one name.** The second `meal-plan` becomes `their-name-meal-plan`.

## The one file that is your setup

```toml
# ~/.khudi/khudi.toml
[khudi]
active_profile = "default"
layers = ["writing", "research", "your-friend/meal-plan", "~/layers/garden"]
```

Edit it by hand or with `khudi layer add`. Either way, `khudi sync` makes every AI app match it. Add a comment, and it stays. Put it in your dotfiles. On a new computer, this file, `khudi.lock`, and your brain are all it takes.

Next: [keeping it safe](06-keep-it-yours.md).
