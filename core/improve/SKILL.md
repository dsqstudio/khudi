---
name: improve
description: >-
  Use when the user asks whether a skill really helps, says "test my skill",
  or wants a skill changed or made better:
  find what goes wrong, test the skill with a real AI, change one thing, and
  keep the version that is truly better.
---
# Improve a skill, and know that it is better

Most skills are written once and believed for ever. Some help. Some do nothing. Some make an AI *worse*, and nobody notices, because nobody compared.

You can compare. Give an AI the same request with the skill and without it, several times, and look at the answers. People call this an *eval*. Most users have never heard of it and do not need to. Say "let's test whether it helps", and do the work for them: you write the requests, run the test, and read the answers. They decide.

## First: can this be tested at all?

A test sees only what it can check. That is fine for sums, dates, formats, and steps that must not be missed. It is blind to voice, warmth, persuasion, humour, and judgement. "When a measure becomes a target, it ceases to be a good measure": tune a letter until it passes every check, and you get a letter that passes checks.

| The skill is about | How to find out whether it is good |
|---|---|
| **Exact work:** counting, formats, facts, steps | The test below |
| **Craft:** writing, negotiation, design, advice | **The user's own eye.** Use the test only as a smoke alarm: nothing invented, nothing private, no step missed |
| **Results in the world:** replies, bookings, a "yes" | What really happened. Ask the user, and log it |

**For craft, let the user judge blind.** Take one real request. Get an answer from each version, remove anything that gives away which is which, and show them as A and B. Ask: "Which one would you send? What makes it better?" Do this for three or more requests before you believe it. Their reasons matter more than the count, so log them with `khudi remember`. That is how their taste gets into the next version.

**"No clear difference" never means "this can go".** It means that the test did not see one. The user's experience of what works is evidence too, and better evidence than a small test.

## Then: is it the skill?

| What happened | What to do |
|---|---|
| The user has a preference the skill could not know | `khudi remember`. Memory already beats every skill. Stop here |
| The preference was remembered, and the AI still got it wrong while using a skill | The skill is in the way. Go on |
| The skill gives wrong numbers, misses steps, or asks needless questions | Go on |
| The user wonders whether a skill is worth having | Go on, and be ready to hear "no" |

## The loop

**1. Find the skill.** `khudi test <skill>` takes a name or a folder. It finds skills in layers, in `brain/skills/`, and in an AI app's own skills folder. Without `--go` it only looks, and spends nothing.

**2. Write two or three requests** in `evals/evals.json`, inside the skill's folder. For a skill that came from Khudi or from someone else, use `brain/skills/<name>/evals/evals.json`. Start with the real request that went wrong, then one ordinary request.

```json
{
  "skill_name": "meal-plan",
  "evals": [
    {
      "id": 1,
      "name": "a-full-week",
      "prompt": "Plan our dinners for next week from recipes.md.",
      "expected_output": "Seven dinners from the file, none repeated, and one shopping list. Pancakes serve two, so the amounts double.",
      "files": ["evals/files/recipes.md"],
      "assertions": ["Every dinner it names is in recipes.md", "It gives one shopping list with amounts added up"],
      "rules": ["It offers at most two other dishes"],
      "memory": ["Nothing that takes an hour on a weekday."],
      "checks": { "runs": ["meal-plan"], "unchanged": true }
    }
  ]
}
```

| Part | What it is for |
|---|---|
| `prompt` | What a person would really type. Not a description of the skill |
| `expected_output` | What the grader needs to know to judge: the right numbers, the trap in the file |
| `files` | Copied into an empty folder before each answer. Make them as messy as real life, with dates that will still work next year |
| `assertions` | Statements that can be proved from the answer. "It says 18 tasks are open", not "it is accurate" |
| `rules` | Optional. What only this skill asks for, such as a limit or a format. Counted apart |
| `memory` | Optional. What the user has settled, to see that the skill gives way to it |
| `checks` | Optional, and exact, with no AI: `says`, `never_says`, `unchanged` (the user's files). `runs` (the layer's tool was used, and worked) and `max_words` are counted with the rules |
| `should_trigger` | Optional. `false` for a request that sounds close but where the skill should stay closed |
| `split` | Optional. `"evolve"` (default, used while editing) or `"held_out"` (kept outside the edit loop for final verification) |

**Be fair to the AI without the skill.** An assertion must be something any sensible person would want from that request. "At most seven items" is the skill's own rule, and nobody told the other AI, so it belongs under `rules`. A test that flatters the skill is worse than none.

**3. Show the cost, and ask.** Run `khudi test <skill>` and show the user what it would ask and how many answers that takes. It uses their own AI account. Run `--go` only after a yes. `--model haiku` is cheaper. `--runs 1` is a quick look, and proves nothing.

**4. Read the answers, not only the score.** They are in the folder it prints. Read the failures on both sides.
- **No clear difference:** the request is too easy, or the AI never needed the skill. Try a harder, real one. If that changes nothing, say so: the user may not need this skill.
- **Clearly worse:** believe it, if it is the kind of thing a test can see. Find the part that gets in the way and change that part.
- **The skill was never opened:** its `description` does not say when to use it, in words a user would say. Fix that first. Nothing else matters until you do.
- **The skill was opened and still fails:** the AI did not understand. Give the *reason* for the rule before you add another rule.
- **Right on one run, wrong on the next:** counting, dates, and sums belong in a small program, not in an AI's head. That is when a skill should grow into a layer (`khudi-make-layer`).
- **A mark looks wrong:** it may be. The grader is an AI, and its reason is in `grading.json`. Fix the statement, and tell the user.

**5. Read the history, then change one thing.** Before editing, run `khudi test <skill> --history` to read the whole `evals/sim.json` ledger (never skip or truncate it). Check *why* earlier rules were added, which model or request motivated them, and which ideas already failed or were reverted. Never edit an installed skill, because an update would undo it. For a skill that came from Khudi or from someone else, copy its folder to `brain/skills/<name>/` and edit the copy. It wins from then on, and `khudi sync` puts it in every AI app. Keep the old text until the new one has proved itself.

**Do not take detail out to make it tidy.** The reader has no context, so the thresholds, the names, the failure modes, and the examples *are* the skill. Before you remove anything, say what it was for, show the user the list, and wait for a yes. Compare the two versions line by line at the end, and not by length.

**6. Predict, test again, and record the attempt.** Cite an existing problem ID (such as `P1`) or name a new root cause, and declare *before* running which requests your edit should fix:

```bash
khudi test <skill> --split evolve --go \
  --problem "P1" \
  --what "Say how many people each recipe serves" \
  --rationale "Prevents silent doubling on two-person dishes" \
  --predict a-full-week
```

Khudi compares the two versions: yours with the original, this run with the last, and your prediction against what actually passed or missed. Keep the change only if it is clearly better, or if it mends a fault you can point to and nothing was lost. If you reject or revert an edit, record that too (`--outcome reverted` or `--outcome rejected`) so a later session or a different model never wastes quota retrying the same dead end. For shared layers that must work across models, test with `--matrix claude:haiku,codex` to pool failure patterns before editing. Two or three rounds are usually enough.

**7. Check the held-out requests.** You improved the skill while looking at the `evolve` requests, so it may only have learned those. Run the unseen `held_out` split (`khudi test <skill> --split held_out --go`), or write one new request if there is no held-out split yet, and tell the user what it says, whatever it says.

## What to hand back

Four lines: what went wrong, what you changed, the result in plain words, and what you are still unsure of.

> Your `meal-plan` skill doubled the pancakes every time, because it never said how many people a recipe serves. I added that. The same three requests went from 14 of 24 checks to 24 of 24, which is clearly better. On a new request it also got the amounts right, but I only tried that once.

## What must always hold

- **Their corrections stay private.** A request made from something the user said lives only in `brain/skills/<name>/evals/`. Never copy that folder into a layer, or send it to anyone.
- **Never spend their quota without a yes.** Not from a schedule, and not in a Dreaming session.
- **Never bend the skill to fit the test.** If a change raises the score and the user likes the result less, the user is right.
- **Never bend the test to fit the skill.** Do not drop a request because it fails, do not run the same version again until it wins, and do not call "no clear difference" a win.
- **To give an improvement back to the author,** send only the changed skill. Rewrite any request with invented people and files, show the user the exact text, and wait for a yes.
