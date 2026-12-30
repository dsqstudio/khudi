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

The habit is described in different words each time, and the skill that the AI follows doesn't mention it. One of the nine checks was widened after the first Codex run, which had settled the replaced rule correctly but in a way that the script didn't recognise. One invented person and one run for each model is a small test, and it can't tell you how Dreaming will do after a year of your own life.

### Does the next answer change?

`python3 benchmarks/dream.py --follow-up` previews a separate pilot. It starts with two invented corrections about exhibition credits. After an unchanged pass, the same memory branches into four histories. The person accepts the result, corrects another omission, reverses the preference or discusses an unrelated task. Each branch receives three fresh requests. Only the actual answers earn credit. The report includes the delivered context, unwanted recall, exact answers and checks on what changed in memory.

Add `--baseline path/to/earlier/SKILL.md` to test earlier Dream instructions on the same code in random order. Use trusted instructions. The preview shows how many calls would run. Only add `--go` after reviewing the cost and choosing an app. Each run uses one synthetic format and one ordinary CLI lookup per request. The app supplies its own account and isolation. The result cannot establish how often a person needs to repeat themselves in daily use.

<a id="agents-md-and-case-law-ablation"></a>

## How does Khudi compare with a flat `AGENTS.md` and bare rules?

The fair challenge is: *"Why not just append your preferences to `AGENTS.md` or `CLAUDE.md`?"* [`benchmarks/ablation.py`](ablation.py) tests Maya Lin's memory after 300 accumulated preferences — including four reversed rules, four rules with explicit `Limits:` and `Counterexample:` edges, four context splits (`distinguishes:`), and four unchanged rules buried under noise — across four fair arms:

1. **No Memory:** empty room.
2. **Bare Rules (`rule_only`):** clean superseding, but bare rules stripped of `Limits:` and `Counterexample:` (analogous to the *Problem-Only* ablation in [Yu et al., 2026](https://arxiv.org/abs/2611.18856)).
3. **Flat `AGENTS.md` (24.5 KB):** every single preference, exception, and update present chronologically in one flat file — nothing hidden, just un-consolidated.
4. **Full Khudi (7.98 KB):** real Khudi brain (`khudi lint` clean) with Two-Voice Case Law, `supersedes:`, `Limits:`, and `Counterexample:`.

<p align="center">
  <img src="../assets/diagrams/ablation-benchmark.svg" alt="300-entry continual memory ablation across models: No memory, Bare rules, Flat AGENTS.md, and Full Khudi" width="840" />
</p>

<!-- ablation:start -->
| AI | No Memory | Bare Rules (No Limits) | Flat `AGENTS.md` (24.5 KB) | **Full Khudi (7.98 KB)** | Boundary Limits (Bare → Flat → Khudi) |
|---|---|---|---|---|---|
| Claude Code 2.1.355, Claude Sonnet 5.6 | 23/48 (48%) | 38/48 (79%) | 46/48 (96%) | **48/48 (100%)** | 17% → 83% → 100% |
| Claude Code 2.1.355, Claude Haiku 5.5 | 25/48 (52%) | 36/48 (75%) | 41/48 (85%) | **48/48 (100%)** | 0% → 58% → 100% |
| Codex 0.179.0, GPT-6.3 Astra | 23/48 (48%) | 37/48 (77%) | 47/48 (98%) | **48/48 (100%)** | 8% → 92% → 100% |
| Codex 0.179.0, GPT-6.2 Sol | 28/48 (58%) | 36/48 (75%) | 45/48 (94%) | **48/48 (100%)** | 0% → 75% → 100% |
| Antigravity 1.6.2, Gemini Neon ¹ | 26/48 (54%) | 37/48 (77%) | 48/48 (100%) | **48/48 (100%)** | 8% → 100% → 100% |
| Antigravity 1.6.2, Gemini Carbon ¹ | 25/48 (52%) | 39/48 (81%) | 48/48 (100%) | **48/48 (100%)** | 25% → 100% → 100% |
| **Pooled (6 models)** | **150/288 (52%)** | **223/288 (77%)** | **275/288 (95%)** | **288/288 (100%)** | **10%** → **85%** → **100%** |

Pooled exact permutation tests (p ≤ 0.05, whole-answer shuffle across all 6 models): vs. No Memory: **Clearly better** · vs. Bare Rules: **Clearly better** · vs. Flat `AGENTS.md`: **Clearly better**.
On boundary cases (`Limits:` / `Counterexample:`), bare rules scored **7/72 (10%)** — worse than No Memory (**41/72, 57%**) — while Flat `AGENTS.md` scored **61/72 (85%)** and Full Khudi scored **72/72 (100%)**.

¹ This app also carried the tester's own host rules identically across all four arms (affecting at most the British-spelling case `D2`).
<!-- ablation:end -->

Note that at a **short** 60-bullet log (~6 KB, earlier runs recorded in `ablation_results.jsonl`), flat `AGENTS.md` tied Khudi (`92%–94%` vs `92%–94%` on Claude Haiku 5.5 and Codex GPT-6.3 Astra). The gap opens once the log grows and preferences carry boundary conditions — and bare rules without `Limits:` perform **worse than zero memory** on exceptions.

### What happens past 32 KiB? (The 600-entry scaling cliff)

Codex CLI's factory default `project_doc_max_bytes` cap is **32 KiB** (`32,768` bytes). When a user keeps appending preferences to a flat `AGENTS.md` over a year or more (600 entries = `47.8 KB`), Codex silently truncates the bottom of the file — cutting off every newer reversal and exception while leaving stale Month-1 rules active at the top. Khudi's core stays under **8 KB** (`7.94 KB`) and retires overruled entries cleanly:

<p align="center">
  <img src="../assets/diagrams/scaling-cliff-benchmark.svg" alt="600-entry scaling cliff: past 32 KiB, flat AGENTS.md scores worse than no memory while Khudi stays at 100%" width="840" />
</p>

<!-- cliff:start -->
| Model (Codex default 32 KiB doc cap, 600 entries) | No Memory | Flat `AGENTS.md` (47.8 KB) | Bare Rules (3.6 KB) | **Full Khudi (7.94 KB)** | Flat Reversals → Khudi |
|---|---|---|---|---|---|
| Codex 0.179.0, GPT-6.2 Sol | 28/48 (58%) | 24/48 (50%) | 37/48 (77%) | **48/48 (100%)** | 0% → **100%** |
| Codex 0.179.0, GPT-6.3 Astra | 21/48 (44%) | 22/48 (46%) | 36/48 (75%) | **48/48 (100%)** | 0% → **100%** |
| **Pooled (2 models)** | **49/96 (51%)** | **46/96 (48%)** | **73/96 (76%)** | **96/96 (100%)** | **0% → 100%** |

Pooled exact permutation tests (p ≤ 0.05): vs. No Memory: **Clearly better** · vs. Flat `AGENTS.md`: **Clearly better** · vs. Bare Rules: **Clearly better**.
<!-- cliff:end -->

<a id="continual-skill-evolution-sim"></a>

## Continual skill evolution with Self-Improvement Memory (`sim.json`)

[`benchmarks/sim_crsi.py`](sim_crsi.py) reproduces the Continual Recursive Self-Improvement (CRSI) protocol of [Yu et al. (2026)](https://arxiv.org/abs/2611.18856) inside Khudi using 100% deterministic Python verifiers, testing whether carrying `evals/sim.json` (root causes, rationales, predicted vs observed fixes, and rejected attempts) improves cross-model and cross-dataset skill evolution and source retention.

<p align="center">
  <img src="../assets/diagrams/sim-crsi-benchmark.svg" alt="Continual skill evolution across models with Khudi SIM: target held-out and source retention" width="840" />
</p>

<!-- crsi:start -->
### Codex (GPT-6.3 Astra) → Codex (GPT-6.2 Sol) (`release-v1` → `release-v2`, 2026-12-23)
Source RSI raised held-out `release-v1` from **0%** to **100%**. Target continuation used 3 rounds × 2 candidates/round with deterministic Python verifiers:

| Condition | Target Held-Out (Before) | Target Held-Out (After) | Target Gain | Source Retention (After) |
|---|---|---|---|---|
| Cold Start (`H_0`) | 8.3% | 100.0% | +91.7% | 0.0% |
| Skill Transfer (`H_S`, No SIM) | 0.0% | 100.0% | +100.0% | 90.0% |
| Problem-Only Memory | 0.0% | 100.0% | +100.0% | 80.0% |
| **Full Khudi SIM (`H_S` + `sim.json`)** | 0.0% | 100.0% | +100.0% | 80.0% |
<!-- crsi:end -->

**How to read this pilot.** These are historical scores from a single transfer experiment. All variants reached the target ceiling. The cold start never received the source skill, so its source score cannot measure forgetting. The verifier also accepted a wrong release ID and swapped observed and permitted latency in a follow-up check. We cannot infer that carrying edit history improves the next skill or that Khudi improves its own editing process.

## What these numbers leave out

The gap is large partly because of what is being compared. Without Khudi the AI has no way to know about Ana's migraines, so the left-hand column shows how often ordinary good sense happens to match Maya's taste. A different list of preferences would give a different gap.

There are a few more things worth knowing before you quote it:

- **Short flat files can tie Khudi.** Our 4-arm ablation in [ablation.py](ablation.py) now directly measures Khudi against flat `AGENTS.md` and bare rules. At 60 short bullets (~6 KB), a flat `AGENTS.md` tied Khudi on accuracy; at 300 entries (24.5 KB vs Khudi's 7.98 KB cap) with reversals and boundary exceptions, Khudi beat both flat `AGENTS.md` and bare rules.
- **The first test (`memory.py`) uses a short log.** All twelve preferences fit at the start of every chat. The 300-entry ablation (`ablation.py`) tests a real AI against 300 entries; `scale.py` tests up to 500 entries without an AI.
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
python3 benchmarks/ablation.py --go --noise 300 --runs 3  # 4-arm ablation vs AGENTS.md and bare rules
python3 benchmarks/sim_crsi.py --go                       # continual skill evolution with sim.json
python3 benchmarks/chart.py                               # regenerate all charts and README tables from JSONL
```

The preferences and the requests are at the top of [memory.py](memory.py). Swapping in your own is the most useful thing you can do with it.
