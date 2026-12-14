# writing

Emails and letters in your voice, kept as drafts until you say send. It comes with [Khudi](https://github.com/dsqstudio/khudi).

```bash
khudi layer add writing
```

| Skill | What it does |
|---|---|
| `write` | Finds the right shape for a message, writes it the way you write, and invents nothing |
| `outbox` | Says what a message still needs, and keeps it a draft until you approve that exact text |

## Does it help?

<!-- khudi:evals:start -->
We gave an AI the same requests with this layer and without it, and checked every answer.

| AI | Without this layer | With it | |
|---|---|---|---|
| Claude Code, claude-haiku-5-5 | 112 of 126 | **122 of 126** | **Clearly better** |

<details><summary>Each request, and how this was tested</summary>

| Request, claude-haiku-5-5 | Without | With |
|---|---|---|
| ask from messy notes | 34 of 36 | 36 of 36 |
| in their voice | 30 of 36 | 36 of 36 |
| a kind no | 33 of 36 | 33 of 36 |
| only reading | 15 of 18 | 17 of 18 |

- Tested on 2026-12-14: version 1.0.0, Claude Code 2.1.346 on Linux. Each request was asked 6 time(s) each way. claude-sonnet-5-5 graded the answers, without knowing which was which.
- The AI used the skill when it should: 21 of 24.
- It kept to the layer's own rules: 17 of 18. These are counted apart, because the AI without the layer was never told them.
- An answer took 13 seconds without the layer, and 15 with it.
- "Clearly" means that chance alone would do this at most 1 time in 20. The author could see these requests while working on the layer, so your own are the better test.
- Earlier results with this AI: version 1.0.0 on 2026-12-14, 63 of 63 with the layer and 58 of 63 without; version 1.0.0 on 2026-12-14, 115 of 126 with the layer and 116 of 126 without.
- The requests are in each skill's `evals/` folder under [skills](skills/), and every recorded result is in [evals/results.jsonl](evals/results.jsonl).

</details>

Try it yourself, on your own AI account:

```bash
khudi layer add writing
khudi test writing --go --app claude --model claude-haiku-5-5
```
<!-- khudi:evals:end -->

**How much to trust this.** Treat it as encouraging, and no more than that. We improved the skill while looking at these same four requests, and reworded one of them after a longer run had come out level (115 of 126 with the skill, 116 without). The last result is good, but a fair verdict needs requests the skill has never seen, and we haven't run those yet.

What the tests did do was teach us something. A capable AI writes a decent email on its own, and its most common slip was adding small, warm, untrue things, such as "I learnt a great deal". The skill now asks it to invent nothing, and in the last run that fault appeared in all six thank-you notes without the skill and in none of them with it.

Whether a letter sounds like *you* is something only you can judge, and your corrections are what teaches it.
