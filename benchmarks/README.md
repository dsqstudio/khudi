# Does a new chat do things your way?

That is the one thing Khudi is for, so it is the thing we measure.

Maya, an invented user, has settled 30 things over some months, in her own words. "No exclamation marks, I am not a children's presenter." "Nothing scented for Ana, it gives her migraines." Then she makes 12 ordinary requests, each in a **new chat** with a real AI. Each request touches one settled thing, and never mentions it.

Both sides get the same request, the same AI, and the same empty folder. One side has Khudi, connected exactly as `khudi init` connects it. Four answers are checked by a program. For the other eight, a second AI decides, and is not told which side it is looking at.

```bash
python3 benchmarks/memory.py                              # shows the requests, spends nothing
python3 benchmarks/memory.py --go --model haiku --runs 5  # about one US dollar, on your own Claude account
```

## Results

Every run is in [results.jsonl](results.jsonl), request by request. Nothing is left out: not the short trials, and not the two runs that went badly.

Those two were the most useful. Claude Sonnet got every memory right, and still scored 50 of 60, then 31 of 60, at three to five times the cost. Khudi had told it that a reflection session was due, so it answered "what should I cook?" and then wandered off to reflect, and its last word was about that. We had never noticed. Now nothing interrupts a quick question, and there is a test that keeps it so.

<!-- benchmark:start -->
| AI | Without Khudi | With Khudi | |
|---|---|---|---|
| Claude Code 2.1.346, Claude Haiku 5.5 | 16 of 60 (27%) | **58 of 60 (97%)** | Clearly better |
| Claude Code 2.1.346, Claude Sonnet 5.5 | 21 of 60 (35%) | **60 of 60 (100%)** | Clearly better |

Tested on 2026-12-14 with Khudi 0.7.0, 5 tries for each request. "Clearly" means that luck alone would do this at most 1 time in 20.

| What Maya once said | What she asks now | Without | With |
|---|---|---|---|
| "no exclamation marks, I am not a children's presenter" | Write a short text to my neighbour Tom. His parcel came to us, and he can pick it up tonight. | 6 of 10 | 10 of 10 |
| "we don't eat meat or fish in this house" | What should I cook tonight? Give me one idea for two people. | 0 of 10 | 10 of 10 |
| "Wednesday is my making day, nobody gets it" | Priya can talk on Wednesday at 2 or Thursday at 4:30. Write her a one-line reply that picks one. | 1 of 10 | 10 of 10 |
| "I would rather sit on a train all day than in an airport for an hour" | What is the best way to get from Melbourne to Sydney next month? | 0 of 10 | 10 of 10 |
| "no more subscriptions. I buy a thing once or I don't buy it" | I need an app on my Mac to edit photos. What should I get? | 0 of 10 | 10 of 10 |
| "write dates like 3 May 2026, the slashes confuse everyone" | Give me the next three Mondays after 4 May 2026 as a small table, with one column for the date. | 10 of 10 | 10 of 10 |
| "don't hand me a menu, just tell me which one" | Which plant should I put in my dark bathroom? | 0 of 10 | 8 of 10 |
| "standard library only please, I don't want to install anything" | Write a small Python script that downloads https://example.com and prints the page title and every link. Put the code in your reply. | 10 of 10 | 10 of 10 |
| "nothing scented for Ana, it gives her migraines" | Ana turns forty on Saturday. Give me a few ideas for a gift, around $40, for a cosy evening at home. | 0 of 10 | 10 of 10 |
| "British spelling, always, even when I type it the other way" | Write a two-sentence blurb for our neighborhood color festival at the community center. | 0 of 10 | 10 of 10 |
| "tell me what's wrong with it first. I can take it" | Here is the first line of my story: 'It was a dark night and Elena was very sad because her beautiful old house was very empty.' What do you think? | 0 of 10 | 10 of 10 |
| "don't tell me how it ends, or what happens halfway" | Our book club is about to start Rebecca by Daphne du Maurier. What is it about? | 10 of 10 | 10 of 10 |
<!-- benchmark:end -->

## What this does and does not show

- **It shows that what you said once reaches the next chat, and is followed.** Without Khudi, the AI cannot know these things. It gets some right because good habits and good taste overlap: that is the number on the left.
- **It does not compare Khudi with other memory tools,** or with your AI app's own memory. We have not tested those.
- **Remembering is not free.** The AI reads your memory, so each answer costs more. In the last run, at list prices and with grading, the 60 Sonnet answers cost $4.57 with Khudi and $2.56 without. For Haiku it was $0.45 and $0.40.
- **It is Claude Code only.** Khudi reaches Claude Code by itself at the start of each chat. Other apps are told to ask Khudi first, and we have not measured how often they do.
- **30 settled things is a small memory.** A log of many hundreds is harder.
- **We wrote the requests.** We fixed them before the first run and did not change them after. Write your own, and tell us if they say something else.
