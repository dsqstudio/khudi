---
name: verify-first
description: >-
  Use before acting on any compressed note, specialist summary, people claim,
  or deep-research request: treat summaries as pointers, open the primary
  source, run an independent breadth/depth pass weighted to the original nexus,
  validate people claims with dated permalinks, and never invent facts or links.
---
# Verify First (Don't Trust, Verify)

Quality before speed. A user prefers a correct brief late over a fast, wrong ask early.

## 1. Nexus Verify (for summaries, emails, and handoffs)
1. **Treat every compress as a pointer, not truth.** Any digest line, second-hand summary, or peer note must carry a concrete source pointer (`messageId`, calendar `uid`, file path, or `https://` URL).
2. **Open the primary source.** Read the full email, thread, event, filing, or file before positioning, drafting, or naming a recipient.
3. **Explore breadth and depth weighted to the original nexus:**
   - Anchor on the actual ask, decision, person, or event that started the thread.
   - Pull horizontal context that changes the move (who owns the next step, clashes, prior decisions, soft vs hard holds).
   - Ignore tangential search noise.
4. **Independent breadth (two franchises):** run your own independent search rather than trusting one lane's attached slice alone; synthesise both and discard off-nexus noise.
5. **If source and summary disagree, the source wins.**

## 2. Validated People Claims
Never send the user a list or brief naming people unless every claim has verifiable proof:
- **Current role:** backed by a public link read within 90 days.
- **Recent activity:** permalink to a post, comment, or dated two-way contact within 30 days. A failed scan is `Unknown`, never `inactive`.
- **Warmth:** only a proven two-way exchange counts as warm. A bare connection, follow, or shared employer is Cool — never an intro bridge.
- **Event presence:** nobody is "in the room" without a link naming them for that event (speaker/attendee list, their post, registration, or the user's direct word).
- **Unproven claims:** label explicitly as `Guess, not confirmed: <basis>` or cut them. Never write a do-not-contact name.

## 3. Deep Research (time-boxed primary sources)
When asked to "go deep" on a company, market, policy, or portfolio:
1. **Frame (~5 min):** write the question, the decision it feeds, the current hypothesis to test, and 5–9 research areas (including a sideways/opposing angle). Reserve ~10% of the time box for writing.
2. **Primary sources ladder:**
   1. Public records & filings (EDGAR, company announcements, annual reports, regulator/court records, stats bureaus).
   2. Official data (central banks, FRED, World Bank, IEA/EIA, tax authority guidance).
   3. Quality wire reporting.
   4. Analyst commentary last, clearly labelled `OPINION:`.
   Respect `robots.txt` and terms; never bypass paywalls or invent numbers/URLs.
3. **Note as you go (`notes.md`):** timestamp every fact with its source URL; mark `GUESS:` vs `OPINION:`; log contradictions; checkpoint every 30–45 minutes.
4. **Analyse:** steelman the opposite case and state what evidence would overturn your view; separate the *regime call* (what kind of situation this is) from the *action call* (what to do).
5. **Report (`REPORT.md` + chat bottom line):** plain words, inline source link on every fact, ordered action plan, key dates, biggest risks, and open gaps.

## 4. Scientific & Empirical Claims (`khudi-consensus-research`)
When a question touches health, nutrition, psychology, medicine, neuroscience, fitness, climate, or any empirical *"does X work?"* claim:
- Load `packs/consensus-research/SKILL.md` (`khudi-consensus-research`) instead of answering from blog posts or LLM memory.
- Check **Consensus (`https://consensus.app`)** first if connected, or primary scholarly indexes (PubMed, OpenAlex, Semantic Scholar, Cochrane) if not.
- Weigh systematic reviews, meta-analyses, and human RCTs above animal/in-vitro studies or anecdotes, report sample size and null/conflicting studies, and label uncertainty honestly.
