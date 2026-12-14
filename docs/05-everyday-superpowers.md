# 05 · Everyday Superpowers: Codex, Research, Writing & Calm Briefs

Memory and Dreaming make an AI know you better over time, yet most people fall in love with Khudi because of what it unlocks in everyday life. Built-in domain packs handle the areas where ordinary chatbots either bluff, waste hours, or steal your calm: keeping real relationships warm, checking science properly, writing clear human emails, triaging inboxes, and protecting your schedule.

## 1. Social Codex & the 5-Stage Social Capital Loop (`packs/codex` + `packs/social-capital-loop`)

Important introductions and thoughtful follow-ups rarely fall apart because you stopped caring. They slip because contacts live scattered across browser tabs, email threads, event flyers, and phone notes.

Khudi ships a private SQLite relationship graph (`codex.sqlite`) that keeps your social memory calm, cited, and strictly under your control. Start by initialising it once:

```bash
khudi codex init
```

Every write in Codex and the Social Capital Loop follows strict integrity rules:

* **Provenance on every record (`--source`):** whether you add a person, an organisation, an event room, a weighted connection edge, or a catch-up note, Khudi requires where the fact came from (`chat`, an event note, or a URL). Re-adding an existing person or room never clobbers `VERIFIED` state or existing fields.
* **Five explicit loop stages (`Warmth`, `Proof`, `Bridge`, `Option`, `Win`):**
  * **Warmth** separates one-way `engaged` signals from two-way `warmth` (`warmth >= 2` requires sourced evidence, never an unsourced guess).
  * **Proof** is its own verified gate (`candidate` to `confirmed`) backed by links, screenshots, or citations.
  * **Bridge** separates raw `exposure` (`signal`), recommendations (`recommended`), proposed routes (`offered`), actual `intros_made` (`made`), and `accepted` (never counting shared attendance alone as a warm intro).
  * **Option** (`offered`, `agreed`, `booked`, `attended`) and **Win** (`landed`) distinguish confirmed opportunities and landed outcomes from raw `spotted` rooms or unconfirmed pipeline noise.

<p align="center">
  <img src="assets/diagrams/social-capital-loop.svg" alt="The 5-Stage Social Capital Loop: Warmth, Proof, Bridge, Option, Win" style="max-width: 100%; border-radius: 8px;" />
</p>

<details>
<summary>Editable Mermaid source</summary>

```mermaid
flowchart LR
    W["1) Warmth<br/>Two-way relationships<br/>(warm vs one-way engaged)"] --> P["2) Proof<br/>Work & attendance<br/>(candidate -> confirmed)"]
    P --> B["3) Bridge<br/>Visibility, routes & intros<br/>(signal · recommended · offered · made · accepted)"]
    B --> O["4) Option<br/>Bookers & open rooms<br/>(offered · agreed · booked · attended)"]
    O --> N["5) Win<br/>Confirmed outcomes<br/>(landed)"]
    N -->|"feeds Warmth again"| W
```

</details>

| Stage | Status words mapped here | Never claim without extra proof |
| :--- | :--- | :--- |
| **Warmth** | Two-way `warm` vs one-way `engaged` | 1st-degree connection or passive like = `warm` |
| **Proof** | `candidate` -> `confirmed` | Scraped link or candidate capture = confirmed proof |
| **Bridge** | `signal`, `recommended`, `offered`, `made`, `accepted` | Mention = intro; `offered` = `made`; `accepted` = meeting held |
| **Option** | `offered`, `agreed`, `booked`, `attended` (`spotted` excluded) | Raw `spotted` room = warm Option; `booked` = `attended` |
| **Win** | `landed` (plus `unknown`/`pending` on unresolved items) | Invite, booked call, or follower spike = Win |
* **Honest unknowns:** unverified or unknown metrics render as an explicit dash marker with a reason, never as a misleading `0`.
* **Candidate-vs-confirmed stages (`stage-set` / `stage-confirm`):** agent proposals stay candidates until you confirm them.
* **Dijkstra warm routes & privacy (`intro`, `forget`, `snapshot`):** `khudi codex intro` computes shortest weighted `knows` paths (depth-1 weight `1.0`, depth-2 weight `3.0`, excluding `member_of` edges). `khudi codex forget` hard-deletes the person (including merged duplicates and `history` PII under `PRAGMA secure_delete = ON`) and stores a per-DB salted hash in `dnc_hash`. When syncing across devices with Syncthing, `khudi codex snapshot` creates a verified atomic copy in `snapshots/codex-latest.sqlite`.

Here is how a real week with Codex looks:

1. **After meeting someone:** tell your AI *"Log that I met Maya Lin at Civic Meetup on 14 September, source: chat"* (`person-add`, `room-add`, `touch`, plus `proof-add` / `proof-verify` for photos or citations).
2. **Before walking into a meeting:** ask *"Give me a one-page brief on Maya Lin"* (`khudi codex brief "Maya Lin"`).
3. **When looking for a warm introduction:** ask *"Find my warmest intro path to Jordan Patel"* (`khudi codex intro "Jordan Patel"`).
4. **When checking who drifted:** ask *"Show me gaps in my Codex"* (`khudi codex gaps`), or open the **3-pane Master-Detail Codex Workspace** (`/codex/`) and **Social Loop** view (`/social/`) in `khudi ui`.

## 2. Consensus Research & Primary Verification (`packs/consensus-research` + `agent/verify-first`)

When you ask an ordinary AI *"Does magnesium threonate actually help sleep?"* or *"Which strength programme works best?"*, it often blends podcast chatter, supplement marketing, and outdated abstracts into one confident paragraph.

Pairing **`consensus-research`** with **`verify-first`** stops that habit:

* On empirical questions across medicine, nutrition, psychology, sleep, fitness, climate, or economics, Consensus Research steers your AI toward **Consensus (`consensus.app`)** and primary scholarly indexes (OpenAlex, PubMed, Semantic Scholar, Cochrane, Crossref) using neutral, non-leading queries.
* It ranks **systematic reviews and human randomised controlled trials** above mouse studies, anecdotes, or blog posts, notes approximate sample size and study limits, and always names the strongest null or dissenting finding.
* `verify-first` reinforces the same discipline in engineering and daily research: trace end-to-end before claiming, run real code and tests after the final edit, check positive controls, date volatile facts, and verify primary URLs.

## 3. Clear Writing & Outbox Gates (`agent/clear-writing` + `agent/outbox-and-gates`)

Good writing outward needs two qualities that rarely live in the same prompt: crisp **ASD-STE100 clarity** (short sentences, active voice, concrete nouns, zero filler) paired with **DEAR/AAA narrative and empathy** when human stakes or disagreements are involved.

* **`clear-writing`:** routes between three clean voice lanes, applies recipient overlays when appropriate, uses **Operational Pack** format for schedules and invoices, and uses **DEAR/AAA** prose in your natural voice for negotiations or boundaries.
* **`outbox-and-gates`:** enforces material send gates (draft-only until you approve the exact text, never sending DMs in your name), tracks dual task clocks (`Wait:` and `Follow-up:`), checks blind-reader hygiene so internal memory jargon never leaks outward, and formats clean HTML wrappers when composing mail.

## 4. Inbox Triage, Morning Brief & Calendar Loops (`packs/inbox-triage`, `packs/morning-brief`, `packs/calendar-and-loops`)

Your attention is finite, so Khudi splits daily operations into three focused packs:

* **`inbox-triage`:** asks *"room, person, body, bill, or mill?"*, protects five human lanes, enforces the unread doctrine (`Protect != leave unread`), checks false-zero queries (*"200 is not proof"*), and uses safe one-click header unsubscribes (`mailto:` stays a draft/send, never scraping HTML bodies; RFC 8058 POST-then-GET under the hood).
* **`morning-brief`:** delivers a crisp 5-line brief (`Need you / Opportunity / Relationship / Events / Parked`, using `none` if empty), respects your quiet hours (starter example: `21:30–05:05`), and keeps scheduled pulses strictly delta-only.
* **`calendar-and-loops`:** applies clear clash verdicts and manages `brain/open-loops.md` (**Live tasks** tier) using explicit state statuses (`TICKETS`, `HUNT`, `SHOOT`, `BUY`, `DIARY`, `SEND`, `WAIT`, `DONE`, `QUALIFIED OUT`), keeping personal domain routines cleanly inside your **Private** `brain/skills/` folder rather than polluting **Shared** defaults.

Once you feel how these built-in packs save time and noise, the natural next step is shaping Khudi around your exact projects and workflows. That is the subject of [Chapter 06 · Making It Yours: Layers, Tools & Skill Migration](06-making-it-yours.md).
