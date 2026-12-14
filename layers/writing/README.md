# writing

Emails and letters in your voice, kept as drafts until you say send. It comes with [Khudi](https://github.com/dsqstudio/khudi).

```bash
khudi layer add writing
```

| Part of `write` | What it is for |
|---|---|
| **The front page** | Every message: your voice, ASD-STE100 clarity, what a message needs, when to stop and ask, and inventing nothing |
| **Strategic** | When something is at stake: DEAR, negotiation, and a "no" that keeps the door open |
| **Action** | One thing you need from someone, at the least possible effort for them. It can be signed by your agent |
| **Pack** | Short decisions on top, and the evidence in tables below |

For sending and following up, add the `day` layer, which has `outbox`.

## Does it help?

<!-- khudi:evals:start -->
We gave an AI the same requests with this layer and without it, and checked every answer.

| AI | Without this layer | With it | |
|---|---|---|---|
| Claude Code, claude-haiku-5-5 | 114 of 126 | 120 of 126 | No clear difference |

<details><summary>Each request, and how this was tested</summary>

| Request, claude-haiku-5-5 | Without | With |
|---|---|---|
| ask from messy notes | 36 of 36 | 36 of 36 |
| in their voice | 32 of 36 | 35 of 36 |
| a kind no | 31 of 36 | 32 of 36 |
| only reading | 15 of 18 | 17 of 18 |

- Tested on 2026-12-14: version 1.0.0, Claude Code 2.1.346 on Linux. Each request was asked 6 time(s) each way. claude-sonnet-5-5 graded the answers, without knowing which was which.
- The AI used the skill when it should: 24 of 24.
- It kept to the layer's own rules: 18 of 18. These are counted apart, because the AI without the layer was never told them.
- An answer took 7 seconds without the layer, and 11 with it.
- "Clearly" means that chance alone would do this at most 1 time in 20. The author could see these requests while working on the layer, so your own are the better test.
- Earlier results with this AI: version 1.0.0 on 2026-12-14, 63 of 63 with the layer and 58 of 63 without; version 1.0.0 on 2026-12-14, 115 of 126 with the layer and 116 of 126 without; version 1.0.0 on 2026-12-14, 122 of 126 with the layer and 112 of 126 without.
- The requests are in each skill's `evals/` folder under [skills](skills/), and every recorded result is in [evals/results.jsonl](evals/results.jsonl).

</details>

Try it yourself, on your own AI account:

```bash
khudi layer add writing
khudi test writing --go --app claude --model claude-haiku-5-5
```
<!-- khudi:evals:end -->

**What this does and doesn't tell you.** These numbers belong to an earlier version. The skill has since become much fuller, with the DEAR, AAA, and negotiation craft spelled out, and hasn't been tested again yet.

These four requests check things that can be proved from the page: the right dates and amounts, no private notes slipping through, nothing invented, and the greeting and sign-off you always use. They don't check whether a letter is kind, persuasive, or likely to get a yes, which is most of what the skill is for, and only one of the four is the sort of difficult letter where it has the most to offer.

Even for what they do check, treat the result as encouraging and no more. We improved the skill while looking at these same requests, and reworded one of them after a longer run had come out level (115 of 126 with the skill, 116 without). A fair verdict needs requests it has never seen.

The tests did teach us something along the way. The most common slip was adding small, warm, untrue things, such as "I learnt a great deal". The skill now asks for nothing to be invented, and in the last run that fault appeared in all six thank-you notes without the skill and in none of them with it.

Whether a letter sounds like *you* is something only you can judge, and your corrections are what teaches it.
