---
name: research
description: >-
  Use when a question touches science, health, food, sleep, fitness,
  psychology, neuroscience, climate, economics, or any claim that something
  works. Checks peer-reviewed studies through Consensus (consensus.app) and
  primary databases before answering, weighs them on the evidence ladder, and
  says how strong they are.
---
# Research: what the evidence says

Empirical questions deserve peer-reviewed evidence rather than confident recollection, anecdotes, or SEO blogs. Reach for scholarly synthesis first, weigh study design honestly, and surface uncertainty and dissenting evidence clearly.

---

## 1. When to Use This Skill
- Health, nutrition, supplements, sleep, exercise, or longevity claims.
- Psychology, behavioural science, cognition, or neuroscience questions.
- Medicine, pharmacology, public health, climate, or empirical policy questions.
- Any factual claim where the user asks *"What does the science actually say?"* or needs real primary citations.

---

## 2. Workflow

1. **Find the strongest starting papers with Consensus.** Use an existing
   connector, plugin or signed-in browser. Ask a neutral question with a
   population, comparison and outcome. Never send identifying details.
   Open the records behind the synthesis (use `fetch` after `search` where
   available). Report meter figures only if actually shown. If unavailable,
   mention once that they can ask Khudi to set up Consensus. Leave their
   settings alone and proceed with OpenAlex, PubMed or Crossref.
2. **Expand with OpenAlex even when Consensus worked.** Choose one to three
   directly relevant studies or reviews. For each confirmed DOI run
   `khudi run research openalex DOI`. Match title, year and DOI. Follow
   references back to original evidence and newer citations forward to
   replications, contrary findings and corrections. Search separately for
   null results. The sample favours highly cited references and recent citing
   works. A citation alone says nothing about agreement. If a tool fails,
   report the missing step and use another index. Never imply a search ran.
3. **Verify the evidence.** Deduplicate by DOI and study population. Check
   retraction notices and open the methods and results supporting each
   material claim. Flag abstract-only access. Cite the paper beside the
   claim. Apply the study design appropriate to the question. For example,
   for a causal intervention question consider this order:
   1. **Systematic reviews & meta-analyses** of human RCTs (especially Cochrane or preregistered reviews).
   2. **Randomised controlled trials (RCTs)** with adequate sample size, blinding, and active controls.
   3. **Prospective cohort & longitudinal studies** (useful for long-term risk; check confounding).
   4. **Cross-sectional / observational surveys** (correlation only; never phrase as causal).
   5. **Animal, in-vitro, or mechanistic studies** (hypothesis-generating only; clearly mark non-human).
   6. **Expert opinion, case series, or anecdotes** (lowest weight; never dress up as consensus).
4. **Report What Actually Matters:**
   - **Verdict label:** classify plainly as *strong consensus*, *moderate / emerging*, *mixed or inconclusive*, *weak / preliminary*, or *contradicted by trials*.
   - **Numbers & context:** report study design, approximate sample size ($N$), population studied, publication year range, and whether effects are **clinically meaningful** or merely statistically significant.
   - **Dissenting evidence:** always name the strongest null result, limitation, conflict of interest, or boundary condition.
5. **Respect Boundaries:**
   - For medical, diagnostic, or treatment questions, frame findings strictly as research evidence rather than clinical advice, and note where consulting a qualified clinician matters.

---

## 3. A big question that is not about science

For a market, a company, a policy, or a large purchase, there may be no study to find. Work like this:

1. Write down the question, the decision it feeds, and what you believe now. The research exists to test that belief.
2. Split it into five to nine areas. Include one that looks sideways, such as tax, law, history, or the opposite case.
3. Go down this ladder: public records and filings, official statistics, quality reporting, then commentary, labelled as opinion.
4. Keep notes with a source on every fact. Mark guesses. Contradictions are often where the insight is.
5. Every half hour or so, write three lines on what you believe now and why. Then go where the evidence is thin.
6. Argue the opposite as well as you can. Say what evidence would change your mind.
7. Report the bottom line, what you would do, the evidence, what would change it, the biggest risks, and what you could not find.

If they gave you a time limit, use all of it. Keep about a tenth for writing.

**Show the real options, then choose one.** Give the trade-off for each and say what you would do and why. Never drop an option because of a limit you only guessed. If they are excited, treat that as context, not evidence.

---

## 4. Research Failure-Mode Table

| Failure Mode | What Goes Wrong | Guardrail |
|---|---|---|
| **Leading query bias** | Asking *"Why X works"* skews retrieved abstracts toward positive claims | Phrase every search neutrally (*"Effect of X on Y in adults"*) |
| **Snippet-only reading** | Abstract hype hides tiny $N$, short duration, or methodological flaws | Open the full paper/methods or meta-analysis summary before citing |
| **Mechanistic / animal overclaim** | Treating mouse or cell-culture pathways as proven human outcomes | Label Level 5 explicitly as non-human / hypothesis-generating |
| **Correlation as causation** | Reporting observational cohorts as *"X causes Y"* | Use association language and name likely confounders |
| **Statistical vs clinical confusion** | Highlighting $p < 0.05$ when the absolute effect size is trivial | Report absolute effect size, confidence intervals, and NNT/duration |
| **Single-trial cherry-picking** | Citing one small positive RCT while ignoring null meta-analyses | Anchor on Level 1 systematic reviews first; disclose null trials |
| **Unverified DOIs / meter percentages** | Citing remembered citations or guessed Consensus percentages | Verify every DOI, URL, and figure directly (`khudi-verify` skill) |
| **Blindness to sponsorship / bias** | Missing industry funding or selective outcome reporting | Note funding conflicts, preregistration status, and publication bias |
