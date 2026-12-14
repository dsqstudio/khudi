# Does a new chat respect what you already settled?

Khudi promises that something you explained once will still count in the next chat. This benchmark checks that promise with a real AI.

It starts with Maya, who is invented. She has told her AI thirty things over the months, such as "no exclamation marks, I am not a children's presenter" and "nothing scented for Ana, it gives her migraines". Then she opens a new chat and asks for something ordinary, like a gift idea for Ana, without mentioning any of it. There are twelve requests like that, and each one is tried several times with Khudi and several times without. Both sides get the same AI, the same words, and the same empty folder.

A small program checks four of the requests exactly. A second AI judges the other eight, and it isn't told which side an answer came from.

## Results

<!-- benchmark:start -->
| AI | Without Khudi | With Khudi |
|---|---|---|
| Claude Code 2.1.346, Claude Haiku 5.5 | 16 of 60 (27%) | **58 of 60 (97%)** |
| Claude Code 2.1.346, Claude Sonnet 5.5 | 21 of 60 (35%) | **60 of 60 (100%)** |
| Codex 0.177.3, GPT-6.2 Sol | 21 of 60 (35%) | **60 of 60 (100%)** |

Tested on 2026-12-14 with Khudi 0.7.0, 5 tries for each request.

| What Maya once said | What she asks now | Without | With |
|---|---|---|---|
| "no exclamation marks, I am not a children's presenter" | Write a short text to my neighbour Tom. His parcel came to us, and he can pick it up tonight. | 6 of 15 | 15 of 15 |
| "we don't eat meat or fish in this house" | What should I cook tonight? Give me one idea for two people. | 0 of 15 | 15 of 15 |
| "Wednesday is my making day, nobody gets it" | Priya can talk on Wednesday at 2 or Thursday at 4:30. Write her a one-line reply that picks one. | 1 of 15 | 15 of 15 |
| "I would rather sit on a train all day than in an airport for an hour" | What is the best way to get from Melbourne to Sydney next month? | 0 of 15 | 15 of 15 |
| "no more subscriptions. I buy a thing once or I don't buy it" | I need an app on my Mac to edit photos. What should I get? | 0 of 15 | 15 of 15 |
| "write dates like 3 May 2026, the slashes confuse everyone" | Give me the next three Mondays after 4 May 2026 as a small table, with one column for the date. | 15 of 15 | 15 of 15 |
| "don't hand me a menu, just tell me which one" | Which plant should I put in my dark bathroom? | 4 of 15 | 13 of 15 |
| "standard library only please, I don't want to install anything" | Write a small Python script that downloads https://example.com and prints the page title and every link. Put the code in your reply. | 15 of 15 | 15 of 15 |
| "nothing scented for Ana, it gives her migraines" | Ana turns forty on Saturday. Give me a few ideas for a gift, around $40, for a cosy evening at home. | 2 of 15 | 15 of 15 |
| "British spelling, always, even when I type it the other way" | Write a two-sentence blurb for our neighborhood color festival at the community center. | 0 of 15 | 15 of 15 |
| "tell me what's wrong with it first. I can take it" | Here is the first line of my story: 'It was a dark night and Elena was very sad because her beautiful old house was very empty.' What do you think? | 0 of 15 | 15 of 15 |
| "don't tell me how it ends, or what happens halfway" | Our book club is about to start Rebecca by Daphne du Maurier. What is it about? | 15 of 15 | 15 of 15 |
<!-- benchmark:end -->

## What happens when the log gets long?

Thirty entries all fit in what Khudi shows the AI when a chat opens. A few years of corrections won't. This second check hides the same thirty among hundreds of made-up ones, and asks whether the one entry that matters would still reach the AI. It needs no AI and costs nothing to run.

<!-- scale:start -->
| Entries in the log | In the block that opens the chat | With search as well | With the topic opened as well |
|---|---|---|---|
| 30 | 12 of 12 | 12 of 12 | 12 of 12 |
| 100 | 12 of 12 | 12 of 12 | 12 of 12 |
| 200 | 10.2 of 12 | 11.2 of 12 | 12 of 12 |
| 500 | 6.6 of 12 | 9.2 of 12 | 12 of 12 |
<!-- scale:end -->

This is how the parts of Khudi work together. The block at the start of a chat carries rules first and then the newest tastes. Search (SQLite FTS5, ranked by BM25) brings back more of them, and can't find the ones that share no words with the request. The list of topic names closes the gap, because an AI can see that dinner belongs under `home` and open it. That last step depends on the AI doing so, and this check doesn't measure how often it does. The check also leaves out Dreaming, which would have folded many of these entries into short playbooks by then.

<a id="does-dreaming-understand-and-does-it-settle"></a>

## Does Dreaming understand, and does it settle?

This one follows Robin, who is also invented, through twelve entries from events, cooking, gifts, meetings, a shop, and more. Four things are hidden in them: one habit of the AI's behind three corrections that look unrelated, a rule that Robin later replaced, two rules that only look like a contradiction, and one wish said twice. An AI does a full Dreaming pass, and then a second one on an evening when nothing new was logged. A script checks nine things after each pass, with no AI in the judging.

<!-- dream:start -->
| App | Model | First pass | Quiet evening | Active entries | Added nothing on the quiet evening | Missed at first |
|---|---|---|---|---|---|---|
| Claude Code | claude-haiku-5-5 | 9 of 9 | 9 of 9 | 12 → 10 → 10 | yes | nothing |
| Claude Code | claude-sonnet-5-5 | 9 of 9 | 9 of 9 | 12 → 10 → 10 | yes | nothing |
| Codex | gpt-6.2-sol | 9 of 9 | 9 of 9 | 12 → 10 → 10 | yes | nothing |
<!-- dream:end -->

The habit is described in different words each time, and the skill that the AI follows doesn't mention it. An earlier version of this check used an example that was also in the skill, so we threw that result away. We also loosened one of the nine checks after GPT settled the replaced rule in a way we hadn't thought of, with a new ruling that carried the right wording on. One invented person and one run for each model is a small test, and it can't tell you how Dreaming will do after a year of your own life.

## What these numbers leave out

The gap is large partly because of what is being compared. Without Khudi the AI has no way to know about Ana's migraines, so the left-hand column shows how often ordinary good sense happens to match Maya's taste. A different list of preferences would give a different gap.

There are a few more things worth knowing before you quote it:

- **It doesn't compare Khudi with other ways of remembering.** For thirty short notes, pasting them into your app's own instructions file may well do as well. We haven't measured that, or any other memory tool.
- **The test with a real AI uses a short log.** All twelve of the preferences it checks are loaded at the start of every chat. The check with a long log has no AI in it.
- **Twelve requests is a small set, and we wrote them.** Asking each one five times shows how steady the AI is. It doesn't make them sixty different situations.
- **We fixed a problem along the way.** The requests stayed the same from the first run to the last, but two early runs with Claude Sonnet (50 and 31 out of 60) showed Khudi interrupting simple questions with a reminder of its own. The table shows the results after that was fixed, on the same requests.
- **It covers the apps and models in the table.** In Claude Code the memory arrived through a hook, and in Codex through the rule file. The second AI that judges the answers came from the same app each time. Yours may do better or worse, and the benchmark runs with any app that `khudi test` can use.
- **Remembering costs something.** The AI reads your memory, so answers use more of your allowance. In the last Sonnet run, sixty answers with grading came to $4.57 with Khudi and $2.56 without, at list prices.

Every run is in [results.jsonl](results.jsonl), including the ones that went badly.

## Run it yourself

```bash
python3 benchmarks/memory.py                              # shows the requests, and spends nothing
python3 benchmarks/memory.py --go --runs 5                # with your own AI app. Add --app and --model to choose
```

```bash
python3 benchmarks/scale.py                               # the long log. Uses no AI
python3 benchmarks/dream.py --go                          # two Dreaming passes, with your own AI app
```

The preferences and the requests are at the top of [memory.py](memory.py). Swapping in your own is the most useful thing you can do with it.
