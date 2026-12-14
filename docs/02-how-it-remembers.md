# 2 · How it remembers

It is Tuesday. Your AI drafts an email: three paragraphs, a table, and a cheerful sign-off. You write back: *"never write to people like that for me. short, plain, and warm."*

An ordinary memory feature saves: *User prefers short emails.* Three weeks later your emails are short, and cold. It kept the instruction and lost the warmth, and the sentence that could have set it right is gone.

Khudi keeps the sentence.

## Two voices

```markdown
### 2026-09-15-short-plain-warm · Write short, plain, and warm
meta: taste · task: writing · scope: global · lanes: all · tags: writing · people: — · status: active
by: agent · source: chat · supersedes: —
> "never write to people like that for me. short, plain, and warm." — User
**Call:** Keep emails brief and plain, with one human line. No tables, no sales tone.
**Read:** *Agent's read — interpretation, not the user's words.* Brevity is respect for the reader. Cold and short would miss the point as badly as long.
```

The first voice is **yours**: your words, untouched, and what to do from now on. The second is **the AI's**, and it is labelled as a guess. A later model can read it, disagree with it, and go back to what you said.

You never have to write this. Your AI does it when you correct it. But it is only a text file, and you can.

## Three files

<p align="center">
  <img src="assets/diagrams/self-alignment-loop.svg" alt="You push back, your exact words are kept in Case Law, Dreaming finds the pattern, and it becomes a Topic Playbook or a Core Principle for your next chat" style="max-width: 100%; border-radius: 8px;" />
</p>

| | File | What it holds | When your AI reads it |
| :--- | :--- | :--- | :--- |
| **Case Law (L2)** | `log.md` | Everything you settled, in your words | Your rules and tastes every session, the rest when it is relevant |
| **Topic Playbooks (L1)** | `playbooks.md` | What that adds up to, by topic | When you work on that topic |
| **Core Principles (L0)** | `WISDOM.md` | What you stand for, 15 at most | All of it, every session |

The L numbers say how *often* a file is read, not how important it is. Case Law is the most important of the three. Like a court's, it is where everything else comes from: every line in the other two names the entries behind it. Ask "why do you think that?" and there is always an answer, with a date.

## How the right thing comes back

Suppose you once said "we don't eat meat in this house", and tonight you ask "what should I cook?". The two share no words, so a search would never connect them.

So Khudi does not rely on search for what matters most. Every session opens with your principles, your standing rules and tastes, and the *names* of your topics. Your AI sees `home` in the list, understands that dinner belongs there, and opens it. Search covers the long tail: decisions from last spring that nobody would think to list.

In Claude Code this is automatic. Other apps are told to look before they answer, and you can always say *"check Khudi first"*.

## Only here, or everywhere

Some rules belong to one project. Say "just for this project" and the entry carries its name. It is followed there, and elsewhere it is at most a hint, clearly marked as coming from another place.

## Changing your mind

You are allowed to. Nothing in your log is ever rewritten. When you say something new, it replaces the old entry, and the old one stays, marked as replaced. Your AI follows the new one. You keep the story of how you got there, and that is sometimes worth more than the rule.

## What never goes in

Khudi refuses the passwords, keys, and card or account numbers it recognises. It cannot recognise every secret, so do not tell it any. When you learn from past chats, emails and phone numbers are removed too. If someone asks not to be in your notes, `khudi people forget` (in the `people` layer) removes them and makes sure nobody adds them back by accident.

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
