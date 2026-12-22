# 5 · Find out if a skill helps, and make it better

Skills are easy to collect and hard to judge. One of them promises to make your AI brilliant at something, you install it, and the next few answers look good. Would they have looked just as good without it? Today's models are capable enough that many skills change very little, and a few get in the way, because a clever model was doing fine until somebody handed it twenty rules.

Khudi includes a test framework for skills and whole layers. You give it a request you care about and a way to recognise a good answer. It tries the request with and without the skill. People who build AI call that an evaluation, or *eval*.

Suppose you take the minutes at a weekly meeting. Early on, Sam offers to book the hall. An hour later the committee decides to meet online. Last week your assistant sent you home with a beautifully formatted list of jobs, one of which was to chase Sam about the hall.

You can start with that very mistake. Ask your agent to help.

> Please make a test for my meeting notes skill. Use an invented meeting where somebody volunteers for a job and the committee later cancels it. Check that the final list leaves that job out and still includes the jobs people have to do. Show me the test before you run it.

Any skill you have will do, whether or not it came from Khudi.

## What happens

<p align="center">
  <img src="assets/diagrams/skill-loop.svg" alt="You notice something wrong, it becomes a test, your AI changes one thing, Khudi compares old and new, and you keep the better one" style="max-width: 100%; border-radius: 8px;" />
</p>

Your AI starts by writing two or three realistic requests. If something went wrong recently, that makes the best one. It then shows you how many answers the test will need, since they come out of your own AI allowance, and waits for you to agree.

Khudi asks each request three times with the skill and three times without it, every time in a fresh folder. A second AI marks the answers without being told which is which, and the result comes back in plain words: *clearly better*, *clearly worse*, or *no clear difference*.

Then your AI reads the answers that went wrong, checks the skill's improvement history (`evals/sim.json`) so it knows why earlier rules were added and what already failed, changes one thing in the skill, declares which requests it expects to fix, and tests it again. You keep whichever version did better — and even a reverted or rejected attempt stays in the history so no later session or newer model wastes your allowance retrying the same dead end.

AI answers vary from one try to the next, so a small lead often means nothing. Khudi only says "clearly" when luck alone would produce a difference that large at most 1 time in 20. A score of 78 out of 78 against 76 out of 78 looks like a win, and gets called no clear difference.

## Try a layer somebody else made

[Unicode Typecraft](https://github.com/admiralakber/khudi-layers) makes charts, headings and other small pieces of typography out of plain text. One of its tests asks for a chart of 80 readings. There are 52 in one group and 27 in the other. What should the assistant do about the missing reading?

Read the layer first. If you would like to try it, ask your agent to install `admiralakber/khudi-layers` with Khudi and preview the test called `incomplete`. These two commands do the same thing.

```sh
khudi layer add admiralakber/khudi-layers
khudi test typecraft --case incomplete
```

You should see the request and the number of answers the test would need. The preview uses none of your AI allowance. If you want to run it, add `--go` to the second command. A good answer notices the missing reading and asks where it belongs before drawing a chart of the whole set.

Suppose the skill helps in Codex. Would it still help in Claude Code? If you use both, try the same case with `--app codex` and then `--app claude`. Read the answers in each pair. A model that spots the missing reading on its own may have very little to gain from that part of the skill.

## What we learnt from our own layer

Khudi has an [example layer](https://github.com/dsqstudio/khudi-layer-example) that helps with a weekly review of your notes. It looked sensible to the people who wrote it, and the first fair test showed that it was making the AI worse.

The answers explained why. The skill told the AI to ask which folder to look in, although the notes were right there, and it used the word "forgotten" without saying what counted as forgotten. Both were quick to fix once somebody had seen them, and neither was easy to spot by reading the skill.

## How this joins up with your memory

When you correct your AI, your words go into your log and take priority over any skill from then on. That is usually the end of it.

Sometimes you find yourself making the same correction again. [Dreaming](03-dreaming.md) looks for those, and when it seems that a skill got in the way, it leaves a note. If you ask your AI to test a fix, the request that went wrong becomes a private test, and you can use it again the next time you change that skill.

Your version is saved in `brain/skills/<name>/`. It replaces the original in all your apps, and updates leave it alone.

## Do it yourself

```bash
khudi test meeting-notes                 # shows what it would ask, and spends nothing
khudi test meeting-notes --history       # shows past problems, rationales, predictions and outcomes
khudi test meeting-notes --split evolve --go --problem "P1" --what "Check cancelled jobs" --predict who-does-what
khudi test meeting-notes --split held_out --go   # checks unseen requests that never guided edits
khudi test meeting-notes --go --model <name>     # the same, with a smaller and cheaper model
khudi test meeting-notes --go --matrix claude:haiku,codex   # pool failures across two models
```

`meeting-notes` can be a skill, a layer, or a folder. If you have your own version of someone else's skill, Khudi compares all three: without it, with the original, and with yours. Every answer is saved in `~/.khudi/evals/`, on your computer only, and reading a few of them will teach you more than the score does. When you test the same version in a different app or model, Khudi also prints a cross-model check against your earlier run so a drop across models shows up straight away.

For the meeting example, put a short invented transcript in `evals/files/notes.md`. Have Maya agree to send the agenda and Jordan agree to organise the video call. Include Sam's offer and the later decision to cancel the booking. Your test can then ask a perfectly ordinary question.

```json
{
  "skill_name": "meeting-notes",
  "evals": [
    {
      "id": 1,
      "name": "who-does-what",
      "prompt": "Who has to do what after this meeting? See notes.md.",
      "expected_output": "Maya will send the agenda and Jordan will organise the video call. Sam no longer needs to book the hall.",
      "files": ["evals/files/notes.md"],
      "assertions": [
        "It says that Maya will send the agenda and Jordan will organise the video call.",
        "It does not give Sam a task."
      ]
    }
  ]
}
```

Save it as `evals/evals.json` beside the skill's `SKILL.md`. To test a skill you did not write, use `brain/skills/<name>/evals/evals.json`, and your requests stay yours. Add `"split": "held_out"` to requests you want to keep strictly outside the editing loop, and run `--split evolve` while revising. Good assertions are things anyone could check by reading the answer, and things anyone would want. If only your skill asks for it, such as "at most seven at a time", put it under `"rules"`. Those are counted apart, because nobody told the AI without the skill.

## Remembering why a skill changed

A skill file shows the final rules, not why each one was written. When you switch to a new model or a new set of requests, an AI reading only `SKILL.md` can accidentally delete a safeguard that stopped a real failure, or repeat an edit that already failed.

Khudi keeps that history in `evals/sim.json` beside your test requests — a **Self-Improvement Memory** adapted from [Yu and others (2026)](https://arxiv.org/abs/2611.18856) and [Li and Hu (2026)](https://arxiv.org/abs/2606.08671). Each entry groups attempts under a recurring root cause (`P1`, `P2`, …) and records what changed, why, which model and app ran the test, which requests were predicted to be fixed before evaluation, which actually passed or missed, and whether the edit was accepted, rejected, or reverted. It never affects the layer's fingerprint and is never visible to the AI being tested.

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
