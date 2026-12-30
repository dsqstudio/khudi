# 3 · Dreaming

Dreaming is how your AI gets better at being yours. It reads your corrections together, finds what connects them, and changes how it works next time. You called a landing page "childish", an email "shouting", and a calendar view "too much". They look like three corrections about three different things, and they may well be one preference that you stated in three ways.

People make sense of their days while they sleep. We live through the day first, and work out what it meant at night. Khudi has the same rhythm. While you work, your AI can reconsider the task as soon as you correct it. Later, in a fresh session, it reads the cases together. We call that **Dreaming**.

## What happens

A fresh reader can start with `khudi dream --cases`. It shows up to twenty recent active cases across topics, with your words and the circumstances the AI recorded. It leaves out the earlier explanations and even the headings, which can give away the verdict. Some apps load guidance as soon as the session opens, so the reader may already have seen some conclusions.

The AI looks for another way to understand what happened, then checks the full log, earlier readings and later decisions. A case can stay open. If two explanations fit, the next task may tell them apart.

Then it puts things in order. A personal playbook reaches every workspace. Two distinct global cases or an explicit global rule can support a line. Project cases stay scoped. If an older playbook cites missing, retired or project-specific evidence, Khudi keeps the file intact and withholds the affected line from ordinary recall. Check `khudi dream --status` for the line numbers. Raw files still contain the original text. If two entries contradict each other, it treats them the way a court would. It never deletes history, and it never picks in silence.

<a id="when-two-rules-clash"></a>

### When two rules clash

| Ruling | When | What Khudi writes |
| :--- | :--- | :--- |
| **Overruled** | A newer decision replaced the older one | The new entry carries `supersedes: <old-id>`. The old entry flips `status: active` to `status: superseded` and stays in the log |
| **Partly overruled** | Only one clause changed | `supersedes: <old-id> (tone clause only)`. The rest of the old entry remains active |
| **Retired** | It no longer applies, and nothing replaced it | A new entry with your words, a `Call` saying it no longer applies, and `supersedes: <old-id>` |
| **Read differently** | Two agents interpreted the same call differently | Both `Read` lines are kept, and the difference is noted in `dreams.md` |
| **Distinguished** | Both rules hold, in different places | Both stay active with explicit boundaries (for example team chat versus client letters), linked via `distinguishes: <id>` |
| **Unresolved** | The evidence cannot settle it yet | Both stay standing and the clash is recorded in `dreams.md`; your AI asks only if a choice is needed for the work in front of it |

When a brand-new edge case brings two valid rules into tension, your decision becomes the next precedent in `log.md`, and the next Dreaming pass records the ruling cleanly.

Then it looks sideways, for things in different corners of your life that share a root, and it asks what has gone quiet, in case something was dropped without anybody noticing.

It reads for the person behind the instruction. *What did that moment feel like? What were they protecting? Which habit of the AI's missed it?* An AI that only collects rules can follow them, and an AI that understands why you flinched can also act well in a situation that no rule mentions.

## Learning from its own mistakes

The most useful entries are the corrections you had to make twice. Sometimes the memory never reached your AI, and Dreaming finds out why and repairs it. Sometimes a *skill* got in the way, and Dreaming makes a note so you can ask your AI to [change the skill and compare it with the old one](05-better-skills.md).

It also goes back over the whole task. The sentence you corrected is usually where the trouble surfaced, and the cause came earlier: the AI took out something it didn't understand, or let its own habits take over from yours, or answered a small remark with a very large change. So it asks what you really wanted, what it changed that you never asked for, and what would have shown it the mistake before you had to. Those lessons are kept as the AI's own reading, apart from your words.

Everything it did is written in `dreams.md`, in plain words, so that you can check.

## What changes the next time?

Suppose you kept a bright orange save button because nobody could find the quiet one. Now there is an edge to that preference for calm. On the next page your AI might take out a row of decorations and leave the one important button bright.

Dreaming revises the playbook as the evidence changes. It keeps its reasoning alongside the examples, so you can ask where it got an idea. Before any possible Core Principle reaches `dreams.md`, a separate fresh-context **Contrarian** attacks the proposal — checking whether an existing principle should be widened instead, whether the cited quotes truly support it, and where it would break. Every surviving proposal carries explicit **Limits** and a **Counterexample**, and stays in `dreams.md` until you say yes. You can leave it there for as long as you like.

## When you have to say it twice

Suppose you have twice asked for the photographer’s name to stay on an exhibition label. Did the instruction reach the earlier chat? Did a skill cut the credit to make the label shorter? Did you mean only this exhibition? Your AI looks for evidence it has permission to read. A fresh lookup tells you what reaches the AI today. The earlier cause can remain unknown.

Dreaming can try a playbook line on a new label, an anonymous entry and an unrelated task before keeping it. It records what a better decision would look like in `dreams.md`. On a later pass it checks the actual work if evidence is available. Nothing needs to run in the background to watch you. Lack of feedback leaves the outcome open.

### Try a line without saving it

Replace the two example IDs with your own global cases. The command tries the requests in order against temporary copies of your personal memory. It makes no AI calls.

```sh
khudi dream --try-playbook publishing \
  --text "Keep supplied photo credits on wall labels. Anonymous entries stay anonymous." \
  --source 2026-05-01-credits --source 2026-05-02-labels \
  --check "Shorten these wall labels" --check "Format an anonymous submission" \
  --check "What paint suits a garden wall?"
```

Compare `before` and `proposed`. Each result tells you whether the proposed wording appeared and whether a cited source appeared. This checks personal text lookup. A named topic, project memory, app settings and an ongoing conversation can give different results. The real test is what happens in the next answer.

### Take back a conclusion

Ask your AI to show what influenced the answer. You can also do it yourself.

```sh
khudi dream --withdraw publishing
```

The preview lists cited bullets with their sources. A bullet includes its indented limits and examples. For a heading like `## Social Media`, use `social-media`. Older notes without sources need direct review. The preview gives their line numbers. To withdraw a bullet, copy its ID and the revision printed in the preview.

```sh
khudi dream --withdraw publishing --line ID --expected REV --confirm
```

Only the selected line goes. A changed or ambiguous preview refuses the edit. The original cases and any independent instructions still apply. A record in `dreams.md` tells the next pass what you turned down. When a proposed line reuses any of those cases or repeats the wording, Khudi’s curation tool requires another source and your explicit approval, even in a different topic. For a paraphrase with entirely different sources, your AI needs to recognise the connection. Direct file edits bypass these checks.

If your preference itself changed, say that so the old instruction can be superseded. Start a fresh chat to check the effect. An older message stays as it was.

In an MCP-only app, `khudi_curate` supports `action="playbook"` with `dry_run=true` and `checks`, or `action="withdraw"` with `topic`. To confirm a withdrawal after showing it to you, the app supplies the exact `line_id`, `expected` and `user_confirmed=true`.

## Does it settle, or does it only pile up?

A memory that only grows becomes a second inbox, so this is worth asking. The log does grow, because it is the evidence. What your AI reads at the start of a chat does not: it stays around 8 KB or less, however long you have used Khudi. When Dreaming folds an entry into a playbook or a principle, that entry gives up its place to something newer, and duplicate accounts of a single event can be merged. Two distinct events can support the same lesson.

`khudi dream --status` shows how it is going. It counts new entries month by month, lists the pairs that are about the same thing, and puts the causes of your corrections side by side — noting whether a habit appeared across several models or only on one older model (when entries record `--app` and `--model`). Fewer corrections are encouraging when the work also gets better. Silence alone tells us little. If it isn't falling, Dreaming is asked to say so, and to look at why the lessons are not arriving.

We also check this with an invented person called Robin. They correct a guest list, a recipe, and a gift, and never say that the same habit is behind all three: the AI filled a gap with a guess. A pass should notice that, retire a rule that Robin has replaced, leave two rules alone that only look like a contradiction, and change no principle without a yes. On a second evening, with nothing new to read, it should add nothing. [The test and its results](https://github.com/dsqstudio/khudi/tree/main/benchmarks#does-dreaming-understand-and-does-it-settle) are in the repository.

## When it runs

Dreaming needs a separate session in your AI app. If you already have it on a schedule, it runs there. Otherwise Khudi tells your AI when a pass is due. In an app that can start a separate session, your AI can then take care of it after your work is done.

Routine passes are quiet, including the full Sunday pass. If a pass cannot finish, the next one covers the same ground. You can also ask for a pass yourself, or ask *"What patterns have you noticed?"*

## Where the idea comes from

Very little of this is new, and that is a good reason to trust it. Dreaming borrows from eight older ideas:

- **Two kinds of memory.** Brains appear to pair a fast memory for events with a slow one for meaning ([McClelland, McNaughton, and O'Reilly, 1995](https://doi.org/10.1037/0033-295X.102.3.419)). Your log is the fast one, and your playbooks and principles are the slow one.
- **Sleep.** The brain replays the day and seems to favour what will matter later ([Diekelmann and Born, 2010](https://doi.org/10.1038/nrn2762)). Khudi looks at corrections first for the same reason.
- **Case law.** Courts build principles out of single cases, can always show which ones, and overrule an old decision openly without pretending that it never happened.
- **Zettelkasten.** Note-takers give each idea its own address, and when they link two of them, they write down *why*.
- **Pattern languages.** The architect Christopher Alexander wrote down solutions with the problems they solve, and expected them to be revised.
- **Decision records.** Software teams keep numbered decisions, and a reversal points back to the one it changes.
- **Agents that reflect.** Researchers found that AI characters behave more believably when they stop to reflect, and cite the memories behind each conclusion ([Park and others, 2023](https://arxiv.org/abs/2304.03442)).
- **Memory in tiers.** Another group kept a small part of an AI's memory always in view and fetched the rest when needed ([Packer and others, 2023](https://arxiv.org/abs/2310.08560)), which is how the three files work.
- **Self-improvement memory and continual learning.** Later work showed that agents evolving across changing tasks or models forget old lessons and collide when rules overwrite one another ([Chen and others, 2026](https://arxiv.org/abs/2610.25858); [Zhao and others, 2026](https://arxiv.org/abs/2611.03219)), and that carrying structured edit rationales, predictions and outcomes lets improvements survive model and benchmark changes ([Yu and others, 2026](https://arxiv.org/abs/2611.18856)). Khudi uses case-law rulings for your personal memory and `evals/sim.json` for your skills.

Next: [what else is in the box](04-batteries.md).
