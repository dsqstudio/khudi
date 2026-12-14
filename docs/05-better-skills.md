# 5 · Find out if a skill helps, and make it better

You found a skill that promises to make your AI brilliant at something. Or you wrote one, and it *feels* better. Is it?

Most people never find out. Some skills help. Some do nothing. And some make your AI worse, because a clever model was doing fine until it was handed twenty rules.

There is a simple way to know. **Ask the same thing with the skill and without it, a few times, and compare the answers.** People who build AI call this an *eval*. You do not need the word, and you do not need to know how. Tell your AI:

> **Test whether my meeting-notes skill really helps, and make it better.**

Use the name of any skill you have. It does not need to come from Khudi.

## What happens

<p align="center">
  <img src="assets/diagrams/skill-loop.svg" alt="You notice something wrong, it becomes a test, your AI changes one thing, Khudi compares old and new, and you keep the better one" style="max-width: 100%; border-radius: 8px;" />
</p>

1. **It writes two or three real requests.** The best one is the one that just went wrong.
2. **It shows you what the test will use.** Testing uses your own AI account, so nothing runs before you say yes.
3. **Khudi asks your AI each request three times with the skill and three times without**, each in a fresh, empty folder. Another AI then marks the answers, and is not told which is which.
4. **You get a plain answer:** *clearly better*, *clearly worse*, or *no clear difference*.
5. **Your AI reads what failed, changes one thing, and tests again.** You keep the version that is truly better.

The words are careful. "Clearly" means that luck alone would give a difference this large at most 1 time in 20. AI answers vary from one try to the next, so 76 out of 78 against 78 out of 78 is *not* a win, and Khudi says so.

## A true story

Khudi has an [example layer](https://github.com/dsqstudio/khudi-layer-example) that does a weekly review of your notes. Its author was proud of it. The first fair test showed that it made the AI **worse**.

Reading the answers showed why. The skill told the AI to ask which folder to look in, when the notes were right there. And it said "forgotten" without explaining what that meant. Two sentences later, the fault was gone. Nobody would have found it by looking at the skill, because the skill looked fine.

## How Khudi keeps getting better at this

You do not have to remember to do any of it.

- **You correct your AI** while it uses a skill. Your words go in the log, as always, and they beat the skill from then on.
- **You correct the same thing again.** [Dreaming](03-dreaming.md) notices that the memory arrived, and a skill got in its way. It leaves a note.
- **Your AI asks you,** at a calm moment: *"You corrected this twice. Shall I change the skill, and test it against the old one?"*
- **You say yes.** Your real request becomes a private test. From then on, every change to that skill has to pass it.

So the skill slowly learns what you meant, and each step is checked. Your version is saved in `brain/skills/<name>/`. It wins over the original in every app, and an update never touches it.

## Do it yourself

```bash
khudi test meeting-notes                 # shows what it would ask, and spends nothing
khudi test meeting-notes --go            # runs it, on your own AI account
khudi test meeting-notes --go --model haiku     # the same, with a smaller and cheaper AI
```

`meeting-notes` can be a skill, a layer, or a folder. If you have your own version of someone else's skill, Khudi compares all three: without it, with the original, and with yours. Every answer is saved in `~/.khudi/evals/`, on your computer only. Read a few. They teach you more than the score.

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

## What a test cannot tell you

- **It only knows the requests you gave it.** You improve a skill while looking at the same few, so finish with one new request it has never seen.
- **Small differences stay hidden.** "No clear difference" can mean the skill does nothing, or that it helps a little. More requests, and harder ones, tell you more.
- **The grader is an AI too, and can be wrong.** Every mark comes with its reason, so you can look.
- **It judges what can be checked.** Whether a letter sounds like you is still for you to say.
- **Claude Code gives the cleanest test:** your own rules and skills are kept out of it. Codex and Cursor work too, but also load yours, and the result says so.

## Is it safe?

With Claude Code, a test runs in its own temporary folder. It cannot read your home folder, your memory, or your contacts. Claude Code does tell the AI your email address, the same on both sides. The skill's programs cannot write anywhere else or go online, and a skill that tries to change the app's settings is refused. Codex and Cursor have no way to close off your files as tightly, so with those, only test skills you trust. Whatever the app, read a stranger's skill before you run it.

Next: [pack it up and share it](06-layers.md).
