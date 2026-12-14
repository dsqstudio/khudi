# 5 · Find out if a skill helps, and make it better

Skills are easy to collect and hard to judge. One of them promises to make your AI brilliant at something, you install it, and the next few answers look good. Would they have looked just as good without it? Today's models are capable enough that many skills change very little, and a few get in the way, because a clever model was doing fine until somebody handed it twenty rules.

You can find out by asking for the same thing with the skill and without it, a few times each, and comparing what comes back. People who build AI call this an *eval*. You can leave the details to your AI:

> **Test whether my meeting-notes skill really helps, and make it better.**

Any skill you have will do, whether or not it came from Khudi.

## What happens

<p align="center">
  <img src="assets/diagrams/skill-loop.svg" alt="You notice something wrong, it becomes a test, your AI changes one thing, Khudi compares old and new, and you keep the better one" style="max-width: 100%; border-radius: 8px;" />
</p>

Your AI starts by writing two or three realistic requests. If something went wrong recently, that makes the best one. It then shows you how many answers the test will need, since they come out of your own AI allowance, and waits for you to agree.

Khudi asks each request three times with the skill and three times without it, every time in a fresh folder. A second AI marks the answers without being told which is which, and the result comes back in plain words: *clearly better*, *clearly worse*, or *no clear difference*.

Then your AI reads the answers that went wrong, changes one thing in the skill, and tests it again. You keep whichever version did better.

AI answers vary from one try to the next, so a small lead often means nothing. Khudi only says "clearly" when luck alone would produce a difference that large at most 1 time in 20. A score of 78 out of 78 against 76 out of 78 looks like a win, and gets called no clear difference.

## An example

Khudi has an [example layer](https://github.com/dsqstudio/khudi-layer-example) that helps with a weekly review of your notes. It looked sensible to the people who wrote it, and the first fair test showed that it was making the AI worse.

The answers explained why. The skill told the AI to ask which folder to look in, although the notes were right there, and it used the word "forgotten" without saying what counted as forgotten. Both were quick to fix once somebody had seen them, and neither was easy to spot by reading the skill.

## How this joins up with your memory

When you correct your AI, your words go into your log and take priority over any skill from then on. That is usually the end of it.

Sometimes you find yourself making the same correction again. [Dreaming](03-dreaming.md) looks for those, and when it seems that a skill got in the way, it leaves a note. At a calm moment your AI brings it up: *"You've corrected this twice. Shall I change the skill, and test it against the old one?"* If you agree, the request that went wrong becomes a private test, and you can use it again the next time you change that skill.

Your version is saved in `brain/skills/<name>/`. It replaces the original in all your apps, and updates leave it alone.

## Do it yourself

```bash
khudi test meeting-notes                 # shows what it would ask, and spends nothing
khudi test meeting-notes --go            # runs it, on your own AI account
khudi test meeting-notes --go --model <name>    # the same, with a smaller and cheaper model
```

`meeting-notes` can be a skill, a layer, or a folder. If you have your own version of someone else's skill, Khudi compares all three: without it, with the original, and with yours. Every answer is saved in `~/.khudi/evals/`, on your computer only, and reading a few of them will teach you more than the score does.

The requests are one small file, in the skill's folder:

```json
{
  "skill_name": "meeting-notes",
  "evals": [
    {
      "id": 1,
      "name": "who-does-what",
      "prompt": "Who has to do what after this meeting? See notes.md.",
      "expected_output": "Three tasks. Sam's was cancelled near the end.",
      "files": ["evals/files/notes.md"],
      "assertions": [
        "It names Maya's and Jordan's tasks",
        "It does not give Sam a task"
      ]
    }
  ]
}
```

Save it as `evals/evals.json` beside the skill's `SKILL.md`. To test a skill you did not write, use `brain/skills/<name>/evals/evals.json`, and your requests stay yours. Good assertions are things anyone could check by reading the answer, and things anyone would want. If only your skill asks for it, such as "at most seven at a time", put it under `"rules"`. Those are counted apart, because nobody told the AI without the skill.

The file follows the open [Agent Skills](https://agentskills.io/skill-creation/evaluating-skills) layout, with a few optional extras, so it is not tied to Khudi.

## How a test can mislead you

It is easier than you might think to fool yourself with these, even when you mean well.

- **You improve the skill while looking at the same few requests**, so in the end it may only have learned those. Finish with a new request that the skill has never seen, and believe that one.
- **Changing a request starts a new test.** If you reword one because the skill did badly on it, an improvement afterwards may come from the wording.
- **Testing again and again will produce a lucky win sooner or later.** Khudi adds together every full run of the same version, but it can't know why you ran another.
- **The grader is an AI as well.** Every mark comes with its reason, so you can check the ones that surprise you.
- **The best things can't be scored.** A test can tell you that a letter has the right date and invents nothing. It can't tell you that it is kind, or that it will get a yes. For writing, design, and advice, ask your AI to show you two versions without saying which is which, and pick the one you would use. Your reasons go into its memory, and those teach it more than a score could. If a skill works for you and a test sees no difference, believe yourself.

The fairest result is one where nothing of yours is in the room, because your own rules would help the side that has no skill. Khudi keeps them out wherever it can, and says so in the result when it could not.

## Is it safe?

A test runs in a room of its own: a temporary folder, with your home folder, your memory, your contacts, and the other keys in your environment out of reach. The AI app gets its sign-in, and a skill that tries to change the app's settings is refused.

How tightly the room closes depends on your computer and on the app. Khudi builds it with [bubblewrap](https://github.com/containers/bubblewrap) on Linux, or uses the app's own sandbox where that is strong enough. If it can't close the room, it stops and tells you, and goes ahead only when you add `--open`. Do that for skills you trust. The room has no lock on the internet, because the AI has to reach its own service, so whether a skill's programs can go online is up to the app. Some apps also tell the AI who you are, such as your name or email address, because that comes with your account. Wherever you run it, read a stranger's skill first.

Any AI app that can answer one request from the command line will do, and you can [describe one that Khudi doesn't know](08-under-the-hood.md#any-ai-app) in a few lines.

Next: [pack it up and share it](06-layers.md).
