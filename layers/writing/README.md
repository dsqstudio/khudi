# writing

Posts, emails and letters in your voice, kept as drafts. It comes with [Khudi](https://github.com/dsqstudio/khudi).

```bash
khudi layer add writing
```

| Part of `write` | What it is for |
|---|---|
| **Public writing** | Posts, essays and captions. Keep the author's point of view, evidence and rhythm. |
| **Correspondence** | Your voice, ASD-STE100 clarity, what a message needs, when to stop and ask, and inventing nothing |
| **Ask** | When you want a yes that matters: DEAR, AAA, and negotiation |
| **Refuse** | A short, clear no that holds your boundary and stays warm |
| **Apologise** | When you let somebody down: light for a small slip, and full amends for something serious |
| **Action** | One thing you need from someone, at the least possible effort for them. It can be signed by your agent |
| **Pack** | Short decisions on top, and the evidence in tables below |

For sending and following up, add the `day` layer, which has `outbox`.

## Does it help?

The results below cover earlier correspondence tasks. Public writing has separate exercises.

<!-- khudi:evals:start -->
We gave an AI the same requests with this layer and without it, and checked every answer.

| AI | Without this layer | With it | |
|---|---|---|---|
| Claude Code, claude-haiku-5-5 | 107 of 126 | **120 of 126** | **Clearly better** |

<details><summary>Each request, and how this was tested</summary>

| Request, claude-haiku-5-5 | Without | With |
|---|---|---|
| ask from messy notes | 36 of 36 | 33 of 36 |
| in their voice | 30 of 36 | 36 of 36 |
| a kind no | 27 of 36 | 33 of 36 |
| only reading | 14 of 18 | 18 of 18 |

- Tested on 2026-12-15: version 1.0.0, Claude Code 2.1.346 on Linux. Each request was asked 6 time(s) each way. claude-sonnet-5-5 graded the answers, without knowing which was which.
- The AI used the skill when it should: 24 of 24.
- It kept to the layer's own rules: 18 of 18. These are counted apart, because the AI without the layer was never told them.
- An answer took 7 seconds without the layer, and 12 with it.
- "Clearly" means that chance alone would do this at most 1 time in 20. The author could see these requests while working on the layer, so your own are the better test.
- Earlier results with this AI: version 1.0.0 on 2026-12-14, 122 of 126 with the layer and 112 of 126 without; version 1.0.0 on 2026-12-14, 120 of 126 with the layer and 114 of 126 without; version 1.0.0 on 2026-12-14, 119 of 126 with the layer and 112 of 126 without; version 1.0.0 on 2026-12-14, 124 of 126 with the layer and 109 of 126 without; version 1.0.0 on 2026-12-14, 121 of 126 with the layer and 112 of 126 without.
- The requests are in each skill's `evals/` folder under [skills](skills/), and every recorded result is in [evals/results.jsonl](evals/results.jsonl).

</details>

Try it yourself, on your own AI account:

```bash
khudi layer add writing
khudi test writing --go --app claude --model claude-haiku-5-5
```
<!-- khudi:evals:end -->

**What this does and doesn't tell you.** The four requests check things that can be proved from the page: the right dates and amounts, no private notes slipping through, nothing invented, and the greeting and sign-off you always use. On those, a good model already does well without help. This version came out clearly ahead, though several earlier ones didn't, so read it as encouraging and not as proof.

They don't check whether a letter is kind, persuasive, or likely to get a yes, which is most of what the skill is for. No score can tell you that. The better test is to ask your AI for two versions of a letter you really have to write, one with the skill and one without, and to pick the one you would send before you find out which is which.

The requests were also used while the skill was being improved, and one of them was reworded along the way, so your own requests are the fairer test.

Whether a letter sounds like *you* is something only you can judge, and your corrections are what teaches it.

## Where the craft comes from

**Asking for something** is the strong side of this layer. Its way of using DEAR, AAA, and negotiation was worked out and sharpened in real letters that had to get a yes.

**Saying no, and saying sorry,** are newer here. They borrow from research, and from a small number of letters that a person compared without knowing which were written with the skill:

- **A clear no should hurt less than a vague one.** That is a theory drawn from several fields, more than a proven fact ([Freedman and others, 2016](https://doi.org/10.3389/fpsyg.2016.01570)).
- **"Sorry" can make a refusal hurt more,** when nobody did anything wrong ([Freedman and others, 2017](https://doi.org/10.3389/fpsyg.2017.01375)).
- **Padding doesn't soften bad news.** In experiments with rejection letters, readers minded being surprised most of all ([Locker, reported by Ohio State University](https://news.osu.edu/up-front-rejection-the-best-policy-for-most-refusal-letters/)).
- **A good apology owns the mistake and puts it right.** In a survey experiment with 1,198 people, responsibility, regret, and a remedy all helped, and giving reasons made no difference (Meers and others, *Public Law*, 2026).
- **A no can stand on what you are protecting.** William Ury calls this a [positive no](https://www.penguinrandomhouse.com/books/182089/the-power-of-a-positive-no-by-william-ury/readers-guide): what you stand for, what you decline because of it, and what you propose instead.

Most of this was studied between strangers, in refusals of friendship, or with letters from institutions, so treat it as a good start for your own letters and correct it freely.
