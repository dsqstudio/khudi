# 2 · How it remembers

When you tell an AI *"never write to people like that for me. short, plain, and warm"*, an ordinary memory feature saves something like *User prefers short emails.* Your emails get shorter, and they also get colder. It kept the instruction and lost the warmth, and the sentence that could have set it right has gone.

Khudi avoids that by keeping the sentence itself.

## Two voices

```markdown
### 2026-09-15-short-plain-warm · Write short, plain, and warm
meta: taste · task: writing · scope: global · lanes: all · tags: writing · people: — · status: active
by: agent · source: chat · supersedes: —
> "never write to people like that for me. short, plain, and warm." — User
**Call:** Keep emails brief and plain, with one human line. No tables, no sales tone.
**Read:** *Agent's read — interpretation, not the user's words.* Brevity is respect for the reader. Cold and short would miss the point as badly as long.
```

The first voice is **yours**. It holds your words exactly as you said them, and what should happen from now on. The second is **the AI's**. When a case comes back, Khudi can show the earlier AI's conclusion beside the evidence, clearly marked as tentative. The next AI can use it, question it or reach a different conclusion. Dreaming takes a fresh look at the evidence first, then compares it with the earlier reading.

When you corrected something, the AI's side tells the rest of the story as well:

```markdown
**Did:** Asked for a short update to Sam. Wrote three paragraphs, a table, and "Exciting news!".
**Cause:** Fell back on the usual company style.
**Next time:** Before writing to someone, read the last two messages they got from you.
```

So the next AI learns what was asked, what was handed over, why it went wrong, and what to do first when the same moment comes round again. That is a good deal more useful than being told to "be warmer".

Sometimes the AI knows it misunderstood you and has no idea why. It can still go back to the original request and reconsider what else depended on its mistake. You can carry on working.

For example, perhaps you said *"Who did we leave out?"* after it cut a guest list. The AI can keep the evidence and leave the meaning open.

```bash
khudi remember "Who did we leave out?" --topic invitations \
  --did "Asked to fit everyone at two tables. I cut the list from twelve to eight." \
  --source "chat 12 May, invitations"
```

Leaving out `--call` here keeps this case searchable without adding a standing instruction. A later AI can find the exchange from the source, if it still has access. Khudi stores the details the AI gives it. It does not record entire conversations in the background.

An entry can also say why you chose this, which options you turned down, and where it stops applying. Those **limits** matter, because a good preference without an edge slowly hardens into a rule that gets followed in the wrong places. "Keep it short" is a fine thing to want from an email and a poor thing to want from a condolence letter.

You never have to write any of this yourself, since your AI does it when you correct it. It is only a text file, though, so you can open it and change how it is put.

<details>
<summary><b>What a full case-law entry can hold</b></summary>
<br/>

Everything above `**Read:**` is your voice (what you said, chose, or approved). `**Read:**` and the lines below it are the AI's tentative reading and trace. Empty fields are simply left out, and the `by:` line can also carry `app:` and `model:` provenance so Dreaming can tell a timeless preference from a single-model quirk.

```markdown
### 2026-05-12-warm-pages · Give pages warmth
meta: taste · task: design · scope: global · lanes: all · tags: design, warmth · people: — · status: active
by: agent · app: Codex · model: gpt-6.2-sol · source: chat 2026-05-12, landing page · supersedes: — · distinguishes: —
> "For our pages I want a warmer feel. Give the headings a serif face, keep the colours muted and leave room to breathe." — User
**Context:** Where it applies, if not everywhere.
**Call:** Give pages warmth: a serif face for headings, muted colour, room to breathe.
**Why:** The reason you gave, if you gave one.
**Roads not taken:** Options you turned down, so nobody offers them again.
**Watch for:** When this is likely to go wrong.
**Wisdom:** The general truth under it, if one showed itself.
**Limits:** Where it stops applying.
**Counterexample:** A real case where the opposite was right.
**Became:** The skill, script, or check that now enforces it.
**Read:** *Agent's read — interpretation, not the user's words.* Reacting to coldness, not to one font.
**Did:** Asked for a landing page. Made a grey grid in the default sans serif.
**Cause:** Reached for the safe default, and never opened their other pages.
**Next time:** Before designing a page, open two they like and name what makes them warm.
```

</details>

## Three files

<p align="center">
  <img src="assets/diagrams/self-alignment-loop.svg" alt="You push back, your exact words are kept in Case Law, Dreaming finds the pattern, and it becomes a Topic Playbook or a Core Principle for your next chat" style="max-width: 100%; border-radius: 8px;" />
</p>

| | File | What it holds | When your AI reads it |
| :--- | :--- | :--- | :--- |
| **Case Law (L2)** | `log.md` | Everything you settled, in your words | Your rules and tastes every session, the rest when it is relevant |
| **Topic Playbooks (L1)** | `playbooks.md` | What that adds up to, by topic | When you work on that topic |
| **Core Principles (L0)** | `WISDOM.md` | What you stand for, 15 at most | All of it, every session |

The L numbers say how *often* a file is read, not how important it is. Case Law is the most important of the three, and it works much like a court's. Everything else comes from it, and every line in the other two files names the entries behind it. You can always ask your AI "why do you think that?" and get an answer with a date on it.

The small limits, 15 principles and 20 lines for each topic, are about attention. An AI that has to read everything at once reads nothing well. Nothing is lost when a line moves out of the short files, because the log underneath keeps it all.

## How the right thing comes back

Suppose you once said "we don't eat meat in this house", and tonight you ask "what should I cook?". The two share no words, so a search would never connect them.

For that reason Khudi doesn't rely on search for the things that matter most. Every session opens with your principles, your standing rules and tastes, and the *names* of your topics. Your AI sees `home` in the list, understands that dinner belongs there, and opens it. Search covers the long tail, such as a decision from last spring that nobody would think to list.

That search is a proper one. Your text files are indexed in SQLite with its FTS5 engine and ranked by BM25, the same family of ranking that has driven search engines for decades. On top of that, rules and corrections count for more than passing tastes, entries from the project you are in come first, and nothing sinks because it is old. It all runs on your computer, and the index can be rebuilt from your text files at any time.

When a playbook or principle matches, Khudi can follow its reference back to an example and show a few of your words alongside what the AI did. It can go the other way too. Finding an old correction can bring back what you learnt from it later.

If you ask "Is that really what I meant?", Khudi can bring the last case back once in the same chat. If you change the subject, it looks for a new match. It can miss the connection. Your AI can look again using the subject and the choice in front of you, without asking you to explain your reasons.

Claude Code can run the lookup on each message. In apps without a hook, the AI needs to call Khudi. Your principles and standing guidance can also reach it through the app's rules. [See how each app connects](08-under-the-hood.md).

## Only here, or everywhere

A personal entry can be about one project. It stays in your own files. To give teammates a decision in Git, use [project memory](repo-mode.md) instead.

If you say "just for this project", the entry carries that project's name. Your AI follows it there, and anywhere else it counts as no more than a hint, clearly marked as coming from another place.

## Changing your mind (and when two rules clash)

People change, and a rule that was right in the autumn can feel too strict by spring. When you say something new, your AI follows the new entry, and the old one stays in the log, marked as replaced. Nothing is rewritten behind your back. You also get to keep the story of how you arrived where you are, and that is sometimes worth more than the rule.

An excerpt can leave out the exception that matters. When two rules seem to clash, ask your AI to read the cases behind them. You can do this yourself too.

1. Run `khudi hydrate --ref wisdom:3` for the third principle in your current `WISDOM.md`. The number can change if you reorder the file.
2. Copy one of the IDs into `khudi hydrate --ref <case-id>`. You get the recorded evidence and any settled decision, limits and counterexample. Earlier AI interpretations stay out.

This lists active personal sources available here. Cases from another workspace and retired decisions stay out. If the cases leave the question open, your AI can ask you. Dreaming can record how you resolved the clash using [six case-law rulings](03-dreaming.md#when-two-rules-clash).

If there is something you would rather not have written down at all, ask your AI to erase it, and it will.

## What never goes in

Khudi refuses the passwords, keys, and card or account numbers it recognises. It can't recognise every secret, so it is best not to tell it any. When you learn from past chats, emails and phone numbers are removed too. If someone asks not to be in your notes, `khudi people forget` (in the `people` layer) removes them and makes sure nobody adds them back by accident.

Next: [how single corrections become understanding](03-dreaming.md).

<details>
<summary>Editable Mermaid source</summary>

```mermaid
flowchart LR
    CL["Case Law (log.md · L2)<br/>SOURCE OF TRUTH · Append-only<br/>Your words + Agent's read<br/>Retrieved on demand via khudi hydrate"]
    PB["Topic Playbooks (playbooks.md · L1)<br/>PERSONAL RULINGS BY TOPIC<br/>Folds repeated rulings & overrides<br/>Loaded when working in that topic"]
    CP["Core Principles (WISDOM.md · L0)<br/>ALWAYS IN PROMPT · Max 15<br/>Universal standards across all work<br/>Every line cites Case Law"]
    SK["Skills & Layers (SKILL.md)<br/>UNIVERSAL CRAFT · Shareable<br/>How-to workflows for any tool<br/>Zero personal history inside"]

    CL -->|"Dreaming folds<br/>repeated patterns"| PB
    CL -->|"Promoted when<br/>truly universal"| CP
    SK -.->|"Shared craft vs.<br/>private settled rulings"| PB
```

</details>
