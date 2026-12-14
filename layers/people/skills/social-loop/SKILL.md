---
name: social-loop
description: >-
  Use when the user wants to build social capital: follow up with people,
  prepare for a room, see which relationships are warm, log who came, capture
  proof, fill in the weekly scorecard, or review how their community life is
  going. The five-aspect loop (Warmth, Proof, Bridge, Option, Win), with exact
  statuses, freshness limits, source quality, and "do not claim" rules, so
  that nothing is said without evidence.
---
# The social capital loop: momentum backed by evidence

This is how to build genuine **social capital** in communities, without automating outreach or making up warmth. Relationships are not a sales funnel, and people are not leads. The five parts feed one another and come in any order: one good evening can bring Warmth, Proof, and a Bridge at once, and every Win feeds Warmth again.

Each part asks what really happened, and how you know. That is so that an AI never tells someone they have a friend, an introduction, or an opportunity that is not real. The stages below describe the *evidence*, never the person. Most relationships rest happily at Warmth, and that is a good place to be.

> **Database CLI:** Store and query entities, edges, touches, proof artefacts, and snapshots via the `khudi-people` skill (`khudi people`).

## State of Mind

* **Endogenous craft, exogenous tracking.** Showing up in real rooms and shipping honest work belongs to the user. The agent's job is eyes-only observation, verification, logging, and crisp pre-room briefs.
* **Evidence before adjectives.** One real encounter can advance several aspects of the loop, yet remains one underlying event. Never inflate a like into warmth, a booking into attendance, or an invite into a win.
* **Unknown is not zero.** An unchecked feed, truncated list, or missing source stays `unknown` or `—`, never `0` or `landed`.

## Hard Invariants

* **Eyes-only boundary:** Never auto-post, auto-comment, auto-like, send DMs, or send connection invites without explicit same-turn approval for a single named action.
* **Strict vocabularies:** Use only the 10-word status vocabulary, the door lifecycle progression, and the 5 source-quality tiers below. Later status updates reference and supersede the original event key rather than creating a second event.
* **Freshness & proof gates:** Every claim about a person must pass its proof rule and max age in Section 4; otherwise drop it or prefix it with its explicit `Guess:` / `Unknown:` label.
* **Mandatory `--summary` and `--source` on writes:** Always pass `--summary` and `--source` to `khudi people touch` and record verified proof via `khudi people proof-add` / `proof-verify`.

---

## 1. The Five-Stage Loop (`Warmth -> Proof -> Bridge -> Option -> Win`)

Social momentum is non-linear; one real encounter can advance several aspects, yet remains one underlying event:

```mermaid
flowchart LR
    W["1) Warmth<br/>Named two-way relationships<br/>(warm vs one-way engaged)"] --> P["2) Proof<br/>Shipped work & attendance<br/>(candidate -> confirmed)"]
    P --> B["3) Bridge<br/>Visibility, routes & intros<br/>(signal · recommended · offered · made · accepted)"]
    B --> O["4) Option<br/>Warm bookers & open doors<br/>(offered · agreed · booked · attended)"]
    O --> N["5) Win<br/>Confirmed outcomes<br/>(landed)"]
    N -->|"feeds Warmth again"| W
```

- **Endogenous (user's craft & presence):** showing up in real rooms and shipping honest work/proof.
- **Exogenous (eyes-only agent tracking):** observing incoming warmth, verified warm bridges, open doors/options, and confirmed outcomes.

### Stage-to-Status Mapping & "Do Not Claim" Gate

| Stage | Status words mapped here | What it proves | Never claim without extra proof |
|---|---|---|---|
| **1. Warmth** | Separate two-way gate (`warm` vs one-way `engaged`) | Named two-way exchange (`met`, two-way DM/email, call, or replied thread) | 1st-degree connection or one-way like = `warm` |
| **2. Proof** | `candidate` -> `confirmed` *(proof gate)* | Work artefact, photo, or diary capture confirmed by user | Scraped post or candidate file = `confirmed` proof |
| **3. Bridge** | **`signal`**, **`recommended`**, **`offered`**, **`made`**, **`accepted`** | Public mention (`signal`), endorsement (`recommended`), intro offer (`offered`), connecting act (`made`), recipient acceptance (`accepted`) | Mention = intro; `offered` = `made`; `accepted` = meeting held |
| **4. Option** | **`offered`**, **`agreed`**, **`booked`**, **`attended`** *(+ doors `spotted -> invited -> tentative -> booked -> passed\|declined\|done`)* | Warm booker or concrete room access/next step | Every `spotted` room = warm Option; `booked` = `attended` |
| **5. Win** | **`landed`** | Verified landed outcome (panel delivered, grant/contract/stall landed) | Mention, invite, booked call, or follower spike = Win |
| **Any stage** | **`unknown` / `pending`** | Incomplete capture, missing source, or awaiting reply | Unknown = `0` or `landed` |

---

## 2. Exact Vocabularies (Statuses, Doors, Scorecard Cells)

### A. Ten-Word Status Vocabulary (Observations & Access)
Use only these exact status words so events never double-count or inflate progress:

1. **`signal`:** observed public visibility only (mention, tag, repost, passive reaction).
2. **`recommended`:** someone explicitly recommended the user or their work.
3. **`offered`:** someone proposed access, an intro, or a slot (pending action).
4. **`made`:** an actual connecting act happened and is evidenced (`from`, `to`, `via`, source + timestamp).
5. **`accepted`:** recipient(s) accepted the introduction (still **not** a meeting or attendance).
6. **`agreed`:** concrete next step agreed between parties.
7. **`booked`:** room slot, call, or registration confirmed.
8. **`attended`:** source-backed physical or live attendance (never inferred from a booking alone).
9. **`landed`:** confirmed outcome evidenced (panel delivered, contract signed, grant awarded, user-confirmed win).
10. **`unknown` / `pending`:** status not established or waiting on resolution (never coerced to `0` or `landed`).

*(Later status annotations reference and supersede the original event key rather than creating a second underlying event.)*

### B. Door / Room Opportunity Lifecycle
Track rooms and open doors through one strict progression:

```text
spotted -> invited -> tentative -> booked -> passed | declined | done
```

### C. Weekly Scorecard Cells

**Use the date it happened, not the date you found it.** Pass `--at YYYY-MM-DD` when you log something late. If you do not know the date, leave it out of the weekly count. If you could not check everything, write "at least 4, not all checked". Never give a partial count as a total.
Report each unit separately with its exact denominator. Leave any unwired or uncaptured cell as `—` with a plain reason; **never invent `0`**:

| Cell | Definition |
|---|---|
| `W1` | Distinct people with verified `warmth` events in the ISO week |
| `W2` | New follow/connection warmth events where tracked (else `—`) |
| `P1` | Confirmed proof items (`user_confirmed` or `diary_spine` captures) shipped in the week |
| `P2` | Post impressions where directly read and logged (else `—`) |
| `B1` | Mention/visibility events (`exposure`) in the week |
| `B1_comment` | Subset of `B1` occurring in comments |
| `B1_post` | Subset of `B1` occurring in posts/reposts |
| `B2` | Distinct rooms/communities touched in bridge activity |
| `O1` | Live warm `Option` rows (on two-way warm contacts, not cold listings) |
| `N1` | Confirmed `Win` events landed in the week (with outcome proof) |
| `network_adds_21d` | Confirmed new connections added across the rolling 21-day window ending that ISO week |

---

## 3. Five Source-Quality Tiers

Every observation carries `source_ptr` (permalink, mail pointer, or capture path) plus one quality tier:

1. **`direct original read`:** agent read the live original post, thread, header, or event page directly.
2. **`user said`:** user's own verbatim firsthand report (`user-said YYYY-MM-DD`, never an agent paraphrase presented as user's words).
3. **`observed handback`:** user-supplied screenshot, photo capture, or exported artefact inspected directly.
4. **`relay only`:** summarised by another agent or third party without opening the original source. **Never promote a relay to confirmed proof.**
5. **`unknown`:** unverified or missing source. **Never mark `confirmed`.**

---

## 4. Fifteen-Claim Freshness & Proof Table (With Guess Labels)

**Before you show any list that names people:** load what the user has already said about each person, because their word beats any field. Gather proof person by person. Check every claim against the table. If one fails, add proof, label it a guess, or cut it. Never reword it to slip past. Then save what you checked today. A tier, a score, a stage, a job title, or a mutual contact helps you rank. None of them is proof.

Every claim about a person in a brief, list, or card must pass its proof rule and age limit below. If proof is missing or expired, **either drop the claim or prefix it with its explicit Guess / Unknown label**:

| # | Claim (`id`) | Proof Required | Max Age | Label When Proof Is Missing / Stale |
|---|---|---|---|---|
| 1 | **`role`** | Public profile, org directory, or dated role URL showing title + org (job ads excluded) | **90 days** | `Guess (role last seen <date>): …` / `Role unconfirmed: <basis>` |
| 2 | **`in_room`** | Speaker list, attendee list, host page, person's own post, registration, `user-said`, or event photo naming them for that room | Upcoming: **<=14 days** before event (Past: never stale) | `Guess, not confirmed: <basis>` (separate section; never *"meet them there"*) |
| 3 | **`warm`** | Two-way exchange on record (in-person meeting, two-way DM/email thread, call, or comment thread with replies) or user's explicit `"warm"` verdict. One-way reaction/comment with no reply is `engaged` only | **90 days** since last two-way touch (`user` verdict: **180 days**) | `Cool: 1st-degree only, no two-way exchange on record` |
| 4 | **`engaged`** | Permalink to the user's own post + dated inbound reaction or comment | **30 days** (older is history) | `Guess: engagement not on file` |
| 5 | **`bridge`** | Bridge-grade two-way contact with introducer (`met`, `dm`, `user-said`; never a passive like) **plus** a sourced link (`URL` or shared sourced current employer) to the target | **90 days** (same as `warm`) | `Guess: engaged only, not an intro route` / `Guess: no sourced link to target` |
| 6 | **`li_active`** | Permalink (`/feed/update/`, `/posts/`) to a public post, comment, or reaction checked within window (failed scan = `Unknown`, not inactive) | **30 days** | `Unknown: platform activity not checked since <date>` |
| 7 | **`interacted`** | Dated permalink, `user-said YYYY-MM-DD`, mail/DM thread, or event photo | Never stale (must be **dated**) | `Guess: …` (or drop) |
| 8 | **`thread`** | Both inbound and outbound directions checked across mail/DM **today** | **Same day** (`checked YYYY-MM-DD`) | `Thread status unchecked today` |
| 9 | **`award`** | Official URL naming the person and award status (`finalist`, `shortlisted`, `won`) or `user-said` / photo | Finalist: until result date; Win: never stale | `Guess: result not checked since <date>` |
| 10 | **`quote`** | Exact permalink to the post, comment, or message where that person wrote those exact words | n/a | Do not quote; paraphrase with `Guess:` or drop |
| 11 | **`post`** | Inline permalink to the specific post | n/a | `no permalink on file` (never invent a link) |
| 12 | **`angle`** | Every supporting fact inline-cited on the same line | Same as the underlying fact it rests on | `Agent read:` / `Guess:` |
| 13 | **`buyer_fit`** | Passing `role` claim + not excluded (`not_pursuing` / competitor) + explicitly marked as an inference | **90 days** (same as `role`) | `Agent read (unverified role): …` |
| 14 | **`contact`** | Work contact row with `basis` + `source_url` + `seen_at` (never personal mobiles unless self-published) | **365 days** since seen | `Guess (pattern): …` |
| 15 | **`connection`** | Network-add capture or profile showing 1st-degree connection | n/a | Fine as a neutral fact; **never counts as `warm` or `bridge`** |

> **Hooks freshness:** timely conversation openers (`hooks` — media, podcast, talk, panel, new role, report, grant, award, post) expire after **21 days** by default (`fresh_until = date + 21d`) unless refreshed.

---

## 5. Attendance Signals (1–5) & Contact Basis Rank

### A. Attendance Signals (1–5)
A calendar hold or ticket registration alone **never** proves attendance (`booked != attended`). Record `attended` only with one of these 5 signals:
1. **Signal 1 (`li_post`):** public post, comment, or tag about the event within 3 days.
2. **Signal 2 (`li_connect_dm`):** new 1st-degree connection or DM with a room-linked person within 7 days.
3. **Signal 3 (follow-up mail):** direct follow-up email from the organiser or an attendee (not a mass newsletter).
4. **Signal 4 (field note):** contemporaneous field log or diary note.
5. **Signal 5 (`user-said`):** user's firsthand confirmation (or user's event photo).

### B. Contact Basis Rank (Business Details Only, Best First)
Rank outreach channels strictly by provenance strength; never downgrade a stronger basis with a weaker hit:
1. **`published`** (`self_published` or `org_published` on an official page)
2. **`signature`** (from an email signature pointer `mail:<inbox>/<thread>#<msg>`, plus `published_work_mobile` on an official `.gov`/org page)
3. **`unverified`** (third-party enrichment tool, always `low` confidence)
4. **`pattern_guess`** (domain pattern inference, always `low` confidence, label `Guess`)
5. **`org_inbox`** (generic `info@` / `office@` fallback on the organisation, ranked below personal addresses)

---

## 6. Consumable Output Contract: Pre-Room Brief & Proof-Capture Loop

### A. 60-Second Pre-Room Brief Template
```markdown
# Pre-room brief: <Event Title>
**Room:** <Day DD Mon YYYY, HH:MM–HH:MM TZ> · <Venue & Street Address> · Status: <booked/invited/tentative>
**Source:** <Event URL> (checked YYYY-MM-DD) · Event record: <id>

## Best people to meet (3–5 max)
- **<Name>** (<Role @ Org>, [source · YYYY-MM-DD]): <warm route or "Cold — approach after session">. *Opener:* <1 concrete shared thread from fresh hook or talk>. *Contact basis:* <published / none on file>.
- **<Name>** *(Guess, not confirmed: <basis>)*: <why listed separately; never assert they will attend>.

## One thing to do in the room
<Single clear objective — e.g. thank the host after the panel and ask about the next term's slate.>

## Proof capture
Snap 2–3 photos (room/stage, slide, or with host/new contact if they are happy) and send them with one line on who you met. Respect Chatham House Rule if applicable.
```

### B. Post-Room Proof-Capture Loop
1. **In the room:** user takes 2–3 photos (room/stage, slide, or with host/contact with consent) and sends them with a 1-line note.
2. **File:** agent creates `YYYY-MM-DD-<room-slug>/notes.md` (room, date, people met, useful points, consent noted).
3. **Log:** agent logs `khudi people touch "<person>" --channel room --direction two_way --summary "Met at <room>; <one-line context>" --source "user-said"` (and optional `khudi people proof-add` for photos/slides), marking the room `attended` only with the capture or `user-said` proof.
4. **Post idea:** agent adds one post idea (hook, photo, who to thank/tag) to `ideas.md`; **the user writes and posts** (agent never posts).
5. **Follow-up updates:** anyone met gets a clear follow-up card when there is real news to share (user writes DMs; emails stay drafts until confirmed).
6. **Weekly score:** Friday/weekly scorecard counts verified captures under `Proof (P1)` and surfaces unused post ideas.

---

## 7. "Do Not Claim" Discipline

| Observation | Allowed Operational Capture | **Do Not Claim** |
|---|---|---|
| Mention, tag, repost, public endorsement | `exposure`, `status=signal`, `loop_aspect=bridge_building_visibility` | Intro made, warm contact, or win |
| One-way reaction or comment on user's post | `engaged`: `khudi people touch "<person>" --channel linkedin --direction one_way --summary "Liked the post" --source "<permalink>"` (`<=30d`) | Two-way relationship or warm intro route |
| Two-way DM/email exchange or logged meeting | `warm` (`<=90d` two-way proof) | Bare co-presence or calendar booking = meeting |
| Mutual contact or shared employer | Potential route only if both links are sourced (`possible intro via same employer`) | *"Y knows X"* or *"Y will introduce us"* without sourced link |
| Explicit recommendation or intro offered | `recommended` (`status=recommended`) or `offered` (`status=offered`) | Introduction completed or meeting agreed |
| Intro actually sent (`from -> to via`) | `made` (`status=made`) with source + timestamp | Accepted, met, or commercial result |
| Recipient accepts intro | New status annotation `status=accepted; supersedes_status_of=<id>` | A second introduction event or meeting held |
| Room invite, booking, or attendance | Door/option status (`invited` / `booked` / `attended` with Signal 1–5) | Booking = attended; room listing = qualified warm option |
| Page self-reactions (user/brand liking own posts) | Logged separately as outbound `self_reaction` | Earned external engagement or inbound warmth |
| Landed outcome | `Win` (`status=landed`) **only** with outcome proof or user confirmation | Mention, invite, planned call, or follower growth = win |
| Candidate photo or unconfirmed stage | `candidate` proof/stage | Confirmed proof without user confirmation or live source |
