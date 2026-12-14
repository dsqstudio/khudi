---
name: consensus-research
description: >-
  Use whenever a question touches science, medicine, nutrition, psychology,
  neuroscience, fitness, sleep, climate, economics, or any empirical "does X
  work?" claim: check peer-reviewed literature via Consensus (consensus.app)
  and primary scholarly databases, weigh the Evidence Ladder, and avoid
  common research failure modes.
---
# Consensus Research (Peer-Reviewed Evidence First)

Empirical questions deserve peer-reviewed evidence rather than confident recollection, anecdotes, or SEO blogs. Reach for scholarly synthesis first, weigh study design honestly, and surface uncertainty and dissenting evidence clearly.

---

## 1. When to Use This Skill
- Health, nutrition, supplements, sleep, exercise, or longevity claims.
- Psychology, behavioural science, cognition, or neuroscience questions.
- Medicine, pharmacology, public health, climate, or empirical policy questions.
- Any factual claim where the user asks *"What does the science actually say?"* or needs real primary citations.

---

## 2. Workflow

1. **Query Consensus (`https://consensus.app`) first:**
   - If a Consensus MCP server, plugin, or browser session is available, ask one **neutral, non-leading question** (for example: *"Does creatine monohydrate improve working memory in healthy adults?"*, never *"Why creatine is great"*).
   - Inspect the synthesis, the study-count breakdown (`Yes` / `Possibly` / `No`), and the individual cited papers — never stop at a summary snippet.
2. **Primary scholarly fallbacks when Consensus is unavailable:**
   - Query open peer-reviewed indexes directly: **OpenAlex**, **PubMed / NCBI**, **Semantic Scholar**, **Cochrane Library**, or **Crossref**.
   - Never fabricate a Consensus meter percentage or cite a DOI, author, or trial you did not actually open and verify (`agent/verify-first/SKILL.md`).
3. **Apply the Evidence Ladder (highest weight first):**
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

## 3. Research Failure-Mode Table

| Failure Mode | What Goes Wrong | Guardrail |
|---|---|---|
| **Leading query bias** | Asking *"Why X works"* skews retrieved abstracts toward positive claims | Phrase every search neutrally (*"Effect of X on Y in adults"*) |
| **Snippet-only reading** | Abstract hype hides tiny $N$, short duration, or methodological flaws | Open the full paper/methods or meta-analysis summary before citing |
| **Mechanistic / animal overclaim** | Treating mouse or cell-culture pathways as proven human outcomes | Label Level 5 explicitly as non-human / hypothesis-generating |
| **Correlation as causation** | Reporting observational cohorts as *"X causes Y"* | Use association language and name likely confounders |
| **Statistical vs clinical confusion** | Highlighting $p < 0.05$ when the absolute effect size is trivial | Report absolute effect size, confidence intervals, and NNT/duration |
| **Single-trial cherry-picking** | Citing one small positive RCT while ignoring null meta-analyses | Anchor on Level 1 systematic reviews first; disclose null trials |
| **Unverified DOIs / meter percentages** | Citing remembered citations or guessed Consensus percentages | Verify every DOI, URL, and figure directly (`agent/verify-first/SKILL.md`) |
| **Blindness to sponsorship / bias** | Missing industry funding or selective outcome reporting | Note funding conflicts, preregistration status, and publication bias |
