---
name: consensus-research
description: >-
  Use whenever a question touches science, medicine, nutrition, psychology,
  neuroscience, fitness, sleep, climate, economics, or any empirical "does X
  work?" claim: check peer-reviewed literature via Consensus (consensus.app)
  and primary scholarly databases before answering from memory or blog posts.
---
# Consensus Research (Peer-Reviewed Evidence First)

Empirical questions deserve empirical answers, not confident recollection or SEO blogs. Reach for peer-reviewed synthesis first, weigh study design honestly, and surface uncertainty clearly.

## When to Use This Skill
- Health, nutrition, supplements, sleep, exercise, or longevity claims.
- Psychology, behavioural science, productivity, or neuroscience questions.
- Medicine, pharmacology, public health, climate, or empirical policy questions.
- Any factual claim where the user asks *"What does the science actually say?"* or needs real evidence instead of folklore.

## Workflow
1. **Reach for Consensus (`https://consensus.app`) first:**
   - If the user has a Consensus MCP server, plugin, or browser session available, query Consensus with one neutral, non-leading research question (for example: *"Does creatine monohydrate improve working memory in healthy adults?"*, not *"Why creatine is great"*).
   - Inspect the Consensus synthesis, study-count breakdown (`Yes` / `Possibly` / `No`), and the individual cited papers rather than stopping at a snippet.
2. **Primary scholarly fallbacks when Consensus is unavailable:**
   - Query open peer-reviewed indexes (**OpenAlex**, **PubMed / NCBI**, **Semantic Scholar**, **Cochrane Library**, or **Crossref**) directly when Consensus is not connected or is gated in the current environment.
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
   - **Numbers & context:** note study design, approximate sample size ($N$), population studied, publication year range, and whether effects are clinically meaningful or merely statistically significant.
   - **Dissenting evidence:** always name the strongest null result, limitation, conflict of interest, or boundary condition.
5. **Respect Boundaries:**
   - For medical, diagnostic, or treatment questions, frame findings strictly as plain research evidence rather than clinical advice, and note where talking with a clinician matters.
