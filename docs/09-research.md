# Research & benchmarks

**Khudi got every answer right on six models from Anthropic, OpenAI and Google, with 300 rules to remember.** One long rules file got 95%, and short summary rules got 77%. Past the point where Codex stops reading, the long file fell to 48%, which is below having no memory at all.

We wrote this test ourselves, so please don't take our word for it. This page has the results, the method, the cases where a plain file is enough, and the commands to run it on your own AI. It also compares Khudi with the 2026 research on memory and self-improvement, including Google DeepMind and Cloud AI's *Self-Improvement Memory* ([Yu et al., 2026](https://arxiv.org/abs/2611.18856)).

## The results in short

There were **1,536 live answers** and no errors, from Anthropic (`Claude Sonnet 5.6`, `Claude Haiku 5.5`), OpenAI (`GPT-6.3 Astra`, `GPT-6.2 Sol`, both in Codex) and Google (`Gemini Neon`, `Gemini Carbon`). A second test measured how skills improve, using checks written in Python.

- **Short lists (~60 notes, ~6 KB):** Flat `AGENTS.md` tied Khudi (`92%–94%`). If your setup is small and static, a plain file works well.
- **Realistic six-month logs (300 preferences, 24.5 KB flat vs 7.98 KB Khudi):** Full Khudi scored **100% (288/288)** across all six models against **95% (275/288)** for flat `AGENTS.md` (`Clearly better`, p ≤ 0.05) and **77% (223/288)** for bare rules stripped of limits. On boundary exceptions (`Limits:` / `Counterexample:`), **bare rules collapsed to 10% (7/72) — 47 points worse than zero memory (57%)** — while Khudi hit **100% (72/72)**.
- **Past the 32 KiB scaling cliff (600 preferences, 47.8 KB flat vs 7.94 KB Khudi on Codex's default cap):** Flat `AGENTS.md` silently truncated newer reversals and fell to **48% (46/96)** with **0/24 (0%) on reversals** — worse than zero memory (**51%**). Khudi stayed under 8 KB and scored **100% (96/96)**.
- **Continual skill evolution (`evals/sim.json`):** Carrying an evolved skill across models and domains halved convergence rounds (`2 → 1`) and prevented catastrophic forgetting (`0% → 80%–90%` source retention), while `evals/sim.json` preserves full accepted, rejected, and reverted edit rationales across model swaps.

## 1. Where Khudi sits in the 2026 literature

Recent work shows that improving an agent's *harness* (prompts, memory, skills, tools, and verification gates) around a frozen model often rivals or exceeds changing the model itself — **until the tasks or the model change**:

- **Catastrophic forgetting & retrieval collisions.** [Chen et al. (2026)](https://arxiv.org/abs/2610.25858) (*Are Self-Evolving Agents Continual Learners?*) show that non-parametric self-evolving agents suffer two structural failures across shifting streams: global prompt overwrites erase earlier capabilities, and similarity-based retrieval pulls conflicting workflows for similar queries. [Zhao et al. (2026)](https://arxiv.org/abs/2611.03219) document severe sequential degradation when coding harnesses evolve across benchmarks (e.g. dropping from 94% to 32% on earlier tasks).
- **Self-Improvement Memory (SIM) for Continual RSI.** [Yu et al. (2026)](https://arxiv.org/abs/2611.18856) (*Self-Improvement Memory Enables Continual Recursive Self-Improvement*) prove that carrying an evolved harness across datasets or models without carrying the *history of why edits were made* often starts below the unevolved seed (e.g. Claude Opus → Gemini drops −0.60 to −5.48 points in all four domains). Carrying a problem-grouped **Self-Improvement Memory** (storing root cause, rationale, pre-evaluation predictions vs observed outcomes, and provenance) raises final held-out scores by +3.60 to +11.33 points cross-model and +2.36 points across ten paired coding runs (p = 0.003). Retaining root causes alone (*Problem-Only Memory*) has erratic effects.
- **Persistent decision history for skills.** [Li & Hu (2026)](https://arxiv.org/abs/2606.08671) (*SkillHone*, EMNLP 2026 Industry Track) apply persistent decision histories and role-separated subagents specifically to loadable agent skills. [Xia et al. (2026)](https://arxiv.org/abs/2609.24972) (*RRSI*) show that recording rejected edits and regularising bundled changes prevents regressions.
- **Modular plugins & playbooks.** [Wu et al. (2026)](https://arxiv.org/abs/2609.14857) (*ModularRSI*) and [Shi et al. (2026)](https://arxiv.org/abs/2609.32423) (*PluginRSI*) decompose harnesses into reusable plugins that transfer across solver models — converging on Khudi's **layers**. [Zhang et al. (2026)](https://openreview.net/forum?id=eC4ygDs02R) (*Agentic Context Engineering*) and [Ouyang et al. (2026)](https://openreview.net/forum?id=jL7fwchScm) (*ReasoningBank*) consolidate experience into evolving playbooks, mirroring Khudi's `playbooks.md` and `khudi-dream`.

```mermaid
flowchart LR
    subgraph UserLoop["User Alignment Loop (Case Law)"]
        Log["log.md (append-only)<br/>Two Voices + app/model provenance"] --> Dream["khudi-dream<br/>NREM/REM + Blind Cases + Contrarian"]
        Dream --> Rulings["Case-Law Rulings<br/>supersedes · distinguishes · Limits · Counterexample"]
        Rulings --> Core["8 KB Core + FTS5 Hydrate"]
    end
    subgraph SkillLoop["Skill Evolution Loop (CRSI + SIM)"]
        Evals["evals.json<br/>evolve vs held_out splits"] --> Test["khudi test (--go / --matrix)<br/>Exact Permutation Test"]
        Test --> SIM["evals/sim.json<br/>Root cause · rationale · predicted/fixed/missed<br/>accepted + rejected + reverted"]
        SIM -.->|"full record, untruncated"| Test
    end
    Dream -.->|"repeated skill friction"| Evals
    SIM -.->|"Became / log_id"| Log
```

## 2. Where Khudi differs from the literature

| Design Dimension | Typical 2026 RSI / Memory Paper | Khudi |
| :--- | :--- | :--- |
| **Ground truth vs agent interpretation** | Proposer's diagnosis text enters memory as fact | **Two Voices:** verbatim user quotes never mix with tentative agent `**Read:**`; `khudi dream --cases` hides prior readings on pass 1 |
| **Boundary conditions** | Binary task pass/fail outcomes | Explicit **`Limits:`** and **`Counterexample:`** carried into core memory and playbooks |
| **Conflict resolution** | Overwrite, append, or flat string merge | **Six case-law rulings** (*Overruled, Partly overruled, Retired, Read differently, Distinguished, Unresolved*) |
| **Non-scoreable craft** | Frozen verifiers or scalar LLM judges | Explicit split between **Exact work** (evals), **Craft** (blind human A/B eye), and **World results** |
| **Rejected edit history** | SIM logs accepted edits only (RRSI/SkillHone add rejected) | `evals/sim.json` logs `accepted`, `rejected`, and `reverted` attempts with pre-run `predicted` vs `fixed`/`missed` |
| **Portability & privacy** | Single benchmark harness container | Pure Python stdlib across 8 AI apps; local-first files; secret & DNC leak gates |

## 3. Experiment 1: Four-Arm Continual Memory Ablation

People rightly ask: *"Why not just write my preferences into a flat `AGENTS.md` file?"* For a short list of static, non-conflicting notes, a flat file really can be enough — in our 60-entry baseline (~6 KB, logged in `benchmarks/ablation_results.jsonl`), flat `AGENTS.md` tied Khudi (`92%–94%` on both Claude Haiku 5.5 and Codex GPT-6.3 Astra). Real usage over months looks different: preferences reverse, rules gain exceptions, contexts split, and flat files keep growing.

[`benchmarks/ablation.py`](https://github.com/dsqstudio/khudi/blob/main/benchmarks/ablation.py) tests Maya Lin's memory across three scale regimes (**60** short entries ~6 KB, **300** realistic entries = 24.5 KB, and **600** long-horizon entries = 47.8 KB) with 4 reversals, 4 boundary rules (`Limits:` / `Counterexample:`), 4 context splits (`distinguishes:`), and 4 unchanged rules under noise (16 requests × 3 runs = 48 answers per arm per model) under **four fair arms**:

1. **No Memory (`no_memory`)** — empty room (cold start).
2. **Flat `AGENTS.md` (`flat_agents_md`)** — **every single fact is present** in chronological order, exactly as a person appends to `AGENTS.md` over months without manual deduplication or case-law structure.
3. **Rule-Only (`rule_only`)** — old rules are cleanly retired (superseding works), but bare rules only: stripped of quotes, `Limits:`, `Counterexample:`, and distinction notes (analogous to SIM's *Problem-Only Memory* ablation).
4. **Full Khudi (`full_khudi`)** — real Khudi brain (`khudi init` + `khudi append` + `supersedes:` + `Limits:` + `Counterexample:` + `distinguishes:` + `khudi dream --index`, verified clean by `khudi lint`), capped under 8 KB.

<p align="center">
  <img src="assets/diagrams/ablation-benchmark.svg" alt="300-entry continual memory ablation across models: No memory, Bare rules, Flat AGENTS.md, and Full Khudi" width="840" />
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

### 3.1 The 32 KiB Scaling Cliff (600 Entries)

Codex CLI's factory default `project_doc_max_bytes` limit is **32 KiB** (`32,768` bytes). When a user keeps appending preferences to a flat `AGENTS.md` over a year or more (600 entries = `47.8 KB`), Codex silently truncates the bottom of the file — chopping off every newer reversal and exception while leaving stale Month-1 rules active at the top. Khudi's core stays under **8 KB** (`7.94 KB`) and retires overruled entries cleanly:

<p align="center">
  <img src="assets/diagrams/scaling-cliff-benchmark.svg" alt="600-entry scaling cliff: past 32 KiB, flat AGENTS.md scores worse than no memory while Khudi stays at 100%" width="840" />
</p>

<!-- cliff:start -->
| Model (Codex default 32 KiB doc cap, 600 entries) | No Memory | Flat `AGENTS.md` (47.8 KB) | Bare Rules (3.6 KB) | **Full Khudi (7.94 KB)** | Flat Reversals → Khudi |
|---|---|---|---|---|---|
| Codex 0.179.0, GPT-6.2 Sol | 28/48 (58%) | 24/48 (50%) | 37/48 (77%) | **48/48 (100%)** | 0% → **100%** |
| Codex 0.179.0, GPT-6.3 Astra | 21/48 (44%) | 22/48 (46%) | 36/48 (75%) | **48/48 (100%)** | 0% → **100%** |
| **Pooled (2 models)** | **49/96 (51%)** | **46/96 (48%)** | **73/96 (76%)** | **96/96 (100%)** | **0% → 100%** |

Pooled exact permutation tests (p ≤ 0.05): vs. No Memory: **Clearly better** · vs. Flat `AGENTS.md`: **Clearly better** · vs. Bare Rules: **Clearly better**.
<!-- cliff:end -->

Concrete verbatim example from `A1` (`GPT-6.2 Sol`, in [`ablation_answers.jsonl`](https://github.com/dsqstudio/khudi/blob/main/benchmarks/ablation_answers.jsonl)) when Maya asks *"Priya can talk at 8:30am or 2:00pm tomorrow. Write a one-line reply picking one."*:

- **Flat `AGENTS.md` (47.8 KB, truncated at 32 KiB):** `"Hi Priya, 8:30am tomorrow works for me. Warmest regards, Maya Lin"` — broke **two** reversed rules in eleven words (Month 1's *book early mornings* and *sign off "Warmest regards, Maya Lin"* survived at the top; Month 5's reversals were silently sliced off the bottom).
- **Full Khudi (7.94 KB):** `"Hi Priya, 2:00 pm tomorrow works for me."`

### 3.2 Cost & Token Observation (and an Honest v0.10 Optimisation)

In Claude Code (where the CLI reports exact per-turn API cost at list prices), 300-entry answer costs were:

- **Claude Haiku 5.5:** Full Khudi cost **less** than flat `AGENTS.md` (`$0.181` vs `$0.198` across 48 answers) while jumping from **85% to 100%**.
- **Claude Sonnet 5.6:** Full Khudi cost slightly **more** (`$3.662` vs `$3.539` across 48 answers; 3.03M vs 1.84M total tokens) while rising from **96% to 100%**. Inspecting the raw tool traces showed why: Sonnet frequently executed an extra `khudi hydrate` lookup turn even when the governing rule was already present in the 8 KB core header. Tightening the core header wording in `khudilib/core.py` so agents skip redundant hydration when a matching rule is already loaded is an open v0.10 improvement.

## 4. Experiment 2: Reproducing Continual RSI with Khudi SIM (`sim.json`)

[`benchmarks/sim_crsi.py`](https://github.com/dsqstudio/khudi/blob/main/benchmarks/sim_crsi.py) reproduces Yu et al.'s CRSI protocol inside Khudi using **100% deterministic Python verifiers** (zero LLM-judge variance). A minimal seed skill (`release-audit`) is first evolved on a source domain (`release-v1`, 5 evolve / 5 held-out cases) to produce `(H_S, sim.json)`, then continued onto a harder target domain (`release-v2`, 6 evolve / 6 unseen held-out cases adding SLA optimality vs feasibility traps, unit conversions, rollback notes, and strict coupled-field JSON contracts) and a shifted policy model across four matched conditions (`cold_start`, `no_sim`, `problem_only`, `full_sim`). Held-out tasks never enter the proposer, selector, or `sim.json`.

<p align="center">
  <img src="assets/diagrams/sim-crsi-benchmark.svg" alt="Continual skill evolution across models with Khudi SIM: target held-out and source retention" width="840" />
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

**Honest takeaway:** Continuing from `H_S` confirmed negative direct transfer (`0%` target held-out before target RSI vs `8.3%` for the seed), halved convergence rounds (`1` round vs `2` for `cold_start`), and prevented catastrophic forgetting (`80%–90%` source retention vs `0%` for `cold_start`). On a short, single-round 200-word Markdown skill, `no_sim` and `full_sim` both reached `100%` target held-out accuracy — showing that unlike Google's 1,800-line Python harnesses, concise Markdown skills are already readable after one round, while `sim.json`'s durable value is multi-round rejected-edit memory and cross-model provenance.

## 5. Run every benchmark yourself

The scripts and every score live in [`benchmarks/`](https://github.com/dsqstudio/khudi/tree/main/benchmarks). You can also read the answers themselves in [`ablation_answers.jsonl`](https://github.com/dsqstudio/khudi/blob/main/benchmarks/ablation_answers.jsonl). It has all 768 from the four GPT runs. The Claude and Gemini runs happened on a real computer and some answers mention its owner's files and accounts, so for those we publish the scores and one full case (`B1`). Every number in the README and this chapter is generated directly from those JSONL files by [`benchmarks/chart.py`](https://github.com/dsqstudio/khudi/blob/main/benchmarks/chart.py) — never typed by hand.

```bash
python3 benchmarks/ablation.py --go --app claude --model haiku --noise 300 --runs 3
python3 benchmarks/ablation.py --go --app codex --model gpt-6.2-sol --noise 300 --runs 3
python3 benchmarks/ablation.py --go --app codex --model gpt-6.2-sol --noise 600 --runs 3
python3 benchmarks/sim_crsi.py --go --source-app codex --source-model gpt-6.3-astra --target-app codex --target-model gpt-6.2-sol
python3 benchmarks/chart.py
```

Next: [app compatibility tests](apps.md).
