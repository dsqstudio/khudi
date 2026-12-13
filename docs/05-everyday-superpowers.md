# 05 · Everyday Superpowers: Codex, Research, Writing & Attention

Memory and Dreaming make an AI know you better over time, yet most people fall in love with Khudi because of what it unlocks in everyday life. Four built-in packs handle areas where ordinary chatbots either bluff, waste hours, or steal your calm: keeping real relationships warm, checking science properly, writing clear human emails, and protecting your attention.

## 1. Social Codex & the Social Loop (`packs/codex`)

Important introductions and thoughtful follow-ups rarely fall apart because you stopped caring. They slip because contacts live scattered across LinkedIn tabs, email threads, event flyers, and phone notes.

Khudi ships a private SQLite relationship graph (`codex.sqlite`) that keeps your social memory calm, cited, and strictly under your control. Start by initialising it once:

```bash
khudi codex init
```

Every write in Codex carries two built-in guardrails:

* **Provenance on every record (`--source`):** whether you add a person, an organisation, an event room, a weighted connection edge, or a catch-up note, Khudi requires where the fact came from (`chat`, an event note, or a URL) so your notes never fill with unverified folklore.
* **Candidate-vs-confirmed stages (`stage-set` / `stage-confirm`):** when an agent proposes moving someone from `met` to `active` or logging an `outcome`, the change stays a **candidate** until you inspect and confirm it.

Here is how a real week with Codex looks using plain requests (or running `khudi codex` directly):

1. **After meeting someone:** tell your AI *"Log that I met Maya Lin at Civic Meetup on 14 September, source: chat"* (`person-add`, `room-add`, `touch`).
2. **Before walking into an event:** ask *"Give me a pre-room brief on who will be at Founders Breakfast and who I already know there"* (`khudi codex brief`).
3. **When looking for a warm introduction:** ask *"Find my warmest intro path from me to Jordan Patel"* (`khudi codex intro`), which computes shortest weighted routes across your real ties using Dijkstra's algorithm.
4. **When checking who drifted:** ask *"Show me gaps in my Codex"* (`khudi codex gaps`) to see contacts with no warm route yet, or open the **6-tab Codex Explorer** (`http://127.0.0.1:8420/codex/`) and **Social Loop** view (`/social/`) in `khudi ui`.
5. **Privacy and Do-Not-Contact (`dnc-add`, `forget`):** if you ever want someone erased cleanly without accidentally re-importing them later, `khudi codex forget` deletes their record and stores a one-way salted hash in `dnc_hash` so future bulk CSV/JSONL imports fail closed and skip them automatically.

## 2. Consensus Research & Primary Verification (`packs/consensus-research` + `agent/verify-first`)

When you ask an ordinary AI *"Does magnesium threonate actually help sleep?"* or *"Which strength programme works best?"*, it often blends podcast chatter, supplement marketing, and outdated abstracts into one confident paragraph.

Pairing **`consensus-research`** with **`verify-first`** stops that habit:

* On empirical questions across medicine, nutrition, psychology, sleep, fitness, climate, or economics, Consensus Research steers your AI toward **Consensus (`consensus.app`)** and primary scholarly indexes (OpenAlex, PubMed, Semantic Scholar, Cochrane, Crossref) using neutral, non-leading queries.
* It ranks **systematic reviews and human randomised controlled trials** above mouse studies, anecdotes, or blog posts, notes approximate sample size and study limits, and always names the strongest null or dissenting finding.
* `verify-first` reinforces the same discipline outside science: open primary documents before summarising, date volatile facts, and verify clickable URLs rather than guessing from compressed notes.

## 3. Clear Writing (`agent/clear-writing`)

Good writing outward needs two qualities that rarely live in the same prompt: crisp **ASD-STE100 clarity** (short sentences, active voice, concrete nouns, zero filler) paired with **DEAR/AAA narrative and empathy** when human stakes or disagreements are involved.

Inside `agent/clear-writing/`:

* **Operational Pack mode** handles schedules, invoices, confirmations, and structured updates with a clear headline ask, short actions, and clean chronological detail.
* **Negotiation / Strategic Ask mode** drops internal headings and writes in your natural first-person voice, calmly holding both sides (Describe, Express, Assert one clear path, Reinforce mutual benefit) and framing constraints with Acknowledge, Align, and Assure (AAA).
* **Hard outbound safety:** your AI never hits send behind your back, never sends DMs in your name, strips internal memory jargon (`blind-reader` hygiene), and waits until you read and approve the exact final draft.

## 4. Calm Attention & Everyday Life (`packs/calm-attention`, `smart-shopper`, `groceries-and-meals`)

Your attention is finite, so Khudi treats every chat message and briefing like precious real estate:

* **Readable on a phone (`calm-attention`):** chat briefings skip wide Markdown tables in favour of crisp labelled bullets, lead with what changed today (`deltas only`), ground schedules in a ±4 day horizon, and treat social feeds or connected inboxes strictly **eyes-only** unless you ask to draft a reply.
* **Fewer, better purchases (`smart-shopper`):** checks repairability, total cost of ownership, and real-world compromises instead of affiliate hype, then parks non-urgent wants on `open-loops.md` for a 48-hour cooling pause (`--focus work` pauses this pack).
* **Practical kitchen runs (`groceries-and-meals`):** builds pantry-first, aisle-grouped shopping lists and leans into fast, affordable high-protein vegan batch staples (`--focus work` also pauses this pack).

Once you feel how these built-in packs save time and noise, the natural next step is reshaping Khudi around your exact projects and workflows. That is the subject of [Chapter 06 · Making It Yours: Profiles, Tools & Custom Packs](06-making-it-yours.md).
