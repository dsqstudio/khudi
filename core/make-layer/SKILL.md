---
name: make-layer
description: >-
  Use when the user wants to turn a repeated workflow, skill, or script into
  something they can reuse on every computer or share with friends, or to
  test whether a skill really helps: design, build, evaluate, and publish a
  Khudi layer.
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

**2. Start from something that works.** `khudi layer new meal-plan` writes a small layer with a working tool and passing tests. Each `TODO` is a question to answer.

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

Tests prove that the tool counts right. They say nothing about whether an AI does better work with the skill. An **eval** does: it gives a real AI the same request with the layer and without it, and compares.

**1. Write two or three cases** in `skills/meal-plan/evals/evals.json`. It is the layout from the [Agent Skills guide](https://agentskills.io/skill-creation/evaluating-skills), so other tools can read it too.

```json
{
  "skill_name": "meal-plan",
  "evals": [
    {
      "id": 1,
      "name": "a-full-week",
      "prompt": "Plan our dinners for next week from recipes.md.",
      "expected_output": "Seven dinners from the file, none repeated, and one shopping list.",
      "files": ["evals/files/recipes.md"],
      "assertions": ["Every dinner it names is in recipes.md", "It gives one shopping list with amounts added up"],
      "rules": ["It offers at most two other dishes"],
      "memory": ["Nothing that takes an hour on a weekday."],
      "checks": { "runs": ["meal-plan"], "unchanged": true, "max_words": 300 }
    }
  ]
}
```

| Part | What it is for |
|---|---|
| `prompt` | What a person would really type. Not a description of the skill |
| `files` | Copied into an empty folder before each run. Invented, but as messy as real life |
| `assertions` | Statements an AI grader can prove from the answer. "It says 18 tasks are open", not "it is accurate" |
| `rules` | Optional. What only your skill asks for, such as a limit or a format. Marked apart, and never counted as a win |
| `memory` | Optional. What this user has settled, to see that the skill gives way to it |
| `checks` | Optional. Exact checks with no AI: `says`, `never_says`, `max_words`, `unchanged` (the user's files), and `runs` (the layer's tool was used, and worked) |

Choose cases where an AI without the skill goes wrong, one ordinary case, and one where the right answer is to do little.

**2. Look, then run.**

```bash
khudi layer eval ./meal-plan            # shows the cases and how many answers it will ask for
khudi layer eval ./meal-plan --go       # three runs each way, on the user's own AI account
```

It costs the user's own quota, so show them the first command's output and get a yes before `--go`. Use `--runs 1` while you are still changing things, `--case a-full-week` for one case, and `--app` or `--model` for another AI.

**3. Read the answers, not only the score.** They are in the folder it prints. Then change one thing:
- **It fails with the layer too:** the skill is unclear, or the assertion is. Read what the AI did, and give the *reason* for the rule before you add another rule.
- **It passes without the layer too:** the case proves nothing. Make it harder, or ask whether the skill is needed.
- **It is worse with the layer:** believe it. The skill is in the way. Cut.
- **The result changes from run to run:** put that step in the tool.

**Be fair to the AI without the skill.** An assertion must be something any sensible person would want from that request. "It lists at most seven" is your rule, and nobody told the other AI. Put it under `rules`, or ask for it in the prompt. When the difference looks too good, read the answers without the layer first.

Never write the cases to fit the skill, or drop one because it fails. A good eval has told you something you did not want to hear.

**4. Record it.** `khudi layer eval ./meal-plan --record` adds the last full run to `evals/results.jsonl`, and shows it in the README. Only scores are written. The answers stay on this computer, because an AI may mention its user's name. Failed and partial runs cannot be recorded, and older results are kept.

### Fine-tune someone else's layer

When a user wants a shared skill to fit them, first use `khudi remember`: most differences are taste. If the method itself should change, copy the skill to `brain/skills/<name>/` and edit it there. Theirs then wins. `khudi layer eval <layer> --mine --go` compares three ways: without, with the original, and with theirs. They can add cases of their own in `brain/skills/<name>/evals/evals.json`. None of that is ever recorded in the layer. If theirs is better for everyone, offer it to the author.

## Share it

Publishing is public and hard to take back. Show the user the file list from `khudi layer check`, and the name and email on their commits, and continue only after a clear yes.

```bash
cd meal-plan && git init && git add . && git status   # read this list with the user
git commit -m "meal-plan 0.1.0"
gh repo create meal-plan --public --source=. --push
gh repo edit --add-topic khudi-layer     # so `khudi layer find` can find it
```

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
