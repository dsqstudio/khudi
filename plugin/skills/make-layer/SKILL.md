---
name: make-layer
description: >-
  Use when the user wants to turn a repeated workflow, skill, or script into
  something they can reuse on every computer or share with friends: design,
  build, test, and publish a Khudi layer. To test or improve a skill they
  already have, use khudi-improve.
---
# Make a layer

A **layer** is a folder that holds a skill together with the tools it needs. A skill alone tells an AI what to do. A layer lets it actually do it, on any computer, for anyone. The idea comes from Spacemacs, where one name turns on everything for one kind of work.

```text
meal-plan/
├── layer.toml                  name, description, programs it needs
├── README.md                   for people
├── skills/meal-plan/SKILL.md   for the AI
├── skills/meal-plan/evals/     real requests, and what a good answer does
├── tools/meal_plan.py          the part that must be exact
├── tests/test_meal_plan.py     proof that the tool works
└── evals/results.jsonl         recorded proof that the skill helps
```

Khudi's own optional parts are layers too. Read one when you want an example: `khudi layer list` shows which are on.

## State of mind

You are packing a bag for a stranger. They were not in this conversation. Their AI knows nothing about you, this user, or what "the usual format" means. Everything it needs is in the bag, or it does not exist.

And respect the AI that will read it. A capable model given a long checklist follows the words and misses the point. Given the *reason*, the limits, and the shape of a good answer, it handles cases you never imagined.

## Method, taste, results

Everything in the user's work is one of three things. Sort it before you write a line.

| | Example | Where it lives | Shared? |
|---|---|---|---|
| **Method** | How to plan a week of meals, and the script that adds up the shopping | The layer | Yes |
| **Taste** | "No mushrooms", "nothing that takes an hour on a weekday" | Their log, with `khudi remember` | No |
| **Results** | This week's plan, the shopping lists so far | `khudi layer data meal-plan`, a folder in their brain | No |

The test: *would this still be true for someone with another life?* If not, it is not method. A friend who adds the layer gets the method, and their own taste and results grow around it.

## Is it a layer?

| What they have | Where it belongs |
|---|---|
| One preference ("British spelling") | `khudi remember` |
| A private skill only for them | `brain/skills/<name>/SKILL.md` |
| A change to a skill they already have | The same name in `brain/skills/`. Theirs always wins |
| Work that repeats, has its own tools, or others would want | A layer |

## Make it

**1. Understand the work first.** Ask for a real recent example, what went wrong, and what "done well" looked like. Check their memory on the topic: `khudi hydrate --task <topic> "<the work>"`.

**2. Start from something that works.** `khudi layer new meal-plan` writes a small layer with a working tool and passing tests. Each `TODO` is a question to answer. If they already have a skill, `khudi layer new meal-plan --from <skill>` puts it in a layer. Its tests stay behind, because they may hold the user's own words.

**3. Write the skill in four parts.**
- **Why this exists:** the problem, and the mistake an AI usually makes here.
- **What must always hold:** real limits with real numbers. "Never more than three options", not "be concise".
- **How to run it:** exact commands.
- **What to hand back:** the shape of a good answer, with one short example.

One skill, one job. The `description` decides whether an AI ever opens it, so write when to use it, in words the user would say.

**4. Put exact work in a tool.** Counting, parsing, dates, and file changes belong in a small script, not in an AI's head. It prints what it would do by default and changes something only with `--go`. It saves what it makes in the folder named by `$KHUDI_LAYER_DATA`, which `khudi run` sets. It exits 0 when done, 1 when it failed, and 2 for wrong arguments. Use Python's standard library where you can.

**5. Name the programs it needs** in `layer.toml`, as the command and its name in [nixpkgs](https://search.nixos.org/packages):

```toml
[requires.bins]
rg = "ripgrep"
```

Always call tools through `khudi run meal-plan ...`. It finds the layer wherever it is installed. If `rg` is missing and the computer has Nix, it fetches it just for that run and installs nothing. Without Nix it says what to install. Never write a path such as `~/.khudi/layers/...`: it breaks for everyone else.

**6. Check it like a stranger.**

```bash
khudi layer check ./meal-plan    # tests, private data, leftover TODOs, and every file others will get
khudi layer add ./meal-plan      # use it for real, from this folder
```

`check` knows what a password, an email, or one of their contacts looks like. It cannot know that "the blue house" is their mother's. Read every file it lists, and look for names, places, and stories.

Then read `SKILL.md` as if you had never met this user. Better, give it to a fresh AI session with one real request and watch where it hesitates.

## Find out whether it helps

Tests prove that the tool counts right. They say nothing about whether an AI does better work with the skill. `khudi test ./meal-plan` finds out: it gives a real AI the same requests with the layer and without it, and compares. `khudi-improve` shows how to write the requests, read the result, and make the skill better. Do this before you share, with two requests at the very least.

`khudi test ./meal-plan --record` then shows the result in the layer's README, for anyone to repeat. Only scores are written. Be honest there: "no clear difference" is a useful thing for a reader to know, and a failed or partial run cannot be recorded.

## Share it

Publishing is public and hard to take back. Show the user the file list from `khudi layer check`, and the name and email on their commits, and continue only after a clear yes.

```bash
cd meal-plan && git init && git add . && git status   # read this list with the user
git commit -m "meal-plan 0.1.0"
gh repo create meal-plan --public --source=. --push
gh repo edit --add-topic khudi-layer     # so `khudi layer find` can find it
```

**For each new version,** in this order: change `version` in `layer.toml`, `khudi test . --go --record`, `khudi layer check .`, then commit and push. A result belongs to one exact version, so test last.

Friends then run `khudi layer add <owner>/meal-plan`, and later `khudi layer update`. A private repository works for a team. To keep a layer on one computer, stop at step 6.

## Optional extras

- **`stubs/`**: blank Markdown files copied once into the user's brain, such as an empty shopping list. Headings only, never content.
- **`ui/index.html`**: a page shown in `khudi ui`. It loads its own files by relative address, and cannot read the user's memory or contacts.
- **Memory:** add a short "If Khudi is installed" part to the skill: follow the rules in `<khudi-context>`, and log corrections with `khudi remember`. The layer must still make sense without it.

## What must always hold

- No names, emails, client stories, keys, or home paths from the user's life. Examples use invented people.
- If another layer the user has already uses a skill name, Khudi refuses yours until they agree with `--override`. Pick a name of your own. Names starting with `khudi-` are reserved.
- No links (symlinks) in `skills/` or `stubs/`. Put the real file there.
- Reading someone else's layer before adding it is part of the job. Its skills steer the user's AI, and its tools run on their computer.
